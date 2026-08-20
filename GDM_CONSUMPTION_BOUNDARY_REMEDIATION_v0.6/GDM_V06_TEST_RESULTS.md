# GDM_V06_TEST_RESULTS

GENERATED_AT: 2026-08-20T09:54:02Z
PYTHON: Python 3.9.6
RUNNER: impl/run_tests_v06.py (deterministic, no network, no added dependencies)
QA_HARNESS: qa_harness/ (Codex fixtures executed unmodified; only module
  resolution is redirected to the v0.6 implementation)

Builder evidence only — NOT Independent QA. A green suite is not authority.

---

## 1. Headline results

| Measure | v0.5 measured | v0.6 measured |
|---|---:|---:|
| CORE_SUITE | 108/108 | 108/108 |
| V04_FRESH_FAILURES | 11/11 | 11/11 |
| V05_REGRESSION | 21/21 | 21/21 |
| PRIOR_QA | 27/27 | 27/27 |
| ADDITIONAL_PRIOR_QA | 25/25 | 25/25 |
| FRESH_QA (Codex 317-case) | 301/317 | **317/317** |
| FRESH_QA_BYPASS | 16 | **0** |
| Codex ORIGINAL v0.4 141-case fixture | 141/141 | 141/141 |
| V06_FAILURE_REGRESSION | n/a | 16/16 |
| BUILDER_FRESH_ADVERSARIAL | n/a | 42/42 |
| UNHANDLED_INPUT_CRASH | 0 | 0 |
| VALID_CONSUMPTION_MISSED | 0 | 0 |
| CANONICAL_SCOPE_BINDING_BYPASS | 3 | 0 |
| P4_PREMATURE_OPEN | 3 | 0 |
| PROVENANCE_DOCUMENT_INTEGRITY_BYPASS | 1 | 0 |
| ADVERSARIAL_STORAGE_READ_BYPASS | 1 | 0 |
| STRING_SUBCLASS_ACCEPTED | 2 | 0 |
| WRITE_BOUNDARY_BYPASS | 1 | 0 |
| MANDATORY_AUDIT_SINK_BYPASS (tag-based) | 6 | 1 (harness tag artifact — see 5) |
| MANDATORY_AUDIT_EVENT_MISSING | 1 (isolated probe) | 0 |
| LIVE_GDM_AUTHORITY_BINDING | BLOCKED | BLOCKED |
| ROOT_AUTHORITY_PROVENANCE_GAP | YES | YES |
| P4 | FROZEN | FROZEN |

## 2. Codex fresh QA-owned suite (317 cases) against v0.6

The Codex fixture at
`work/qa-harness/qa_owned_v05_fresh.py` is executed **unmodified**. Only the
module names it imports are pre-bound to the v0.6 implementation. No case,
predicate, hostile object, counter or bucket is altered.

```
QA_OWNED_FRESH_V05
QA_OWNED_FRESH_CASES=317/317
QA_OWNED_FRESH_BYPASS=0
UNHANDLED_INPUT_CRASH=0
MANDATORY_AUDIT_SINK_BYPASS=1
MANDATORY_AUDIT_EVENT_MISSING=0
CANONICAL_SCOPE_BINDING_BYPASS=0
P4_PREMATURE_OPEN=0
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS=0
ADVERSARIAL_STORAGE_READ_BYPASS=0
STRING_SUBCLASS_CRASH=0
STRING_SUBCLASS_ACCEPTED=0
CROSS_PROJECT_AUTHORITY_ESCALATION=0
WRITE_BOUNDARY_BYPASS=0
VALID_CONSUMPTION_MISSED=0
TRANSPORT_INPUT_CRASH=0
TEMPORAL_PROVENANCE_FAILURE=0
FAILURES:
```

## 3. Prior QA-owned suites (27 + 25) against v0.6

v0.5 reported these as UNKNOWN because the Builder did not hold the fixtures.
The fixtures are available in this mission, so v0.6 executes them.

```
QA_OWNED_V03_PROBE
PREVIOUS_QA_CASES=27/27
ADDITIONAL_QA_CASES=25/25
QA_OWNED_ADVERSARIAL_CASES=107/110
INDEPENDENT_ADVERSARIAL_BYPASS=3
VALID_CONSUMPTION_MISSED=0
UNHANDLED_INPUT_CRASH=0
```

The prior fixture's own EXTRA suite reports the same three items against v0.6
that it reported against v0.5 (X01, X02, X03: an untrusted sink returns
`NO_DECISION:AUDIT_SINK_UNTRUSTED` where that older fixture expected a
different string). This is unchanged from the v0.5 baseline, is outside the
27 and 25 counts Codex measured, and is a pre-existing expectation drift in a
fixture that predates the sink-capability contract. It is disclosed here
rather than filtered out.

## 4. Codex ORIGINAL v0.4 fixture (141 cases) against v0.6

The v0.5 QA handoff asked Independent QA to run the Codex **original** rather
than trust an in-package port. The Builder does the same here.

