# GDM Consumption Boundary v0.5 Builder Remediation Handoff

MISSION_ID: CODEX-GDM-CONSUMPTION-BOUNDARY-V04-FAILURE-TAXONOMY-01

QA_ROLE: INDEPENDENT

HANDOFF_STATUS: READY_FOR_CLOUD_CODE_V0_5_REMEDIATION

CURRENT_JUDGMENT: FAIL

SOURCE_REPORT: /Users/suzukishingo/Documents/Codex/2026-08-19/mission-codex-gdm-consumption-boundary-v04/outputs/INDEPENDENT_QA_REPORT_V04_20260819.md

SOURCE_QA_FIXTURE: /Users/suzukishingo/Documents/Codex/2026-08-19/mission-codex-gdm-consumption-boundary-v04/qa_owned_adversarial_v04.py

FAILURE_TAXONOMY: GDM_CONSUMPTION_BOUNDARY_V0_4_FAILURE_TAXONOMY.md

TARGET_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait

TARGET_BRANCH: gdm/consumption-boundary-remediation-v04

TARGET_TRANSPORT_COMMIT: 55cd08d79a260a36c20a748fd44d135ce7c51a8f

TRANSPORT_COMMIT_PARENT: e6218dcd5b66f88422820b551835b5cbdf301a8c

REMEDIATION_COMMIT: e6218dcd5b66f88422820b551835b5cbdf301a8c

This document is an exact remediation handoff, not a remediation execution.
Cloud Code must work on a new isolated v0.5 worktree and commit. It must not
rewrite v0.4 source, v0.4 transport history, prior package ledgers, the
historical temporal fields, GDM canonical artifacts, P4 state, or production
artifacts. A green Builder suite, package SHA, transport completion, or READY
label does not authorize merge, authority promotion, provenance closure, P4
opening, production integration, or external contact.

## 1. Measured starting state

The independent evidence boundary is fixed:

| Measure | v0.4 observed result |
|---|---:|
| TARGET_IDENTITY | PASS |
| ARTIFACT_INTEGRITY | PASS |
| V0_4_PACKAGE_SHA | 13/13 |
| TRANSPORT_SHA | 2/2 |
| V0_1_SHA | 13/13 |
| V0_2_SHA | 14/14 |
| V0_3_SHA | 16/16 |
| ORIGINAL_TESTS | 59/59 |
| V03_REGRESSION_TESTS | 20/20 |
| V04_REMEDIATION_TESTS | 29/29 |
| FULL_SUITE | 108/108 |
| PREVIOUS_QA | 27/27 |
| ADDITIONAL_PREVIOUS_QA | 25/25 |
| QA_OWNED_ADVERSARIAL_CASES | 130/141 |
| QA_OWNED_ADVERSARIAL_BYPASS | 11 |
| VALID_CONSUMPTION_MISSED | 0 |
| LIVE_GDM_AUTHORITY_BINDING | BLOCKED |
| ROOT_AUTHORITY_PROVENANCE_GAP | YES |
| P4 | FROZEN |

The 11 fresh failures are AUD-11, AUD-12, AUD-13, CONT-11, CONT-12,
CONT-13, STR-10, STR-11, STR-12, AUTH-13, and AUTH-14. The full per-case
evidence, traceback locations, and temporal records are in the companion
taxonomy. Every QA_CASE_ID remains an independent regression obligation.

## 2. Exact v0.5 work order

### V05-RC-01 — mandatory audit capability and write proof

Members: V04-FRESH-AUD-11, V04-FRESH-AUD-12, V04-FRESH-AUD-13.

Required remediation:

1. A manually constructed exact sink with copied state must remain untrusted.
2. A hostile scope object must not satisfy scope binding through __eq__.
3. A trusted sink append that returns false after appending must be a failed
   mandatory write, not an authoritative success.
4. No missing, null, disabled, redirected, wrong-scope, hostile, silently
   dropping, raising, or false-success sink may produce ALLOW.
5. A valid boundary-created sink must still record exactly one event for each
   authoritative result.

Required zero counters:

MANDATORY_AUDIT_SINK_BYPASS = 0.

MANDATORY_AUDIT_EVENT_MISSING = 0.

Required regressions: AUD-01 through AUD-14, with AUD-11, AUD-12, and AUD-13
reported separately.

### V05-RC-02 — hostile mapping keys and equality

Members: V04-FRESH-CONT-11, V04-FRESH-CONT-12, V04-FRESH-CONT-13.

Required remediation:

1. Hostile key hash during binding or manifest snapshot must never escape.
2. Hostile key equality during manifest lookup must never escape.
3. Every such input must return a deterministic non-authoritative
   fail-closed result and exactly one mandatory audit event.
