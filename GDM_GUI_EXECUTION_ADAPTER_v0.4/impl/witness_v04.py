"""GDM GUI Execution Adapter v0.4 — external anti-rollback monotonic witness.

The v0.3 journal HMAC chain authenticated the *presented snapshot* but proved
nothing about its *freshness*: twelve copied pre-execution stores were accepted
and executed (FT-013..FT-024). Integrity is not freshness.

The witness is the freshness anchor. It is deliberately NOT derived from the
store it protects:

* it lives in a witness root created and owned by the SUPERVISOR, in a
  different directory from the owner store, so copying or restoring the store
  does not copy or roll back the witness;
* it is authenticated by a witness key held in the supervisor's key custody,
  never inside the store and never on any caller-reachable path;
* it records ``(owner_instance, release_digest, policy_digest, epoch,
  journal_sequence, head_hash)`` and advances strictly monotonically;
* a lower sequence, an equal sequence with a different head, an unknown owner
  instance, a wrong release/policy binding, or an unknown epoch is REFUSED and
  the caller-visible effect is a quarantine, never a silent accept.

`ANTI_ROLLBACK_WITNESS_SELF_AUTHENTICATED_ONLY = 0`: the witness record is
authenticated by a key the protected store does not contain, so a copied store
cannot mint a matching witness state.
"""

import fcntl
import json
import os

import core_v04 as CORE

WITNESS_SCHEMA = "GDM_GUI_V04_WITNESS/1"

WITNESS_REFUSED = "WITNESS_REFUSED"
WITNESS_ROLLBACK = "WITNESS_ROLLBACK_REFUSED"
WITNESS_FORK = "WITNESS_HEAD_FORK_REFUSED"
WITNESS_UNKNOWN_OWNER = "WITNESS_UNKNOWN_OWNER"
WITNESS_RELEASE_MISMATCH = "WITNESS_RELEASE_MISMATCH"
WITNESS_POLICY_MISMATCH = "WITNESS_POLICY_MISMATCH"
WITNESS_EPOCH_MISMATCH = "WITNESS_EPOCH_MISMATCH"
WITNESS_CORRUPT = "WITNESS_RECORD_CORRUPT"
WITNESS_ABSENT = "WITNESS_RECORD_ABSENT"

RECORD_NAME = "witness.json"
KEY_NAME = "witness_key.bin"


