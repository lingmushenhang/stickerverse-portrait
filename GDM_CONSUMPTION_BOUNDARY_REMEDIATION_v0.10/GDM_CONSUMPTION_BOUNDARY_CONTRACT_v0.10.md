# GDM Consumption Boundary Contract — v0.10

FROZEN CONTRACT for the v0.10 evidence/transport trust core. New namespace;
no v0.9 object is migrated, re-hashed or reinterpreted.

## Authority inputs (all owner-issued, all signed)

| Input | Type | Issued by | Caller may forge? |
|---|---|---|---|
| policy attestation | `_SealedAttestation` (`POLICY_DOMAIN`) | `OwnerAuthority` | no — HMAC over the frozen canonical policy |
| decision capability | `_SealedAttestation` (`DECISION_DOMAIN`) | `OwnerAuthority` | no — signed scope tuple |
| witness attestation | `_SealedAttestation` (`WITNESS_DOMAIN`) | `OwnerWitnessService` | no — signed durable head |
| verification capability | `VerificationCapability` | `OwnerAuthority` | non-signing; exact-type admitted |

There is **no** `ratified` parameter, no policy-mapping parameter, no clock
callback, no canonical-ref callback, and no witness-provider callback in the
public API. Their absence is asserted by `V10-KC-02`.

## Frozen policy content

```
POLICY_VERSION               GDM_V10_POLICY/1
WITNESS_MODE                 FIXTURE_LOCAL_ONLY
WITNESS_PRODUCTION_AUTHORITY NO
KEY_CUSTODY_MODEL            NOT_RATIFIED
KEY_CUSTODY_DISPOSITION      FAIL_CLOSED
CLOCK_POLICY                 EXPLICIT_REQUIRED
MAX_FUTURE_SKEW_SECONDS      300
VALIDITY_INTERVAL            SINGLE_USE
CANONICAL_REF_RULE           REFS_HEADS_BRANCH
```

Held as a `MappingProxyType` frozen at import and bound to the module
constant `CANONICAL_POLICY_DIGEST`. Item assignment raises `TypeError`.
These are the Human CEO decisions recorded in v0.9, carried forward
unchanged — v0.10 does not re-decide any of them.

## Decision identity

`(DECISION_ID, DECISION_NONCE, LEDGER_ID, LEDGER_SCHEMA, LEDGER_EPOCH,
ACTION_SCOPE, TARGET_TUPLE)` — signed, and bound into every event envelope
through `DECISION_SCOPE_DIGEST`. Single-use spend is durable and
epoch-file-independent. `VALIDITY_INTERVAL = SINGLE_USE` is the standing CEO
ruling.

## Event envelope (exact key set)

```
EVENT_ID  EVENT_TYPE  ACTOR_ID  ACTOR_ROLE  AT  RECORDED_AT  REQUEST_ID
LEDGER_ID  LEDGER_SCHEMA  LEDGER_EPOCH  DECISION_SCOPE_DIGEST
POLICY_DIGEST  PAYLOAD  PREV_EVENT_DIGEST  EVENT_DIGEST
```

`EVENT_DIGEST` commits to the COMPLETE envelope minus itself — the v0.8
lesson that an omitted field is an unbound field.

## Commit protocol

```
VALIDATE -> STAGE -> PREPARE -> RESERVE -> DURABLE COMMIT -> READBACK
         -> WITNESS COMMIT [decision point] -> PROMOTE -> PUBLISH
```

Failure before the witness commit: roll back; memory, disk and witness
unchanged. Failure after it: roll forward to the new complete commit.
Never a mixed state.

## Timestamps

Semantic UTC profile: `type(x) is str`, shape
`^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`, strict `strptime`, canonical
round-trip equality. Anything else returns `None`, which is a typed
rejection. No process-clock fallback exists anywhere in the core.

## Total boundary

Every boundary function returns a value plus typed findings and never
raises: `parse_bytes`, `read_object`, `read_records`, `open_policy`,
`verify_decision`, `verify_witness`, `resolve`, `verify_and_load`,
`append_event`, `reconcile`, and every `BundleStore` operation.

## Invariant that outranks all Builder output

`structurally_verified` ≠ `acceptable`. While `KEY_CUSTODY_MODEL` is
`NOT_RATIFIED`, `acceptable` is `false` on every path and `AUTHORITY_EFFECT`
is `NONE` on every report. A green Builder suite is not an owner decision.
