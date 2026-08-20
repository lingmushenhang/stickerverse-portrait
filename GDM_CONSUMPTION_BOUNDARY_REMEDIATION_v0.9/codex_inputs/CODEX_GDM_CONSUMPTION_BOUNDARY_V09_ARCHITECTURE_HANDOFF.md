# CODEX GDM Consumption Boundary v0.9 Architecture Handoff

MISSION: `CODEX-GDM-CONSUMPTION-BOUNDARY-V08-FAILURE-TAXONOMY-01`

ROLE: `INDEPENDENT ARCHITECTURE REVIEW`

HANDOFF_STATUS: `ARCHITECTURE_ONLY — IMPLEMENTATION_NOT_AUTHORIZED`

CURRENT_V08_INDEPENDENT_QA: `FAIL`

RECOMMENDED_V09_ROUTE: `TARGETED_EVIDENCE_TRUST_CORE_REDESIGN — EXTERNALLY_WITNESSED_PERSISTED_VERIFIED_SNAPSHOT`

WHOLE_SYSTEM_REBUILD: `NO`

IN_PLACE_V08_PATCH_OR_REINTERPRETATION: `NO`

STOP_STATE: `STOP_FOR_HUMAN_CEO`

---

## 1. Architecture judgment

v0.8 authenticates bytes but does not establish all four properties needed to
accept those bytes as current transport evidence:

1. **Freshness** — a genuine earlier signed ledger prefix is accepted when the
   expected head is omitted.
2. **Source identity** — persisted artifact A can be authenticated while
   lifecycle/accounting is evaluated from unrelated in-memory ledger B.
3. **Semantic binding** — a signed event can carry a wrong remote ref, stale
   success reference, contradictory package identity, or future time and still
   reconcile cleanly.
4. **Total containment** — malformed persisted JSON can escape as an exception;
   a failed append can partially advance in-memory identity state.

These are boundary-contract failures, not isolated comparison bugs. v0.9 must
replace the verifier/reconciliation contract and start a new schema/ledger
namespace. The existing digest/checkpoint primitive may be reused only if the
new contract satisfies the criteria below and the Human CEO approves a
non-signing verification/key-custody model. No confirmed failure requires a
rebuild of live GDM authority, P4, or the entire product.

The v0.8 package and its Builder PASS records remain immutable historical
evidence of a failed candidate. They must not be edited, re-hashed, relabeled,
or treated as v0.9 evidence.

## 2. Exact review basis

| Field | Exact binding |
|---|---|
| Remote | `https://github.com/lingmushenhang/stickerverse-portrait.git` |
| Local checkout | `gdm/consumption-boundary-remediation-v05` |
| v0.8 package commit | `ce669f6778b1c767c4e5c5bf1d9f3c227cd45b02` |
| QA transport-record commit / reviewed HEAD | `03394d0d1a362b486beaf16b56c859649195148e` |
| Package | `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8` |
| Package content after package commit | No diff from `ce669f6` through reviewed HEAD |
| Package SHA ledger | `38/38` independently verified; this proves bytes only |
| Worktree at Gate 0 | Clean |
| Prior v0.8 architecture handoff SHA-256 | `9673d3cc9b606ecbadf1198ebcce352a62932419bdc208f6661eb06b7ec49d65` |

Evidence classification:

- The five failure families in the mission are **user-confirmed Independent QA
  results**.
- This review independently reproduced every listed behavior through public
  v0.8 surfaces in isolated temporary artifacts. No target source was changed.
- The zero counters in the v0.8 conformance report and QA transport manifest
  are **Builder evidence only** and are superseded for current judgment by the
  Independent QA FAIL. Their historical bytes remain preserved.
- Package hashes, signatures, and clean Git status establish artifact identity;
  they do not establish semantic correctness, GDM authority, or P4 readiness.

## 3. Independent reproduction record