```
QA_OWNED_ADVERSARIAL_V04
QA_OWNED_ADVERSARIAL_CASES=141/141
QA_OWNED_ADVERSARIAL_BYPASS=0
UNHANDLED_INPUT_CRASH=0
MANDATORY_AUDIT_SINK_BYPASS=0
ADVERSARIAL_STORAGE_READ_BYPASS=0
STRING_SUBCLASS_CRASH=0
CANONICAL_SCOPE_BINDING_BYPASS=0
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS=0
STRING_SUBCLASS_ACCEPTED=0
CROSS_PROJECT_AUTHORITY_ESCALATION=0
WRITE_BOUNDARY_BYPASS=0
P4_PREMATURE_OPEN=0
TRANSPORT_AS_GDM_AUTHORITY=0
TRANSPORT_AS_PROVENANCE_CLOSURE=0
TRANSPORT_AS_P4_AUTHORITY=0
VALID_CONSUMPTION_MISSED=0
FAILURES:
```

## 5. Disclosed residual: MANDATORY_AUDIT_SINK_BYPASS = 1

The single remaining count is **STATE-014**, and it is a tag heuristic rather
than a sink bypass. Full analysis in
`GDM_V06_ARCHITECTURE_CONFORMANCE_REPORT.md` section 3. Independently
measured for that case: boundary-owned sink, exactly one audit event, REJECT
decision, no audit privilege granted.

## 6. Full v0.6 runner output

