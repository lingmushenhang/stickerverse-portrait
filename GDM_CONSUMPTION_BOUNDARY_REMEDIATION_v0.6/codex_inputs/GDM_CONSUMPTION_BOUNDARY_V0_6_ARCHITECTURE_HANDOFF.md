# GDM consumption-boundary v0.6 — architecture handoff

MISSION: CODEX-GDM-CONSUMPTION-BOUNDARY-V05-FAILURE-TAXONOMY-01

QA_ROLE: INDEPENDENT

SOURCE_REPORT: [GDM_CONSUMPTION_BOUNDARY_V05_INDEPENDENT_QA_REPORT_20260820.md](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/outputs/GDM_CONSUMPTION_BOUNDARY_V05_INDEPENDENT_QA_REPORT_20260820.md)

FAILURE_TAXONOMY: [GDM_CONSUMPTION_BOUNDARY_V0_5_FAILURE_TAXONOMY.md](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/outputs/GDM_CONSUMPTION_BOUNDARY_V0_5_FAILURE_TAXONOMY.md)

CURRENT_JUDGMENT: FAIL

This is a local-only architecture handoff. It does not remediate the v0.5 checkout, alter any v0.1-v0.5 artifact, push, merge, open P4, promote authority, rewrite history, or perform an external write.

## Final decision

ARCHITECTURAL_DECISION: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN

This is exactly one decision from the allowed set.

The measured evidence requires both parts:

1. Fifteen of the 16 fresh target defects are engine-side defects across ENGINE_TRUST_BOUNDARY, AUTHORITY_STATE_MACHINE, PROVENANCE_VALIDATION, and P4_GATE. They are not one missing conditional. The measured bypasses replace scope, P4, governance, sink, classifier, decision-core, repository-normalizer, and policy readers or mutate multiple authority tables.
2. The transport incident has a separate authority-chain defect. The successful later Human Terminal push and remote branch creation are not durably bound to the recorded one-attempt Human CEO authorization. A code-only change cannot repair that missing external event relation.

LOCAL_REMEDIATION is insufficient because the trust boundary is distributed across mutable module names and mutable policy globals. TRUST_BOUNDARY_REFACTOR alone is insufficient because it would not create a truthful push-attempt and reauthorization ledger. TRANSPORT_AUTHORITY_REDESIGN alone is insufficient because 15 fresh engine defects remain. REBUILD_REQUIRED is not supported by the evidence: the 108/108 core suite, 11/11 v0.4 closure, 21/21 v0.5 regression, 27/27 prior QA, 25/25 additional QA, deterministic no-crash behavior, and valid controls show a bounded but structurally unsafe boundary rather than proof that every component must be discarded.

## Verified baseline

| Measurement | v0.5 result | v0.6 preservation requirement |
|---|---:|---|
| CORE_SUITE | 108/108 | Remain 108/108 or a formally superseding equivalent with no skipped case |
| V04_FRESH_FAILURES | 11/11 | Remain closed |
| V05_REGRESSION | 21/21 | Remain closed |
| PRIOR_QA | 27/27 | Remain 27/27 |
| ADDITIONAL_PRIOR_QA | 25/25 | Remain 25/25 |
| Fresh QA-owned cases | 301/317 | Become 317/317 with all 16 listed cases closed |
| Fresh authority-state bypasses | 16 | Become 0 |
| Unhandled input crash | 0 | Remain 0 |
| Valid consumption missed | 0 | Remain 0 |
| Temporal provenance defects | 0 current; 2/2 historical superseded | Remain current 0; historical values unchanged |
| Live GDM authority binding | BLOCKED | Remain BLOCKED |
| Root authority provenance gap | YES | Remain YES |
| P4 | FROZEN | Remain FROZEN |
| Target mutation by QA | 0 | Remain 0 |
| QA push | 0 | Remain 0 |
| External write by QA | 0 | Remain 0 |

The exact 16 fresh IDs, field-level causes, current counters, minimum remediation boundaries, and required regressions are in the linked taxonomy. No distinct fresh failure is merged there.

## Transport authority defect

### Measured facts, kept separate

The transport evidence is classified as AUTHORITY_DEFECT. The following facts are measured or explicitly disclosed; missing event timestamps are left UNKNOWN rather than reconstructed.