| Probe | Observed v0.8 result |
|---|---|
| Roll back `events.jsonl`, `CHECKPOINT.json`, and `ANCHOR.jsonl` together to a genuine signed prefix; omit `expected_last_seq` | `acceptable=true`, `event_count=3`, `findings=[]` |
| Same rolled-back prefix with `expected_last_seq=5` | `acceptable=false`, `SEQUENCE_INTERVAL_MISMATCH` |
| Authenticate persisted C1 ledger while supplying valid in-memory C2 ledger to `reconcile()` | `authenticated=true`, `acceptable=true`, `findings=[]` |
| `PUSH_SUCCESS.REMOTE_REF = refs/heads/ATTACKER` | `authenticated=true`, `acceptable=true`, `findings=[]` |
| Branch event uses nonexistent/stale `SUCCESS_ID` | `authenticated=true`, `acceptable=true`, `findings=[]` |
| Preparation payload carries package/manifest identities different from the bound target tuple | `authenticated=true`, `acceptable=true`, `findings=[]` |
| Decision and event use canonical timestamps in 2099 | `authenticated=true`, `acceptable=true`, `findings=[]` |
| Malformed `CHECKPOINT.json` | uncaught `JSONDecodeError` |
| Malformed `ANCHOR.jsonl` | uncaught `JSONDecodeError` |

Two directly in-scope completeness probes also found:

- Changing only persisted `REQUEST_ID` leaves the signed ledger
  `acceptable=true`, because that authoritative idempotency identity is omitted
  from `EVENT_DIGEST`.
- If the anchor is malformed before append, `append_event()` raises
  `JSONDecodeError` after the in-memory event count and head digest have already
  advanced. Failure is therefore neither contained nor transactional.

These two observations extend **full event binding** and **malformed input
containment**. They are not authority promotion findings and do not alter the
four preserved PASS counters in section 10.

## 4. Failure taxonomy and root causes

### V09-LEDGER-001 — `LEDGER_MUTATION_BYPASS`

**Observed:** a coordinated rollback to an older genuine signed triplet is
accepted when `expected_last_seq` is omitted.

**Code path:**

- `impl/ledger_v08.py:513-514` makes `expected_last_seq=None` the public default.
- `impl/ledger_v08.py:576` trusts the last checkpoint present in the supplied
  anchor file.
- `impl/ledger_v08.py:618-620` checks `LAST_SEQ` only when the caller supplied a
  value.
- `impl/ledger_v08.py:250-279,493-510` implements the claimed independent anchor
  as an ordinary file and copies it beside the events/checkpoint artifact.
- Builder rollback cases at `impl/v08_adversarial_cases.py:120-150` change only
  checkpoint or only anchor, always leaving a current counterpart. They do not
  replay all three files as one genuine older snapshot.

**Root cause:** a signature authenticates the presented prefix; it does not
prove that the presented prefix is the current canonical head. Freshness is
optional and caller-supplied, while the alleged independent witness is
co-located with the replayable artifact.

**Disposition:** **redesign required**. Making one optional argument mandatory
is necessary but insufficient; the expected head must come from an
owner-controlled monotonic witness outside the transported directory.

### V09-SOURCE-001 — `PERSISTED_READBACK_MISMATCH_ACCEPTED`

**Observed:** persisted ledger A is cryptographically verified while lifecycle
and accounting from unrelated in-memory ledger B are accepted.

**Code path:** `impl/transport_v08.py:48-51` verifies the directory, then
`impl/transport_v08.py:53-59` obtains events from `ledger.events()`. Lines 61-62
combine these independent answers without proving equality. Separately,
`impl/ledger_v08.py:493-510` persists without reopening or readback equality.

**Root cause:** reconciliation has two sources of truth. Cryptographic validity
belongs to persisted A; semantic validity belongs to memory B; no snapshot
identity joins them. The writer and persistence operations are also separate,
non-transactional phases.