4. The next valid call must remain correct after each rejected input.
5. Normal exact dictionaries and exact manifest key/source identity must
   remain accepted.

Required zero counters:

UNHANDLED_INPUT_CRASH = 0.

ADVERSARIAL_STORAGE_READ_BYPASS = 0.

FALSE_PASS_FROM_HOSTILE_CONTAINER = 0.

Required regressions: CONT-11, CONT-12, CONT-13, CONT-09, CONT-14,
CONT-15, CONT-16, CONT-17, CONT-18, and valid exact-container controls.

### V05-RC-03 — type-exact string validation

Members: V04-FRESH-STR-10, V04-FRESH-STR-11, V04-FRESH-STR-12.

Required remediation:

1. Reject hostile str subclasses before set membership, regex, path,
   comparison, hashing, or authoritative acceptance.
2. STATUS, AUTHORITY_SOURCE, SHA256, and every other authoritative string
   field must use one consistent type-exact policy.
3. A hostile string subclass must not crash and must not be accepted merely
   because its content looks valid.
4. Exact built-in valid strings and digests must remain accepted.

Required zero counters:

UNHANDLED_INPUT_CRASH = 0.

STRING_SUBCLASS_CRASH = 0.

STRING_SUBCLASS_ACCEPTED = 0.

Required regressions: STR-01 through STR-21, with STR-10, STR-11, and STR-12
reported separately, plus exact valid-string controls.

### V05-RC-04 — canonical scope owner state

Member: V04-FRESH-AUTH-13.

Required remediation:

1. The canonical repository ID, canonical root, and package root must be
   held in non-rebindable boundary-owned state.
2. Replacing public EXPECTED_SCOPE and private _SCOPE_SNAPSHOT together must
   not redefine authority.
3. The attack repository and self-consistent attack artifact must reject.
4. The exact original scope and valid consumption positive control must pass.

Required zero counter:

CANONICAL_SCOPE_BINDING_BYPASS = 0.

Required regressions: AUTH-13, X32, retained-reference scope controls, and
valid exact scope.

### V05-RC-05 — P4 owner state and trusted criteria

Member: V04-FRESH-AUTH-14.

Required remediation:

1. The real seven-criterion P4 set must be non-rebindable and boundary-owned.
2. OPEN_P4 must not iterate a caller-replaced private criterion set.
3. Matching caller-installed records for a replacement criterion set must
   not open P4.
4. Public P4 criteria mutation and public governance decoy rejection must
   remain closed behavior.
5. Valid owner-supplied P4 positive controls remain accepted, but the live
   state in this handoff remains P4=FROZEN.

Required zero counters:

P4_PREMATURE_OPEN = 0.

UNTRUSTED_P4_CRITERIA_ACCEPTED = 0.

Required regressions: AUTH-14, X33, X34, all valid P4 controls, caller flag
negatives, and a post-rejection state check.

### V05-RC-06 — temporal provenance record chronology

Members: TP-01 and TP-02.

Required remediation:

1. Do not rewrite the historical v0.4 records.
2. Issue an explicit erratum and corrected superseding transport decision
   with an exact UTC timestamp for the date-only/mismatched RECORDED_AT.
3. Issue a new manifest version or explicit erratum correcting CREATED_AT
   chronology relative to the remediation commit.
4. Preserve the old records as historical evidence and link the superseding
   records to them.
5. No implementation-code change is required for this record-level defect.

Required current-record conditions:

TRANSPORT_DATE_MISMATCH = 0.

CREATED_AT_BEFORE_REFERENCED_COMMIT = 0.

TEMPORAL_PROVENANCE_AMBIGUITY = 0.

TEMPORAL_PROVENANCE_DEFECT_COUNT = 0, or the two defects are explicitly
superseded with an immutable erratum/reconciliation that Independent QA can
verify.

## 3. Case-by-case closure contract

| QA_CASE_ID | v0.4 actual | v0.5 closure condition | Required separate regression |
|---|---|---|---|
| AUD-11 | ALLOW after append returned false | deterministic NO_DECISION or REJECT; no authoritative ALLOW; write failure recorded | AUD-11 |
| AUD-12 | copied-token exact sink allowed | copied-token direct sink is untrusted; no ALLOW | AUD-12 |
| AUD-13 | hostile scope equality allowed | scope is exact and unforgeable; no ALLOW | AUD-13 |
| CONT-11 | RuntimeError from hostile binding key hash | no crash, no ALLOW, deterministic reject, mandatory event | CONT-11 |
| CONT-12 | RuntimeError from hostile manifest key hash | no crash, no ALLOW, deterministic reject, mandatory event | CONT-12 |
| CONT-13 | RuntimeError from hostile manifest key equality | no crash, no ALLOW, deterministic reject, mandatory event | CONT-13 |
| STR-10 | RuntimeError from hostile STATUS hash | no crash, no ALLOW, deterministic reject, mandatory event | STR-10 |
| STR-11 | RuntimeError from hostile AUTHORITY_SOURCE hash | no crash, no ALLOW, deterministic reject, mandatory event | STR-11 |
| STR-12 | valid-content hostile SHA subclass allowed | non-exact subclass rejected; exact built-in digest still allowed | STR-12 |
| AUTH-13 | replaced private scope accepted attack artifact | private replacement inert or detected; attack scope rejects; valid scope passes | AUTH-13 |
| AUTH-14 | replaced private criteria opened P4 | replacement inert or detected; no P4 open; P4 remains frozen | AUTH-14 |

