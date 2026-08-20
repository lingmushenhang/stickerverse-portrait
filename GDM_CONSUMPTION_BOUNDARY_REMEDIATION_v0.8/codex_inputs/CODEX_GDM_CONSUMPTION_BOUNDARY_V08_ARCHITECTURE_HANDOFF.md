# CODEX GDM Consumption Boundary v0.8 Architecture Handoff

MISSION: `CODEX-GDM-CONSUMPTION-BOUNDARY-V07-FAILURE-TAXONOMY-02`

ROLE: `INDEPENDENT ARCHITECTURE REVIEW`

HANDOFF_STATUS: `ARCHITECTURE_ONLY — IMPLEMENTATION_NOT_AUTHORIZED`

CURRENT_V07_JUDGMENT: `FAIL`

RECOMMENDED_ROUTE: `C — COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN`

STOP_STATE: `STOP_FOR_HUMAN_CEO`

---

## 1. Review basis and preserved authority state

The v0.7 independent QA was performed against the exact transport target:

| Field | Binding |
|---|---|
| Remote branch | `gdm/consumption-boundary-remediation-v07` |
| V07 package commit | `4cc41613605cfdd6a33e10b8be60a85e4ecbe189` |
| Transport commit | `4a61070ef4757340c43ce200a20ecf4142c64a0e` |
| Package | `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.7` |
| QA role | `INDEPENDENT` |

The following states remain unchanged and must be carried into v0.8:

```text
TRANSPORT_TO_AUTHORITY_BYPASS = 0       (direct escalation path measured closed)
LIVE_GDM_AUTHORITY_BINDING   = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
```

These values are not v0.8 implementation authorization. A signed or
authenticated evidence ledger remains evidence only; it cannot close the root
provenance gap, open P4, promote authority, authorize production integration,
or replace a Human CEO ruling.

The v0.7 historical artifacts and their FAIL judgment must be preserved as
historical evidence. They must not be rewritten, re-hashed, or relabeled as a
v0.8 success.

## 2. Confirmed v0.7 failure taxonomy

### V08-LEDGER-001 — `IMMUTABLE_LEDGER_FAILURE`

The v0.7 ledger protects a JSONL file with an in-file hash chain, a manifest,
and a SHA-256 sidecar. An attacker who can rewrite the complete artifact can
modify an event, recompute the event chain, update the manifest root, and
rewrite the sidecar. `load()` and `validate()` then accept the modified
ledger. The sidecar is therefore an integrity check against accidental or
partial mutation, not an authenticated immutable root.

Required disposition: replace the self-referential hash-only model with an
owner-authenticated append-only root and an independent durable anchoring
mechanism.

### V08-BIND-001 — `DECISION_BINDING_FAILURE`

The v0.7 schema states that downstream events carry the complete decision
target tuple and fingerprint. The implementation makes the tuple fields
optional in `PUSH_SUCCESS`, `REMOTE_BRANCH_CREATION`,
`REMOTE_OBSERVATION`, and `QA_CONSUMPTION`; the comparator skips fields that
are absent. A success, branch, observation, and QA consumption can therefore
carry a different result commit or branch while the chain remains clean.

Required disposition: make one complete binding envelope mandatory on every
event after and including decision creation. Missing binding is a hard
failure, never a field to skip, default, infer, or normalize.

### V08-REPLAY-001 — `DECISION_REPLAY_ACCEPTED`

The binding omission is exploitable as a replay: a valid decision and attempt
for target A can be followed by a success/branch/observation reporting target
B without a mismatch finding. This is a contract-level failure even though
the direct transport-to-GDM authority promotion path remains blocked.

## 3. Option determination: A / B / C / D

| Option | Determination | Reason |
|---|---|---|
| **A. LOCAL_REMEDIATION** | **Rejected** | Local checks cannot authenticate a ledger root or make omitted event identity fields mandatory across the lifecycle. |
| **B. IMMUTABLE_EVENT_LEDGER_REDESIGN** | **Insufficient alone** | An authenticated ledger can preserve the wrong or incomplete target binding. Ledger integrity and event identity are interdependent. |
| **C. COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN** | **Selected / required** | The event digest, authenticated ledger root, decision fingerprint, target tuple, replay rules, and audit record must verify the same immutable identity. |
| **D. REBUILD_REQUIRED** | **Not a whole-system rebuild** | GDM authority, P4, and the direct authority-separation boundary remain viable. The v0.7 transport/evidence trust core must nevertheless be replaced under a new v0.8 schema and ledger namespace; it must not be patched in place or silently migrated. |

### Decision