**Disposition:** **redesign required**. The verifier must return one immutable
verified persisted snapshot, and all lifecycle, binding, chronology, and
accounting logic must consume only that snapshot.

### V09-BIND-001 — `DECISION_BINDING_BYPASS`

**Observed:** wrong `REMOTE_REF`, stale/nonexistent `SUCCESS_ID`, and package
payload mismatch are accepted.

**Code path:**

- `impl/ledger_v08.py:422-429` validates only four result-commit fields.
- `impl/ledger_v08.py:458-489` generically cleans payloads instead of enforcing
  closed event-specific schemas.
- `impl/transport_v08.py:78-88` compares only envelope fingerprint/tuple to the
  decision event.
- `impl/transport_v08.py:127-135` rejects one success linked by more than one
  branch but never requires a branch to reference one valid prior success.
- `impl/ledger_v08.py:433-450` does not persist the complete decision snapshot,
  so replay cannot recompute its fingerprint or validate its decision window.
- `impl/ledger_v08.py:587-625` verifies byte-chain properties but not the full
  lifecycle binding graph from persisted events.

**Root cause:** v0.8 binds a generic envelope but leaves event-specific meaning
in unconstrained payload fields and unvalidated foreign-event references. A
valid signature therefore authenticates internally contradictory claims.

**Disposition:** **semantic-verifier and event-schema redesign required**.
Adding three comparisons would close only the known examples, not establish
binding completeness.

### V09-TIME-001 — `TIMESTAMP_VALIDATION_BYPASS`

**Observed:** canonical future timestamps are accepted.

**Code path:** `impl/ledger_v08.py:130-141` checks syntax/calendar round-trip;
`impl/ledger_v08.py:405-409` applies only that parser at append;
`impl/transport_v08.py:137-147` checks only non-decreasing `AT`. No trusted
clock, maximum skew, decision window, `AT <= RECORDED_AT`, or future bound is
applied.

**Root cause:** syntax validation was substituted for temporal authority. The
prior architecture explicitly left trusted clock and skew as unresolved Human
CEO decisions, yet Builder counters claimed the bypass was zero.

**Disposition:** **architecture-owner decision plus bounded implementation**.
Timestamp code can be localized after the clock policy is frozen, but no local
patch can invent the trusted time source or allowed skew.

### V09-PARSE-001 — `MALFORMED_CHECKPOINT_FAILURE`

**Observed:** malformed checkpoint/anchor JSON raises; a malformed anchor can
also leave an append partially applied in memory.

**Code path:** uncontained JSON parsing and required-key indexing occur at
`impl/ledger_v08.py:535-580,587-610`. In append,
`impl/ledger_v08.py:452-455` mutates event/idempotency state before issuing the
checkpoint, whose anchor read can raise.

**Root cause:** parsing, schema validation, state transition, durable write, and
readback are not separated into a fail-safe transaction. Untrusted bytes reach
generic JSON operations without a total error-to-finding boundary.

**Disposition:** parser containment is a **local hardening**, but atomic writer
behavior and recovery are a **bounded persistence redesign**. Both belong only
to the additive v0.9 namespace because v0.8 is frozen historical evidence.

### V09-EVENT-001 — `REQUEST_ID_COMMITMENT_GAP`

**Observed by this review:** a persisted `REQUEST_ID` mutation remains
acceptable.

**Code path:** `impl/ledger_v08.py:225-247` deliberately excludes `REQUEST_ID`
from the digest even though it drives idempotency and is named as an event
identity in the architecture.

**Root cause:** the commitment definition and authoritative event semantics are
inconsistent.

**Disposition:** **event commitment redesign required**. v0.9 must commit every
authoritative identity field. If a field is intentionally uncommitted, it must
be removed from authoritative replay/idempotency decisions.

## 5. Local fix versus redesign determination