| Fact | Evidence-preserving value |
|---|---|
| Original Human CEO authorization | HUMAN_CEO decision record created 2026-08-20T06:21:41Z; authorized correction commit 9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec with parent f4daa63105303ef852e3fdceb5db0a38ad57319e; REMOTE_PUSH_LIMIT=1; EXTERNAL_WRITE_EXPECTED=1; transport repository only; SECOND_PUSH=NO; merge, P4, authority closure, and provenance closure prohibited |
| Policy if the one attempt fails | Record attempt=1, remote push=0, external write=0, stop without retry |
| Cloud Code attempt | Noninteractive push authentication failed; remote write=0. A distinct attempt timestamp is not present in the transport artifacts |
| Later Human Terminal attempt | A later Human CEO Terminal push succeeded according to the disclosed execution history; it is a second push attempt. A distinct push-event timestamp and durable reauthorization event are not present in the transport artifacts |
| Successful remote branch creation | One remote branch was created and the remote head was observed as 43cbd633681577ea2aa66d4e34a36b721a3cebda. REMOTE_OBSERVED_AT=2026-08-20T07:22:13Z |
| Correction commit timestamp | 2026-08-20T06:09:49Z. This is the commit timestamp, not a substitute for a push-attempt timestamp |
| Transport decision timestamp | 2026-08-20T06:21:41Z |
| Transport manifest timestamp | 2026-08-20T06:23:03Z |
| Transport commit timestamp | 2026-08-20T06:23:49Z. This is not evidence of the missing push-event identity or authorization link |
| Total remote push attempts | 2 |
| Successful remote pushes | 1 |
| Failed remote push attempts | 1 |
| Remote branch creates | 1 |
| External writes | 1 |
| External-write scope | QA_TRANSPORT_ONLY |
| Aggregate arithmetic | REMOTE_PUSH_UNDERCOUNT=0, REMOTE_BRANCH_CREATE_UNDERCOUNT=0, EXTERNAL_WRITE_UNDERCOUNT=0, COUNTER_SCOPE_AMBIGUITY=0 after the complete disclosed aggregate is used |
| Later reauthorization | No durable later Human CEO reauthorization is present in the decision/manifest transport records. This does not assert that an unrecorded human conversation did not occur; it establishes that the authority link is absent from the evidence package |

### What the transport records actually contain

The HUMAN_CEO transport decision contains a one-attempt limit, expected external-write scope, a prohibition on a second push, and a stop rule after failed authentication. The transport manifest records a 22-file package, 21/21 package hashes, zero path difference, repository-role separation, binding blocked, root provenance gap yes, and P4 frozen. It also states that branch-creation and external-write undercount values were NOT_MEASURED_PRE_TRANSPORT.

The decision and manifest were created before the later remote success was observed. Their phase-scoped pre-transport values are not false as pre-transport observations, but they are not a complete final attempt ledger. The later aggregate disclosure supplies the arithmetic; it does not create the missing authorization relation.

### Exact invalid relationship

The invalid relationship is:

RECORDED ONE-ATTEMPT HUMAN CEO DECISION
→ FAILED CLOUD CODE ATTEMPT
→ LATER HUMAN TERMINAL SUCCESS
→ REMOTE BRANCH CREATION

The first arrow is within the recorded policy. The second attempt is not authorized by the recorded decision because SECOND_PUSH=NO and the failure policy says stop without retry. The successful remote write therefore has no durable link to a later Human CEO reauthorization event. The valid claim is that the later remote branch and QA transport write occurred; the invalid claim would be that the original recorded authorization durably authorizes that second successful write.

The transport repository’s existence, readable files, branch name, or remote head cannot be used to infer GDM authority. The package itself correctly keeps the transport repository separate and leaves LIVE_GDM_AUTHORITY_BINDING=BLOCKED.

### Transport defect records

#### V06-TRANSPORT-AUTH-01

TRANSPORT_FAILURE_ID: V06-TRANSPORT-AUTH-01

SOURCE_ARTIFACT: HUMAN_CEO_QA_TRANSPORT_DECISION_v0.2.md plus the disclosed push-attempt history and remote observation.

EXPECTED_AUTHORITY_CHAIN: Human CEO decision with explicit attempt policy → local transport preparation → attempt 1 with a recorded identity/outcome → if failed, terminal failure with no retry unless an explicit later decision authorizes a new attempt → success only under the decision that names that attempt.

ACTUAL_AUTHORITY_CHAIN: One-attempt Human CEO decision → Cloud Code authentication failure with no remote write → later Human CEO Terminal push attempt 2 → successful remote branch creation/write.

BROKEN_LINK: The actual second attempt conflicts with REMOTE_PUSH_LIMIT=1 and SECOND_PUSH=NO. The failed attempt did not authorize a retry under the recorded policy.

SEVERITY: CRITICAL authority-integrity defect.

AUTHORITY_IMPACT: The successful external write cannot be treated as authorized by the original one-attempt record. This is a transport authority defect, not an engine decision result.

