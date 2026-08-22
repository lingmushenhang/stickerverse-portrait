"""Durable transaction journal and irreversible-commit state machine.

Closes QA-F05 / RC-04 (NON_ATOMIC_POST_DECISION_DURABILITY).

The Codex handoff specifies the states exactly:

    PRIOR_COMPLETE -> STAGED -> PREPARED -> RESERVED -> DURABLE_COMMITTED
      -> WITNESS_COMMITTED -> PROMOTED -> POST_READBACK_VERIFIED -> PUBLISHED

    QUARANTINED is the only terminal failure state after WITNESS_COMMITTED.

The v0.10.1 defect was not that rollback-after-commit was chosen by mistake;
it was that nothing in the system could tell the difference. `fail()` called
`witness.abort()`, discarded the new bundle, and cleared prepared state on
every failure path, including the one that ran after a durable witness
commit.

v0.11 therefore makes the invalid transition STRUCTURALLY UNREPRESENTABLE.
`record()` is the only way to change state, it validates against
`_ALLOWED`, and there is no edge from WITNESS_COMMITTED or later back to
ROLLED_BACK. A caller that tries gets ROLLBACK_AFTER_WITNESS_FORBIDDEN and
the journal does not move. The trust root independently refuses
WITNESS_ABORT on a committed reservation, so the same rule is enforced on
both sides of the process boundary.

Every record is fsynced before `record()` returns, so the journal is
restart-readable at every transition -- which is what the required
process-kill fault tests actually exercise.
"""

import json
import os
import tempfile

PRIOR_COMPLETE = "PRIOR_COMPLETE"
STAGED = "STAGED"
PREPARED = "PREPARED"
RESERVED = "RESERVED"
DURABLE_COMMITTED = "DURABLE_COMMITTED"
WITNESS_COMMITTED = "WITNESS_COMMITTED"
PROMOTED = "PROMOTED"
POST_READBACK_VERIFIED = "POST_READBACK_VERIFIED"
PUBLISHED = "PUBLISHED"
ROLLED_BACK = "ROLLED_BACK"
QUARANTINED = "QUARANTINED"
RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"

ORDER = (PRIOR_COMPLETE, STAGED, PREPARED, RESERVED, DURABLE_COMMITTED,
         WITNESS_COMMITTED, PROMOTED, POST_READBACK_VERIFIED, PUBLISHED)

IRREVERSIBLE_FROM = WITNESS_COMMITTED

TERMINAL = (PUBLISHED, ROLLED_BACK, QUARANTINED)

ROLLBACK_AFTER_WITNESS_FORBIDDEN = "ROLLBACK_AFTER_WITNESS_FORBIDDEN"
ILLEGAL_TRANSITION = "TXN_ILLEGAL_TRANSITION"
JOURNAL_UNREADABLE = "TXN_JOURNAL_UNREADABLE"
JOURNAL_MALFORMED_RECORD = "TXN_JOURNAL_MALFORMED_RECORD"
TXN_UNKNOWN = "TXN_UNKNOWN"

_ALLOWED = {
    # A transaction refused during validation, before anything is staged,
    # still has to reach a terminal state -- otherwise it lingers as
    # "unfinished" and makes an otherwise clean ledger unconsumable.
    PRIOR_COMPLETE: (STAGED, ROLLED_BACK),
    STAGED: (PREPARED, ROLLED_BACK),
    PREPARED: (RESERVED, ROLLED_BACK),
    RESERVED: (DURABLE_COMMITTED, ROLLED_BACK),
    DURABLE_COMMITTED: (WITNESS_COMMITTED, ROLLED_BACK),
    # From here on there is no edge back to ROLLED_BACK. This is the whole
    # point of the module.
    WITNESS_COMMITTED: (PROMOTED, QUARANTINED, RECONCILIATION_REQUIRED),
    PROMOTED: (POST_READBACK_VERIFIED, QUARANTINED, RECONCILIATION_REQUIRED),
    POST_READBACK_VERIFIED: (PUBLISHED, QUARANTINED, RECONCILIATION_REQUIRED),
    PUBLISHED: (),
    ROLLED_BACK: (),
    RECONCILIATION_REQUIRED: (QUARANTINED, PROMOTED, POST_READBACK_VERIFIED),
    QUARANTINED: (),
}


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def is_at_or_after_witness(state):
    if state in (QUARANTINED, RECONCILIATION_REQUIRED):
        return True
    if state not in ORDER:
        return False
    return ORDER.index(state) >= ORDER.index(IRREVERSIBLE_FROM)