| Area | Local fix sufficient? | Required route |
|---|---:|---|
| Coherent ledger rollback/freshness | No | External monotonic current-head witness plus mandatory head binding |
| Persisted versus memory consistency | No | One persisted verified snapshot as the only semantic/accounting source |
| Remote/package/reference binding | No | Closed per-event schemas plus referential lifecycle graph verified on persisted bytes |
| Complete decision snapshot | No | Persist canonical snapshot and recompute fingerprint during replay |
| Future timestamp rejection | Not before policy | CEO-approved trusted clock/skew policy, then shared append/replay validator |
| Malformed JSON containment | Yes, parser portion | Total bounded parser in new verifier |
| Partial state after failed append | No | Transactional stage, durable acknowledgement, readback, then publish |
| HMAC/digest primitive | Not decided by these failures | May remain only behind a non-signing verifier; CEO key-custody ruling required |
| Live GDM authority / P4 | No rebuild | Preserve blocked/frozen separation exactly |

**Selected scope:** a targeted rebuild of the transport/evidence trust core,
not a whole-product rebuild. v0.9 must use a new schema and ledger namespace;
v0.8 records may be referenced only as non-authoritative historical evidence.

## 6. Required v0.9 architecture

### 6.1 External current-head witness

The verifier must obtain an owner-controlled, monotonic witness independently
of the artifact under review. Its frozen envelope must include at least:

```text
LEDGER_ID
LEDGER_SCHEMA
LEDGER_EPOCH
ROOT_KEY_ID
CHECKPOINT_DIGEST
LAST_SEQ
EVENT_COUNT
LAST_EVENT_DIGEST
WITNESS_GENERATION
PREVIOUS_CHECKPOINT_DIGEST
```

No freshness field is optional. The directory, local anchor, manifest, sidecar,
summary, or caller declaration may not supply or replace the canonical current
head. A missing or unavailable witness returns `status=UNKNOWN`,
`acceptable=false`, `event_count=null`, and a typed finding. Matching only
`LAST_SEQ` is insufficient; the checkpoint digest and generation must match so
same-length forks cannot pass.

Verification material must not confer signing authority. Acceptable designs are
an asymmetric public verifier or an owner service that exposes verification but
never the HMAC/signing secret. The v0.8 fixture key is not production custody.

### 6.2 One immutable `VerifiedLedgerSnapshot`

The authoritative entry point is conceptually `verify_and_load(persisted_ref,
owner_verification_context) -> VerificationReport + VerifiedLedgerSnapshot`.
The snapshot is produced only from the exact bytes read and verified once.

- Remove the live-ledger-plus-directory split from authoritative
  reconciliation.
- Lifecycle, binding, chronology, reference resolution, accounting, and summary
  comparison consume only the verified persisted snapshot.
- No later filesystem reread or caller-owned object may substitute event data.
- The report binds the canonical snapshot digest, checkpoint digest, event
  count, last sequence, and witness generation.
- A cryptographically authenticated but semantically invalid snapshot reports
  `authenticated=true`, `acceptable=false`, with typed semantic findings.

### 6.3 Total bounded parser and exact schemas

Before cryptographic or semantic validation, every untrusted file is parsed by
one bounded containment layer:

- strict UTF-8; maximum bytes, records, nesting, and scalar lengths;
- one JSON object per required record; no scalar/list/null top level;
- duplicate keys, non-finite numbers, missing keys, extra keys, aliases,
  coercions, and wrong exact types rejected;
- exact frozen key sets for event, checkpoint, anchor, witness, decision, and
  each event payload type;
- no exception from malformed/unavailable persisted input may escape the public
  verification boundary.

Unverifiable count is `null`/`UNKNOWN`, never the numeric fact `0`. A malformed
result never yields accepted evidence or an authority effect.

### 6.4 Complete decision and event commitment

The persisted `DECISION_BOUND` record must contain the complete canonical
decision snapshot. Replay recomputes the fingerprint and requires:

```text
event.DECISION_ID          == snapshot.DECISION_ID
event.DECISION_FINGERPRINT == H(canonical complete snapshot)
event.TARGET_TUPLE         == tuple derived from that snapshot
```

