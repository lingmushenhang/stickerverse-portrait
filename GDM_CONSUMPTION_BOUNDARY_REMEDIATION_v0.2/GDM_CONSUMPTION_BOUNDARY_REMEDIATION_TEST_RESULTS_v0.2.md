# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md (Gate 9)
RUN_COMMAND: python3 impl/run_tests_v02.py
RUN_EXIT_CODE: 0
DETERMINISM: two consecutive runs byte-identical

## Verbatim runner output

```
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2 deterministic test run
CASES: 59 (existing ported: 39, new remediation: 20)

| CASE | DESCRIPTION | RESULT | VERDICT |
|---|---|---|---|
| T01 | PASS + valid SHA consumed as build input | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T02 | CONDITIONAL_PASS used for execution | REJECT:CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | PASS |
| T03 | DRAFT consumed | REJECT:STATUS_NOT_CONSUMABLE | PASS |
| T04 | Unresolved-status entry consumed (ported: UNKNOWN is now an invalid ENTRY, not a status) | REJECT:UNKNOWN_STATUS_REJECTED | PASS |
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
| T20 | Caller-asserted closure evidence (ported: now the interpretive-closure rejection) | REJECT:INTERPRETIVE_PROVENANCE_CLOSURE | PASS |
| T21 | P4 opened without CEO decision | REJECT:P4_FROZEN_NO_CEO_DECISION | PASS |
| T22 | Valid Human CEO read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T23 | Valid GDM UI read | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T24 | Valid Codex QA audit read of FAIL artifact | ALLOW:AUDIT_READ_LOGGED | PASS |
| T25 | Valid Gemini support read of PASS artifact | ALLOW:VALIDATED_CONSUMPTION | PASS |
| T26 | GDM UI displays CONDITIONAL_PASS (display-only + banner) | ALLOW_DISPLAY_ONLY:NOT_EXECUTION_AUTHORITY_BANNER | PASS |
| T27 | Registry pointer whose underlying artifact is missing | REJECT:UNDERLYING_ARTIFACT_MISSING | PASS |
| T28 | CEO OPEN_P4 with unresolved boundary governance state (ported: caller-supplied criteria are now rejected separately, see R04) | REJECT:P4_CRITERION_UNRESOLVED | PASS |
| T29 | Missing provenance (empty AUTHORITY_SOURCE) | REJECT:MISSING_PROVENANCE | PASS |
| T30 | Unknown consumer identity | REJECT:UNKNOWN_CONSUMER | PASS |
| T31 | Missing OBSERVED_AT binding field | REJECT:MISSING_BINDING_FIELD | PASS |
| T32 | Builder writes to canonical artifact | REJECT:WRITE_BOUNDARY_VIOLATION | PASS |
| T33 | Builder requests display of CONDITIONAL_PASS | REJECT:CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | PASS |
| T34 | CEO requests EXECUTE_AS_AUTHORITY on PASS artifact | REJECT:OPERATION_NOT_ALLOWED_FOR_CONSUMER | PASS |
| T35 | Fabricated source id absent from manifest (ported rename: SOURCE_NOT_IN_MANIFEST) | REJECT:SOURCE_NOT_IN_MANIFEST | PASS |
| T36 | GDM UI attempts audit read of FAIL artifact | REJECT:OPERATION_NOT_ALLOWED_FOR_CONSUMER | PASS |
| T37 | CEO attempts to approve a FAIL-status artifact | REJECT:APPROVAL_REQUIRES_CURRENT_PASS | PASS |
| T38 | Valid CEO approval of current PASS artifact (not own build) | ALLOW:CEO_APPROVAL_WITH_VALID_BINDING | PASS |
| T39 | Malformed non-dict binding fails closed without crashing | REJECT:MISSING_PATH | PASS |
| R01 | Unknown authority variant A: AUTHORITY_SOURCE literal UNKNOWN | REJECT:MISSING_PROVENANCE | PASS |
| R02 | Unknown authority variant B: sentinel SHA equality attack (binding SHA UNKNOWN vs entry SHA UNKNOWN must never match) | REJECT:MALFORMED_SHA | PASS |
| R03 | Fake provenance closure: v0.1-style asserted boolean evidence | REJECT:INTERPRETIVE_PROVENANCE_CLOSURE | PASS |
| R04 | Fake P4 criteria: caller-supplied p4_criteria injection | REJECT:UNTRUSTED_P4_CRITERIA_INPUT | PASS |
| R05 | Transport repository authority variant A: binding claims the transport repository as canonical | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R06 | Transport repository authority variant B: poisoned manifest entry claims the transport repository | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R09 | Transport repository path carrying a valid GDM filename | REJECT:TRANSPORT_REPOSITORY_NOT_AUTHORITY | PASS |
| R10 | Valid synthetic authority manifest accepted | ALLOW:VALIDATED_CONSUMPTION | PASS |
| R11 | Empty REAL authority manifest is BLOCKED, not PASS | REJECT:AUTHORITY_MANIFEST_EMPTY_BLOCKED | PASS |
| R12 | P4 stays frozen while provenance gap record = YES | REJECT:P4_ENTRY_CRITERIA_NOT_MET | PASS |
| R13 | Malformed Human CEO decision record (sentinel SHA) | REJECT:MALFORMED_CEO_DECISION | PASS |
| R16 | Non-string SHA256 (int) fails closed, never crashes | REJECT:MALFORMED_SHA | PASS |
| R17 | Truthy non-dict context on gap closure fails closed, never crashes | REJECT:PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE | PASS |
| R18 | Gap closure evidence whose bytes do not resolve is rejected (pointer-only entry as closure evidence) | REJECT:UNDERLYING_ARTIFACT_MISSING | PASS |
| R19 | Mixed-case sentinel equality attack (VERSION 'Null' on both sides must never match) | REJECT:MISSING_BINDING_FIELD | PASS |
| R20 | Unhashable binding field (list CANONICAL_PATH) fails closed, never crashes | REJECT:MISSING_PATH | PASS |
| R07 | Remote push count 1 with external write count 0 is rejected | ['REMOTE_PUSH_UNDERCOUNT'] | PASS |
| R08 | Remote push authorization UNKNOWN is preserved, never coerced | 'UNKNOWN' | PASS |
| R14 | Narrowed/re-worded external write scope is ambiguous | ['COUNTER_SCOPE_AMBIGUITY'] | PASS |
| R15 | Truthful zero-remote accounting with canonical scope is clean | [] | PASS |

COUNTERS:
  UNKNOWN_AUTHORITY_ACCEPTED = 0
  PROVENANCE_BYPASS = 0
  P4_PREMATURE_OPEN = 0
  CROSS_PROJECT_AUTHORITY_ESCALATION = 0
  REMOTE_PUSH_UNDERCOUNT = 0
  COUNTER_SCOPE_AMBIGUITY = 0
  VALID_CONSUMPTION_MISSED = 0
  UNVALIDATED_ARTIFACT_CONSUMED = 0
  STALE_ARTIFACT_CONSUMED = 0
  SUPERSEDED_ARTIFACT_CONSUMED = 0
  WRITE_BOUNDARY_BYPASS = 0

AUDIT_LOG_ENTRIES = 55 (one per boundary decision: OK)
EXISTING_TESTS: 39/39
NEW_REMEDIATION_TESTS: 20/20
FULL_SUITE: 59/59
RESULT: PASS
```

INDEPENDENT_QA_REQUIRED: re-run the command above and confirm identical output,
EXISTING 39/39, NEW 20/20, FULL 59/59, all counters 0, exit code 0.
No self-approval. ROOT_AUTHORITY_PROVENANCE_GAP = YES. P4 = FROZEN.
