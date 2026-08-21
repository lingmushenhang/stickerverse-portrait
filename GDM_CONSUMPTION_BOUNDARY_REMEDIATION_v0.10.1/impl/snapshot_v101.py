"""GDM v0.10 opaque verified snapshot (closes V10-SNAP-001).

v0.9 defect: "`__slots__` prevents dynamic attributes but does not make
existing slots immutable... The snapshot is an ordinary caller-reachable
object rather than an opaque owner-held capability."

v0.10 contract:
  * The authoritative content lives in a MODULE-PRIVATE registry keyed by an
    unguessable handle token. The handle object a caller holds carries NO
    authoritative data at all -- mutating the handle cannot alter bytes,
    digest, count, epoch, policy digest, witness binding, or outcome.
  * Content is deep-frozen; projections are defensive copies.
  * The sealed digest commits to the COMPLETE representation (canonical event
    stream + policy digest + witness binding + epoch + commit version), not
    to selected metadata, so metadata-only alteration cannot retain an old
    digest (V10-SNAP-04).
  * v0.10 defect F23: the registry was keyed by token ALONE, so anyone who
    could read a live handle's `_token` could mint authority from it --
    `VerifiedSnapshotHandle(stolen_token)` resolved cleanly, a subclass
    carrying the token resolved cleanly, and a dead handle could be REVIVED
    by writing the token back. v0.10.1 binds the registered HANDLE OBJECT
    itself and compares by identity (`entry["HANDLE"] is handle`), so a
    token is no longer sufficient: only the exact object `issue()` returned
    is authoritative.
  * `object.__setattr__` can still bypass any pure-Python `__setattr__`, but
    with identity binding that only KILLS a handle (denial). It cannot FORGE
    one, and it can no longer REVIVE one. Fail-closed, never fail-open.
  * Only `issue()` -- called by the trust core after verification -- can
    create an entry. A caller-constructed snapshot, event list, mapping, or
    deserialised copy is not accepted anywhere (V10-SNAP-02): consumers call
    `resolve()`, which admits only a registered handle.
"""

import os

import owner_capability_v101 as OC

SNAPSHOT_NOT_AUTHORITATIVE = "SNAPSHOT_NOT_AUTHORITATIVE"
SNAPSHOT_COMMITMENT_MISMATCH = "SNAPSHOT_COMMITMENT_MISMATCH"

# module-private; never exported, never returned to a caller
_REGISTRY = {}


class VerifiedSnapshotHandle(object):
    """An opaque owner-issued handle. Deliberately carries no authority
    data: the token is a lookup key into the private registry."""

    __slots__ = ("_token",)

    def __init__(self, token):
        object.__setattr__(self, "_token", token)

    def __setattr__(self, name, value):
        raise AttributeError(SNAPSHOT_NOT_AUTHORITATIVE)

    def __delattr__(self, name):
        raise AttributeError(SNAPSHOT_NOT_AUTHORITATIVE)

    def __repr__(self):
        return "<VerifiedSnapshotHandle %s>" % str(self._token)[:12]


def sealed_commitment(record):
    """Commitment to the COMPLETE immutable representation."""
    return OC._h("GDM-V101-SNAPSHOT", OC._canonical({
        "LEDGER_ID": record["LEDGER_ID"],
        "LEDGER_SCHEMA": record["LEDGER_SCHEMA"],
        "LEDGER_EPOCH": record["LEDGER_EPOCH"],
        "COMMIT_VERSION": record["COMMIT_VERSION"],
        "BUNDLE_DIGEST": record["BUNDLE_DIGEST"],
        "EVENT_STREAM": record["EVENT_STREAM"],
        "EVENT_COUNT": record["EVENT_COUNT"],
        "POLICY_DIGEST": record["POLICY_DIGEST"],
        "WITNESS_BINDING": record["WITNESS_BINDING"],
    }))


def issue(record):
    """Register a verified snapshot and return an opaque handle.

    `record` must already be verified by the trust core; this function seals
    it. The token is 32 random bytes: a caller cannot guess or forge one."""
    frozen = OC.deep_freeze(OC.thaw(record))
    commitment = sealed_commitment(OC.thaw(frozen))
    token = OC._h("GDM-V101-TOKEN", os.urandom(32).hex(), commitment)
    handle = VerifiedSnapshotHandle(token)
    # the HANDLE OBJECT itself is part of the registry entry, so possessing a
    # token is no longer possessing authority (v0.10.1 correction for F23)
    _REGISTRY[token] = {"RECORD": frozen, "COMMITMENT": commitment,
                        "HANDLE": handle}
    return handle


def resolve(handle):
    """Admit ONLY an owner-issued handle. Returns (record_copy, findings).

    A caller-created snapshot object, dict, event list, or deserialised copy
    is rejected as non-authoritative (V10-SNAP-02). Total: never raises."""
    try:
        # EXACT type: a subclass carrying a stolen token is not authoritative
        if type(handle) is not VerifiedSnapshotHandle:
            return None, [SNAPSHOT_NOT_AUTHORITATIVE]
        token = object.__getattribute__(handle, "_token")
        entry = _REGISTRY.get(token)
        if entry is None:
            return None, [SNAPSHOT_NOT_AUTHORITATIVE]
        # IDENTITY binding: possessing the token is not possessing authority
        if entry.get("HANDLE") is not handle:
            return None, [SNAPSHOT_NOT_AUTHORITATIVE]
        record = OC.thaw(entry["RECORD"])
        # re-derive the commitment on every consumption: metadata-only
        # alteration cannot survive with the old digest (V10-SNAP-04)
        if sealed_commitment(record) != entry["COMMITMENT"]:
            return None, [SNAPSHOT_COMMITMENT_MISMATCH]
        return record, []
    except Exception:
        return None, [SNAPSHOT_NOT_AUTHORITATIVE]


def projection(handle):
    """Read-only metadata projection for reporting. Defensive copy."""
    record, findings = resolve(handle)
    if findings:
        return None, findings
    return {
        "LEDGER_ID": record["LEDGER_ID"],
        "LEDGER_SCHEMA": record["LEDGER_SCHEMA"],
        "LEDGER_EPOCH": record["LEDGER_EPOCH"],
        "COMMIT_VERSION": record["COMMIT_VERSION"],
        "BUNDLE_DIGEST": record["BUNDLE_DIGEST"],
        "EVENT_COUNT": record["EVENT_COUNT"],
        "POLICY_DIGEST": record["POLICY_DIGEST"],
        "SNAPSHOT_DIGEST": sealed_commitment(record),
    }, []


def snapshot_digest(handle):
    view, findings = projection(handle)
    return None if findings else view["SNAPSHOT_DIGEST"]