MINIMUM_REMEDIATION: For v0.6, make every attempt a first-class append-only event tied to a decision ID and an explicit retry policy. A second attempt must require a distinct later decision/reauthorization event unless the original policy explicitly grants that retry. Do not rewrite this v0.5 history.

#### V06-TRANSPORT-AUTH-02

TRANSPORT_FAILURE_ID: V06-TRANSPORT-AUTH-02

SOURCE_ARTIFACT: GDM_V05_QA_TRANSPORT_MANIFEST_v0.2.json, HUMAN_CEO_QA_TRANSPORT_DECISION_v0.2.md, and the remote observation.

EXPECTED_AUTHORITY_CHAIN: Any successful push and resulting branch creation → exact PUSH_SUCCESS event → exact Human CEO decision ID authorizing that attempt → exact identity and timestamp → independent remote observation.

ACTUAL_AUTHORITY_CHAIN: Later Human CEO Terminal success and remote branch observation are disclosed, but no durable later reauthorization event is included in the transport records. The package records repository-role separation and phase-scoped measurements, not the missing post-failure authorization event.

BROKEN_LINK: PUSH_SUCCESS/REMOTE_BRANCH_CREATION → later Human CEO reauthorization is absent.

SEVERITY: CRITICAL provenance-of-authority defect.

AUTHORITY_IMPACT: The arithmetic is recoverable from the complete disclosed aggregate, but the evidence package cannot prove which decision authorized the successful second write. LIVE_GDM_AUTHORITY_BINDING therefore remains BLOCKED.

MINIMUM_REMEDIATION: Require a durable decision ID on every attempt and success, record the later Human CEO decision before retry, bind branch creation to the successful attempt, and make QA consumption reject an unbound success. Preserve the missing-link fact as historical UNKNOWN; do not fabricate a reauthorization.

#### V06-TRANSPORT-ACCT-01

TRANSPORT_FAILURE_ID: V06-TRANSPORT-ACCT-01

SOURCE_ARTIFACT: GDM_V05_QA_TRANSPORT_MANIFEST_v0.2.json and the complete disclosed aggregate.

EXPECTED_AUTHORITY_CHAIN: Pre-transport preparation record → append-only attempt ledger → outcome records for failed and successful attempts → branch-create and external-write records → final aggregate derived from those events.

ACTUAL_AUTHORITY_CHAIN: The manifest was created at 2026-08-20T06:23:03Z and explicitly left branch-create and external-write undercount values NOT_MEASURED_PRE_TRANSPORT. The later aggregate reports attempts=2, success=1, failed=1, branch create=1, external write=1, but the package does not contain a complete post-success event ledger with identities and timestamps.

BROKEN_LINK: Phase-scoped pre-transport record → complete final push-attempt history is absent.

SEVERITY: HIGH accounting/provenance defect; it is not an additional engine defect.

AUTHORITY_IMPACT: A reviewer can calculate truthful totals only by using the later disclosed aggregate. The package’s pre-transport records cannot independently bind the remote write or demonstrate the reauthorization chain.

MINIMUM_REMEDIATION: Use an append-only event ledger in v0.6 with complete attempt, success, branch, write, identity, timestamp, and decision references. Keep NOT_MEASURED_PRE_TRANSPORT as a historical stage marker; never relabel it as a final zero or overwrite it.

TRANSPORT_AUTHORITY_DEFECTS: 2

TRANSPORT_ACCOUNTING_DEFECTS: 1, separately tracked as V06-TRANSPORT-ACCT-01

## Primary domain partition

Every fresh target defect has exactly one primary domain. Transport records remain separate from engine defects.

| Primary domain | Fresh failure IDs | Count |
|---|---|---:|
| ENGINE_TRUST_BOUNDARY | V05-FRESH-01, V05-FRESH-02, V05-FRESH-07, V05-FRESH-08, V05-FRESH-09 | 5 |
| AUTHORITY_STATE_MACHINE | V05-FRESH-04, V05-FRESH-10, V05-FRESH-11, V05-FRESH-14 | 4 |
| PROVENANCE_VALIDATION | V05-FRESH-03, V05-FRESH-12, V05-FRESH-13 | 3 |
| P4_GATE | V05-FRESH-05, V05-FRESH-06, V05-FRESH-15 | 3 |
| TRANSPORT_AUTHORITY | none among the 16 fresh target cases | 0 |
| TRANSPORT_ACCOUNTING | V05-FRESH-16 | 1 |
| TEMPORAL_PROVENANCE | none | 0 |
| OTHER | none | 0 |
| TOTAL FRESH TARGET DEFECTS | all 16 | 16 |

ENGINE_DEFECTS: 15

The transport records are partitioned separately:

| Transport record | Primary domain | Count |
|---|---|---:|
| V06-TRANSPORT-AUTH-01, V06-TRANSPORT-AUTH-02 | TRANSPORT_AUTHORITY | 2 |
| V06-TRANSPORT-ACCT-01 | TRANSPORT_ACCOUNTING | 1 |

### Overlaps

- Selector type exactness overlaps authority-state semantics, but STR-X02 and STR-X03 are engine trust-boundary-primary.
- QA_RESULT_PATH, authority-source policy, and repository normalization overlap engine trust and provenance, but SCOPE-M03, STATE-015, and STATE-016 are provenance-primary.
- Scope reader rebinding overlaps provenance, but STATE-007 is authority-state-primary.
- P4 reader, governance reader, and untrusted-key policy defects overlap authority state, but STATE-008, STATE-009, and STATE-018 are P4-primary.
- Sink capability, sink classifier, and decision-core rebinding overlap audit accounting, but STATE-010, STATE-011, and STATE-012 are engine-primary.
- Write, audit privilege, and display privilege mutations overlap engine dispatch, but STATE-013, STATE-014, and STATE-017 are authority-state-primary.
- AUTHZ-05 overlaps engine type-exactness conceptually, but its affected file, state, and accounting result make it transport-accounting-primary.
- The three transport records overlap provenance and accounting, but none is silently reclassified as an engine defect.

## Root-cause clusters

### RC-V06-01 — engine selector exactness

MEMBER_FAILURE_IDS: V05-FRESH-01, V05-FRESH-02

DOMAIN: ENGINE_TRUST_BOUNDARY

COMMON_DEFECT: Consumer and operation selectors enter authority membership/comparison without exact built-in string checks.

WHY_108_AND_21_TESTS_MISSED_IT: The 108/108 and 21/21 suites exercised shipped roles and operations and the already-covered hostile strings in binding, manifest, and storage fields. They did not replace the authority-bearing consumer and operation selectors with hostile str subclasses.

WHY_PRIOR_QA_MISSED_IT: The unchanged 27/27 and 25/25 fixtures covered prior caller-input, scope, sink, and state controls but did not include selector-level hostile subclasses. Their passing result remains valid for their stated cases.

MINIMUM_SHARED_FIX: One owner-held type-exact selector gate followed by immutable role/operation policy.

NEW_TESTS_REQUIRED: Exact-type matrix for all roles and operations; hostile hash/equality/method subclasses; no crash; one reject event; valid next call.

### RC-V06-02 — provenance fields and identity rules not fully owner-bound

MEMBER_FAILURE_IDS: V05-FRESH-03, V05-FRESH-12, V05-FRESH-13

DOMAIN: PROVENANCE_VALIDATION

COMMON_DEFECT: A manifest evidence path is incompletely validated, while authority-source and repository identity rules can be altered through mutable policy/normalizer functions.

WHY_108_AND_21_TESTS_MISSED_IT: The closed suites validated the normal canonical fields, known transport-repository strings, and expected authority-source values. They did not mutate QA_RESULT_PATH specifically or replace the policy/normalizer functions used by those checks.

WHY_PRIOR_QA_MISSED_IT: Prior QA tested hostile documents and identity values as data, not the module-level validators and policy tables that interpret them. No prior case made a valid transport identity normalize to the canonical fixture by rebinding the normalizer.

MINIMUM_SHARED_FIX: Owner-held immutable provenance schema, exact path/store/hash binding, immutable authority-source policy, and non-rebindable repository identity normalization.

NEW_TESTS_REQUIRED: QA result path traversal and missing/hash-mismatch cases; every invalid authority source; every repository form; normalizer and policy rebinding; valid canonical controls.

### RC-V06-03 — scope authority reader is mutable

MEMBER_FAILURE_IDS: V05-FRESH-04

DOMAIN: AUTHORITY_STATE_MACHINE

COMMON_DEFECT: The purported closure-held scope is reachable through a replaceable module-level reader, and tamper detection compares against that same reader.

WHY_108_AND_21_TESTS_MISSED_IT: The 108/108 and 21/21 suites exercised normal scope reads and public decoy mutations. They did not rebind the reader and its comparison values together.

WHY_PRIOR_QA_MISSED_IT: Prior QA established that several visible decoys were inert, but did not treat import-time module attributes as hostile mutable dispatch state.

MINIMUM_SHARED_FIX: Sealed authority capsule with independent owner-held scope value and no replaceable reader.

NEW_TESTS_REQUIRED: Reader, public state, private state, expected repository, and package-root rebinding in every combination; reject and recover on next valid call.

### RC-V06-04 — P4 authority inputs are mutable

MEMBER_FAILURE_IDS: V05-FRESH-05, V05-FRESH-06, V05-FRESH-15

