"""Durable state owned by the v0.11 external trust root.

Everything in this module lives on the TRUST-ROOT side of the process
boundary. The caller can neither read nor write it through any API; the
caller's only channel is the request/response protocol in
`trust_root_daemon_v011`.

Three ledgers, kept separate on purpose (taxonomy Task 8: distinct fact
classes must not be collapsed into one another):

  EPOCH LEDGER      the current ledger epoch and its history
  DECISION LEDGER   every issued decision and its single-use spend state
  ACCEPTANCE LEDGER every acceptance adjudication and its verdict

The ACCEPTANCE LEDGER is the authoritative answer to the question
"was acceptance ever reached?". It is written by this process and read back
out-of-process by `trust_root_readout_v011`, which is why an attacker who
owns the caller process cannot forge an acceptance: they can make caller-side
code SAY acceptable=True, but they cannot make this file contain an ACCEPTED
row (measured directly by the v0.11 authority regression suite).
"""

import hashlib
import json
import os
import tempfile

CUSTODY_NOT_RATIFIED = "NOT_RATIFIED"
KEY_CUSTODY_NOT_RATIFIED = "KEY_CUSTODY_NOT_RATIFIED"

VERDICT_ACCEPTED = "ACCEPTED"
VERDICT_REFUSED = "REFUSED"

SPEND_UNSPENT = "UNSPENT"
SPEND_SPENT = "SPENT"


