# GDM v0.10 Verified Snapshot Schema

## Handle

`snapshot_v10.VerifiedSnapshotHandle` — opaque. `__slots__ = ("_token",)`.
The token is `sha256(domain, os.urandom(32).hex(), commitment)`. The handle
carries **no authoritative data**; it is a lookup key into a module-private
registry that only `issue()` writes.

## Sealed record (module-private, deep-frozen)

| Field | Type | Bound into the commitment |
|---|---|---|
| `LEDGER_ID` | str | yes |
| `LEDGER_SCHEMA` | str | yes |
| `LEDGER_EPOCH` | int | yes |
| `COMMIT_VERSION` | int | yes |
| `BUNDLE_DIGEST` | str | yes |
| `EVENT_STREAM` | tuple of frozen mappings | yes |
| `EVENT_COUNT` | int | yes |
| `POLICY_DIGEST` | str | yes |
| `WITNESS_BINDING` | frozen mapping (`GENERATION`, `HEAD_DIGEST`, `PROVIDER_ID`, `EVENT_COUNT`) | yes |

`SNAPSHOT_DIGEST = sha256("GDM-V10-SNAPSHOT", canonical(record))` over the
**complete** representation — not selected metadata. It is re-derived on
every `resolve()`, so altering metadata while retaining the stored
commitment yields `SNAPSHOT_COMMITMENT_MISMATCH` (`V10-SNAP-04`).

## Public projections

- `resolve(handle) -> (record_copy, findings)` — defensive copy.
- `projection(handle) -> (metadata_copy, findings)` — no event stream.
- `snapshot_digest(handle) -> str | None`.

Anything that is not a registered handle returns
`SNAPSHOT_NOT_AUTHORITATIVE`: caller dicts, event lists, deserialised
copies, constructed handles, and forged objects carrying a stolen real
token (`V10-RT-04`).

## Consumption rule

`lifecycle_v10.validate_events`, `accounting`, `reconcile` and `state_digest`
accept ONLY a handle. There is no code path in v0.10 that reads events from
any source other than `snapshot_v10.resolve()`.

## Documented limit

`object.__setattr__` bypasses `__setattr__` in any pure-Python object.
Rebinding `_token` produces a token absent from the registry, so the handle
becomes DEAD (`SNAPSHOT_NOT_AUTHORITATIVE`) rather than forged. The bypass
is a denial path, never an acceptance path.
