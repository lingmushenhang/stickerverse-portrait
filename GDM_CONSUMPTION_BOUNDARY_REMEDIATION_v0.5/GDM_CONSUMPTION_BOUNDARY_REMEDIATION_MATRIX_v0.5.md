# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_MATRIX_v0.5

Traceability from the Codex v0.4 failure taxonomy to the v0.5 remediation.
Builder evidence only — NOT Independent QA.

## 1. Case-by-case closure (11/11)

| QA_CASE_ID | v0.4 actual | v0.5 actual | Events | Closure condition met |
|---|---|---|---:|---|
| AUD-11 | ALLOW:VALIDATED_CONSUMPTION | NO_DECISION:AUDIT_SINK_WRITE_FAILED | 1 | YES — write failure recorded, no authoritative ALLOW |
| AUD-12 | ALLOW:VALIDATED_CONSUMPTION | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | YES — copied token does not authenticate |
| AUD-13 | ALLOW:VALIDATED_CONSUMPTION | NO_DECISION:AUDIT_SINK_UNTRUSTED | 0 | YES — scope exact and unforgeable |
| CONT-11 | CRASH:RuntimeError | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | YES — no crash, deterministic, mandatory event |
| CONT-12 | CRASH:RuntimeError | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | YES |
| CONT-13 | CRASH:RuntimeError | REJECT:UNSAFE_CONTAINER_KEY_TYPE | 1 | YES |
| STR-10 | CRASH:RuntimeError | REJECT:UNKNOWN_STATUS_REJECTED | 1 | YES |
| STR-11 | CRASH:RuntimeError | REJECT:MISSING_PROVENANCE | 1 | YES |
| STR-12 | ALLOW:VALIDATED_CONSUMPTION | REJECT:MALFORMED_SHA | 1 | YES — non-exact subclass rejected, exact digest still allowed |
| AUTH-13 | ALLOW:VALIDATED_CONSUMPTION | REJECT:BOUNDARY_STATE_TAMPERED | 1 | YES — private replacement detected, valid scope passes |
| AUTH-14 | ALLOW:P4_ENTRY_CRITERIA_MET | REJECT:BOUNDARY_STATE_TAMPERED | 1 | YES — no P4 open, P4 remains FROZEN |

FRESH_FAILED_CASES_RESOLVED: 11/11

## 2. Root-cause cluster closure (6/6)

| Cluster | Members | Minimum shared fix implemented | New regressions |
|---|---|---|---|
| V05-RC-01 audit capability, scope, write proof | AUD-11, AUD-12, AUD-13 | closure-held capability registry keyed by object identity; positive write acknowledgement (append must return `None`) | AUD-11/12/13 separately, V5-AUD-14, V5-AUD-EVENTS, V5-AUD-POS; AUD-01..AUD-14 retained in the replay |
| V05-RC-02 hostile mapping keys | CONT-11, CONT-12, CONT-13 | type-exact safe-key policy applied before insertion/lookup; global fail-closed exception boundary with one mandatory event | CONT-11/12/13 separately, 5x `-NEXT` subsequent-state cases; CONT-09, CONT-14..18 retained |
| V05-RC-03 type-exact strings | STR-10, STR-11, STR-12 | single `_exact_str()` policy before membership/regex/path/compare/hash; final acceptance gate | STR-10/11/12 separately, V5-STR-POS; STR-01..STR-21 retained |
| V05-RC-04 rebindable canonical scope | AUTH-13 | closure-held scope vault; module attributes are decoys; divergence fails closed | AUTH-13, V5-SCOPE-X32, V5-SCOPE-RETAINED, V5-SCOPE-POS |
| V05-RC-05 rebindable P4 criteria | AUTH-14 | closure-held P4 vault; OPEN_P4 iterates the vault only | AUTH-14, V5-P4-X33, V5-P4-X34, V5-P4-POS, V5-GAP-POS, 5 caller-flag negatives, post-rejection state check |
| V05-RC-06 transport chronology | TP-01, TP-02 | erratum + superseding decision and manifest; historical records preserved, never rewritten | temporal replay in `temporal_provenance_v05.py` |

ROOT_CAUSE_CLUSTERS_CLOSED: 6/6 (V05-RC-06 at record level, as specified)

## 3. Incremental counters (3/3)

| Counter | v0.4 observed | v0.5 measured | Implementation |
|---|---:|---:|---|
| MANDATORY_AUDIT_EVENT_MISSING | 5 (auxiliary) | 0 | live in `decide()`: every decision except the contractually eventless write-failure must record exactly one boundary-owned event |
| STRING_SUBCLASS_ACCEPTED | 1 | 0 | live acceptance gate in `emit()`: an ALLOW carrying a non-exact string subclass is converted to REJECT and counted |
| TEMPORAL_PROVENANCE_DEFECT_COUNT | 2 | 0 for current records; 2 preserved historical defects explicitly superseded | `temporal_provenance_v05.measure_current_records()` |

NEW_COUNTERS_REQUIRED: 3 — implemented as live instrumentation, not report decoration.