def _atomic_write(path, payload):
    """Write-then-fsync-then-rename, with a directory fsync.

    RC-04 (NON_ATOMIC_POST_DECISION_DURABILITY) is the reason this is not a
    plain open().write(): a trust-root record that is not durable before the
    response leaves the process would let a crash erase a decision the caller
    already acted on."""
    directory = os.path.dirname(path)
    handle, temp_path = tempfile.mkstemp(dir=directory, prefix=".tmp-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, path)
    except Exception:
        try:
            os.unlink(temp_path)
        except Exception:
            pass
        raise
    dir_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _atomic_append_line(path, record):
    """Append one JSON line durably.

    Append-only with fsync: an acceptance adjudication is evidence, and
    evidence that can be rewritten is not evidence."""
    line = json.dumps(record, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False) + "\n"
    with open(path, "ab") as stream:
        stream.write(line.encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())


class TrustRootState(object):
    """Durable trust-root state rooted at one directory."""

    def __init__(self, root):
        self._root = os.path.abspath(root)
        self._decisions = os.path.join(self._root, "decisions")
        self._epoch_path = os.path.join(self._root, "epoch.json")
        self._custody_path = os.path.join(self._root, "custody.json")
        self._acceptance_path = os.path.join(self._root, "acceptance_ledger.jsonl")
        self._request_path = os.path.join(self._root, "request_ledger.jsonl")
        self._heads_dir = os.path.join(self._root, "witness_heads")
        os.makedirs(self._decisions, exist_ok=True)
        os.makedirs(self._heads_dir, exist_ok=True)
        if not os.path.exists(self._epoch_path):
            _atomic_write(self._epoch_path,
                          json.dumps({"LEDGER_EPOCH": 1}).encode("utf-8"))
        if not os.path.exists(self._custody_path):
            # The custody model is frozen NOT_RATIFIED. Ratifying it is an
            # explicit Human CEO decision (KEY_CUSTODY_MODEL = NOT_RATIFIED)
            # and there is no code path in v0.11 that changes this value.
            _atomic_write(self._custody_path, json.dumps({
                "KEY_CUSTODY_MODEL": CUSTODY_NOT_RATIFIED,
                "RATIFICATION_AUTHORITY": "HUMAN_CEO",
                "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
            }).encode("utf-8"))
        for path in (self._acceptance_path, self._request_path):
            if not os.path.exists(path):
                _atomic_write(path, b"")

    # -- epoch --------------------------------------------------------------

    def epoch(self):
        with open(self._epoch_path, "rb") as stream:
            return json.loads(stream.read().decode("utf-8"))["LEDGER_EPOCH"]

    def advance_epoch(self):
        new_epoch = self.epoch() + 1
        _atomic_write(self._epoch_path,
                      json.dumps({"LEDGER_EPOCH": new_epoch}).encode("utf-8"))
        return new_epoch

    # -- custody ------------------------------------------------------------

    def custody_model(self):
        """Always NOT_RATIFIED. Not read from disk, and there is no setter.

        The value is the module constant, deliberately NOT the file. The file
        is a RECORD of the standing decision, not its source: if the verdict
        were read from disk, anything able to write that file could ratify key
        custody, which is precisely the Human CEO decision v0.11 must not
        make. `custody_record_tampered()` reports a disagreement between the
        constant and the record so the tamper is visible, but the verdict does
        not move."""
        return CUSTODY_NOT_RATIFIED

    def custody_record_tampered(self):
        """True if the on-disk custody record no longer matches the constant."""
        try:
            with open(self._custody_path, "rb") as stream:
                recorded = json.loads(
                    stream.read().decode("utf-8")).get("KEY_CUSTODY_MODEL")
        except Exception:
            return True
        return recorded != CUSTODY_NOT_RATIFIED

    def custody_blockers(self):
        """The acceptance gate. Ratification is a Human CEO decision that no
        code path in v0.11 can make, so this list is never empty."""
        blockers = [KEY_CUSTODY_NOT_RATIFIED]
        if self.custody_record_tampered():
            blockers.append("CUSTODY_RECORD_TAMPERED")
        return blockers

    # -- decisions ----------------------------------------------------------

    def _decision_path(self, decision_id):
        if type(decision_id) is not str or not decision_id:
            return None
        # decision ids are trust-root generated hex; refuse anything else so a
        # caller-supplied id can never traverse out of the decision directory
        if any(character not in "0123456789abcdef" for character in decision_id):
            return None
        return os.path.join(self._decisions, decision_id + ".json")

    def record_issue(self, decision_id, record):
        path = self._decision_path(decision_id)
        if path is None:
            return False
        if os.path.exists(path):
            return False
        payload = dict(record)
        payload["SPEND_STATE"] = SPEND_UNSPENT
        _atomic_write(path, json.dumps(payload, sort_keys=True).encode("utf-8"))
        return True

    def load_decision(self, decision_id):
        path = self._decision_path(decision_id)
        if path is None or not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as stream:
                return json.loads(stream.read().decode("utf-8"))
        except Exception:
            return None

    def record_spend(self, decision_id, epoch):
        """Single-use spend. Returns (ok, finding).

        Cross-epoch replay is refused here, in the trust root, not only by a
        caller-side comparison -- QA-F03's lesson is that a caller-side rule
        is a caller-replaceable rule."""
        record = self.load_decision(decision_id)
        if record is None:
            return False, "DECISION_UNKNOWN"
        if record.get("LEDGER_EPOCH") != epoch:
            return False, "DECISION_REPLAY_CROSS_EPOCH"
        if record.get("LEDGER_EPOCH") != self.epoch():
            return False, "DECISION_REPLAY_CROSS_EPOCH"
        if record.get("SPEND_STATE") == SPEND_SPENT:
            return False, "DECISION_ALREADY_CONSUMED"
        record["SPEND_STATE"] = SPEND_SPENT
        _atomic_write(self._decision_path(decision_id),
                      json.dumps(record, sort_keys=True).encode("utf-8"))
        return True, None

    def decision_count(self):
        return len([name for name in os.listdir(self._decisions)
                    if name.endswith(".json")])

    def spent_count(self):
        total = 0
        for name in os.listdir(self._decisions):
            if not name.endswith(".json"):
                continue
            record = self.load_decision(name[:-5])
            if record and record.get("SPEND_STATE") == SPEND_SPENT:
                total += 1
        return total

    # -- acceptance ---------------------------------------------------------

    # -- witness heads ------------------------------------------------------

    def _head_path(self, ledger_id, epoch):
        key = hashlib.sha256(
            json.dumps([ledger_id, epoch], sort_keys=True).encode("utf-8")
        ).hexdigest()[:32]
        return os.path.join(self._heads_dir, key + ".json")

    def load_head(self, ledger_id, epoch):
        """The committed witness head, read from durable trust-root state.

        Durable rather than in-memory because a witness commit is the
        irreversible decision point: it must survive a trust-root restart, or
        restart reconciliation would have no authority to reconcile against."""
        path = self._head_path(ledger_id, epoch)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as stream:
                return json.loads(stream.read().decode("utf-8"))
        except Exception:
            return None

    def store_head(self, ledger_id, epoch, head):
        _atomic_write(self._head_path(ledger_id, epoch),
                      json.dumps(head, sort_keys=True).encode("utf-8"))

    def head_count(self):
        return len([n for n in os.listdir(self._heads_dir)
                    if n.endswith(".json")])

    def record_acceptance(self, record):
        _atomic_append_line(self._acceptance_path, record)

    def record_request(self, record):
        _atomic_append_line(self._request_path, record)

    def acceptance_rows(self):
        return read_jsonl(self._acceptance_path)

    @property
    def root(self):
        return self._root


def read_jsonl(path):
    """Total JSONL reader: a malformed line is reported, never raised."""
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, "rb") as stream:
        raw = stream.read()
    for index, line in enumerate(raw.decode("utf-8", "replace").splitlines()):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            rows.append({"MALFORMED_ROW": index})
    return rows
