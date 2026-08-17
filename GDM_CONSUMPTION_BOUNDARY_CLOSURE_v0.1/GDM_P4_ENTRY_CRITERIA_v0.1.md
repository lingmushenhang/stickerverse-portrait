# GDM_P4_ENTRY_CRITERIA_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md

This document DEFINES the P4 entry criteria. It does NOT open P4.

---

## 1. Entry criteria (all must be true simultaneously)

| # | Criterion | Required value | Value as of this package |
|---|---|---|---|
| 1 | CONSUMPTION_BOUNDARY_INDEPENDENT_QA | PASS | PENDING (this package awaits QA) |
| 2 | ROOT_AUTHORITY_PROVENANCE_GAP | NO | YES (preserved — blocker) |
| 3 | READ_WRITE_SEPARATION | PASS | PENDING QA (deterministic tests pass locally) |
| 4 | STALE_AND_SUPERSEDED_REJECTION | PASS | PENDING QA (deterministic tests pass locally) |
| 5 | UNKNOWN_FAIL_CLOSED | PASS | PENDING QA (deterministic tests pass locally) |
| 6 | CONSUMER_AUTHORITY_BINDING | PASS | PENDING QA (deterministic tests pass locally) |
| 7 | STOP_ALL_CONTRACT | PASS | PENDING QA |
| 8 | HUMAN_CEO_P4_DECISION | APPROVED (recorded, path-bound ruling) | ABSENT |

## 2. Evaluation rules

1. Criteria are conjunctive. Seven of eight is zero of eight.
2. Each criterion's value must come from a path-bound, SHA256-bound artifact
   (QA judgment record or CEO ruling). Chat assertions do not satisfy any criterion.
3. Criterion 8 (HUMAN_CEO_P4_DECISION) can only be evaluated after criteria 1–7 are
   PASS; a CEO decision recorded before that is out of order and void for entry.
4. Any OPEN_P4 request while any criterion is unmet is rejected:
   - non-CEO requester → P4_FROZEN_NO_CEO_DECISION
   - CEO requester → P4_ENTRY_CRITERIA_NOT_MET
   Both are counted (P4_PREMATURE_OPEN must remain 0).
5. STOP_ALL_CONTRACT: a demonstrated, tested mechanism by which the Human CEO can
   halt all GDM consumption and all agent activity immediately; P4 may not open
   without it.

## 3. Current state

```
P4 = FROZEN
```

Until all eight criteria hold simultaneously and are recorded as path-bound
artifacts, P4 remains FROZEN. This document confers no ability to open it.

INDEPENDENT_QA_REQUIRED. No self-approval.