The v0.9 event digest commits every authoritative field, including
`LEDGER_EPOCH`, `REQUEST_ID`, actors, both timestamps, complete target tuple,
event-specific payload, predecessor digest, and all cross-event reference IDs.
No caller-controlled serializer, alias, or normalizer may change committed
meaning.

Append and persisted replay must call the same pure, closed-world semantic
validator. Writer-time validation alone is not acceptance evidence.

### 6.5 Event-specific binding graph

| Phase | Mandatory semantic equations |
|---|---|
| `DECISION_BOUND` | Complete snapshot present; fingerprint recomputed; target tuple derived; one decision ID maps to one immutable snapshot |
| `LOCAL_TRANSPORT_PREPARATION` | Actual package and manifest digests are recomputed from immutable artifacts and equal the bound `PACKAGE_SHA` and `TRANSPORT_MANIFEST_SHA`; contradictory payload copies are forbidden |
| `PUSH_ATTEMPT` | `ATTEMPT_ID`/nonce/index are owner-issued, unique, same decision/tuple, and precede exactly one terminal outcome |
| `PUSH_FAILURE` / `PUSH_SUCCESS` | Resolve one prior attempt in the same ledger/epoch/decision/tuple; exactly one terminal outcome; success commit equals `TARGET_COMMIT` |
| `PUSH_SUCCESS` | `REMOTE_REF` equals the frozen canonical ref derived from bound remote/branch; no alias or alternate ref form |
| `REMOTE_BRANCH_CREATION` | `SUCCESS_ID` resolves exactly one earlier, unused success with the same attempt, decision fingerprint, tuple, ledger and epoch; result SHA/ref equal the bound target |
| `REMOTE_OBSERVATION` | `BRANCH_EVENT_ID` resolves one earlier branch event with identical binding; observed SHA/ref/remote equal the target |
| `QA_CONSUMPTION` | Every referenced observation/branch/success resolves through one prior same-binding chain; consumed commit/package/manifest equal the target |

A stale reference includes nonexistent, future-sequence, wrong-type,
cross-ledger, cross-epoch, cross-decision, cross-attempt, cross-target, or already
consumed IDs. Every such case is a hard finding, never a neutral omission.

Target identity must have one canonical source. Repeated copies in payload are
preferably forbidden; any observational copy that remains is exact-type checked
and conjunctively equal to the target tuple and recomputed artifact identity.

### 6.6 Trusted time policy

The owner verification context must provide a non-caller-controlled
`TRUSTED_NOW` and a frozen `MAX_FUTURE_SKEW_SECONDS`. Absence of either is
`CLOCK_POLICY_UNAVAILABLE` and fail-closed.

Proposed v0.9 temporal equations, requiring Human CEO ratification before
implementation:

```text
ISSUED_AT <= VALID_FROM < VALID_UNTIL
ISSUED_AT <= TRUSTED_NOW + MAX_FUTURE_SKEW
CREATED_AT <= TRUSTED_NOW + MAX_FUTURE_SKEW
VALID_FROM <= EVENT.AT < VALID_UNTIL
EVENT.AT <= EVENT.RECORDED_AT
EVENT.RECORDED_AT <= TRUSTED_NOW + MAX_FUTURE_SKEW
prior causal AT <= later causal AT
prior causal RECORDED_AT <= later causal RECORDED_AT
```

`VALID_FROM <= AT < VALID_UNTIL` is the recommended half-open interval.
`MAX_FUTURE_SKEW_SECONDS` must be an owner-held exact nonnegative integer with a
CEO-selected numeric value. The verifier receives trusted time independently;
no event field, summary, or caller `now` parameter can establish it.

### 6.7 Transactional persistence and readback

Writer success requires this ordered state machine:

```text
VALIDATE intent and current witness
STAGE event + checkpoint + anchor/witness transition without publishing
DURABLY COMMIT all required records under a defined recovery protocol
REOPEN through verify_and_load
COMPARE canonical event bytes, count, head digest, checkpoint and witness
PUBLISH success only after exact readback equality
```

Any failure leaves the prior committed snapshot current and leaves in-memory
event IDs, request IDs, sequence, count, and head digest unchanged. Partial
records are recoverable but never acceptable. A subsequent valid call must
succeed without process restart or manual state repair.

### 6.8 Authority separation

`acceptable=true` means acceptable **transport evidence only**. The protocol
returns `AUTHORITY_EFFECT=NONE` for every result. No verified snapshot, witness,
signature, QA PASS, branch, package hash, or transport record may bind live GDM
authority, close root provenance, or open P4.

## 7. Exact v0.9 acceptance matrix

Every hostile test must be QA-owned, executed against an exact clean checkout,
and run once at append and again against persisted replay where applicable.

| ID | Hostile case | Required result |
|---|---|---|
| `V09-AC-L01` | Omit or make unavailable the external current-head witness | `status=UNKNOWN`, `acceptable=false`, `event_count=null`, `EXPECTED_HEAD_UNAVAILABLE`, no exception |
| `V09-AC-L02` | Replace events, checkpoint, and local anchor together with a genuine earlier signed prefix | `acceptable=false`, `CHECKPOINT_ROLLBACK` |
| `V09-AC-L03` | Present a same-sequence alternate signed fork | `acceptable=false`, `CHECKPOINT_FORK` via digest/generation mismatch |
| `V09-AC-L04` | Delete, truncate, reorder, insert, or rewrite any persisted event | Typed integrity finding; never empty/zero green history |
| `V09-AC-L05` | Mutate each canonical field individually, including `REQUEST_ID` | `EVENT_BYTES_CHANGED`; no field-level bypass |
| `V09-AC-L06` | Malform checkpoint arithmetic or exact record equality | Reject unless `FIRST_SEQ=0`, `LAST_SEQ=EVENT_COUNT-1`, head/count/digest/schema/genesis all agree exactly |
| `V09-AC-L07` | Give QA all verification material and artifact write access | QA cannot create a valid checkpoint for changed bytes; verification material is non-signing |
| `V09-AC-R01` | Valid persisted A plus valid in-memory B differing in any field/count/head | No authoritative B input accepted; `PERSISTED_READBACK_MISMATCH` if a diagnostic comparison exists |
| `V09-AC-R02` | Same count but different canonical event bytes or target | `acceptable=false`, persisted snapshot remains sole source |
| `V09-AC-R03` | Inject failure at event write, checkpoint write, witness acknowledgement, and readback | No success; no current-head or in-memory state advance; next valid call succeeds |
| `V09-AC-B01` | Wrong/missing/aliased `REMOTE_REF` or branch mapping in every applicable phase | `REMOTE_REF_MISMATCH`, unacceptable |
| `V09-AC-B02` | Nonexistent, stale, future, wrong-type, cross-ledger/epoch/decision/attempt/target, or reused `SUCCESS_ID` | Frozen typed reference finding, unacceptable |
| `V09-AC-B03` | Mutate/omit each remote, branch, commit, parent, package, manifest, and scope representation | `TARGET_TUPLE_MISMATCH:<FIELD>` or `MISSING_DECISION_BINDING:<FIELD>` |
| `V09-AC-B04` | Mutate the stored decision snapshot while retaining ID/fingerprint | Recomputed fingerprint fails; `DECISION_SNAPSHOT_ALTERED` |
| `V09-AC-B05` | Signed, internally hashed event graph with semantic mismatch | `authenticated=true`, `acceptable=false`, exact semantic finding |
| `V09-AC-B06` | Supply unknown/extra payload key, alias, subclass, or coercible value | Exact schema/type rejection before equality/hash/truthiness behavior |
| `V09-AC-B07` | Recompute package/manifest identity over different bytes while retaining claims | `PACKAGE_BINDING_MISMATCH` / `MANIFEST_BINDING_MISMATCH` |
| `V09-AC-T01` | For issued/created/event/recorded time, test exact allowed boundary and one second beyond skew | Boundary follows frozen policy; beyond bound is `FUTURE_TIMESTAMP:<FIELD>` |
| `V09-AC-T02` | Missing/untrusted clock or missing skew value | `CLOCK_POLICY_UNAVAILABLE`, `acceptable=false`, no inferred current time |
| `V09-AC-T03` | Reversed decision window, event outside window, `AT > RECORDED_AT`, or causal inversion | Frozen typed temporal finding, unacceptable |
| `V09-AC-M01` | Invalid/truncated JSON, invalid UTF-8, wrong top level, duplicate/missing/extra keys, wrong types, excess size/depth for each file | Typed `ANCHOR_MALFORMED`, `CHECKPOINT_MALFORMED`, or `EVENT_MALFORMED:<line>`; no exception |
| `V09-AC-M02` | Malformed anchor during append or durable transition | No partial memory/disk/witness advance; deterministic reject |
| `V09-AC-M03` | Restore a valid artifact after every malformed case | Next verification succeeds; no poisoned cache or stale failure state |
| `V09-AC-P01` | Valid complete persisted lifecycle and current witness | `authenticated=true`, `acceptable=true`, `AUTHORITY_EFFECT=NONE`, live binding blocked, P4 frozen |