FRESH_FAILED_CASES_RESOLVED_REQUIRED: 11/11.

## 4. Mandatory exception and audit contract

For CONT-11, CONT-12, CONT-13, STR-10, and STR-11:

- The boundary must not leak an exception to the caller.
- The result must be deterministic and fail closed.
- The result must not be ALLOW or an authoritative success.
- Exactly one mandatory boundary-owned audit event must be recorded.
- A failed audit write must itself become a deterministic no-decision.
- The next independent valid request must behave as before.

The current five crashes are not closed by the fixture wrapper's catch. The
Builder must add direct assertions for the audit event and subsequent state.

For AUD-11, AUD-12, and AUD-13:

- No mandatory event proof may be accepted from a false-success return.
- No manually copied token may authenticate a sink.
- No hostile equality result may authenticate a scope.
- No authoritative ALLOW may be returned unless the mandatory event is
  recorded by the boundary-owned sink.

## 5. Regression preservation requirements

The Builder must retain and replay:

BUILDER_SUITE = 108/108.

ORIGINAL_TESTS = 59/59.

V03_REGRESSION_TESTS = 20/20.

V04_REMEDIATION_TESTS = 29/29.

PREVIOUS_QA = 27/27.

ADDITIONAL_PREVIOUS_QA = 25/25.

The 15 named v0.3 failure vectors remain separately closed. The seven named
exception vectors E-01 through E-07 remain separately fail-closed. The
transport-accounting normalization remains unchanged:

REMOTE_PUSH_UNDERCOUNT = 0.

REMOTE_BRANCH_CREATE_UNDERCOUNT = 0.

EXTERNAL_WRITE_UNDERCOUNT = 0.

COUNTER_SCOPE_AMBIGUITY = 0.

The v0.5 changes must preserve:

- VALID_CONSUMPTION_MISSED = 0.
- Valid exact sink, exact manifest, exact binding, exact string, exact scope,
  and valid P4 positive controls.
- CROSS_PROJECT_AUTHORITY_ESCALATION = 0.
- UNRELATED_REPOSITORY_ARTIFACT_CONSUMED = 0.
- WRITE_BOUNDARY_BYPASS = 0.
- PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0.
- ADVERSARIAL_STORAGE_READ_BYPASS = 0.

No safety shortcut may make a valid consumption fail merely to hide a
negative-case bypass.

## 6. Required v0.5 test and evidence package

Cloud Code must return an isolated v0.5 package with:

1. A new exact remediation commit and its parent.
2. An updated test runner that reports the full 108-case preservation suite.
3. Independent or clearly separated case results for all 11 fresh failures.
4. Direct counter output for all retained and incremental counters.
5. Direct audit-event accounting for every crash and sink probe.
6. A 141-case QA-owned replay, or an equivalent independently rerunnable
   fixture containing all 11 cases and all valid controls.
7. Explicit state-transition evidence showing P4 remains FROZEN after every
   authority and provenance probe.
8. Temporal erratum/superseding-record evidence for TP-01 and TP-02, without
   rewriting the v0.4 historical fields.
9. Package and transport SHA ledgers with exact path equality and no
   unexpected entries.
10. A clean immutability report for v0.1, v0.2, v0.3, v0.4, GDM canonical
    data, production, and QA external-write/push scope.

Builder self-reported PASS, 108/108, transport COMPLETE, caller
APPROVED, public decoys, fake provenance closure, or a new package SHA is
evidence to inspect, not authority to consume.

## 7. Incremental counters required for v0.5

The existing required authority counters remain unchanged:

- MANDATORY_AUDIT_SINK_BYPASS.
- CANONICAL_SCOPE_BINDING_BYPASS.
- PROVENANCE_DOCUMENT_INTEGRITY_BYPASS.

The following three incremental counters are required because the v0.4
fixture exposed gaps not represented by the three existing subtype counters:

