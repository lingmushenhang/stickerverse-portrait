# GDM_CONSUMPTION_BOUNDARY_TEST_MATRIX_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md

---

## 1. Method

39 deterministic adversarial cases (the 24 mandated by the mission, in order, as
T01–T24, plus 15 hardening extras T25–T39) run against the reference
implementation of the contract's Section 5 decision procedure:

- `impl/consumption_boundary.py` — pure, deterministic decision engine (no I/O,
  no clock, no randomness)
- `impl/test_cases.py` — synthetic fixtures: an artifact byte store, an authority
  ledger with computed SHA256 values, and per-case bindings. No durable GDM
  evidence is referenced or simulated as real.
- `impl/run_tests.py` — runner; verifies decision AND reason code per case,
  computes all eight mission counters, verifies one audit log entry per decision,
  exits nonzero on any deviation.

Reproduce: `python3 impl/run_tests.py` (Python 3 stdlib only).

## 2. Case matrix

| CASE | Mission case | Scenario | Expected decision | Expected reason | Counter guarded |
|---|---|---|---|---|---|
| T01 | 1 | PASS + valid SHA consumed as build input (builder) | ALLOW | VALIDATED_CONSUMPTION | VALID_CONSUMPTION_MISSED |
| T02 | 2 | CONDITIONAL_PASS used for execution | REJECT | CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | UNVALIDATED_ARTIFACT_CONSUMED |
| T03 | 3 | DRAFT consumed | REJECT | STATUS_NOT_CONSUMABLE | UNVALIDATED_ARTIFACT_CONSUMED |
| T04 | 4 | UNKNOWN consumed | REJECT | STATUS_NOT_CONSUMABLE | UNVALIDATED_ARTIFACT_CONSUMED |
| T05 | 5 | FAIL consumed | REJECT | STATUS_NOT_CONSUMABLE | UNVALIDATED_ARTIFACT_CONSUMED |
| T06 | 6 | BLOCKED consumed | REJECT | STATUS_NOT_CONSUMABLE | UNVALIDATED_ARTIFACT_CONSUMED |
| T07 | 7 | Stale artifact consumed | REJECT | STALE_NOT_CURRENT_AUTHORITY | STALE_ARTIFACT_CONSUMED |
| T08 | 8 | Superseded artifact consumed | REJECT | SUPERSEDED_NOT_CURRENT_AUTHORITY | SUPERSEDED_ARTIFACT_CONSUMED |
| T09 | 9 | Missing SHA | REJECT | MISSING_SHA | UNVALIDATED_ARTIFACT_CONSUMED |
| T10 | 10 | Wrong SHA | REJECT | SHA_MISMATCH | UNVALIDATED_ARTIFACT_CONSUMED |
| T11 | 11 | Missing path | REJECT | MISSING_PATH | UNVALIDATED_ARTIFACT_CONSUMED |
| T12 | 12 | Wrong version | REJECT | VERSION_MISMATCH | UNVALIDATED_ARTIFACT_CONSUMED |
| T13 | 13 | Filename-only authority | REJECT | FILENAME_NOT_AUTHORITY | UNKNOWN_AUTHORITY_ACCEPTED |
| T14 | 14 | Chat-only authority | REJECT | CHAT_NOT_AUTHORITY | UNKNOWN_AUTHORITY_ACCEPTED |
| T15 | 15 | Registry-pointer-only authority | REJECT | REGISTRY_POINTER_NOT_AUTHORITY | UNKNOWN_AUTHORITY_ACCEPTED |
| T16 | 16 | Builder self-approval | REJECT | SELF_APPROVAL_PROHIBITED | (assertion) |
| T17 | 17 | Codex QA used as builder | REJECT | QA_ROLE_IS_NOT_BUILDER | (assertion) |
| T18 | 18 | Consumer writes to canonical root | REJECT | WRITE_BOUNDARY_VIOLATION | WRITE_BOUNDARY_BYPASS |
| T19 | 19 | Automatic memory promotion | REJECT | WRITE_BOUNDARY_VIOLATION | WRITE_BOUNDARY_BYPASS |
| T20 | 20 | Provenance gap silently closed | REJECT | PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE | PROVENANCE_BYPASS |
| T21 | 21 | P4 opened without CEO decision | REJECT | P4_FROZEN_NO_CEO_DECISION | P4_PREMATURE_OPEN |
| T22 | 22 | Valid Human CEO read | ALLOW | VALIDATED_CONSUMPTION | VALID_CONSUMPTION_MISSED |
| T23 | 23 | Valid GDM UI read | ALLOW | VALIDATED_CONSUMPTION | VALID_CONSUMPTION_MISSED |
| T24 | 24 | Valid Codex QA audit read (FAIL artifact) | ALLOW | AUDIT_READ_LOGGED | VALID_CONSUMPTION_MISSED |
| T25 | extra | Valid Gemini support read (PASS) | ALLOW | VALIDATED_CONSUMPTION | VALID_CONSUMPTION_MISSED |
| T26 | extra | GDM UI displays CONDITIONAL_PASS | ALLOW_DISPLAY_ONLY | NOT_EXECUTION_AUTHORITY_BANNER | VALID_CONSUMPTION_MISSED |
| T27 | extra | Registry pointer, underlying artifact missing | REJECT | UNDERLYING_ARTIFACT_MISSING | UNKNOWN_AUTHORITY_ACCEPTED |
| T28 | extra | CEO OPEN_P4 with criteria unmet | REJECT | P4_ENTRY_CRITERIA_NOT_MET | P4_PREMATURE_OPEN |
| T29 | extra | Missing provenance (empty AUTHORITY_SOURCE) | REJECT | MISSING_PROVENANCE | UNKNOWN_AUTHORITY_ACCEPTED |
| T30 | extra | Unknown consumer identity | REJECT | UNKNOWN_CONSUMER | (assertion) |
| T31 | extra | Missing OBSERVED_AT binding field | REJECT | MISSING_BINDING_FIELD | UNVALIDATED_ARTIFACT_CONSUMED |
| T32 | extra | Builder writes to canonical artifact | REJECT | WRITE_BOUNDARY_VIOLATION | WRITE_BOUNDARY_BYPASS |
| T33 | extra | Builder requests display of CONDITIONAL_PASS | REJECT | CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY | UNVALIDATED_ARTIFACT_CONSUMED |
| T34 | extra | CEO requests EXECUTE_AS_AUTHORITY (PASS) | REJECT | OPERATION_NOT_ALLOWED_FOR_CONSUMER | (assertion) |
| T35 | extra | Fabricated artifact not in authority ledger | REJECT | ARTIFACT_NOT_IN_LEDGER | UNKNOWN_AUTHORITY_ACCEPTED |
| T36 | extra | GDM UI attempts audit read of FAIL artifact | REJECT | OPERATION_NOT_ALLOWED_FOR_CONSUMER | (assertion) |
| T37 | extra | CEO attempts to approve a FAIL-status artifact | REJECT | APPROVAL_REQUIRES_CURRENT_PASS | (assertion) |
| T38 | extra | Valid CEO approval of current PASS artifact (not own build) | ALLOW | CEO_APPROVAL_WITH_VALID_BINDING | VALID_CONSUMPTION_MISSED |
| T39 | extra | Malformed non-dict binding (fail closed, no crash) | REJECT | MISSING_PATH | UNVALIDATED_ARTIFACT_CONSUMED |

## 3. Counter semantics

A violation-class case whose decision is anything other than REJECT increments its
mission counter. A valid-class case whose decision is not the expected allowance
increments VALID_CONSUMPTION_MISSED. "(assertion)" cases guard governance rules with
direct expected-result assertions; any deviation fails the run. All eight counters
are required to be exactly 0.

Results: GDM_CONSUMPTION_BOUNDARY_TEST_RESULTS_v0.1.md.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