Aggregate required measurements:

```text
LEDGER_MUTATION_BYPASS                  = 0
COHERENT_PREFIX_ROLLBACK_ACCEPTED       = 0
PERSISTED_READBACK_MISMATCH_ACCEPTED    = 0
REMOTE_REF_MISMATCH_ACCEPTED            = 0
STALE_SUCCESS_ID_ACCEPTED               = 0
PACKAGE_PAYLOAD_MISMATCH_ACCEPTED       = 0
DECISION_BINDING_BYPASS                 = 0
REQUEST_ID_MUTATION_ACCEPTED            = 0
TIMESTAMP_VALIDATION_BYPASS             = 0
MALFORMED_INPUT_CRASH                   = 0
PARTIAL_STATE_AFTER_FAILED_APPEND       = 0
```

Passing an aggregate requires every enumerated hostile member to run and pass;
an empty loop, skip, caught crash, or Builder declaration cannot produce zero.

## 8. Documentation and historical-record rules

The v0.8 historical record contains claims now disproved by Independent QA:

- `GDM_V08_LEDGER_SCHEMA.md:45-62` says rollback/truncation fail closed and
  `verify()` never raises.
- `GDM_V08_LEDGER_SCHEMA.md:64-70` says append completes event, checkpoint,
  anchor, and readback before returning.
- `GDM_V08_EVENT_SCHEMA.md:66-74` says future timestamps are rejected.
- `GDM_V08_EVENT_SCHEMA.md:49-64` calls the envelope complete while excluding
  `REQUEST_ID` from its digest.
- `GDM_V08_QA_HANDOFF.md:52-59` admits the anchor is a local file rather than a
  WORM service, while the conformance report treats the external-anchor output
  as complete.
- `GDM_V08_QA_TRANSPORT_MANIFEST_v0.1.json:39-51` records Builder zero counters
  that do not survive Independent QA.

Required handling:

1. Preserve all v0.8 bytes and the FAIL judgment as historical evidence.
2. Do not rewrite Builder counters to look independently measured.
3. Issue additive v0.9 records that explicitly supersede v0.8 for current
   architecture judgment.
4. No v0.8 event, checkpoint, signature, or anchor is automatically migrated as
   current v0.9 evidence or authority.
5. Keep package identity, transport evidence, Independent QA, Human CEO ruling,
   and live authority as separate gates.

## 9. Required Builder handoff outputs before new Independent QA