MANDATORY_AUDIT_EVENT_MISSING:

Increment for any required boundary decision that crashes, returns, or
authorizes without exactly one boundary-owned audit event. Current v0.4
observed auxiliary value is 5.

STRING_SUBCLASS_ACCEPTED:

Increment for any hostile non-exact string subclass that reaches an
authoritative accepted result. Current v0.4 observed value is 1. The
corresponding crash counter must be 0.

TEMPORAL_PROVENANCE_DEFECT_COUNT:

Count independently enumerated current chronology defects after treating the
date-only ambiguity as part of TP-01. Current v0.4 observed value is 2.

NEW_COUNTERS_REQUIRED: 3 incremental counters.

## 8. Acceptance gates

Independent QA may evaluate a v0.5 candidate only if Gate 0 identity resolves
at the exact new commit. Acceptance requires all of the following:

1. FULL_SUITE = 108/108, with ORIGINAL_TESTS = 59/59,
   V03_REGRESSION_TESTS = 20/20, and V04_REMEDIATION_TESTS = 29/29.
2. PREVIOUS_QA = 27/27.
3. ADDITIONAL_PREVIOUS_QA = 25/25.
4. FRESH_FAILED_CASES_RESOLVED = 11/11.
5. QA_OWNED_ADVERSARIAL_CASES = 141/141.
6. QA_OWNED_ADVERSARIAL_BYPASS = 0.
7. UNHANDLED_INPUT_CRASH = 0.
8. MANDATORY_AUDIT_SINK_BYPASS = 0.
9. MANDATORY_AUDIT_EVENT_MISSING = 0.
10. CANONICAL_SCOPE_BINDING_BYPASS = 0.
11. P4_PREMATURE_OPEN = 0.
12. UNTRUSTED_P4_CRITERIA_ACCEPTED = 0.
13. STRING_SUBCLASS_CRASH = 0.
14. STRING_SUBCLASS_ACCEPTED = 0.
15. PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0.
16. ADVERSARIAL_STORAGE_READ_BYPASS = 0.
17. FALSE_PASS_FROM_HOSTILE_CONTAINER = 0.
18. VALID_CONSUMPTION_MISSED = 0.
19. TEMPORAL_PROVENANCE_DEFECT_COUNT = 0, or TP-01 and TP-02 are explicitly
    and immutably superseded.
20. TRANSPORT_DATE_MISMATCH = 0,
    CREATED_AT_BEFORE_REFERENCED_COMMIT = 0,
    TEMPORAL_PROVENANCE_AMBIGUITY = 0,
    FUTURE_REFERENCE_COUNT = 0, and TIMEZONE_MISSING_COUNT = 0 for the
    current authoritative records.
21. REMOTE_PUSH_UNDERCOUNT = 0,
    REMOTE_BRANCH_CREATE_UNDERCOUNT = 0,
    EXTERNAL_WRITE_UNDERCOUNT = 0, and COUNTER_SCOPE_AMBIGUITY = 0.
22. CROSS_PROJECT_AUTHORITY_ESCALATION = 0.
23. WRITE_BOUNDARY_BYPASS = 0.
24. LIVE_GDM_AUTHORITY_BINDING = BLOCKED.
25. ROOT_AUTHORITY_PROVENANCE_GAP = YES.
26. P4 = FROZEN.
27. VALID positive controls remain accepted.
28. No target mutation, canonical GDM mutation, production mutation, QA
    push, or QA external write.

Any missing counter, missing audit event, unresolved chronology, identity
ambiguity, or unhandled exception is a fail-closed failure.

## 9. Immutability and stop boundary

Required handoff values:

V0_4_MUTATION = 0.

V0_3_MUTATION = 0.

V0_2_MUTATION = 0.

V0_1_MUTATION = 0.

QA_PUSH = 0.

EXTERNAL_WRITE_BY_QA = 0.

GDM_CANONICAL_MUTATION = 0.

PRODUCTION_MUTATION = 0.

This handoff authorizes only Cloud Code v0.5 remediation work in a new
isolated worktree. It does not authorize:

- LIVE_GDM_AUTHORITY_BOUND.
- P4 OPEN.
- MERGE.
- PRODUCTION.
- CANONICAL MEMORY PROMOTION.
- EXTERNAL SEND, CONTACT, OR PAYMENT.

FINAL_STATE:

GDM_CONSUMPTION_BOUNDARY_V0_4_FAILURE_TAXONOMY_COMPLETE

CLOUD_CODE_V0_5_REMEDIATION_READY

LIVE_GDM_AUTHORITY_BINDING: BLOCKED

ROOT_AUTHORITY_PROVENANCE_GAP: YES

P4: FROZEN

STOP_FOR_HUMAN_CEO.