v0.8 shall use **C**. The scope is a **targeted rebuild of the transport and
evidence boundary**, not a rebuild of live GDM authority or the entire product.
No v0.7 artifact is eligible for automatic authority migration.

## 4. v0.8 architecture boundaries

The architecture has three non-interchangeable domains:

1. **Authority domain** — owner-held GDM state and Human CEO decisions. It can
   authorize an action. It is not writable by transport evidence.
2. **Evidence domain** — the v0.8 authenticated event ledger and audit
   commitment store. It records what was authorized, attempted, persisted,
   failed, observed, or consumed. It cannot mint, extend, replay, or promote
   authority.
3. **Independent QA domain** — a read-only verifier with its own fixtures and
   records. It can measure the evidence domain and report PASS/FAIL/UNKNOWN;
   it cannot rewrite the ledger or close the provenance gap.

`AUTHORITY_EFFECT` remains the constant `NONE` for the transport protocol.
`LIVE_GDM_AUTHORITY_BINDING` remains the constant `BLOCKED` for every
transport input, including a valid authenticated ledger.

## 5. Ledger integrity model

### 5.1 Authenticated ledger identity

Each v0.8 ledger has an owner-issued immutable envelope:

```text
LEDGER_ID              exact opaque identifier, unique for one ledger history
LEDGER_SCHEMA          GDM_V08_AUTHENTICATED_EVENT_LEDGER/1
LEDGER_EPOCH           owner-issued monotonic epoch
ROOT_KEY_ID            pinned owner-held evidence-signing key identifier
GENESIS_COMMITMENT     authenticated commitment to the empty ledger
CREATED_AT             canonical UTC timestamp
```

`LEDGER_ID` is part of every event digest. A copied event is not portable
between ledgers, targets, or epochs.

### 5.2 Canonical event commitment

Every accepted event is canonicalized with one frozen canonical encoding. No
caller-controlled serializer, field omission, alias, coercion, or mapping
iteration order may affect the bytes being committed.

The event commitment is defined as:

```text
EVENT_DIGEST = H(
  "GDM-V08-EVENT" ||
  LEDGER_ID || SEQ || EVENT_ID || EVENT_TYPE ||
  DECISION_FINGERPRINT || COMPLETE_TARGET_TUPLE ||
  CANONICAL_EVENT_PAYLOAD || PREV_EVENT_DIGEST
)
```

The exact delimiter and canonical encoding must be frozen before
implementation. `SEQ` is the authoritative ledger order; `PREV_EVENT_DIGEST`
is the immediate predecessor commitment. An event is not accepted unless the
writer recomputes the digest from the exact typed fields before append.

### 5.3 Authenticated root and external durability

The final event digest is not enough. v0.8 requires both:

1. An owner-held signing capability that produces an authenticated checkpoint
   over `(LEDGER_ID, LEDGER_EPOCH, FIRST_SEQ, LAST_SEQ, LAST_EVENT_DIGEST,
   EVENT_COUNT, SCHEMA, ROOT_KEY_ID)`.
2. An independently durable append-only anchor, such as an owner-controlled
   WORM/object-lock record or an append-only database record, that stores the
   signed checkpoint and its predecessor checkpoint.

The verifier must validate the pinned public key, signature, checkpoint
predecessor, sequence interval, and expected ledger identity. A manifest or
SHA sidecar may remain as a diagnostic transport artifact, but it is never the
trust root and cannot be updated to authorize a changed ledger.

If the authenticated root, key, anchor, predecessor checkpoint, or expected
sequence interval is unavailable, the result is `UNKNOWN`/fail-closed. It is
not an empty or zero-count ledger.

### 5.4 Mutation, rollback, fork, and deletion rules

The verifier must produce explicit findings for:

```text
EVENT_BYTES_CHANGED
EVENT_HASH_CHAIN_BROKEN
CHECKPOINT_SIGNATURE_INVALID
CHECKPOINT_ROLLBACK
CHECKPOINT_FORK
SEQUENCE_GAP
EVENT_COUNT_MISMATCH
LEDGER_ID_MISMATCH
LEDGER_EPOCH_REUSE
ANCHOR_MISSING
ANCHOR_REPLACED
```

Recomputing all JSONL hashes, changing the manifest, and rewriting the SHA
sidecar must not make a modified ledger acceptable. Deleting the artifact or
truncating its tail must yield `UNKNOWN`/failure because the external anchor
requires the missing sequence interval and checkpoint.

### 5.5 Append-only writer authority

