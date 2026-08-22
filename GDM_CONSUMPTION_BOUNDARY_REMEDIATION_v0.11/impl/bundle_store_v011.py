"""Durable bundle store for v0.11. REFERENCE_PROCESS_ONLY.

Layout, all under one store root that lives OUTSIDE the package tree:

    staging/<version>/     candidate files, not yet durable
    committed/<version>/   fsynced candidate files, immutable once written
    prepared.json          the prepare record for the in-flight transaction
    active.json            the published pointer: {version, digest}

The store deliberately does NOT know about witnesses, epochs, or acceptance.
It answers three questions honestly -- what is staged, what is durable, what
is active -- and `evidence_writer_v011` composes them into the state machine.
Keeping the store dumb is what lets the post-commit readback be a real
independent measurement rather than a restatement of an in-memory variable
(taxonomy Failure B: v0.10.1's shipped fixture compared only presence).

`discard_version` is guarded: it refuses to remove a committed version, so a
mistaken post-witness cleanup cannot destroy the authenticated candidate that
roll-forward needs.
"""

import hashlib
import json
import os
import shutil
import tempfile

BUNDLE_FILE_NAMES = ("events.json", "checkpoint.json")

STAGE_INVALID_FILE_SET = "STAGE_INVALID_FILE_SET"
STAGE_FILE_TOO_LARGE = "STAGE_FILE_TOO_LARGE"
STAGE_NOT_UTF8 = "STAGE_NOT_UTF8"
STAGE_FAILED = "STAGE_FAILED"
PREPARE_FAILED = "PREPARE_FAILED"
DURABLE_COMMIT_FAILED = "DURABLE_COMMIT_FAILED"
DURABLE_COMMIT_ABSENT_STAGING = "DURABLE_COMMIT_ABSENT_STAGING"
READBACK_MISSING = "READBACK_MISSING"
READBACK_DIGEST_MISMATCH = "READBACK_DIGEST_MISMATCH"
PROMOTE_FAILED = "PROMOTE_FAILED"
PROMOTE_NOT_COMMITTED = "PROMOTE_NOT_COMMITTED"
DISCARD_COMMITTED_FORBIDDEN = "DISCARD_COMMITTED_FORBIDDEN"

MAX_BUNDLE_FILE_BYTES = 1 << 22


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write(path, payload):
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
    _fsync_dir(directory)


def bundle_digest_of(files):
    """Digest over the COMPLETE file set: names, lengths, and bytes.

    Length is folded in so no pair of files can be re-split to collide, and
    the name set is folded in so a missing file is a different bundle rather
    than a shorter one."""
    hasher = hashlib.sha256()
    hasher.update(b"GDM-V011-BUNDLE|")
    for name in sorted(files):
        payload = files[name]
        hasher.update(name.encode("utf-8"))
        hasher.update(b"|")
        hasher.update(str(len(payload)).encode("ascii"))
        hasher.update(b"|")
        hasher.update(payload)
        hasher.update(b"|")
    return hasher.hexdigest()