class Witness(object):
    """Owner/supervisor-side monotonic witness over a witness root."""

    __slots__ = ("_root", "_key", "_record_path")

    def __init__(self, root, key):
        if type(key) is not bytes or len(key) != 32:
            raise CORE.Refusal(WITNESS_REFUSED + ":KEY")
        self._root = root
        self._key = key
        self._record_path = os.path.join(root, RECORD_NAME)

    # -- record authentication ---------------------------------------------

    def _mac(self, body):
        return CORE.mac_hex(self._key, CORE.canonical(body))

    def _read(self):
        if not os.path.exists(self._record_path):
            return None
        try:
            with open(self._record_path, "rb") as fh:
                rec = json.loads(fh.read().decode("utf-8"))
        except Exception:
            raise CORE.Refusal(WITNESS_CORRUPT + ":PARSE")
        if type(rec) is not dict or "MAC" not in rec:
            raise CORE.Refusal(WITNESS_CORRUPT + ":SHAPE")
        mac = rec.pop("MAC")
        if not CORE.mac_equal(mac, self._mac(rec)):
            raise CORE.Refusal(WITNESS_CORRUPT + ":MAC")
        return rec

    def _write(self, rec):
        body = dict(rec)
        body["MAC"] = self._mac(rec)
        tmp = self._record_path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, CORE.canonical(body))
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(tmp, self._record_path)
        dfd = os.open(self._root, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)

    # -- lifecycle ----------------------------------------------------------

    def register(self, owner_instance, release_digest, policy_digest):
        """First-time registration of an owner instance. Refuses to re-register
        a different instance over an existing record (that is the copied-store
        / fake-owner case)."""
        with _lock(self._root):
            cur = self._read()
            if cur is not None:
                if cur["OWNER_INSTANCE"] != owner_instance:
                    raise CORE.Refusal(WITNESS_UNKNOWN_OWNER)
                if cur["RELEASE_DIGEST"] != release_digest:
                    raise CORE.Refusal(WITNESS_RELEASE_MISMATCH)
                if cur["POLICY_DIGEST"] != policy_digest:
                    raise CORE.Refusal(WITNESS_POLICY_MISMATCH)
                return dict(cur)
            rec = {
                "SCHEMA": WITNESS_SCHEMA,
                "OWNER_INSTANCE": owner_instance,
                "RELEASE_DIGEST": release_digest,
                "POLICY_DIGEST": policy_digest,
                "EPOCH": 1,
                "JOURNAL_SEQUENCE": 0,
                "HEAD_HASH": "GENESIS",
            }
            self._write(rec)
            return dict(rec)

    def current(self):
        with _lock(self._root):
            rec = self._read()
            if rec is None:
                raise CORE.Refusal(WITNESS_ABSENT)
            return dict(rec)

    def open_epoch(self, owner_instance, release_digest, policy_digest):
        """Owner restart: rotate to a new session epoch. Binds the release and
        policy; a different release or policy is refused."""
        with _lock(self._root):
            rec = self._read()
            if rec is None:
                raise CORE.Refusal(WITNESS_ABSENT)
            if rec["OWNER_INSTANCE"] != owner_instance:
                raise CORE.Refusal(WITNESS_UNKNOWN_OWNER)
            if rec["RELEASE_DIGEST"] != release_digest:
                raise CORE.Refusal(WITNESS_RELEASE_MISMATCH)
            if rec["POLICY_DIGEST"] != policy_digest:
                raise CORE.Refusal(WITNESS_POLICY_MISMATCH)
            rec["EPOCH"] = rec["EPOCH"] + 1
            self._write(rec)
            return dict(rec)

    def verify_freshness(self, owner_instance, release_digest, policy_digest,
                         epoch, journal_sequence, head_hash):
        """Startup / pre-commit freshness check.

        The presented store state must EXACTLY match the witness record. A
        store whose sequence is behind the witness is a rollback; a store at
        the same sequence with a different head is a fork; either is refused.
        This is what makes a copied or restored store unusable."""
        with _lock(self._root):
            rec = self._read()
            if rec is None:
                raise CORE.Refusal(WITNESS_ABSENT)
            if rec["OWNER_INSTANCE"] != owner_instance:
                raise CORE.Refusal(WITNESS_UNKNOWN_OWNER)
            if rec["RELEASE_DIGEST"] != release_digest:
                raise CORE.Refusal(WITNESS_RELEASE_MISMATCH)
            if rec["POLICY_DIGEST"] != policy_digest:
                raise CORE.Refusal(WITNESS_POLICY_MISMATCH)
            if not CORE.exact_int(epoch) or epoch != rec["EPOCH"]:
                raise CORE.Refusal(WITNESS_EPOCH_MISMATCH)
            if not CORE.exact_int(journal_sequence):
                raise CORE.Refusal(WITNESS_REFUSED + ":SEQ_TYPE")
            if journal_sequence < rec["JOURNAL_SEQUENCE"]:
                raise CORE.Refusal(WITNESS_ROLLBACK)
            if journal_sequence > rec["JOURNAL_SEQUENCE"]:
                # store claims to be ahead of the witness: the witness is the
                # authority, so an unwitnessed advance is a fork, not freshness
                raise CORE.Refusal(WITNESS_FORK + ":UNWITNESSED_ADVANCE")
            if head_hash != rec["HEAD_HASH"]:
                raise CORE.Refusal(WITNESS_FORK)
            return dict(rec)

    def advance(self, owner_instance, release_digest, policy_digest, epoch,
                from_sequence, to_sequence, new_head):
        """Advance the witness for a committed authority effect. Must be called
        BEFORE the effect is externally acknowledged. Strictly monotonic."""
        with _lock(self._root):
            rec = self._read()
            if rec is None:
                raise CORE.Refusal(WITNESS_ABSENT)
            if rec["OWNER_INSTANCE"] != owner_instance:
                raise CORE.Refusal(WITNESS_UNKNOWN_OWNER)
            if rec["RELEASE_DIGEST"] != release_digest:
                raise CORE.Refusal(WITNESS_RELEASE_MISMATCH)
            if rec["POLICY_DIGEST"] != policy_digest:
                raise CORE.Refusal(WITNESS_POLICY_MISMATCH)
            if epoch != rec["EPOCH"]:
                raise CORE.Refusal(WITNESS_EPOCH_MISMATCH)
            if from_sequence != rec["JOURNAL_SEQUENCE"]:
                raise CORE.Refusal(WITNESS_FORK + ":FROM_SEQUENCE")
            if not CORE.exact_int(to_sequence) or to_sequence <= from_sequence:
                raise CORE.Refusal(WITNESS_ROLLBACK + ":NOT_MONOTONIC")
            rec["JOURNAL_SEQUENCE"] = to_sequence
            rec["HEAD_HASH"] = new_head
            self._write(rec)
            return dict(rec)


class _lock(object):
    """Exclusive cross-process lock over the witness root."""

    __slots__ = ("_path", "_fd")

    def __init__(self, root):
        self._path = os.path.join(root, ".witness.lock")
        self._fd = None

    def __enter__(self):
        self._fd = os.open(self._path, os.O_RDWR | os.O_CREAT, 0o600)
        fcntl.flock(self._fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        try:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
        finally:
            os.close(self._fd)
            self._fd = None
        return False


def create_witness_root(root):
    """Supervisor-only. Creates the witness root and its key. The key is NOT
    placed in the owner store and is never given to the caller."""
    os.makedirs(root, mode=0o700, exist_ok=True)
    try:
        os.chmod(root, 0o700)
    except OSError:
        pass
    key_path = os.path.join(root, KEY_NAME)
    if os.path.exists(key_path):
        with open(key_path, "rb") as fh:
            return fh.read()
    import secrets
    key = secrets.token_bytes(32)
    fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, key)
        os.fsync(fd)
    finally:
        os.close(fd)
    return key