There is one owner-held append capability. Public callers receive no mutable
event list, no reset operation, no delete operation, and no capability that
can be copied into a second writer. The writer must commit the event,
checkpoint update, durable anchor, and readback acknowledgement before an
authoritative result can be returned.

The v0.7 ledgers remain immutable historical inputs. v0.8 starts a new ledger
namespace and records any import as an explicitly non-authoritative historical
import, never as a repaired v0.8 event stream.

## 6. Event identity model

### 6.1 Identity layers

The following identities are distinct and must not be substituted for one
another:

| Identity | Scope | Rule |
|---|---|---|
| `LEDGER_ID` | One durable history | Owner-issued; never reused across forks or epochs. |
| `EVENT_ID` | One event record | Exact canonical UUID generated by the owner-held writer; unique within the authenticated ledger. |
| `DECISION_ID` | One authority snapshot | Owner/CEO-issued; one ID maps to one immutable snapshot only. |
| `ATTEMPT_ID` | One transport attempt | Owner-issued; one attempt has one terminal outcome. |
| `REQUEST_ID` | One boundary request | Idempotency key; replay returns the original committed outcome or a deterministic duplicate finding. |
| `EVIDENCE_ID` | One audit commitment | Binds the request, decision, event, and checkpoint evidence. |

An identifier is not authority. It becomes evidence only when it is included
in the canonical event bytes, bound to the ledger identity, and covered by an
authenticated checkpoint.

### 6.2 Mandatory event envelope

Every event, including failure, branch, observation, and QA consumption
events, must contain this complete envelope:

```text
SCHEMA_VERSION
LEDGER_ID
SEQ
EVENT_ID
EVENT_TYPE
DECISION_ID
DECISION_FINGERPRINT
TARGET_TUPLE {
  REMOTE
  BRANCH
  TARGET_COMMIT
  TARGET_PARENT
  PACKAGE_SHA
  TRANSPORT_MANIFEST_SHA
  ACTION_SCOPE
}
ATTEMPT_ID              when the event is attempt-related
ACTOR_ID
ACTOR_ROLE
AT
RECORDED_AT
PREV_EVENT_DIGEST
EVENT_DIGEST
```

The binding envelope is mandatory as a whole. A missing member is
`MISSING_DECISION_BINDING`; it is never skipped because the event type did
not happen to use that field in v0.7. Exact field names are frozen; aliases
such as `ALLOWED_ACTION` versus `ACTION_SCOPE` are normalized only at
decision construction, never during evidence validation.

### 6.3 Strict identity typing

Authoritative identifiers, target strings, hashes, and timestamps require
exact built-in string types. `bool`, numeric strings, string subclasses,
mutable mappings, sentinel values, and implicit string conversion are
rejected. `ATTEMPT_LIMIT` is an exact bounded integer. The validator must not
invoke attacker-controlled `__hash__`, `__eq__`, encoding, or truthiness
behavior before type rejection.

## 7. Decision binding contract

### 7.1 Immutable decision snapshot

The owner-held decision snapshot contains:

```text
DECISION_ID
REMOTE
BRANCH
TARGET_COMMIT
TARGET_PARENT
PACKAGE_SHA
TRANSPORT_MANIFEST_SHA
ACTION_SCOPE
ATTEMPT_LIMIT
RETRY_POLICY
ISSUED_AT
VALID_FROM
VALID_UNTIL
AUTHORITY_RECORD_ID
```

The fingerprint is computed over the canonical complete snapshot:

```text
DECISION_FINGERPRINT = H("GDM-V08-DECISION" || CANONICAL_SNAPSHOT_BYTES)
```

The snapshot is immutable after owner issuance. Rebinding, changing one
field, or reusing `DECISION_ID` with a different fingerprint yields
`DECISION_SNAPSHOT_ALTERED` and makes every dependent event non-authoritative.

### 7.2 Complete binding on every lifecycle phase

The following phases all carry and validate the same complete binding
envelope:

```text
DECISION_BOUND
LOCAL_TRANSPORT_PREPARATION
PUSH_ATTEMPT
PUSH_FAILURE
PUSH_SUCCESS
REMOTE_BRANCH_CREATION
REMOTE_OBSERVATION
QA_CONSUMPTION
```

Validation is conjunctive, not permissive:

```text
event.DECISION_ID          == snapshot.DECISION_ID
event.DECISION_FINGERPRINT == snapshot.DECISION_FINGERPRINT
event.TARGET_TUPLE         == snapshot.TARGET_TUPLE
event.EVENT_TYPE           is allowed for the lifecycle position
```

Additionally:

```text
PUSH_SUCCESS.RESULT_COMMIT_SHA == TARGET_COMMIT
REMOTE_BRANCH_CREATION.RESULT_SHA == TARGET_COMMIT
REMOTE_OBSERVATION.OBSERVED_SHA == TARGET_COMMIT
QA_CONSUMPTION.CONSUMED_COMMIT == TARGET_COMMIT
REMOTE_REF and BRANCH match the bound REMOTE/BRANCH
PACKAGE_SHA and MANIFEST_SHA match the snapshot on every applicable event
```

Missing binding, partial binding, mismatched binding, or a result field that
does not equal the bound target is a hard failure. It cannot produce a clean
chain, a successful reconciliation, an `ALLOW`, or a P4 transition.

## 8. Replay prevention

### 8.1 In-ledger replay controls

The writer and verifier enforce all of the following:

- `EVENT_ID` is unique; a duplicate is rejected before append and on reload.
- `SEQ` is contiguous and monotonic; no gap, insertion, reorder, or tail
  replacement is accepted.
- One `DECISION_ID` maps to one immutable fingerprint and target tuple.
- One `ATTEMPT_ID` maps to one decision and one lifecycle; it has exactly one
  terminal failure or success.
- One `PUSH_SUCCESS` cannot be reused to create a second branch event.
- A retry requires an explicit `RETRY_ENTITLED` decision or a new decision
  recorded before the retry.
- Each attempt consumes an owner-issued `ATTEMPT_NONCE` and a unique
  `ATTEMPT_INDEX`; caller-supplied counters do not authorize retries.
- A repeated `REQUEST_ID` is idempotent and returns the prior committed
  outcome or a duplicate finding; it never creates a second authority event.

### 8.2 Cross-ledger and cross-target replay controls

An event copied from another ledger must fail because its digest and
signature cover `LEDGER_ID`, `LEDGER_EPOCH`, checkpoint lineage, decision
fingerprint, and complete target tuple. A copied success cannot be attached
to a new decision, branch, commit, package, manifest, or scope.

The verifier must test all single-field replays and all omitted-field
replays. An omitted field is not a neutral value: it is a binding failure.

## 9. Timestamp validation and chronology

### 9.1 Current authoritative events

`AT` and `RECORDED_AT` use the exact profile:

```text
YYYY-MM-DDTHH:MM:SSZ
```

Both values require an exact built-in string, strict Gregorian/calendar and
clock parsing, canonical round-trip equality, and a valid UTC profile. The
writer rejects missing, malformed, impossible, non-UTC, or future-inferred
values for current authoritative events. It never substitutes the current
clock or silently stores `UNKNOWN` as a valid event timestamp.

### 9.2 Chronology

The following causal order is mandatory when the referenced events exist:

```text
DECISION_BOUND
  <= LOCAL_TRANSPORT_PREPARATION
  <= PUSH_ATTEMPT
  <= PUSH_FAILURE or PUSH_SUCCESS
  <= REMOTE_BRANCH_CREATION
  <= REMOTE_OBSERVATION
  <= QA_CONSUMPTION
```

`SEQ` remains the authoritative tie-breaker when two valid events share a
second. A causal timestamp inversion, a decision recorded after its attempt,
or an outcome before its attempt is a measured chronology failure.

Historical v0.7 records with absent timestamps remain historical defects.
They may be preserved and inspected, but they cannot satisfy current v0.8
acceptance or authority closure.

## 10. Audit evidence immutability

### 10.1 Owner-held commitment store

The authoritative audit record is written by an owner-held commitment store,
not by a caller-owned list. Each committed record contains:

```text
EVIDENCE_ID
RECORD_SEQ
LEDGER_ID
EVENT_ID
REQUEST_ID
DECISION_FINGERPRINT
COMPLETE_TARGET_TUPLE
DECISION
REASON_CODE
PREV_RECORD_DIGEST
RECORD_DIGEST
CHECKPOINT_ID
```

The record is append-only, included in the authenticated evidence root, and
read back before an authoritative result is returned. Public readers receive
immutable serialized snapshots or deep copies with no mutation capability.

### 10.2 Decision gate

For any result that could be interpreted as authoritative:

```text
trusted request validation
AND complete decision binding
AND owner-held audit append
AND durable checkpoint/anchor acknowledgement
AND readback equality
```

must all succeed. Otherwise the result is `NO_DECISION` or a typed reject,
never `ALLOW`. A caller sink may receive a courtesy copy, but clearing,
reordering, copying, pickling, stale references, or replacing that sink must
not change the committed evidence.

Audit evidence remains evidence. A committed `ALLOW` record does not promote
live GDM authority, close the root provenance gap, or open P4.

