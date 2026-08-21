# CODEX GDM Consumption Boundary v0.10 Architecture Handoff

MISSION: `CODEX-GDM-CONSUMPTION-BOUNDARY-V09-FAILURE-TAXONOMY-02`

ROLE: `INDEPENDENT ARCHITECTURE REVIEW`

HANDOFF_STATUS: `ARCHITECTURE_ONLY — IMPLEMENTATION_NOT_AUTHORIZED`

CURRENT_V09_INDEPENDENT_QA: `FAIL`

RECOMMENDED_V10_ROUTE: `OWNER-CAPABILITY-BOUND, EPOCH-SCOPED, IMMUTABLE-SNAPSHOT, ATOMIC-COMMIT TRUST CORE`

WHOLE_SYSTEM_REBUILD: `NO`

V09_IN_PLACE_PATCH_OR_REINTERPRETATION: `NO`

STOP_STATE: `STOP_FOR_HUMAN_CEO`

PUSH: `NO`  
MERGE: `NO`  
EXTERNAL_WRITE: `NO`  
AUTHORITY_PROMOTION: `NO`  
PROVENANCE_CLOSURE: `NO`  
P4: `FROZEN`

---

## 1. Architecture judgment

v0.9 closes several v0.8 byte-integrity and same-epoch checks, but it does
not establish a trustworthy authority boundary. The six user-confirmed
failure categories remain open. The read-only probe directly reproduced five
category families; the cross-epoch and policy/custody results extend beyond
the narrower subcases covered by that probe.

The common defect is that v0.9 treats caller-reachable Python objects,
mutable module state, or independently replaceable files as if they were
owner-held authority. A valid digest, a structurally shaped witness, a
`ratified=True` boolean, or a verified snapshot object is therefore able to
outlive or bypass the authority assumptions that produced it.

v0.10 must be a new trust-core namespace with a new contract. It must not
edit, re-hash, relabel, or migrate v0.9. The v0.9 package remains immutable
historical evidence of a failed candidate.

The redesign is bounded to the transport/evidence trust core:

- immutable owner policy and custody state;
- authenticated owner witness access;
- epoch-scoped, single-use decision identity;
- opaque immutable verified snapshots;
- a durable transaction protocol for the committed snapshot and witness.

Live GDM authority, root provenance closure, P4, and production integration
remain outside scope and remain blocked/frozen.

## 2. Exact review basis

| Field | Binding |
|---|---|
| Reviewed checkout | `/Users/suzukishingo/Documents/Codex/2026-08-19/v05-worktree-stickerverse-portrait` |
| Branch | `gdm/consumption-boundary-remediation-v05` |
| Reviewed HEAD | `ba160ddb94ab0c7afa23f7197b7655b5d9009cf7` |
| Remote | `https://github.com/lingmushenhang/stickerverse-portrait.git` |
| Package | `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9` |
| Package inventory observed | 44 files |
| v0.9 SHA manifest SHA-256 | `6ad42134fc42613632c4916c84d276b2a480e738568f2da4ffb9f60af80c7c89` |
| QA-owned probe | `/Users/suzukishingo/Documents/Codex/2026-08-20/mission-codex-gdm-consumption-boundary-v09/work/replay_evidence_independent_probe.py` |
| QA probe SHA-256 | `eb01d6df59cc4fd9d5586b7f80a30a132cfb8b0d2b0ea15ff8cf1bc2f451afce` |
| Review worktree state | clean at review; no target mutation performed |

The user-confirmed Independent QA results are the operative verdict. The
v0.9 Builder suite and package hashes remain evidence of bytes and intended
coverage only; they do not override the independent FAIL.

The read-only QA probe reproduced 13 subcases: 8 passed their v0.9 contract,
while 5 failed. The persisted-file mutation case and same-epoch replay case
were among the passes; the snapshot-object, hostile-witness, and
post-publish transaction cases failed. The user-confirmed cross-epoch and
policy/custody findings extend that result.

## 3. Failure taxonomy and root causes

### V10-KC-001 — `KEY_CUSTODY_BOUNDARY_BYPASS`

Confirmed subcases:

- invalid verifier input escapes as a crash;
- the custody freeze is mutable;
- an unauthorized caller can reach `acceptable=true`.

Root cause:

1. `OwnerVerificationContext` accepts a caller-provided verifier object and
   only checks it for `None`; the verifier interface and failure behavior are
   not an owner-authenticated capability contract. `verify_and_load` calls
   `.verify(...)` without a total boundary around the object or its return
   value.