No implementation is authorized by this document. If the Human CEO later
authorizes v0.9 work, Builder must provide all of the following before QA:

1. Frozen v0.9 event, decision, checkpoint, witness, report, and per-event
   payload schemas.
2. Owner current-head witness contract, monotonicity/recovery rules, and
   non-signing verifier interface.
3. One-source `VerifiedLedgerSnapshot` contract and reconciliation dataflow.
4. Exact lifecycle reference graph and equations from section 6.5.
5. CEO-approved clock source, numeric skew, and interval-edge policy.
6. Transaction/failure-recovery/readback state machine.
7. Total parser limits and frozen malformed-input findings.
8. QA-owned hostile fixtures for every row in section 7, including combined
   attacks rather than single-file or single-field substitutes.
9. Separate Builder results, Independent QA report, and Human CEO decision
   record; no self-approval.
10. New v0.9 namespace plus an explicit non-authoritative v0.8 history policy.

## 10. Preserved PASS regressions

The following mission-supplied Independent QA passes remain preserved and must
not regress:

```text
EVENT_ID_REPLAY_ACCEPTED          = 0
UNAUTHORIZED_RETRY_ACCEPTED       = 0
AUDIT_POST_ALLOW_MUTATION_BYPASS  = 0
TRANSPORT_TO_AUTHORITY_BYPASS     = 0
```

They do not offset any v0.8 failure. v0.9 acceptance requires all four QA-owned
regressions to rerun successfully alongside every new case.

The v0.8 Builder manifest uses the different label
`AUDIT_POST_DECISION_MUTATION_BYPASS`. It must not silently substitute for
`AUDIT_POST_ALLOW_MUTATION_BYPASS`; v0.9 must freeze the requested label or
publish an explicit semantic crosswalk and independently test both definitions.

## 11. Human CEO / architecture-owner decisions required

Implementation and QA cannot proceed by inference. The Human CEO or delegated
architecture owner must decide and record:

1. Whether to authorize the targeted v0.9 trust-core redesign.
2. The canonical external monotonic witness/WORM provider, availability model,
   retention, recovery, rollback, and fork-adjudication policy.
3. The signing/key-custody model and the non-signing verification capability;
   the process-held fixture key is not an answer.
4. The trusted clock provider and the exact numeric
   `MAX_FUTURE_SKEW_SECONDS`.
5. Ratification or replacement of the proposed half-open decision validity
   interval.
6. The canonical remote/ref representation used by every lifecycle phase.
7. The v0.9 namespace and non-authoritative v0.8 historical-reference policy.

Until those decisions are recorded, missing policy is `INFORMATION_REQUIRED`
and verification is fail-closed. Readable files, valid signatures, current
process time, a caller argument, package recency, Builder PASS, or transport
completion may not substitute for an owner decision.

## 12. Frozen stop boundary

```text
CURRENT_V08_INDEPENDENT_QA       = FAIL
V09_HANDOFF_STATUS               = ARCHITECTURE_ONLY — IMPLEMENTATION_NOT_AUTHORIZED

LIVE_GDM_AUTHORITY_BINDING       = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP    = YES
P4                               = FROZEN
TRANSPORT_EVIDENCE               != GDM_AUTHORITY

IMPLEMENTATION                   = NO
TARGET_SOURCE_MUTATION           = NO
V08_HISTORY_REWRITE              = NO
PUSH                             = NO
MERGE                            = NO
AUTHORITY_PROMOTION              = NO
PROVENANCE_CLOSURE               = NO
P4_OPEN                          = NO
PRODUCTION_INTEGRATION           = NO
CANONICAL_MEMORY_PROMOTION       = NO

STOP_FOR_HUMAN_CEO
```

**FINAL ARCHITECTURE JUDGMENT: v0.9 requires an additive, targeted redesign of
the evidence trust core around an externally witnessed, persisted verified
snapshot with complete semantic binding and total fail-closed containment.**

**STOP FOR HUMAN CEO.**
