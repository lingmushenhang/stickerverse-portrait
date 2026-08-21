"""GDM v0.10 transactional bundle store (closes V10-TXN-001).

v0.9 defect: "v0.9 publishes the external witness before all staged files are
promoted. Three independently replaceable files are treated as one commit
without a durable multi-file commit record or atomic version pointer."

v0.10 contract -- an immutable VERSIONED BUNDLE plus ONE atomic pointer:

    bundles/<version>/{events.json,checkpoint.json,anchor.json}
    PREPARED.json     durable transaction intent
    ACTIVE            atomic pointer naming the committed version

Commit ordering, and why it is the ordering:

    1 VALIDATE      candidate rejected -> nothing written at all
    2 STAGE         bundle written under a NEW version dir; ACTIVE unchanged
    3 PREPARE       durable intent record; ACTIVE unchanged
    4 RESERVE       witness reservation; A RESERVATION IS NOT A HEAD
    5 DURABLE COMMIT+FSYNC of every bundle file
    6 READBACK      re-open the exact staged bytes and compare digests
    7 WITNESS COMMIT   <-- THE atomic commit decision point
    8 PROMOTE       os.replace of ACTIVE (atomic on POSIX)
    9 PUBLISH       in-memory snapshot handle issued

The witness commit is the single point that decides the transaction, which
is what makes "commit is atomic at the authority level" true across two
stores. Recovery is therefore total and deterministic:

  * witness head == PREPARED bundle digest  -> the commit WAS decided;
    recovery completes it by promoting ACTIVE (roll forward).
  * otherwise                                -> the commit was NOT decided;
    recovery discards the staged version (roll back).

Either way the result is the PRIOR complete commit or the NEW complete
commit -- never a mixed event/checkpoint/anchor/witness state. Failure at
any step leaves ACTIVE, the witness head, and memory at their pre-call
values (V10-TXN-02/03/04/05/06/08).

`fault_hook` is an explicitly injected test seam. Production passes None.
"""

import os
import shutil

import owner_capability_v101 as OC
import parser_v101 as PARSE

BUNDLE_FILES = ("events.json", "checkpoint.json", "anchor.json")

COMMIT_READBACK_MISMATCH = "COMMIT_READBACK_MISMATCH"
COMMIT_STAGE_FAILED = "COMMIT_STAGE_FAILED"
COMMIT_PROMOTE_FAILED = "COMMIT_PROMOTE_FAILED"
BUNDLE_MISSING = "BUNDLE_MISSING"
BUNDLE_CORRUPT = "BUNDLE_CORRUPT"


class InjectedFault(Exception):
    """Raised only by a test fault hook."""


