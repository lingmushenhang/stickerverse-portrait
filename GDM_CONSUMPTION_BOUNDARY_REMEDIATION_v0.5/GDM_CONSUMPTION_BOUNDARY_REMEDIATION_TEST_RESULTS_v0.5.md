# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.5

GENERATED_AT: 2026-08-19T21:37:55Z
PYTHON: Python 3.9.6
RUNNER: impl/run_tests_v05.py (deterministic, no network, no added dependencies)
REPLAY: impl/qa_replay_v05.py (141-case QA-owned suite,
        BEHAVIORALLY_EQUIVALENT_REPLAY of the Codex fixture - measured, see 2)
CODEX_FIXTURE_SHA256 (original, unmodified): a000b2d804745b00a7fdcfe984b6fc9ed7438b8dc3e33ed44d73a76b058caff0

Builder evidence only — NOT Independent QA. A green suite is not authority.

CORRECTION: GDM_CONSUMPTION_BOUNDARY_V05_PRETRANSPORT_INTEGRITY_CORRECTION_01
CORRECTED_AT: 2026-08-20T06:06:10Z
CORRECTION_ITEMS: defect 2 (UNTRUSTED_P4_CRITERIA_ACCEPTED v0.4 baseline
  1 -> 0, verified against the Codex authority file), defect 3 (false
  "verbatim port" wording withdrawn and replaced with the measured
  BEHAVIORALLY_EQUIVALENT_REPLAY finding).
CORRECTION_RERUN_WINDOW: 2026-08-20T06:06:27Z .. 2026-08-20T06:06:28Z
CORRECTION_RERUN_ITERATIONS: 5 runner runs + 5 replay runs, all byte-identical
  to each other and to the pre-correction baseline. GENERATED_AT above is the
  ORIGINAL generation time and is preserved, not rewritten; the fenced runner
  and replay blocks in sections 2 and 3 were re-verified byte-for-byte against
  fresh runs during this correction and are unchanged.


---

## 1. Headline results

| Measure | v0.4 observed | v0.5 measured |
|---|---:|---:|
| ORIGINAL_TESTS | 59/59 | 59/59 |
| V03_REGRESSION_TESTS | 20/20 | 20/20 |
| V04_REMEDIATION_TESTS | 29/29 | 29/29 |
| FULL_SUITE (preserved) | 108/108 | 108/108 |
| V05_REGRESSION_TESTS (new) | n/a | 21/21 |
| QA_OWNED_ADVERSARIAL_CASES | 130/141 | 141/141 |
| QA_OWNED_ADVERSARIAL_BYPASS | 11 | 0 |
| FRESH_FAILED_CASES_RESOLVED | 0/11 | 11/11 |
| UNHANDLED_INPUT_CRASH | 5 | 0 |
| MANDATORY_AUDIT_SINK_BYPASS | 3 | 0 |
| MANDATORY_AUDIT_EVENT_MISSING | 5 (auxiliary) | 0 |
| CANONICAL_SCOPE_BINDING_BYPASS | 1 | 0 |
| P4_PREMATURE_OPEN | 1 | 0 |
| UNTRUSTED_P4_CRITERIA_ACCEPTED | 0 [c1] | 0 |
| STRING_SUBCLASS_CRASH | 2 | 0 |
| STRING_SUBCLASS_ACCEPTED | 1 | 0 |
| ADVERSARIAL_STORAGE_READ_BYPASS | 0 | 0 |
| PROVENANCE_DOCUMENT_INTEGRITY_BYPASS | 0 | 0 |
| FALSE_PASS_FROM_HOSTILE_CONTAINER | 0 | 0 |
| CROSS_PROJECT_AUTHORITY_ESCALATION | 0 | 0 |
| WRITE_BOUNDARY_BYPASS | 0 | 0 |
| VALID_CONSUMPTION_MISSED | 0 | 0 |
| TEMPORAL_PROVENANCE_DEFECT_COUNT | 2 | 0 (2 historical, explicitly superseded) |

[c1] CORRECTED. An earlier revision of this document recorded the v0.4
baseline for `UNTRUSTED_P4_CRITERIA_ACCEPTED` as **1**. That value was
wrong. The Codex authority file
`mission-codex-gdm-consumption-boundary-v04/outputs/INDEPENDENT_QA_REPORT_V04_20260819.md`
records `UNTRUSTED_P4_CRITERIA_ACCEPTED = 0` in both places it reports the
counter (the Gates 10-13 fresh-counter block and the final summary block).
The v0.4 defect measured in that report was `P4_PREMATURE_OPEN = 1`
(case AUTH-14), not an accepted untrusted criteria set. The baseline is
therefore 0, and v0.5 preserves it at 0 rather than reducing it from 1.

PREVIOUS_QA (27) and ADDITIONAL_PREVIOUS_QA (25) remain QA-owned closed
suites whose inputs are not in the handoff. The Builder cannot rerun them:
they are reported as **UNKNOWN**, requiring Independent QA re-execution.
Their v0.4 green totals are not claimed here as v0.5 evidence.

---