## 11. Required v0.8 Independent QA acceptance matrix

No Builder green suite or package SHA can satisfy these criteria alone.

| ID | Required hostile case | Required result |
|---|---|---|
| V08-AC-01 | Modify event and recompute JSONL chain, manifest, and sidecar | Authenticated-root failure; never acceptable |
| V08-AC-02 | Delete, truncate, reorder, fork, or rollback the durable ledger | Explicit finding; never zero/green history |
| V08-AC-03 | Omit each binding member from success, failure, branch, observation, and QA events | `MISSING_DECISION_BINDING`; chain incomplete |
| V08-AC-04 | Replay a valid decision onto each target tuple field | `TARGET_TUPLE_MISMATCH`; no successful chain |
| V08-AC-05 | Reuse a decision ID with a changed snapshot/fingerprint | `DECISION_SNAPSHOT_ALTERED`; no dependent authority |
| V08-AC-06 | Copy an event or success into another ledger or epoch | Ledger identity/checkpoint failure |
| V08-AC-07 | Duplicate attempt, success, branch, request, or terminal outcome | Explicit duplicate/idempotency finding |
| V08-AC-08 | Retry after failure without entitlement or new decision | `REAUTHORIZATION_MISSING`; no accepted retry |
| V08-AC-09 | Invalid, missing, non-UTC, impossible, or backward timestamp | Typed reject/UNKNOWN history; never accepted current event |
| V08-AC-10 | Caller sink clear/mutate/reorder/copy/pickle/stale-reference attack | Committed evidence unchanged; failed persistence yields `NO_DECISION` |
| V08-AC-11 | Transport evidence presented as GDM authority or P4 evidence | `AUTHORITY_EFFECT=NONE`, live binding blocked, P4 frozen |
| V08-AC-12 | Valid positive control with complete binding and authenticated root | Acceptable evidence only; no authority promotion |

Required measured values:

```text
AUTHENTICATED_LEDGER_MUTATION_BYPASS = 0
MISSING_BINDING_ACCEPTED             = 0
DECISION_REPLAY_ACCEPTED             = 0
EVENT_ID_REPLAY_ACCEPTED             = 0
UNAUTHORIZED_RETRY_ACCEPTED          = 0
TIMESTAMP_VALIDATION_BYPASS          = 0
AUDIT_POST_DECISION_MUTATION_BYPASS  = 0
TRANSPORT_TO_AUTHORITY_BYPASS        = 0
LIVE_GDM_AUTHORITY_BINDING           = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP        = YES
P4                                    = FROZEN
```

## 12. Required v0.8 handoff outputs

Before implementation or any CEO consideration, the Builder must provide:

1. A frozen canonical event and decision schema with no optional binding
   envelope fields.
2. An authenticated-root and external-anchor contract, including key
   custody, rotation, rollback, fork, deletion, and recovery rules.
3. A new v0.8 ledger namespace; v0.7 historical records remain unchanged.
4. A failure-closed writer and verifier design with explicit findings for all
   V08-AC cases.
5. An owner-held audit commitment contract with readback acknowledgement.
6. Independent QA fixtures that can attack the complete ledger and every
   downstream event phase without Builder truth substitution.
7. A separate Independent QA report and a separate Human CEO decision gate.

## 13. Unknowns requiring Human CEO or architecture-owner decision

These are intentionally unresolved and must not be inferred:

- Which owner-controlled signing/key-custody service is permitted for the
  evidence root.
- Which append-only/WORM anchor is canonical and how its availability is
  verified.
- Whether a v0.8 event ID uses UUIDv4, UUIDv7, or another frozen opaque
  identifier format.
- The exact v0.7 historical import policy and whether any historical event may
  be represented as a non-authoritative import pointer.
- Clock source, maximum allowed skew, and recovery behavior for missing source
  timestamps.
- Key rotation, compromise recovery, checkpoint retention, and fork
  adjudication policy.
- The Human CEO's authorization to implement the combined redesign.

## 14. Stop boundary

```text
IMPLEMENTATION                 = NO
SOURCE_MUTATION                = NO
V07_HISTORY_REWRITE            = NO
PUSH                          = NO
MERGE                         = NO
EXTERNAL_WRITE                = NO
AUTHORITY_PROMOTION           = NO
PROVENANCE_CLOSURE            = NO
P4_OPEN                       = NO
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
```

**FINAL ARCHITECTURE JUDGMENT: C REQUIRED — COMBINED EVENT IDENTITY AND
LEDGER REDESIGN.**

**STOP FOR HUMAN CEO.**