class BundleStore(object):

    __slots__ = ("_root",)

    def __init__(self, root):
        self._root = os.path.abspath(root)
        for sub in ("", "staging", "committed"):
            os.makedirs(os.path.join(self._root, sub), exist_ok=True)

    @property
    def root(self):
        return self._root

    def _staging_dir(self, version):
        return os.path.join(self._root, "staging", str(version))

    def _committed_dir(self, version):
        return os.path.join(self._root, "committed", str(version))

    # -- stage --------------------------------------------------------------

    def stage(self, version, files):
        """Returns (digest, findings). Total."""
        try:
            if type(files) is not dict \
                    or set(files) != set(BUNDLE_FILE_NAMES):
                return None, [STAGE_INVALID_FILE_SET]
            for name in BUNDLE_FILE_NAMES:
                payload = files[name]
                if type(payload) is not bytes:
                    return None, [STAGE_INVALID_FILE_SET + ":" + name]
                if len(payload) > MAX_BUNDLE_FILE_BYTES:
                    return None, [STAGE_FILE_TOO_LARGE + ":" + name]
                try:
                    payload.decode("utf-8", "strict")
                except Exception:
                    return None, [STAGE_NOT_UTF8 + ":" + name]
            target = self._staging_dir(version)
            if os.path.isdir(target):
                shutil.rmtree(target)
            os.makedirs(target)
            for name in BUNDLE_FILE_NAMES:
                _atomic_write(os.path.join(target, name), files[name])
            _fsync_dir(target)
            return bundle_digest_of(files), []
        except Exception:
            return None, [STAGE_FAILED]

    # -- prepare ------------------------------------------------------------

    def prepare(self, record):
        try:
            _atomic_write(os.path.join(self._root, "prepared.json"),
                          json.dumps(record, sort_keys=True).encode("utf-8"))
            return True, []
        except Exception:
            return False, [PREPARE_FAILED]

    def prepared(self):
        """The prepare record, or None if there is none.

        An UNREADABLE record is not None. Collapsing "corrupt" into "absent"
        would let a damaged in-flight transaction read as a clean store, which
        is the class of mistake the handoff's "corrupted or missing prepared
        candidates" test exists to catch."""
        path = os.path.join(self._root, "prepared.json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as stream:
                return json.loads(stream.read().decode("utf-8"))
        except Exception:
            return {"PREPARED_RECORD": "UNREADABLE"}

    def clear_prepared(self):
        path = os.path.join(self._root, "prepared.json")
        try:
            if os.path.exists(path):
                os.unlink(path)
                _fsync_dir(self._root)
        except Exception:
            pass

    # -- durable commit -----------------------------------------------------

    def durable_commit(self, version):
        try:
            source = self._staging_dir(version)
            if not os.path.isdir(source):
                return False, [DURABLE_COMMIT_ABSENT_STAGING]
            target = self._committed_dir(version)
            if os.path.isdir(target):
                shutil.rmtree(target)
            os.replace(source, target)
            _fsync_dir(target)
            _fsync_dir(os.path.join(self._root, "committed"))
            _fsync_dir(os.path.join(self._root, "staging"))
            return True, []
        except Exception:
            return False, [DURABLE_COMMIT_FAILED]

    def committed_files(self, version):
        directory = self._committed_dir(version)
        if not os.path.isdir(directory):
            return None
        files = {}
        try:
            for name in sorted(os.listdir(directory)):
                path = os.path.join(directory, name)
                if not os.path.isfile(path):
                    return None
                with open(path, "rb") as stream:
                    files[name] = stream.read()
        except Exception:
            return None
        return files

    def bundle_digest(self, version):
        """Recomputed from the ACTUAL committed bytes, every time.

        Never cached and never taken from the prepare record: a corrupted
        events.json must change this value (taxonomy Failure B)."""
        files = self.committed_files(version)
        if files is None:
            return None
        return bundle_digest_of(files)

    def readback_matches(self, version, digest):
        actual = self.bundle_digest(version)
        if actual is None:
            return False, [READBACK_MISSING]
        if actual != digest:
            return False, [READBACK_DIGEST_MISMATCH]
        return True, []

    # -- promote ------------------------------------------------------------

    def promote(self, version):
        try:
            digest = self.bundle_digest(version)
            if digest is None:
                return False, [PROMOTE_NOT_COMMITTED]
            _atomic_write(
                os.path.join(self._root, "active.json"),
                json.dumps({"ACTIVE_VERSION": version,
                            "BUNDLE_DIGEST": digest},
                           sort_keys=True).encode("utf-8"))
            return True, []
        except Exception:
            return False, [PROMOTE_FAILED]

    def active(self):
        path = os.path.join(self._root, "active.json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as stream:
                return json.loads(stream.read().decode("utf-8"))
        except Exception:
            return None

    def active_version(self):
        record = self.active()
        return None if record is None else record.get("ACTIVE_VERSION")

    def active_recorded_digest(self):
        record = self.active()
        return None if record is None else record.get("BUNDLE_DIGEST")

    # -- discard ------------------------------------------------------------

    def discard_version(self, version, allow_committed=False):
        """Remove a staged version. Returns (ok, findings).

        Refuses to delete a COMMITTED version unless explicitly allowed,
        which nothing in the write path does. QA-F05's cleanup destroyed the
        exact authenticated candidate that roll-forward needed; here that
        call fails loudly instead."""
        try:
            staging = self._staging_dir(version)
            if os.path.isdir(staging):
                shutil.rmtree(staging)
                _fsync_dir(os.path.join(self._root, "staging"))
            committed = self._committed_dir(version)
            if os.path.isdir(committed):
                if not allow_committed:
                    return False, [DISCARD_COMMITTED_FORBIDDEN]
                shutil.rmtree(committed)
                _fsync_dir(os.path.join(self._root, "committed"))
            return True, []
        except Exception:
            return False, [DISCARD_COMMITTED_FORBIDDEN]