class TransactionJournal(object):
    """Append-only, fsynced, restart-readable transaction journal."""

    __slots__ = ("_root", "_path")

    def __init__(self, root):
        self._root = os.path.abspath(root)
        os.makedirs(self._root, exist_ok=True)
        self._path = os.path.join(self._root, "txn_journal.jsonl")
        if not os.path.exists(self._path):
            handle, temp_path = tempfile.mkstemp(dir=self._root, prefix=".tmp-")
            with os.fdopen(handle, "wb") as stream:
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self._path)
            _fsync_dir(self._root)

    @property
    def path(self):
        return self._path

    # -- reading ------------------------------------------------------------

    def records(self):
        """All journal records in order. Returns (records, findings). Total."""
        if not os.path.exists(self._path):
            return [], [JOURNAL_UNREADABLE]
        try:
            with open(self._path, "rb") as stream:
                raw = stream.read()
        except Exception:
            return [], [JOURNAL_UNREADABLE]
        records, findings = [], []
        for index, line in enumerate(raw.decode("utf-8", "replace").splitlines()):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except Exception:
                findings.append(JOURNAL_MALFORMED_RECORD + ":" + str(index))
                continue
            if type(record) is not dict or type(record.get("STATE")) is not str \
                    or type(record.get("TXN_ID")) is not str:
                findings.append(JOURNAL_MALFORMED_RECORD + ":" + str(index))
                continue
            records.append(record)
        return records, findings

    def state_of(self, txn_id):
        """Latest recorded state for one transaction, or None."""
        records, _findings = self.records()
        state = None
        for record in records:
            if record["TXN_ID"] == txn_id:
                state = record["STATE"]
        return state

    def records_of(self, txn_id):
        records, _findings = self.records()
        return [r for r in records if r["TXN_ID"] == txn_id]

    def unfinished_transactions(self):
        """Transactions whose latest state is not terminal.

        Restart reconciliation starts here: anything left mid-flight by a
        process death is visible without consulting memory."""
        records, _findings = self.records()
        latest = {}
        for record in records:
            latest[record["TXN_ID"]] = record["STATE"]
        return sorted(txn for txn, state in latest.items()
                      if state not in TERMINAL)

    # -- writing ------------------------------------------------------------

    def record(self, txn_id, state, payload=None):
        """Append one durable state record. Returns (ok, findings).

        Refuses any transition not in `_ALLOWED`, and refuses ROLLED_BACK
        from WITNESS_COMMITTED onward with a distinct finding so the fault
        suite can assert on the exact refusal."""
        if type(txn_id) is not str or not txn_id:
            return False, [ILLEGAL_TRANSITION + ":TXN_ID"]
        if state not in _ALLOWED:
            return False, [ILLEGAL_TRANSITION + ":UNKNOWN_STATE"]
        current = self.state_of(txn_id)
        if current is None:
            if state != PRIOR_COMPLETE:
                return False, [ILLEGAL_TRANSITION + ":" + str(current)
                               + "->" + state]
        else:
            if state not in _ALLOWED[current]:
                if state == ROLLED_BACK and is_at_or_after_witness(current):
                    return False, [ROLLBACK_AFTER_WITNESS_FORBIDDEN]
                return False, [ILLEGAL_TRANSITION + ":" + current + "->" + state]
        record = {"TXN_ID": txn_id, "STATE": state}
        if payload is not None:
            record["PAYLOAD"] = payload
        line = json.dumps(record, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False) + "\n"
        try:
            with open(self._path, "ab") as stream:
                stream.write(line.encode("utf-8"))
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            return False, [JOURNAL_UNREADABLE]
        return True, []