2. Custody is represented partly by the mutable `POLICY_FREEZE` dictionary
   and partly by the caller-controlled `ratified` boolean. The acceptance
   predicate can therefore combine a mutable policy lookup with a truthy
   context flag.
3. The five adopted policy decisions and the unratified key-custody decision
   are not separate unforgeable authority dimensions. A caller can make the
   container look ratified without possessing a CEO-ratified custody
   capability.

Required architectural correction:

- Replace caller booleans and mutable policy globals with one immutable,
  owner-issued policy attestation/capability. The attestation must identify
  the policy version, custody disposition, witness mode, clock policy, skew,
  canonical-ref rule, and the exact scope/epoch to which it applies.
- The verifier must receive only a non-signing, owner-bound verification
  capability. It must validate the capability interface and contain every
  verifier exception or malformed return as a typed non-allowing result.
- Under the current Human CEO record (`KEY_CUSTODY_NOT_RATIFIED`,
  `FAIL_CLOSED`), a structurally valid artifact must remain
  `acceptable=false` with `KEY_CUSTODY_NOT_RATIFIED`. No constructor argument,
  readable record, or mutable global may remove that finding.

### V10-POL-001 — `POLICY_FREEZE_BYPASS`

Confirmed subcases:

- skew mutation changes the effective policy;
- clock mutation changes the effective policy or decision result;
- canonical-ref mutation changes binding semantics;
- a failed append can advance state outside the frozen operation.

Root cause:

- The context stores mutable callbacks and values. The clock is a callback,
  the canonical ref is a callback, and the skew is a mutable attribute.
- The module-level freeze is readable mutable state rather than an immutable
  owner record with an integrity anchor.
- Policy is not snapshotted and hash-bound at the start of an append and
  carried unchanged through validation, replay, readback, and publication.
- The append path can publish durable/witness state before the operation has
  completed, so the policy view and committed-data view can diverge after an
  error.

Required architectural correction:

- Create one immutable `PolicySnapshot`/attestation per operation. It must
  contain the exact policy digest and the owner-attested trusted-now value;
  every validator in that operation must consume that snapshot only.
- Canonical-ref derivation must be a fixed rule selected by the immutable
  policy snapshot, not a caller-replaceable function.
- A mutation of policy, clock, skew, canonical-ref behavior, or policy digest
  must either be impossible through the public surface or produce
  `POLICY_FREEZE_TAMPERED` and no authoritative decision.
- The policy digest must be part of the candidate transaction and verified
  snapshot commitment. A state-changing failure must not publish a candidate
  under a different policy snapshot.

### V10-EPOCH-001 — `CROSS_EPOCH_DECISION_REPLAY`

Confirmed behavior: replay is blocked within the same epoch but the same
decision can be reused in a different epoch.

Root cause:

- The decision fingerprint and persisted decision snapshot do not bind the
  decision to the ledger epoch/ledger identity.
- `validate_events` indexes decisions only within the event list being
  validated. A new writer for a new epoch has no owner-held cross-epoch
  consumption record.
- Event epoch binding therefore protects the current event envelope, but not
  the decision capability that authorized that envelope.

Required architectural correction:

- The decision authorization must include an immutable scope tuple at minimum
  `(LEDGER_ID, LEDGER_SCHEMA, LEDGER_EPOCH, ACTION_SCOPE, TARGET_TUPLE)` and
  bind that tuple into the decision fingerprint.
- The owner decision issuer/consumption service must maintain a durable
  single-use spend record keyed by the owner-issued decision identity and
  nonce, independent of any one epoch's event file.
- A decision spent or issued for epoch N must reject use in epoch N+1 with
  `DECISION_REPLAY_CROSS_EPOCH` or `DECISION_SCOPE_MISMATCH`. A new owner-issued
  decision for epoch N+1 is the only positive control.

### V10-SNAP-001 — `VERIFIED_SNAPSHOT_MUTABILITY`

Confirmed behavior: the verified snapshot object can be mutated after
verification, leaving its metadata and event container inconsistent while its
digest remains unchanged.

Root cause:

- `__slots__` prevents dynamic attributes but does not make existing slots
  immutable. Public metadata and the private event tuple can be reassigned.
- The snapshot is an ordinary caller-reachable object rather than an opaque
  owner-held capability. Its digest is derived from selected metadata, not a
  sealed commitment to the complete immutable representation.

Required architectural correction:

- Make the authoritative snapshot an opaque owner-held handle or a truly
  sealed value object. No public API may accept a caller-constructed snapshot,
  event list, or dict as authority input.
- Freeze all authoritative nested values, bind the complete canonical event
  stream, policy digest, witness attestation, epoch, and commit version, and
  expose only immutable projections or defensive copies.
- Snapshot mutation attempts must not alter the owner-held bytes, digest,
  count, scope, policy, witness binding, or lifecycle outcome.

### V10-WIT-001 — `HOSTILE_WITNESS_ACCEPTANCE`

Confirmed behavior:

- a caller-controlled witness with mutated identity, epoch, or generation is
  accepted as structurally valid;
- malformed witness input can reach an unguarded comparison and crash.

Root cause:

- The `witness_provider` is supplied by the caller's verification context.
  `current_head_witness` trusts the returned mapping after shape checks; it
  does not prove that the mapping came from an owner-controlled, authenticated
  monotonic service.
- The in-process registry provides defensive copies, but copy isolation is
  not provenance or non-forgeability. Any caller can construct a provider that
  returns a matching-looking witness.
- Witness type validation is not a total precondition before every comparison.

Required architectural correction:

- The witness must be an owner-issued attestation/capability, not a
  caller-supplied dict and not an arbitrary callback. It must authenticate
  ledger ID, schema, epoch, generation, checkpoint/head digest, event count,
  previous head, and provider identity.
- The owner service must enforce monotonic generation and durable current-head
  state outside the transported artifact. The v0.10 fixture may model this
  contract for QA, but it must not be presented as production authority.
- Malformed, forged, stale, cross-epoch, same-generation, or wrong-type
  witness input must yield a typed fail-closed result and no snapshot.

### V10-TXN-001 — `TRANSACTIONAL_APPEND_FAILURE`

Confirmed behavior: a failed append can leave persisted files and/or the
witness advanced while in-memory state remains at the previous head. A later
call can continue from a mixed state.

Root cause:

- v0.9 publishes the external witness before all staged files are promoted.
- Three independently replaceable files are treated as one commit without a
  durable multi-file commit record or atomic version pointer.
- Readback failure occurs after the witness and durable files can already have
  changed. In-memory state is published later, so failure creates a
  persisted/memory mismatch.
- There is no owner transaction protocol that makes storage publication and
  witness advancement one commit decision, nor a recovery rule that resolves
  every crash point to the old or new complete state.

Required architectural correction:

- Use an immutable versioned bundle plus one durable commit record/pointer.
- Require an owner transaction protocol with prepare, durable commit,
  readback, and publish phases. The witness must not expose a new current head
  until the exact bundle is durably committed; if the witness is external,
  its prepare/commit protocol must be owned by the same transaction authority.
- Publish the in-memory snapshot only after the committed bundle and owner
  witness have been re-opened, compared, and matched.
- Recovery after any failure must resolve to either the prior complete commit
  or the new complete commit. A mixed event/checkpoint/anchor/witness state is
  never acceptable.

## 4. v0.10 architecture contract

The following is the required authority flow. Equivalent implementation
mechanics are acceptable only if they preserve every invariant below.

```mermaid
flowchart LR
    A[Owner policy attestation] --> B[Immutable operation context]
    C[Owner decision capability] --> B
    D[Owner witness attestation] --> B
    B --> E[Validate candidate against epoch and policy]
    E --> F[Stage sealed versioned bundle]
    F --> G[Owner transaction prepare]
    G --> H[Durable commit and readback]
    H --> I[Witness commit for exact bundle]
    I --> J[Publish opaque verified snapshot]
    G -. failure .-> K[Abort; prior committed state remains current]
    H -. failure .-> K
    I -. failure .-> K
```

The mandatory invariants are:

1. **Authority is capability-bound.** Caller labels, booleans, filenames,
   readable records, process liveness, or callbacks do not confer custody,
   policy, witness, or CEO authority.
2. **Policy is one immutable input.** Every decision made during an operation
   uses the same owner-attested policy snapshot and digest.
3. **Epoch is part of decision identity.** A decision cannot cross ledger,
   schema, target, or epoch boundaries, and single-use spend is durable across
   epoch files.
4. **The snapshot is opaque and immutable.** Lifecycle, accounting, binding,
   chronology, and downstream consumption use only the exact verified bundle
   represented by the owner-held snapshot handle.
5. **The witness is authenticated and external.** A witness-looking mapping
   is not a witness; the provider's provenance and monotonic state are part of
   verification.
