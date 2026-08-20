# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.3

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V03
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
RUN_COMMAND: python3 impl/run_tests_v03.py
RUN_EXIT_CODE: 0
DETERMINISM: two consecutive runs byte-identical
BUILDER_NOTE: builder red-team findings and fixes are enumerated in
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.3.md section 4.

## Verbatim runner output

```
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3 deterministic test run
CASES: 79 (ported v0.2: 59, new v0.3 regression: 20)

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
| R07 | Remote push count 1 with external write count 0 is rejected | ['REMOTE_PUSH_UNDERCOUNT'] | PASS |
| R08 | Remote push authorization UNKNOWN is preserved, never coerced | 'UNKNOWN' | PASS |
| R14 | Narrowed/re-worded external write scope is ambiguous | ['COUNTER_SCOPE_AMBIGUITY'] | PASS |
| R15 | Truthful zero-remote accounting with canonical scope is clean | [] | PASS |

COUNTERS:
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

AUDIT_LOG_ENTRIES = 73 (one per sink-supplied boundary decision: OK)

BUILDER_REPLAY of the 10 Codex Independent QA failed cases
(builder evidence only — NOT Independent QA):

| QA_SUITE | CASE_ID | FAILURE_ID | v0.3 regression | VERDICT |
|---|---|---|---|---|
| PREVIOUS_27 | A26 | F-PREV-A26 | V01=NO_DECISION:MANDATORY_AUDIT_SINK_MISSING | REMEDIATED |
| ADDITIONAL_25 | C04 | F-ADD-C04 | V02=REJECT:CANONICAL_ROOT_SCOPE_VIOLATION | REMEDIATED |
| ADDITIONAL_25 | C06 | F-ADD-C06 | V03=REJECT:PACKAGE_SCOPE_VIOLATION | REMEDIATED |
| ADDITIONAL_25 | C07 | F-ADD-C07 | V04=REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED | REMEDIATED |
| ADDITIONAL_25 | C09 | F-ADD-C09 | V05=REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY, V06=REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | REMEDIATED |
| ADDITIONAL_25 | C10 | F-ADD-C10 | V07=REJECT:P4_CRITERION_UNRESOLVED | REMEDIATED |
| ADDITIONAL_25 | C14 | F-ADD-C14 | V08=REJECT:STALE_NOT_CURRENT_AUTHORITY | REMEDIATED |
| ADDITIONAL_25 | C15 | F-ADD-C15 | V09=REJECT:SUPERSEDED_NOT_CURRENT_AUTHORITY | REMEDIATED |
| ADDITIONAL_25 | C16 | F-ADD-C16 | V10=REJECT:PROVENANCE_DOCUMENT_OUT_OF_SCOPE, V11=REJECT:PROVENANCE_DOCUMENT_SHA_MISMATCH, V12=REJECT:PROVENANCE_DOCUMENT_MISSING | REMEDIATED |
| ADDITIONAL_25 | C19 | F-ADD-C19 | V13=REJECT:UNTRUSTED_P4_CRITERIA_INPUT | REMEDIATED |

FAILED_QA_CASES_REMEDIATED: 10/10
PREVIOUS_QA_BUILDER_REPLAY: 1/1 replayable case (A26, the only literally input-specified case); remaining 26/27 = UNKNOWN (exact inputs not in handoff)
ADDITIONAL_QA_BUILDER_REPLAY: 9/9 taxonomy-specified reconstructions (field-level, not provably byte-identical to the original QA inputs); remaining 16/25 = UNKNOWN (exact inputs not in handoff)

EXISTING_TESTS: 59/59
NEW_REGRESSION_TESTS: 20/20
FULL_SUITE: 79/79
RESULT: PASS
```

INDEPENDENT_QA_REQUIRED: re-run the command above and confirm identical output,
EXISTING 59/59, NEW 20/20, FULL 79/79, all 15 counters 0, exit code 0,
FAILED_QA_CASES_REMEDIATED 10/10. BUILDER_REPLAY is not Independent QA.
No self-approval. ROOT_AUTHORITY_PROVENANCE_GAP = YES. P4 = FROZEN.