class BundleStore(object):

    def __init__(self, directory, fault_hook=None):
        self._dir = directory
        self._fault = fault_hook
        if not os.path.isdir(self._dir):
            os.makedirs(self._dir)
        bundles = os.path.join(self._dir, "bundles")
        if not os.path.isdir(bundles):
            os.makedirs(bundles)

    # -- paths -------------------------------------------------------------

    def _bundles_dir(self):
        return os.path.join(self._dir, "bundles")

    def version_dir(self, version):
        """TOTAL: a non-integer version is a typed None, not a TypeError
        (v0.10.1 correction for finding F24)."""
        if type(version) is not int or type(version) is bool:
            return None
        return os.path.join(self._bundles_dir(), "v%08d" % version)

    def _active_path(self):
        return os.path.join(self._dir, "ACTIVE")

    def _prepared_path(self):
        return os.path.join(self._dir, "PREPARED.json")

    def _trip(self, point):
        if self._fault is not None:
            self._fault(point)

    # -- durable primitives -------------------------------------------------

    def _fsync_dir(self, path):
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def _write_durable(self, path, raw):
        tmp = path + ".tmp"
        with open(tmp, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)

    # -- read side ----------------------------------------------------------

    def active_version(self):
        path = self._active_path()
        if not os.path.exists(path):
            return None
        try:
            with open(path) as handle:
                text = handle.read().strip()
            return int(text)
        except Exception:
            return None

    def bundle_digest(self, version):
        """Digest recomputed from the EXACT bytes on disk. Never raises."""
        directory = self.version_dir(version)
        if directory is None:
            return None
        parts = []
        for name in BUNDLE_FILES:
            path = os.path.join(directory, name)
            try:
                with open(path, "rb") as handle:
                    raw = handle.read(PARSE.MAX_BYTES + 1)
            except Exception:
                return None
            if len(raw) > PARSE.MAX_BYTES:
                return None
            parts.append(name)
            parts.append(OC._h("GDM-V10-FILE", raw))
        return OC._h("GDM-V10-BUNDLE", version, *parts)

    def read_bundle(self, version):
        """(bundle_dict, findings). Total: malformed content is typed."""
        directory = self.version_dir(version)
        if directory is None or not os.path.isdir(directory):
            return None, [BUNDLE_MISSING]
        out = {}
        events, findings = PARSE.read_records(
            os.path.join(directory, "events.json"))
        if findings:
            return None, [BUNDLE_CORRUPT + ":events:" + findings[0]]
        out["EVENTS"] = events
        for name, key in (("checkpoint.json", "CHECKPOINT"),
                          ("anchor.json", "ANCHOR")):
            value, findings = PARSE.read_object(
                os.path.join(directory, name))
            if findings:
                return None, [BUNDLE_CORRUPT + ":" + name + ":" + findings[0]]
            out[key] = value
        return out, []

    def read_active(self):
        version = self.active_version()
        if version is None:
            return None, None, [BUNDLE_MISSING]
        bundle, findings = self.read_bundle(version)
        if findings:
            return None, version, findings
        return bundle, version, []

    def prepared_record(self):
        path = self._prepared_path()
        if not os.path.exists(path):
            return None
        value, findings = PARSE.read_object(path)
        return None if findings else value

    def fingerprint(self):
        """Authoritative durable-state fingerprint (handoff 5.5)."""
        version = self.active_version()
        return OC._h("GDM-V10-STORE-FP", OC._canonical({
            "ACTIVE_VERSION": version,
            "ACTIVE_BUNDLE_DIGEST":
                self.bundle_digest(version) if version is not None else None,
            "PREPARED": self.prepared_record(),
        }))

    # -- write side ---------------------------------------------------------

    def stage(self, version, files):
        """Write a NEW immutable version dir. ACTIVE is untouched.

        Returns (bundle_digest, findings). A failure here leaves a partial
        version dir that is NOT consumable: it is not ACTIVE, it has no
        PREPARED record, and recovery deletes it (V10-TXN-02)."""
        try:
            directory = self.version_dir(version)
            if directory is None:
                return None, [COMMIT_STAGE_FAILED + ":VERSION_INVALID"]
            if os.path.isdir(directory):
                return None, [COMMIT_STAGE_FAILED + ":VERSION_EXISTS"]
            os.makedirs(directory)
            for name in BUNDLE_FILES:
                self._trip("STAGE_WRITE:" + name)
                raw = files[name]
                if type(raw) is not bytes:
                    return None, [COMMIT_STAGE_FAILED + ":NOT_BYTES"]
                if len(raw) > PARSE.MAX_BYTES:
                    return None, [COMMIT_STAGE_FAILED + ":SIZE"]
                try:
                    raw.decode("utf-8")
                except Exception:
                    return None, [COMMIT_STAGE_FAILED + ":NOT_UTF8"]
                self._write_durable(os.path.join(directory, name), raw)
            self._trip("STAGE_SEAL")
            self._fsync_dir(directory)
            digest = self.bundle_digest(version)
            if digest is None:
                return None, [COMMIT_STAGE_FAILED + ":SEAL"]
            return digest, []
        except InjectedFault:
            return None, [COMMIT_STAGE_FAILED + ":INJECTED"]
        except Exception:
            return None, [COMMIT_STAGE_FAILED]

    def prepare(self, record):
        try:
            self._trip("PREPARE")
            raw = OC._canonical(record)
            self._write_durable(self._prepared_path(), raw)
            self._fsync_dir(self._dir)
            return True, []
        except InjectedFault:
            return False, ["COMMIT_PREPARE_FAILED:INJECTED"]
        except Exception:
            return False, ["COMMIT_PREPARE_FAILED"]

    def durable_commit(self, version):
        """Re-fsync every bundle file, then verify readback of exact bytes."""
        try:
            self._trip("DURABLE_COMMIT")
            directory = self.version_dir(version)
            for name in BUNDLE_FILES:
                fd = os.open(os.path.join(directory, name), os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            self._fsync_dir(directory)
            return True, []
        except InjectedFault:
            return False, ["COMMIT_DURABLE_FAILED:INJECTED"]
        except Exception:
            return False, ["COMMIT_DURABLE_FAILED"]

    def readback_matches(self, version, expected_digest):
        """Re-open the exact bundle and compare (V10-TXN-04/06)."""
        try:
            self._trip("READBACK")
            actual = self.bundle_digest(version)
            if actual is None or actual != expected_digest:
                return False, [COMMIT_READBACK_MISMATCH]
            bundle, findings = self.read_bundle(version)
            if findings:
                return False, findings
            return True, []
        except InjectedFault:
            return False, [COMMIT_READBACK_MISMATCH + ":INJECTED"]
        except Exception:
            return False, [COMMIT_READBACK_MISMATCH]

    def promote(self, version):
        """Atomic pointer promotion."""
        try:
            self._trip("PROMOTE")
            self._write_durable(self._active_path(),
                                ("%d\n" % version).encode("utf-8"))
            self._fsync_dir(self._dir)
            return True, []
        except InjectedFault:
            return False, [COMMIT_PROMOTE_FAILED + ":INJECTED"]
        except Exception:
            return False, [COMMIT_PROMOTE_FAILED]

    def clear_prepared(self):
        try:
            path = self._prepared_path()
            if os.path.exists(path):
                os.remove(path)
                self._fsync_dir(self._dir)
            return True
        except Exception:
            return False

    def discard_version(self, version):
        """Roll back a staged version. Never touches ACTIVE."""
        try:
            if self.active_version() == version:
                return False
            directory = self.version_dir(version)
            if os.path.isdir(directory):
                shutil.rmtree(directory)
                self._fsync_dir(self._bundles_dir())
            return True
        except Exception:
            return False

    # -- recovery -----------------------------------------------------------

    def recover(self, witness_service, ledger_id, epoch):
        """Deterministic crash recovery (V10-TXN-08).

        Resolves to EXACTLY the prior complete commit or the new complete
        commit, decided by whether the witness head named the staged bundle.
        Returns (outcome, findings)."""
        try:
            prepared = self.prepared_record()
            if prepared is None:
                # nothing in flight; clean up any orphan staged dirs
                self._discard_orphans()
                return "NO_TRANSACTION", []
            version = prepared.get("COMMIT_VERSION")
            digest = prepared.get("BUNDLE_DIGEST")
            if type(version) is not int or type(digest) is not str:
                self.clear_prepared()
                return "ROLLED_BACK", ["COMMIT_PREPARE_CORRUPT"]
            head = witness_service._load_head(ledger_id, epoch)
            decided = (head not in (None, "CORRUPT")
                       and head.get("HEAD_DIGEST") == digest
                       and head.get("STATE") == "COMMITTED")
            if decided:
                # the witness decided the commit: ROLL FORWARD
                actual = self.bundle_digest(version)
                if actual != digest:
                    return "RECOVERY_FAILED", [COMMIT_READBACK_MISMATCH]
                if self.active_version() != version:
                    ok, findings = self.promote(version)
                    if not ok:
                        return "RECOVERY_FAILED", findings
                self.clear_prepared()
                witness_service.abort(ledger_id, epoch)
                return "ROLLED_FORWARD", []
            # not decided: ROLL BACK to the prior complete commit
            witness_service.abort(ledger_id, epoch)
            self.discard_version(version)
            self.clear_prepared()
            return "ROLLED_BACK", []
        except Exception:
            return "RECOVERY_FAILED", ["RECOVERY_CONTAINED"]

    def _discard_orphans(self):
        active = self.active_version()
        try:
            for name in os.listdir(self._bundles_dir()):
                if not name.startswith("v"):
                    continue
                try:
                    version = int(name[1:])
                except Exception:
                    continue
                if active is None or version != active:
                    shutil.rmtree(os.path.join(self._bundles_dir(), name),
                                  ignore_errors=True)
        except Exception:
            pass