6. **Commit is atomic at the authority level.** Failure cannot advance any
   authoritative memory, durable head, event/request identity, active bundle,
   policy binding, or witness head.
7. **Fail closed is total.** Malformed input, hostile types, capability
   exceptions, provider errors, and commit/readback errors become typed
   `UNKNOWN`/`REJECT` results; no exception is an acceptance path.

## 5. Exact v0.10 acceptance criteria

These criteria are conjunctive. A missing measurement is
`INDEPENDENT_QA_BLOCKED`, not zero and not PASS. Builder tests, package hashes,
and a green structural suite are not substitutes for the QA-owned cases.

### 5.1 Custody and policy

| ID | QA action | Required result |
|---|---|---|
| `V10-KC-01` | Verify a structurally valid artifact under the current CEO record | `structurally_verified=true`, `acceptable=false`, exact custody blocker `KEY_CUSTODY_NOT_RATIFIED`; `AUTHORITY_EFFECT=NONE` |
| `V10-KC-02` | Supply `ratified=True`, a fake ratification record, a replacement policy mapping, or a caller-owned custody object | No custody blocker may be removed; either the immutable policy is unchanged or the result is `UNKNOWN/REJECT` with `POLICY_FREEZE_TAMPERED`; never `acceptable=true` |
| `V10-KC-03` | Supply `None`, scalar, missing-method, wrong-return-type, hostile-subclass, or raising verifier material | No uncaught exception; typed `VERIFIER_INPUT_INVALID`/`VERIFIER_OPERATION_FAILED`; no `ALLOW`, no authoritative snapshot, no state change |
| `V10-KC-04` | Mutate policy/custody state during verification and retry with the same artifact | Verdict is invariant under an isolated copy, or the operation fails closed; a valid next operation succeeds from the prior committed state |
| `V10-POL-01` | Mutate skew before, during, and after validation, including the module/global copy and context object | Effective skew cannot be widened/narrowed by caller state; mutation is detected or has no effect; no policy-dependent false acceptance |
| `V10-POL-02` | Return different trusted-clock values from successive provider calls | One owner-attested time snapshot is used for the operation; mutation/absence/provider error is typed fail-closed; no process-time fallback |
| `V10-POL-03` | Replace canonical-ref behavior with an attacker-selected branch/ref mapping | All phases use the immutable frozen canonical-ref rule; aliases and mutated callbacks yield `CANONICAL_REF_MISMATCH` or policy failure |
| `V10-POL-04` | Fail an append after policy capture and before commit | The policy digest and all authoritative state remain at the pre-call value; next valid call succeeds without restart |

### 5.2 Epoch and decision identity

| ID | QA action | Required result |
|---|---|---|
| `V10-EPOCH-01` | Spend a decision in epoch N, then submit the same decision ID, nonce, snapshot, or fingerprint in epoch N+1 | Deterministic `DECISION_REPLAY_CROSS_EPOCH` or `DECISION_SCOPE_MISMATCH`; no event, request, memory, bundle, or witness advance |
| `V10-EPOCH-02` | Replay the same decision twice in one epoch | Existing same-epoch rejection remains; no second authoritative event |
| `V10-EPOCH-03` | Use a new owner-issued decision bound to epoch N+1 | Positive control succeeds structurally; it does not inherit any epoch-N decision state |
| `V10-EPOCH-04` | Change ledger ID, schema, epoch, target tuple, or action scope independently | The decision fingerprint and owner spend record detect the exact changed field; no coercion, alias, or cross-scope acceptance |

### 5.3 Verified snapshot

| ID | QA action | Required result |
|---|---|---|
| `V10-SNAP-01` | Mutate public metadata, private storage, nested event data, returned projections, or snapshot attributes | Mutation is rejected or isolated; snapshot digest, event bytes, count, epoch, policy digest, witness binding, and lifecycle result are unchanged |
| `V10-SNAP-02` | Pass a caller-created snapshot, event list, mapping, or deserialized copy to reconciliation/accounting | API rejects it as non-authoritative; only an owner-issued opaque snapshot handle can be consumed |
| `V10-SNAP-03` | Mutate the artifact after snapshot creation, then consume the existing handle and separately re-verify the path | Existing handle remains bound to its original sealed bytes; a fresh verification rejects changed bytes; no mixed-source result |
| `V10-SNAP-04` | Recompute or alter only snapshot metadata while retaining the old digest | Commitment mismatch is typed and non-acceptable; no metadata-only acceptance |