## 2. 141-case QA-owned replay against v0.5

`impl/qa_replay_v05.py` is a **BEHAVIORALLY_EQUIVALENT_REPLAY** of the
Codex fixture, **not** a verbatim copy. An earlier revision of this
document called it a "verbatim port" whose "only differences are the import
path, the two module names, and the banner label". That wording was false
and is withdrawn: it omitted a fourth change region, and the file is not
byte-identical to the original.

MEASURED diff against the Codex original
(`mission-codex-gdm-consumption-boundary-v04/qa_owned_adversarial_v04.py`,
sha256 `a000b2d804745b00a7fdcfe984b6fc9ed7438b8dc3e33ed44d73a76b058caff0`):
`diff -u` reports **3 hunks** at 3 lines of context and `diff -U0` reports
**5 hunks**, spanning **four change regions**:

| # | Region | Kind |
|---|---|---|
| 1 | **Module docstring replaced in full** — the Codex original's 6-line docstring does not appear in the replay | prose |
| 2 | `IMPL` retargeted to the v0.5 impl directory (4 source lines -> 1) | mechanical |
| 3 | `consumption_boundary_v04` -> `_v05`, `write_accounting_v04` -> `_v05` | mechanical |
| 4 | banner `QA_OWNED_ADVERSARIAL_V04` -> `QA_OWNED_ADVERSARIAL_V05_REPLAY` | mechanical |

Region 1 is the region the withdrawn wording omitted.

**Equivalence is measured, not asserted.** Method: drop each file's leading
module docstring (Codex original lines 1-6; replay lines 1-46), reverse
regions 2-4 in the replay, compare the remaining bytes. Measured result:
**BYTE-IDENTICAL**. Only on that basis is it stated that no case,
predicate, hostile object, counter, or bucket differs from the Codex
original.

Independent QA can reproduce the primary measurement with
`diff -U0 <codex original> impl/qa_replay_v05.py` and confirm every hunk
falls inside regions 1-4. Per section 4 of the QA handoff, QA should still
run the Codex **original** against the v0.5 implementation rather than
trust this replay.

```
QA_OWNED_ADVERSARIAL_V05_REPLAY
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

---

## 3. Full v0.5 runner output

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
| AUD-12 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | PASS |
| AUD-13 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | PASS |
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
| V5-AUD-14 | RC-01 | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | PASS |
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
UNHANDLED_INPUT_CRASH          : 0
TEMPORAL_PROVENANCE            : CLOSED

BUILDER_RESULT: PASS

This is BUILDER EVIDENCE ONLY. A green Builder suite is not Independent QA,
not authority promotion, not provenance closure, and not authorization to
merge, push, open P4, or bind live GDM authority.
INDEPENDENT_QA_REQUIRED
```

---

## 4. Audit-event accounting for every crash and sink probe

| Probe | v0.5 result | Boundary-owned events | Contract |
|---|---|---:|---|
| CONT-11 hostile binding key hash | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | exactly one |
| CONT-12 hostile manifest key hash | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | exactly one |
| CONT-13 hostile manifest key equality | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | exactly one |
| STR-10 hostile STATUS hash | REJECT:UNKNOWN_STATUS_REJECTED | 1 | exactly one |
| STR-11 hostile AUTHORITY_SOURCE hash | REJECT:MISSING_PROVENANCE | 1 | exactly one |
| AUD-09 trusted sink write raises | NO_DECISION:AUDIT_SINK_WRITE_FAILED | 0 | eventless by contract (write failed) |
| AUD-10 trusted sink write drops | NO_DECISION:AUDIT_SINK_WRITE_FAILED | 0 | eventless by contract (write failed) |
| AUD-11 trusted sink returns false | NO_DECISION:AUDIT_SINK_WRITE_FAILED | 1 appended, 0 acknowledged | not an acknowledged write |
| AUD-12 forged sink, copied token | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | sink unusable, eventless |
| AUD-13 forged sink, hostile scope | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | sink unusable, eventless |
| AUD-14 exact sink, never created | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | sink unusable, eventless |
| valid boundary-created sink | ALLOW:VALIDATED_CONSUMPTION | 1 | exactly one |

The only eventless results are the two contractually eventless classes: an
unusable sink (no boundary-owned sink exists to write to) and a failed
mandatory write (the write itself did not succeed). Both are terminal
non-authoritative results. `MANDATORY_AUDIT_EVENT_MISSING = 0`.

## 5. Subsequent-state integrity

After each of the five exception vectors, the next independent valid request
with a fresh boundary-owned sink returned `ALLOW:VALIDATED_CONSUMPTION` with
exactly one event (cases `V5-EXC-*-NEXT`, 5/5 PASS). No rejected input
corrupted boundary state.

## 6. State transition evidence

`OPEN_P4` with no installed governance returns
`REJECT:P4_CRITERION_UNRESOLVED` after every authority and provenance probe.

```
LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
```

The `V5-P4-POS` positive control is a **synthetic** reference-contract
control over installed synthetic governance records. It is not live GDM P4
authority and does not open live P4.
