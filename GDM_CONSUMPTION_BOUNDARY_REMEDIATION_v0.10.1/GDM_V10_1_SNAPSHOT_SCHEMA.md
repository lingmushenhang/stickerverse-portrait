# GDM v0.10.1 Verified Snapshot Schema

## Handle

`snapshot_v101.VerifiedSnapshotHandle` — opaque, `__slots__ = ("_token",)`.
The handle carries **no authoritative data**; it is a lookup key.

## Registry entry (module-private)

| Key | Purpose |
|---|---|
| `RECORD` | deep-frozen authoritative content |
| `COMMITMENT` | sealed digest over the complete representation |
| `HANDLE` | **the issued handle object itself** |

`resolve()` requires all three to agree: exact type, token present, and
`entry["HANDLE"] is handle`.

**Why the HANDLE key exists.** In v0.10 the entry was keyed by token alone, so
anyone who could read a live handle's `_token` minted authority from it — a
constructed handle, a subclass, or a *revived* dead handle all resolved
cleanly (finding F23). Identity binding means possessing a token is no longer
possessing authority.

## Sealed record

| Field | Bound into the commitment |
|---|---|
| `LEDGER_ID`, `LEDGER_SCHEMA`, `LEDGER_EPOCH` | yes |
| `COMMIT_VERSION`, `BUNDLE_DIGEST` | yes |
| `EVENT_STREAM` (tuple of frozen mappings) | yes |
| `EVENT_COUNT`, `POLICY_DIGEST` | yes |
| `WITNESS_BINDING` (`GENERATION`, `HEAD_DIGEST`, `PROVIDER_ID`, `EVENT_COUNT`) | yes |

`SNAPSHOT_DIGEST = sha256("GDM-V101-SNAPSHOT", canonical(record))` over the
**complete** representation, re-derived on every `resolve()`, so altering
metadata while retaining the stored commitment yields
`SNAPSHOT_COMMITMENT_MISMATCH`.

## Consumption rule — scoped precisely

**No CONSUMER path reads events from any source other than
`snapshot_v101.resolve()`.** `lifecycle_v101.validate_events`, `accounting`,
`reconcile` and `state_digest` accept only a handle.

v0.10's schema stated this as an absolute ("no code path reads events
elsewhere"), which the trust core necessarily contradicts (finding F30):
`evidence_core_v101.verify_and_load` reads the committed bundle from disk
exactly once in order to **build** the snapshot. Construction reads; consumption
does not. Those are different claims and are now stated as such.

## Rejected inputs

Caller dicts, event lists, shallow copies, deep copies, JSON round-trips,
pickle round-trips, constructed handles, subclasses carrying a stolen token,
revived dead handles, `None`, and scalars — all `SNAPSHOT_NOT_AUTHORITATIVE`
(`V101-B08`, `V101-B09`).

## Documented limit

`object.__setattr__` bypasses any pure-Python `__setattr__`. With identity
binding this can only **kill** a handle (denial). It cannot forge one and, as
of v0.10.1, cannot revive one. Fail-closed, never fail-open.