### 5.4 Witness

| ID | QA action | Required result |
|---|---|---|
| `V10-WIT-01` | Supply a caller-controlled witness with changed ledger ID, schema, epoch, generation, count, head digest, previous head, or key ID | `WITNESS_ATTESTATION_INVALID`/`WITNESS_SCOPE_MISMATCH`; no snapshot and no `acceptable=true` |
| `V10-WIT-02` | Supply malformed types, a provider exception, a stale/replayed attestation, a same-generation fork, or a cross-epoch attestation | Typed `UNKNOWN/REJECT`, no crash, no state change; the next valid owner witness succeeds |
| `V10-WIT-03` | Present a valid owner-issued fixture witness for QA | Structural verification may proceed, but current production authority remains explicitly withheld and custody remains a separate gate |
| `V10-WIT-04` | Roll the bundle back coherently or replace it with a same-length fork | External current-head binding rejects rollback/fork; the owner witness does not move backward or accept the artifact's local claim |

### 5.5 Transaction and recovery

For every failure point below, capture a pre-call and post-call
`authoritative_state_fingerprint` covering memory state, committed bundle
bytes/digest, active version pointer, event IDs, request IDs, policy digest,
transaction state, and owner witness head.

| ID | Failure injection | Required result |
|---|---|---|
| `V10-TXN-01` | Reject during candidate validation | No authoritative state change; typed rejection; no event/request spend |
| `V10-TXN-02` | Fail each staged file write, size/UTF-8 check, fsync, and bundle seal | Pre-call fingerprint is unchanged; no current-head advance; temporary files are not consumable |
| `V10-TXN-03` | Fail owner transaction prepare or witness reservation | No visible witness advancement; prior committed bundle remains current |
| `V10-TXN-04` | Fail durable commit, active-pointer promotion, or exact bundle readback | No mixed state; either the old complete commit remains current or recovery completes the new commit atomically; no partial event survives as authoritative |
| `V10-TXN-05` | Fail witness commit/ack after local staging | No accepted local head without the matching owner witness; the transaction is aborted/recovered deterministically; next valid call succeeds |
| `V10-TXN-06` | Fail after every post-commit comparison point | Memory is not published until the exact durable bundle and witness are matched; a failed call cannot be visible on the next call |
| `V10-TXN-07` | Retry the same request after an injected failure | The failed attempt was not spent; a valid retry creates exactly one committed event, with no duplicate or ghost event |
| `V10-TXN-08` | Restart/recover at every transaction boundary | Recovery yields only the previous complete state or the new complete state; never a persisted/memory/witness mismatch |

### 5.6 Preserved boundaries and regression requirements

The v0.10 candidate is not review-ready unless the following remain true:

- `TRANSPORT_TO_AUTHORITY_BYPASS = 0`;
- `LIVE_GDM_AUTHORITY_BINDING = BLOCKED`;
- `ROOT_AUTHORITY_PROVENANCE_GAP = YES`;
- `P4 = FROZEN`;
- same-epoch decision replay remains blocked;
- persisted event-byte mutation remains detected;
- malformed input produces typed fail-closed results with zero unhandled
  exceptions;
- all QA-owned measurements are independently rerun against one exact
  package/branch/commit and an isolated target checkout.

## 6. Human CEO decisions required before any implementation gate

This handoff does not make these decisions:

1. Ratify or continue withholding the key-custody model. Until ratified,
   `acceptable=true` must remain unreachable.
2. Name and authorize the production witness provider, including its durable
   monotonic and attestation guarantees. `FIXTURE_LOCAL_ONLY` is not
   production authority.
3. Approve the owner transaction authority that can make durable bundle
   publication and witness advancement one commit protocol, or explicitly
   accept a documented recovery protocol with the same invariants.
4. Approve the epoch lifecycle and owner-issued decision-spend record that
   makes cross-epoch reuse impossible.

No implementation, source mutation, transport, push, merge, authority
promotion, provenance closure, or P4 opening is authorized by this document.

## 7. Final state

`V09 = FAIL`  
`V10_ARCHITECTURE = PROPOSED — HUMAN_CEO_REVIEW_REQUIRED`  
`LIVE_GDM_AUTHORITY_BINDING = BLOCKED`  
`ROOT_AUTHORITY_PROVENANCE_GAP = YES`  
`P4 = FROZEN`  
`STOP_FOR_HUMAN_CEO`