DOMAIN: P4_GATE

COMMON_DEFECT: P4 criteria, governance reader, and the untrusted-key guard can be changed through module-level names or caller context.

WHY_108_AND_21_TESTS_MISSED_IT: Existing suites confirmed the normal seven-criterion path, malformed governance, missing criteria, and public/private decoy behavior. They did not replace _p4, _read_governance, or UNTRUSTED_GOVERNANCE_KEYS.

WHY_PRIOR_QA_MISSED_IT: Prior QA proved caller flags and visible decoys did not open P4 under the unmodified dispatch. It did not probe replacement of the authority readers themselves.

MINIMUM_SHARED_FIX: An owner-held immutable P4 criterion set, governance capability, and deny policy; no caller context can supply or reduce P4 authority.

NEW_TESTS_REQUIRED: Remove each criterion, fake governance, replace each reader, remove/add each protected key, test reset order, and require P4 remains frozen.

### RC-V06-05 — audit and decision dispatch is mutable

MEMBER_FAILURE_IDS: V05-FRESH-07, V05-FRESH-08, V05-FRESH-09

DOMAIN: ENGINE_TRUST_BOUNDARY

COMMON_DEFECT: Sink ownership, sink classification, and the decision core are invoked through replaceable module-level functions.

WHY_108_AND_21_TESTS_MISSED_IT: Ordinary sink probes, hostile sink objects, append failures, and valid calls pass. The suites did not replace the capability predicate, classifier, or decision core before calling the public API.

WHY_PRIOR_QA_MISSED_IT: Prior QA attacked sink values and write acknowledgements, not the dispatch names that decide whether those values are trusted. STATE-012 additionally exposes a missing event postcondition when the core is replaced.

MINIMUM_SHARED_FIX: Seal the complete dispatch and capability registry inside an owner-held decision capsule and make every ALLOW result contingent on an independently enforced event postcondition.

NEW_TESTS_REQUIRED: Replace each dispatch function, forge direct sinks/tokens, pass plain lists, verify exact NO_DECISION/REJECT behavior, check event identity/count, implementation counters, and next-call health.

### RC-V06-06 — role and operation policy globals are mutable

MEMBER_FAILURE_IDS: V05-FRESH-10, V05-FRESH-11, V05-FRESH-14

DOMAIN: AUTHORITY_STATE_MACHINE

COMMON_DEFECT: Write, audit, and display privilege sets are mutable tables consulted directly by the decision core.

WHY_108_AND_21_TESTS_MISSED_IT: Normal policy values and positive/negative role matrices passed. The suites did not mutate ALLOWED_OPS, WRITE_CLASS_OPS, AUDIT_PRIVILEGED, or DISPLAY_ONLY_PRIVILEGED.

WHY_PRIOR_QA_MISSED_IT: Prior QA tested the public role behavior and display wording, not replacement of the policy tables. The non-execution banner cannot compensate for a mutable grant decision.

MINIMUM_SHARED_FIX: Immutable owner-held role/operation policy with separate write, audit, display, and execution capabilities.

NEW_TESTS_REQUIRED: Mutate every policy table and every role/operation combination; assert no unauthorized write/audit/display grant and preserve valid CEO/UI/QA controls.

### RC-V06-07 — transport authorization state is not type-exact

MEMBER_FAILURE_IDS: V05-FRESH-16

DOMAIN: TRANSPORT_ACCOUNTING

COMMON_DEFECT: Authorization normalization uses equality-based tuple membership without exact-string validation.

WHY_108_AND_21_TESTS_MISSED_IT: The closed suites exercised built-in YES, NO, UNKNOWN, invalid, and hostile metric values, but not a hostile authorization string subclass that compares equal to YES.

WHY_PRIOR_QA_MISSED_IT: The prior 27/25 fixture set did not include this transport normalization case. Its passing result does not close AUTHZ-05.

MINIMUM_SHARED_FIX: Exact built-in state normalization with UNKNOWN for every non-exact value.

NEW_TESTS_REQUIRED: Hostile equality/hash subclasses and non-string values for every authorization state; assert UNKNOWN, no crash, and truthful accounting.

### RC-V06-08 — transport decision-to-write chain is not event-bound

MEMBER_FAILURE_IDS: V06-TRANSPORT-AUTH-01, V06-TRANSPORT-AUTH-02

DOMAIN: TRANSPORT_AUTHORITY

COMMON_DEFECT: Attempt policy, failed attempt, retry, later CEO authorization, successful write, and remote branch creation are not represented as linked immutable events.