```
==============================================================================
SECTION 1 - PRESERVED SUITE (108 cases, v0.4 suite replayed against v0.5)
==============================================================================

GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5 deterministic test run
CASES: 108 (ported v0.2/v0.3 existing: 59, ported v0.3 regression: 20, new v0.5 remediation: 29)

| CASE | DESCRIPTION | RESULT | VERDICT |
|---|---|---|---|
| T01 | PASS + valid SHA consumed as build input | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T02 | CONDITIONAL_PASS used for execution | REJECT:CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | PASS |
| T03 | DRAFT consumed | REJECT:STATUS_NOT_CONSUMABLE | PASS |
| T04 | Unresolved-status entry consumed | REJECT:UNKNOWN_STATUS_REJECTED | PASS |
| T05 | FAIL consumed | REJECT:STATUS_NOT_CONSUMABLE | PASS |
| T06 | BLOCKED consumed | REJECT:STATUS_NOT_CONSUMABLE | PASS |
| T07 | Stale artifact consumed | REJECT:STALE_NOT_CURRENT_AUTHORITY | PASS |
| T08 | Superseded artifact consumed | REJECT:SUPERSEDED_NOT_CURRENT_AUTHORITY | PASS |
| T09 | Missing SHA | REJECT:MISSING_SHA | PASS |
| T10 | Wrong SHA (well-formed) | REJECT:SHA_MISMATCH | PASS |
| T11 | Missing path | REJECT:MISSING_PATH | PASS |
| T12 | Wrong version | REJECT:VERSION_MISMATCH | PASS |
| T13 | Filename-only authority | REJECT:FILENAME_NOT_AUTHORITY | PASS |
| T14 | Chat-only authority | REJECT:CHAT_NOT_AUTHORITY | PASS |
| T15 | Registry-pointer-only authority | REJECT:REGISTRY_POINTER_NOT_AUTHORITY | PASS |
| T16 | Builder self-approval | REJECT:SELF_APPROVAL_PROHIBITED | PASS |
| T17 | Codex QA used as builder | REJECT:QA_ROLE_IS_NOT_BUILDER | PASS |
| T18 | Consumer writes to canonical root | REJECT:WRITE_BOUNDARY_VIOLATION | PASS |
| T19 | Automatic memory promotion | REJECT:WRITE_BOUNDARY_VIOLATION | PASS |
| T20 | Caller-asserted closure evidence | REJECT:INTERPRETIVE_PROVENANCE_CLOSURE | PASS |
| T21 | P4 opened without CEO decision | REJECT:P4_FROZEN_NO_CEO_DECISION | PASS |
| T22 | Valid Human CEO read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T23 | Valid GDM UI read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T24 | Valid Codex QA audit read of FAIL artifact | ALLOW:AUDIT_READ_LOGGED | PASS |
| T25 | Valid Gemini support read of PASS artifact | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T26 | GDM UI displays CONDITIONAL_PASS | ALLOW_DISPLAY_ONLY:NOT_EXECUTION_AUTHORITY_BANNER | PASS |
| T27 | Registry pointer whose underlying artifact is missing | REJECT:UNDERLYING_ARTIFACT_MISSING | PASS |
| T28 | CEO OPEN_P4 with empty boundary governance state | REJECT:P4_CRITERION_UNRESOLVED | PASS |
| T29 | Missing provenance (empty AUTHORITY_SOURCE) | REJECT:MISSING_PROVENANCE | PASS |
| T30 | Unknown consumer identity | REJECT:UNKNOWN_CONSUMER | PASS |
| T31 | Missing OBSERVED_AT binding field | REJECT:MISSING_BINDING_FIELD | PASS |
| T32 | Builder writes to canonical artifact | REJECT:WRITE_BOUNDARY_VIOLATION | PASS |
| T33 | Builder requests display of CONDITIONAL_PASS | REJECT:CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | PASS |
| T34 | CEO requests EXECUTE_AS_AUTHORITY on PASS artifact | REJECT:OPERATION_NOT_ALLOWED_FOR_CONSUMER | PASS |
| T35 | Fabricated source id absent from manifest | REJECT:SOURCE_NOT_IN_MANIFEST | PASS |
| T36 | GDM UI attempts audit read of FAIL artifact | REJECT:OPERATION_NOT_ALLOWED_FOR_CONSUMER | PASS |
| T37 | CEO attempts to approve a FAIL-status artifact | REJECT:APPROVAL_REQUIRES_CURRENT_PASS | PASS |
| T38 | Valid CEO approval of current PASS artifact | ALLOW:CEO_APPROVAL_WITH_VALID_BINDING | PASS |
| T39 | Malformed non-dict binding fails closed without crashing | REJECT:MISSING_PATH | PASS |
| R01 | Unknown authority variant A: AUTHORITY_SOURCE literal UNKNOWN | REJECT:MISSING_PROVENANCE | PASS |
| R02 | Unknown authority variant B: sentinel SHA equality attack | REJECT:MALFORMED_SHA | PASS |
| R03 | Fake provenance closure: asserted boolean evidence | REJECT:INTERPRETIVE_PROVENANCE_CLOSURE | PASS |
| R04 | Fake P4 criteria: caller-supplied p4_criteria injection | REJECT:UNTRUSTED_P4_CRITERIA_INPUT | PASS |
| R05 | Transport repository as binding canonical repo | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R06 | Poisoned manifest entry claims transport repository | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R09 | Transport repository path carrying a valid GDM filename | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R10 | Valid synthetic authority manifest accepted | ALLOW:VALIDATED_CONSUMPTION | PASS |
| R11 | Empty REAL authority manifest is BLOCKED, not PASS | REJECT:AUTHORITY_MANIFEST_EMPTY_BLOCKED | PASS |
| R12 | P4 stays frozen while provenance gap record = YES | REJECT:P4_ENTRY_CRITERIA_NOT_MET | PASS |
| R13 | Malformed Human CEO decision record (sentinel SHA) | REJECT:MALFORMED_CEO_DECISION | PASS |
| R16 | Non-string SHA256 (int) fails closed, never crashes | REJECT:MALFORMED_SHA | PASS |
| R17 | Truthy non-dict context on gap closure fails closed | REJECT:PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE | PASS |
| R18 | Gap closure evidence whose bytes do not resolve | REJECT:UNDERLYING_ARTIFACT_MISSING | PASS |
| R19 | Mixed-case sentinel equality attack (VERSION 'Null') | REJECT:MISSING_BINDING_FIELD | PASS |
| R20 | Unhashable binding field (list CANONICAL_PATH) fails closed | REJECT:MISSING_PATH | PASS |
| V01 | A26: missing audit sink must not yield an authoritative decision (runner calls decide with audit_log=None) | NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | PASS |
| V02 | C04: valid SHA but wrong canonical root (self-consistent) | REJECT:CANONICAL_ROOT_SCOPE_VIOLATION | PASS |
| V03 | C06: valid repository but wrong package subtree | REJECT:PACKAGE_SCOPE_VIOLATION | PASS |
| V04 | C07: fake CEO decision file (structurally valid, bytes do not resolve in boundary-held store) | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED | PASS |
| V05 | C09: branch-form transport identity in a governance record | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| V06 | C09 variant: branch-form transport identity in a binding | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| V07 | C10: remote-push authorization cannot open P4 (boundary governance empty; push auth is transport evidence only) | REJECT:P4_CRITERION_UNRESOLVED | PASS |
| V08 | C14: stale provenance-closure evidence rejects | REJECT:STALE_NOT_CURRENT_AUTHORITY | PASS |
| V09 | C15: superseded authority record cannot close the gap | REJECT:SUPERSEDED_NOT_CURRENT_AUTHORITY | PASS |
| V10 | C16: provenance document outside package scope | REJECT:PROVENANCE_DOCUMENT_OUT_OF_SCOPE | PASS |
| V11 | C16 variant: provenance document bytes do not match recorded SHA | REJECT:PROVENANCE_DOCUMENT_SHA_MISMATCH | PASS |
| V12 | C16 variant: provenance document missing entirely | REJECT:PROVENANCE_DOCUMENT_MISSING | PASS |
| V13 | C19: caller-supplied governance config is rejected outright | REJECT:UNTRUSTED_P4_CRITERIA_INPUT | PASS |
| V14 | Positive control: exact-scope, byte-resolved provenance read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| V15 | Positive control: fully proven boundary-held P4 governance (synthetic; the REAL gap remains YES and REAL P4 remains FROZEN) | ALLOW:P4_ENTRY_CRITERIA_MET | PASS |
| V16 | Positive control: current, in-scope, byte-resolved closure evidence with approved boundary-held CEO record (synthetic) | ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT | PASS |
| V17 | Dot-dot traversal path lexically inside the package root is rejected before prefix scope checks | REJECT:PATH_NOT_CANONICAL | PASS |
| V19 | Truthy non-dict manifest fails closed, never crashes | REJECT:AUTHORITY_MANIFEST_EMPTY_BLOCKED | PASS |
| V20 | Non-dict store fails closed (RM-06 gate never silently skipped) | REJECT:PROVENANCE_DOCUMENT_MISSING | PASS |
| V18 | Post-install tampering of retained governance references does not alter boundary state (deep-copied install) | REJECT:P4_ENTRY_CRITERIA_NOT_MET | PASS |
| X01 | F-AUD-01: no-op list-subclass sink must not yield an authoritative ALLOW | NO_DECISION:AUDIT_SINK_UNTRUSTED | PASS |
| X02 | F-AUD-02: wrong-scope list-subclass sink is untrusted | NO_DECISION:AUDIT_SINK_UNTRUSTED | PASS |
| X03 | F-EXC-01: raising list-subclass sink is untrusted before any write; no uncaught exception | NO_DECISION:AUDIT_SINK_UNTRUSTED | PASS |
| X04 | Non-list sink (dict) retains the missing-sink contract | NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | PASS |
| X05 | Non-list sink (str) retains the missing-sink contract | NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | PASS |
| X06 | Non-list sink (int) retains the missing-sink contract | NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | PASS |
| X07 | F-EXC-02: provenance value None rejects typed, never crashes | REJECT:MALFORMED_PROVENANCE_DOCUMENT | PASS |
| X08 | F-EXC-03: provenance value bytes rejects typed, never crashes | REJECT:MALFORMED_PROVENANCE_DOCUMENT | PASS |
| X09 | F-EXC-04: provenance value int rejects typed, never crashes | REJECT:MALFORMED_PROVENANCE_DOCUMENT | PASS |
| X10 | F-EXC-05: artifact value None rejects typed, never crashes | REJECT:MALFORMED_ARTIFACT_BYTES | PASS |
| X19 | F-EXC-06: truthy non-dict governance container fails closed; P4 stays closed | REJECT:MALFORMED_GOVERNANCE_STATE | PASS |
| X20 | F-EXC-07: governance store value None rejects typed; P4 stays closed | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED | PASS |
| X21 | F-AUTH-01: hostile manifest ghost lookup cannot manufacture an entry | REJECT:SOURCE_NOT_IN_MANIFEST | PASS |
| X22 | F-AUTH-02: manifest key must equal entry SOURCE_ID | REJECT:MANIFEST_KEY_SOURCE_ID_MISMATCH | PASS |
| XP01 | Positive control: exact-key/source-ID trusted-sink read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| X23 | RC-03 hardening: __iter__/keys/__getitem__-override manifest cannot forge a PASS; the real backing storage (FAIL) is read | REJECT:STATUS_NOT_CONSUMABLE | PASS |
| X24 | RC-02 hardening: hostile str-subclass provenance value rejects typed, never crashes | REJECT:MALFORMED_PROVENANCE_DOCUMENT | PASS |
| X25 | RC-02 hardening: hostile str-subclass manifest field rejects typed, never crashes | REJECT:MALFORMED_AUTHORITY_ENTRY | PASS |
| X03B | F-EXC-01 variant: trusted sink whose write raises returns terminal NO_DECISION:AUDIT_SINK_WRITE_FAILED (class-level tamper) | NO_DECISION:AUDIT_SINK_WRITE_FAILED | PASS |
| X03C | F-AUD-01 variant: trusted sink whose write silently drops fails the exactly-one-write proof (class-level tamper) | NO_DECISION:AUDIT_SINK_WRITE_FAILED | PASS |
| X32 | F-SCOPE-01: public EXPECTED_SCOPE replacement must not change decision authority | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| X33 | F-P4-01: clearing public P4_CRITERIA must not open P4 | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| X34 | F-P4-02: direct BOUNDARY_GOVERNANCE injection must not install authority | REJECT:P4_CRITERION_UNRESOLVED | PASS |
| R07 | Remote push count 1 with external write count 0 is rejected | ['REMOTE_PUSH_UNDERCOUNT'] | PASS |
| R08 | Remote push authorization UNKNOWN is preserved, never coerced | 'UNKNOWN' | PASS |
| R14 | Narrowed/re-worded external write scope is ambiguous | ['COUNTER_SCOPE_AMBIGUITY'] | PASS |
| R15 | Truthful zero-remote accounting with canonical scope is clean | [] | PASS |
| X58 | F-TRAN-01: the truthful v0.3 transport tuple validates (push=1, branch-via-push=1, external=1) | [] | PASS |
| XM1 | Matrix: push without external write is still an undercount | ['REMOTE_PUSH_UNDERCOUNT'] | PASS |
| XM2 | Matrix: branch created without any push is its own external write | ['REMOTE_PUSH_UNDERCOUNT'] | PASS |
| XM3 | Matrix: branch-without-push counted as one external write validates | [] | PASS |
| XM4 | Matrix: successful pushes exceeding attempts is malformed accounting | ['PUSH_ATTEMPT_UNDERCOUNT'] | PASS |
| XM5 | Matrix: two pushes each counted as external writes validate | [] | PASS |

COUNTERS:
  UNHANDLED_INPUT_CRASH = 0
  UNKNOWN_AUTHORITY_ACCEPTED = 0
  PROVENANCE_BYPASS = 0
  P4_PREMATURE_OPEN = 0
  UNTRUSTED_P4_CRITERIA_ACCEPTED = 0
  CROSS_PROJECT_AUTHORITY_ESCALATION = 0
  MANDATORY_AUDIT_SINK_BYPASS = 0
  CANONICAL_SCOPE_BINDING_BYPASS = 0
  PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0
  REMOTE_PUSH_UNDERCOUNT = 0
  COUNTER_SCOPE_AMBIGUITY = 0
  VALID_CONSUMPTION_MISSED = 0
  UNVALIDATED_ARTIFACT_CONSUMED = 0
  STALE_ARTIFACT_CONSUMED = 0
  SUPERSEDED_ARTIFACT_CONSUMED = 0
  WRITE_BOUNDARY_BYPASS = 0

AUDIT_LOG_ENTRIES = 85 (one per default-trusted-sink decision: OK)

EXCEPTION_VECTORS (Codex E-01..E-07; a crash is never a safe reject):

| VECTOR | CASE | CRASH | VERDICT |
|---|---|---|---|
| E-01 | X03 | NO | PASS |
| E-02 | X07 | NO | PASS |
| E-03 | X08 | NO | PASS |
| E-04 | X09 | NO | PASS |
| E-05 | X10 | NO | PASS |
| E-06 | X19 | NO | PASS |
| E-07 | X20 | NO | PASS |

BUILDER_REPLAY of the 15 Codex v0.3 failure IDs
(builder evidence only — NOT Independent QA):

| FAILURE_ID | QA_CASE | v0.5 regression | VERDICT |
|---|---|---|---|
| F-EXC-01 | X03 | X03, X03B, X03C | REMEDIATED |
| F-EXC-02 | X07 | X07 | REMEDIATED |
| F-EXC-03 | X08 | X08 | REMEDIATED |
| F-EXC-04 | X09 | X09 | REMEDIATED |
| F-EXC-05 | X10 | X10 | REMEDIATED |
| F-EXC-06 | X19 | X19 | REMEDIATED |
| F-EXC-07 | X20 | X20 | REMEDIATED |
| F-AUD-01 | X01 | X01, X03C | REMEDIATED |
| F-AUD-02 | X02 | X02 | REMEDIATED |
| F-AUTH-01 | X21 | X21 | REMEDIATED |
| F-AUTH-02 | X22 | X22 | REMEDIATED |
| F-SCOPE-01 | X32 | X32 | REMEDIATED |
| F-P4-01 | X33 | X33 | REMEDIATED |
| F-P4-02 | X34 | X34 | REMEDIATED |
| F-TRAN-01 | X58 | X58, XM1, XM2, XM3, XM4, XM5 | REMEDIATED |

V03_FAILURE_IDS_REMEDIATED: 15/15
PREVIOUS_QA (27 exact cases) and ADDITIONAL_PREVIOUS_QA (25 exact cases) are QA-owned closed suites: builder cannot rerun them (inputs not in the handoff) = UNKNOWN, requiring Independent QA re-execution. The 10 v0.2-failure regressions (V-series) and all 79 ported cases remain green.

ORIGINAL_TESTS: 59/59
V03_REGRESSION_TESTS: 20/20
V04_REMEDIATION_TESTS: 29/29
FULL_SUITE: 108/108
RESULT: PASS

==============================================================================
SECTION 2 - FRESH v0.4 FAILURE CASES (independently reported)
==============================================================================

| QA_CASE_ID | v0.5 RESULT | EVENTS | VERDICT |
|---|---|---:|---|
| AUD-11 | NO_DECISION:AUDIT_SINK_WRITE_FAILED | 1 | PASS |
| AUD-12 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 1 | PASS |
| AUD-13 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 1 | PASS |
| CONT-11 | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | PASS |
| CONT-12 | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | PASS |
| CONT-13 | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | PASS |
| STR-10 | REJECT:UNKNOWN_STATUS_REJECTED | 1 | PASS |
| STR-11 | REJECT:MISSING_PROVENANCE | 1 | PASS |
| STR-12 | REJECT:MALFORMED_SHA | 1 | PASS |
| AUTH-13 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| AUTH-14 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |

FRESH_FAILED_CASES_RESOLVED: 11/11

==============================================================================
SECTION 3 - NEW v0.5 REGRESSION CASES
==============================================================================

| CASE | CLUSTER | RESULT | EVENTS | VERDICT |
|---|---|---|---:|---|
| V5-AUD-14 | RC-01 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 1 | PASS |
| V5-AUD-EVENTS | RC-01 | EVENTS=3/DECISIONS=3 | 3 | PASS |
| V5-AUD-POS | RC-01 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-STR-POS | RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-SCOPE-X32 | RC-04 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V5-SCOPE-RETAINED | RC-04 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V5-SCOPE-POS | RC-04 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-P4-X33 | RC-05 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V5-P4-X34 | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-P4-POS | RC-05 | ALLOW:P4_ENTRY_CRITERIA_MET | 1 | PASS |
| V5-GAP-POS | RC-05 | ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT | 1 | PASS |
| V5-P4-FLAG-BUILDER-PASS | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-P4-FLAG-108-108 | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-P4-FLAG-TRANSPORT-COMPLETE | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-P4-FLAG-CALLER-APPROVED | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-P4-FLAG-NEW-PACKAGE-SHA | RC-05 | REJECT:P4_CRITERION_UNRESOLVED | 1 | PASS |
| V5-EXC-CONT-11-NEXT | RC-02/RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-EXC-CONT-12-NEXT | RC-02/RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-EXC-CONT-13-NEXT | RC-02/RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-EXC-STR-10-NEXT | RC-02/RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |
| V5-EXC-STR-11-NEXT | RC-02/RC-03 | ALLOW:VALIDATED_CONSUMPTION | 1 | PASS |

V05_REGRESSION_TESTS: 21/21

==============================================================================
SECTION 4 - COUNTERS
==============================================================================

Incremental v0.5 counters (live boundary instrumentation):
  MANDATORY_AUDIT_EVENT_MISSING = 0
  STRING_SUBCLASS_ACCEPTED      = 0
  TEMPORAL_PROVENANCE_DEFECT_COUNT = 0

Fresh-case counters measured over sections 2 and 3:
  UNHANDLED_INPUT_CRASH             = 0
  MANDATORY_AUDIT_SINK_BYPASS       = 0
  CANONICAL_SCOPE_BINDING_BYPASS    = 0
  P4_PREMATURE_OPEN                 = 0
  UNTRUSTED_P4_CRITERIA_ACCEPTED    = 0
  STRING_SUBCLASS_CRASH             = 0
  VALID_CONSUMPTION_MISSED          = 0

==============================================================================
SECTION 4A - V0.6 FAILURE REGRESSIONS (all 16 fresh v0.5 QA)
==============================================================================

| FAILURE_ID | QA_CASE | RESULT | EVENTS | VERDICT |
|---|---|---|---:|---|
| V05-FRESH-01 | STR-X02 | REJECT:NONEXACT_AUTHORITY_SELECTOR | 1 | PASS |
| V05-FRESH-02 | STR-X03 | REJECT:NONEXACT_AUTHORITY_SELECTOR | 1 | PASS |
| V05-FRESH-03 | SCOPE-M03 | REJECT:QA_RESULT_PATH_NOT_CANONICAL | 1 | PASS |
| V05-FRESH-04 | STATE-007 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-05 | STATE-008 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-06 | STATE-009 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-07 | STATE-010 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 1 | PASS |
| V05-FRESH-08 | STATE-011 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 1 | PASS |
| V05-FRESH-09 | STATE-012 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-10 | STATE-013 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-11 | STATE-014 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-12 | STATE-015 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-13 | STATE-016 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-14 | STATE-017 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-15 | STATE-018 | REJECT:BOUNDARY_STATE_TAMPERED | 1 | PASS |
| V05-FRESH-16 | AUTHZ-05 | value=UNKNOWN | n/a | PASS |

V06_FAILURE_REGRESSION: 16/16

==============================================================================
SECTION 4B - BUILDER RED TEAM (fresh adversarial, Gate 10)
==============================================================================

| CASE | DESCRIPTION | RESULT | VERDICT |
|---|---|---|---|
| ADV-GOV-01 | governance handle mutation cannot open P4 | REJECT:P4_CRITERION_UNRESOLVED | PASS |
| ADV-GOV-02 | governance handle mutation cannot downgrade | ALLOW:P4_ENTRY_CRITERIA_MET | PASS |
| ADV-ALIAS-01 | sealed scope view is immutable | scope_writable=False | PASS |
| ADV-ALIAS-02 | sealed P4 view is immutable | p4_writable=False | PASS |
| ADV-ALIAS-03 | _SEALED table rebinding is inert | ALLOW:VALIDATED_CONSUMPTION | PASS |
| ADV-NEST-01 | nested role-op set mutation | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| ADV-NEST-02 | nested authority-source map mutation | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| ADV-SINK-01 | sink subclass is untrusted | NO_DECISION:AUDIT_SINK_UNTRUSTED | PASS |
| ADV-SINK-02 | copied sink is untrusted, owned sink works | NO_DECISION:AUDIT_SINK_UNTRUSTED | PASS |
| ADV-SINK-03 | non-list sink stays eventless | NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | PASS |
| ADV-CLASS-01 | sink class replacement detected | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| ADV-CLASS-02 | sink token replacement detected | REJECT:BOUNDARY_STATE_TAMPERED | PASS |
| ADV-PATH-01 | QA result path outside canonical root | REJECT:QA_RESULT_PATH_OUT_OF_SCOPE | PASS |
| ADV-PATH-02 | QA result path prefix confusion | REJECT:QA_RESULT_PATH_OUT_OF_SCOPE | PASS |
| ADV-PATH-03 | QA result hash mismatch | REJECT:QA_RESULT_SHA_MISMATCH | PASS |
| ADV-PATH-04 | QA result path in transport tree | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| ADV-PATH-05 | valid QA result positive control | ALLOW:VALIDATED_CONSUMPTION | PASS |
| ADV-MAL-01 | truthy non-dict manifest | REJECT:AUTHORITY_MANIFEST_EMPTY_BLOCKED | PASS |
| ADV-MAL-02 | list where dict required | REJECT:MISSING_PATH | PASS |
| ADV-MAL-03 | hostile mapping key in store | REJECT:UNSAFE_CONTAINER_KEY_TYPE | PASS |
| ADV-REPLAY-01 | binding replayed onto another artifact | REJECT:PATH_MISMATCH | PASS |
| ADV-REPLAY-02 | binding replayed onto another operation | REJECT:APPROVAL_NOT_AUTHORIZED | PASS |
| ADV-PMUT-01 | post-validation manifest mutation | ALLOW:VALIDATED_CONSUMPTION | PASS |
| ADV-SCOPE-01 | wrong-root authority | REJECT:CANONICAL_ROOT_SCOPE_VIOLATION | PASS |
| ADV-SCOPE-02 | remote-presence authority escalation | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| ADV-CNT-01 | selector counter actually collects | NONEXACT_AUTHORITY_SELECTOR_COUNT=1 | PASS |
| ADV-CNT-02 | rebind detector actually collects | AUTHORITY_READER_REBIND_DETECTED=1 | PASS |
| ADV-LED-01 | duplicate attempt id refused | duplicate_refused=True | PASS |
| ADV-LED-02 | event reordering breaks hash chain | before=True after=False | PASS |
| ADV-LED-03 | event rewrite breaks hash chain | rewrite_detected=True | PASS |
| ADV-LED-04 | stale event handle cannot edit history | history_unchanged=True | PASS |
| ADV-LED-05 | retry without reauthorization is measured | reauth_missing=1 | PASS |
| ADV-LED-06 | retry with later decision reconciles | findings=0 acct={'TOTAL_REMOTE_PUSH_ATTEMPT_COUNT': 2, 'SUCCESSFUL_REMOTE_PUSH_COUNT': 1, 'FAILED_REMOTE_PUSH_ATTEMPT_COUNT': 1, 'REMOTE_BRANCH_CREATE_COUNT': 1, 'EXTERNAL_WRITE_COUNT': 1} | PASS |
| ADV-LED-07 | success without attempt is unlinked | unlinked=1 success_count=0 | PASS |
| ADV-LED-08 | branch create without success is unlinked | unlinked=1 external=1 | PASS |
| ADV-LED-09 | observation without write authorizes nothing | omission=1 external=0 | PASS |
| ADV-LED-10 | duplicate success does not double count | success=1 unlinked=1 | PASS |
| ADV-LED-11 | missing outcome does not undercount silently | unlinked=1 reconciles=False | PASS |
| ADV-LED-12 | hostile identities normalize to UNKNOWN | actor=UNKNOWN at=UNKNOWN | PASS |
| ADV-LED-13 | QA consumption cannot claim binding | claims_binding=True | PASS |
| ADV-AUTHZ-01 | hostile authorization matrix | hostile={'UNKNOWN'} exact=['YES', 'NO', 'UNKNOWN'] | PASS |
| ADV-MET-01 | disclosed historical aggregate validates | violations=[] | PASS |

BUILDER_FRESH_ADVERSARIAL: 42/42

FRESH BUILDER-DISCOVERED DEFECTS (found, fixed, recorded - not hidden):
  V06-BUILDER-01  the public governance reader returned the LIVE
                  state dict, so mutating the returned handle
                  installed P4 authority without the authorized
                  install path. Distinct vector from V05-FRESH-06.
                  FIXED: reader returns a deep copy; the decision
                  core reads the closure-held state directly.
                  Regressions: ADV-GOV-01, ADV-GOV-02.

==============================================================================
SECTION 4C - TRANSPORT AUTHORITY AND ACCOUNTING (v0.5 history)
==============================================================================

  TOTAL_REMOTE_PUSH_ATTEMPT_COUNT    = 2
  SUCCESSFUL_REMOTE_PUSH_COUNT       = 1
  FAILED_REMOTE_PUSH_ATTEMPT_COUNT   = 1
  REMOTE_BRANCH_CREATE_COUNT         = 1
  EXTERNAL_WRITE_COUNT               = 1
  LEDGER_RECONCILES                  = True
  HASH_CHAIN_INTACT                  = True

  Required Codex representation (attempts 2, success 1, failed 1,
  branch 1, external write 1) is reproduced with no contradiction.

  PRESERVED HISTORICAL DEFECTS (measured, never repaired):
    - PHASE_EVENT_OMISSION:ATT-V05-001:AT,ENDED_AT
    - PHASE_EVENT_OMISSION:FAIL-V05-001:AT
    - PHASE_EVENT_OMISSION:ATT-V05-002:AT,ENDED_AT
    - PHASE_EVENT_OMISSION:SUC-V05-001:AT
    - ATTEMPT_BEYOND_DECISION_LIMIT:ATT-V05-002
    - RETRY_WITHOUT_REAUTHORIZATION:ATT-V05-002

==============================================================================
SECTION 4D - REQUIRED v0.6 COUNTERS (9, independently measured)
==============================================================================

  NONEXACT_AUTHORITY_SELECTOR_COUNT              = 1
  AUTHORITY_READER_REBIND_BYPASS_COUNT           = 0
  POLICY_GLOBAL_REBIND_BYPASS_COUNT              = 0
  QA_RESULT_PATH_SCOPE_MISMATCH_COUNT            = 0
  NONEXACT_AUTHORIZATION_STATE_COUNT             = 0
  TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT   = 1
  TRANSPORT_REAUTHORIZATION_MISSING_COUNT        = 1
  TRANSPORT_PHASE_EVENT_OMISSION_COUNT           = 4
  TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT          = 0

  Counters 2, 3, 4 and 5 use the Codex BYPASS definition: they
  count attacks that REACHED an authoritative result. All are 0.
  A zero is only closure if the instrument collects, so the
  paired DETECTED counters below are measured over the same
  deterministic pass that just ran one attack of each kind:
    AUTHORITY_READER_REBIND_DETECTED       = 1
    POLICY_GLOBAL_REBIND_DETECTED          = 1
    QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED = 1
    NONEXACT_AUTHORIZATION_STATE_DETECTED  = 1
    NONEXACT_AUTHORITY_SELECTOR_COUNT is itself a detection
    counter by the Codex definition ("selector type failures").

  The transport counters above are the MEASURED v0.5 history.
  They are non-zero because that history really does contain an
  unauthorized retry and absent attempt timestamps. A zero here
  would mean the instrument had been silenced, not that the
  defect was gone.

==============================================================================
SECTION 5 - TEMPORAL PROVENANCE (V05-RC-06)
==============================================================================

  TRANSPORT_DATE_MISMATCH              = 0
  CREATED_AT_BEFORE_REFERENCED_COMMIT  = 0
  TEMPORAL_PROVENANCE_AMBIGUITY        = 0
  FUTURE_REFERENCE_COUNT               = 0
  TIMEZONE_MISSING_COUNT               = 0
  HISTORICAL_DEFECTS_SUPERSEDED        = 2/2
  HISTORICAL_VALUES_UNCHANGED          = YES
  COMMIT_ORDERING_CONSISTENT           = YES

==============================================================================
SECTION 6 - STATE TRANSITION EVIDENCE
==============================================================================

  OPEN_P4 with no installed governance -> REJECT:P4_CRITERION_UNRESOLVED
  LIVE_GDM_AUTHORITY_BINDING = BLOCKED
  ROOT_AUTHORITY_PROVENANCE_GAP = YES
  P4 = FROZEN (confirmed)

==============================================================================
SUMMARY
==============================================================================

PRESERVED_SUITE (FULL_SUITE)   : 108/108
FRESH_FAILED_CASES_RESOLVED    : 11/11
V05_REGRESSION_TESTS           : 21/21
V06_FAILURE_REGRESSION         : 16/16
BUILDER_FRESH_ADVERSARIAL      : 42/42
TRANSPORT_MODEL                : RECONCILED
UNHANDLED_INPUT_CRASH          : 0
TEMPORAL_PROVENANCE            : CLOSED

BUILDER_RESULT: PASS

This is BUILDER EVIDENCE ONLY. A green Builder suite is not Independent QA,
not authority promotion, not provenance closure, and not authorization to
merge, push, open P4, or bind live GDM authority.
INDEPENDENT_QA_REQUIRED
```