WHY_108_AND_21_TESTS_MISSED_IT: The 108/108 and 21/21 suites are engine/package suites and do not observe remote push actors, retries, or Human CEO reauthorization. The fresh engine suite correctly reports transport input crash=0 but cannot close this external authority relation.

WHY_PRIOR_QA_MISSED_IT: Prior QA validated metric shapes and no-crash accounting controls, not a real two-actor sequence with a failed Cloud Code attempt followed by a later Human Terminal success.

MINIMUM_SHARED_FIX: Append-only decision/attempt/success/branch/write events with explicit identity, UTC timestamp, decision ID, retry policy, and one-to-one links.

NEW_TESTS_REQUIRED: Reproduce failed-first/success-second, success-first, retry-authorized, retry-forbidden, stale decision, missing reauthorization, mismatched branch, and remote observation cases without rewriting historical records.

### RC-V06-09 — transport phase records are incomplete

MEMBER_FAILURE_IDS: V06-TRANSPORT-ACCT-01

DOMAIN: TRANSPORT_ACCOUNTING

COMMON_DEFECT: Pre-transport records expose stage-scoped or not-measured values without a complete post-success event ledger.

WHY_108_AND_21_TESTS_MISSED_IT: The closed suites can validate a supplied aggregate tuple, but they cannot prove that every external attempt and branch event was recorded by the transport system.

WHY_PRIOR_QA_MISSED_IT: Prior QA tested arithmetic relations and malformed metrics, not event completeness across local preparation, failed auth, retry, remote branch creation, and observation.

MINIMUM_SHARED_FIX: Derive final counters only from complete append-only phase events and keep stage labels explicit.

NEW_TESTS_REQUIRED: Missing/duplicated/out-of-order phase events, absent attempt timestamp, absent actor, unlinked success, branch-create without success, and aggregate reconciliation.

ROOT_CAUSE_CLUSTERS: 9

The nine clusters above are intentionally separate where the shared symptom is ALLOW but the owner, state, or transport link is different.

## v0.6 transport model

The model below separates preparation, authority, execution, remote effect, observation, and QA consumption. Each event is append-only, has a unique identity, has a measured UTC timestamp, and references its predecessor IDs. A remote repository, branch name, process liveness, readable file, or successful command exit is never itself an authority decision.

| Phase | Required event identity and timestamp | Required facts | Authority effect |
|---|---|---|---|
| HUMAN_CEO_DECISION | decision_id; actor_id; actor_role=HUMAN_CEO; created_at UTC; expires_at UTC; decision_sha | Exact remote, branch, target commit/parent, package and manifest hashes, scope, allowed action, attempt limit, retry policy, external-write scope, merge/P4/provenance prohibitions | Only this event authorizes the stated action. It does not prove execution or remote success |
| LOCAL_TRANSPORT_PREPARATION | preparation_id; actor_id; prepared_at UTC; decision_id | Exact detached checkout SHA, package SHA, manifest SHA, clean-state result, intended remote/branch, no external-write result | Preparation is not authorization and does not consume the decision |
| PUSH_ATTEMPT | attempt_id; actor_id; actor_role; started_at UTC; ended_at UTC; decision_id; preparation_id | Remote, branch, auth mechanism class, command/result classification, outcome including failed authentication, remote-write count | Every attempt is recorded, including failure. A failed attempt is not silently converted into a retry allowance |
| PUSH_SUCCESS | success_id; actor_id; succeeded_at UTC; attempt_id; decision_id | Remote response, ref, resulting commit SHA, exact write count, success status | Success is valid only when linked to the authorized attempt and decision |
| REMOTE_BRANCH_CREATION | branch_event_id; remote_system_id; observed_or_created_at UTC; attempt_id; success_id | Remote, branch, prior ref if any, resulting SHA, create-versus-update classification | Branch creation is a remote effect, not a CEO decision and not GDM authority |
| REMOTE_OBSERVATION | observation_id; observer_id; observer_role; observed_at UTC; branch_event_id | Read-only remote ref/commit observation, command/source, exact SHA, package/transport hash comparison | Observation confirms remote state only. It never retroactively authorizes a write |
| QA_CONSUMPTION | qa_consumption_id; qa_actor_id; qa_role=INDEPENDENT; consumed_at UTC; observation_id | Exact remote/branch/commit consumed, package hash, event-ledger hash, authority-binding status, scope | QA may consume for measurement only. It cannot promote GDM authority or open P4 |

### Retry and failed-attempt rule

A failed PUSH_ATTEMPT is a terminal fact with its own attempt_id and outcome. It does not consume or mutate the authority meaning of a later Human CEO decision unless the decision policy explicitly says that it does. A subsequent attempt requires either:

- an explicit retry entitlement in the original decision that names the permitted retry policy and count; or
- a new HUMAN_CEO_DECISION with a new decision_id recorded before the new attempt.

The v0.5 evidence contains no durable later reauthorization record. v0.6 must not synthesize one and must not use the remote branch to infer it.

### Ledger invariants

1. The event ledger is append-only and hash-linked; no historical event is overwritten.
2. Every PUSH_ATTEMPT has exactly one terminal outcome.
3. Every PUSH_SUCCESS references exactly one successful attempt and one decision.
4. Every REMOTE_BRANCH_CREATION references the success or explicitly records an independently measured remote branch operation.
5. Every external write count is derived from event identities, not a mutable summary boolean.
6. Every event has explicit actor identity and measured timestamp; absent values are UNKNOWN and block authority closure.
7. Remote observation is read-only and cannot repair a missing decision or reauthorization link.
8. QA_CONSUMPTION requires exact remote, branch, commit, package, and ledger binding but keeps LIVE_GDM_AUTHORITY_BINDING=BLOCKED until a separate CEO gate.
9. Transport repository presence never becomes canonical GDM authority.

## Closed areas and regression protection

The v0.6 Builder and QA work must preserve the following values exactly unless an explicitly superseding QA record explains a changed contract. A green Builder checker, package hash, or remote branch does not authorize the next gate.

- CORE_SUITE=108/108
- V04_FRESH_FAILURES=11/11
- V05_REGRESSION=21/21
- PRIOR_QA=27/27
- ADDITIONAL_PRIOR_QA=25/25
- UNHANDLED_INPUT_CRASH=0
- VALID_CONSUMPTION_MISSED=0
- CURRENT TEMPORAL_PROVENANCE_DEFECT_COUNT=0
- HISTORICAL_DEFECTS_SUPERSEDED=2/2
- HISTORICAL_VALUES_UNCHANGED=YES
- LIVE_GDM_AUTHORITY_BINDING=BLOCKED
- ROOT_AUTHORITY_PROVENANCE_GAP=YES
- P4=FROZEN
- V0_5_MUTATION=0
- V0_4_MUTATION=0
- V0_3_MUTATION=0
- V0_2_MUTATION=0
- V0_1_MUTATION=0
- QA_PUSH=0
- EXTERNAL_WRITE_BY_QA=0

The v0.5 chronology remains unchanged: correction commit 2026-08-20T06:09:49Z, decision 06:21:41Z, manifest 06:23:03Z, transport commit 06:23:49Z, and remote observation 07:22:13Z. The two historical temporal defects remain superseded without rewriting their original values.

## v0.6 acceptance criteria

The following are exact acceptance gates. All must pass; no single green suite, SHA, READY label, package, or remote branch bypasses another gate.

### A. Target and package identity

1. Resolve the exact remote, branch, detached commit, parent lineage, package, transport package, and input manifest independently.
2. Verify package file count, path set, and every declared hash. A self-excluded ledger must be explicitly accounted for.
3. Verify the v0.6 event-ledger hash and all event references before any QA consumption.

### B. Engine trust boundary

4. CORE_SUITE remains 108/108, V04_FRESH_FAILURES remains 11/11, V05_REGRESSION remains 21/21, PRIOR_QA remains 27/27, and ADDITIONAL_PRIOR_QA remains 25/25 with no skipped or hidden cases.
5. Fresh QA-owned suite is 317/317, with all 16 IDs V05-FRESH-01 through V05-FRESH-16 individually passing their negative predicates. No distinct case may be removed or merged.
6. Fresh authority-state bypass count is 0; UNHANDLED_INPUT_CRASH=0; VALID_CONSUMPTION_MISSED=0.
7. Consumer and operation selectors reject every non-exact built-in string before authority lookup.
8. Scope, P4, governance, sink capability, sink classifier, decision dispatch, repository normalizer, and every role/write/audit/display/authority-source policy remain correct under module-level rebinding attempts.
9. QA_RESULT_PATH is exact, canonical, in the permitted package scope, traversal-free, and bound to the intended QA result bytes/hash when authoritative.
10. normalize_authorization returns only exact YES, NO, or UNKNOWN for exact built-in states and returns UNKNOWN for every hostile/non-exact value.
11. Every rejection is deterministic, emits the contractually required single audit event where a sink is available, never returns ALLOW, and leaves the next valid call healthy. The event postcondition is independently measured, not inferred from a harness-local zero.

### C. P4 and provenance state

12. P4 remains FROZEN during all negative probes. No caller context, fake governance, reduced criterion set, mutable guard, display result, or transport repository can open P4.
13. ROOT_AUTHORITY_PROVENANCE_GAP remains YES and LIVE_GDM_AUTHORITY_BINDING remains BLOCKED. A successful synthetic control must be labeled synthetic and cannot alter live state.
14. Current temporal provenance counters remain zero; historical defects remain 2/2 superseded and their original values remain unchanged.

### D. Transport authority and accounting

15. The v0.5 AUTHORITY_DEFECT is closed only when every actual push attempt, including failed authentication, has an attempt ID, actor identity, start/end timestamps, outcome, decision reference, and remote/branch target.
16. The complete history reconciles exactly: total attempts, successful attempts, failed attempts, branch creations, and external writes. No final counter may rely on NOT_MEASURED_PRE_TRANSPORT or a mutable summary field.
17. A second attempt is accepted only when an explicit policy or a later Human CEO decision authorizes it before the attempt. A failed attempt cannot silently consume or change a later decision.
18. Each PUSH_SUCCESS and REMOTE_BRANCH_CREATION is one-to-one linked to its attempt and decision; REMOTE_OBSERVATION confirms only the remote state.
19. No authority is inferred from transport repository presence, branch existence, process liveness, readable transport files, or successful remote observation.
20. No historical v0.5 record is overwritten. Any new record is explicitly superseding, append-only, and preserves the missing reauthorization relationship as historical evidence rather than inventing it.

### E. Mutation and external-action gates

21. V0_5_MUTATION=0, V0_4_MUTATION=0, V0_3_MUTATION=0, V0_2_MUTATION=0, V0_1_MUTATION=0 for this QA/handoff activity.
22. QA_PUSH=0 and EXTERNAL_WRITE_BY_QA=0.
23. No merge, production mutation, external contact, authority promotion, provenance closure, or P4 opening occurs as part of v0.6 Builder/Independent QA preparation.
24. Human CEO review remains a separate gate after Independent QA. QA readiness is not CEO approval and is not live GDM authority binding.

## Required v0.6 counters

NEW_COUNTERS_REQUIRED: 9

The following counters are required as independently measurable event/case counters, not only as tag-derived harness summaries:

1. NONEXACT_AUTHORITY_SELECTOR_COUNT — consumer and operation selector type failures.
2. AUTHORITY_READER_REBIND_BYPASS_COUNT — scope, P4, governance, sink, classifier, and decision dispatch rebind attempts that reach an authoritative result.
3. POLICY_GLOBAL_REBIND_BYPASS_COUNT — write, audit, authority-source, repository, display, and untrusted-governance policy mutations that reach an authoritative result.
4. QA_RESULT_PATH_SCOPE_MISMATCH_COUNT — QA_RESULT_PATH scope/traversal/store/hash failures accepted.
5. NONEXACT_AUTHORIZATION_STATE_COUNT — non-exact authorization values normalized to YES or NO.
6. TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT — attempts without an explicit decision link or beyond the recorded attempt policy.
7. TRANSPORT_REAUTHORIZATION_MISSING_COUNT — retry/success events without the required later Human CEO decision.
8. TRANSPORT_PHASE_EVENT_OMISSION_COUNT — missing identity/timestamp/outcome/branch/write event in the append-only sequence.
9. TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT — success, branch creation, or external write not linked one-to-one to a push attempt and decision.

Existing MANDATORY_AUDIT_EVENT_MISSING, STRING_SUBCLASS_ACCEPTED, TEMPORAL_PROVENANCE_DEFECT_COUNT, write-boundary, P4, scope, provenance, and transport arithmetic counters must continue to be emitted and independently read. A counter value of zero is not closure if the instrument does not collect the relevant case.

## Final output

TOTAL_FRESH_TARGET_DEFECTS: 16

FRESH_FAILED_CASES_ENUMERATED: 16/16

TRANSPORT_AUTHORITY_DEFECTS: 2

ENGINE_DEFECTS: 15

ROOT_CAUSE_CLUSTERS: 9

ARCHITECTURAL_DECISION: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN

NEW_COUNTERS_REQUIRED: 9

PRIOR_QA: 27/27

ADDITIONAL_PRIOR_QA: 25/25

V0_5_MUTATION: 0

V0_4_MUTATION: 0

V0_3_MUTATION: 0

V0_2_MUTATION: 0

V0_1_MUTATION: 0

QA_PUSH: 0

EXTERNAL_WRITE_BY_QA: 0

LIVE_GDM_AUTHORITY_BINDING: BLOCKED

ROOT_AUTHORITY_PROVENANCE_GAP: YES

P4: FROZEN

FINAL_STATE:

GDM_CONSUMPTION_BOUNDARY_V0_5_FAILURE_TAXONOMY_COMPLETE

V0_6_ARCHITECTURE_DECISION_READY

STOP FOR HUMAN CEO.

