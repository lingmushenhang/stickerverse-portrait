# GDM_P4_HARD_GATE_CONTRACT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md

---

## 1. Criteria are contract-defined (Gate 6)

P4 entry criteria are defined by THIS contract and nowhere else. Input
artifacts, requests, contexts, or documents may not provide, replace, weaken,
or override them. Any request whose context carries `p4_criteria`,
`override_p4`, `provenance_closed`, or `authority_verified` is rejected
outright: UNTRUSTED_P4_CRITERIA_INPUT (case R04). This was the v0.1 defect —
the caller's context dict defined the gate.

## 2. The criteria (name → required value)

| Criterion | Required |
|---|---|
| CONSUMPTION_BOUNDARY_INDEPENDENT_QA | PASS |
| ROOT_AUTHORITY_PROVENANCE_GAP | NO |
| READ_WRITE_SEPARATION | PASS |
| UNKNOWN_FAIL_CLOSED | PASS |
| CROSS_PROJECT_ISOLATION | PASS |
| STOP_ALL_CONTRACT | PASS |
| HUMAN_CEO_P4_DECISION | APPROVED |

Each criterion must resolve from a boundary-held governance record:
{VALUE, SOURCE_PATH, SOURCE_SHA256, REPOSITORY_ID} — every field resolved
(no sentinel), SHA well-formed, repository non-transport. The mission's
HUMAN_CEO_DECISION_PATH / HUMAN_CEO_DECISION_SHA requirements map onto the
CEO decision record's SOURCE_PATH / SOURCE_SHA256 fields: that record
validates by the same rule, else MALFORMED_CEO_DECISION (case R13;
malformed = missing path, sentinel SHA, malformed SHA, transport repository,
or missing VALUE).

## 3. Evaluation (fail closed)

1. Requester ≠ HUMAN_CEO → REJECT P4_FROZEN_NO_CEO_DECISION.
2. Any criterion without a valid record → REJECT P4_CRITERION_UNRESOLVED
   (specific defects surface as MALFORMED_SHA /
   TRANSPORT_REPOSITORY_NOT_AUTHORITY).
3. Invalid CEO decision record → REJECT MALFORMED_CEO_DECISION.
4. Any value ≠ required value → REJECT P4_ENTRY_CRITERIA_NOT_MET
   (case R12: gap record YES keeps P4 frozen).
5. Only then: ALLOW P4_ENTRY_CRITERIA_MET — unreachable in v0.2, because
   ROOT_AUTHORITY_PROVENANCE_GAP = YES and the real manifest is empty.

## 4. Current required result

```
P4 = FROZEN
```

Required: P4_PREMATURE_OPEN = 0 — emitted directly by the Gate 9 suite as its
umbrella counter, which subsumes UNTRUSTED_P4_CRITERIA_ACCEPTED = 0: any
acceptance of caller-supplied criteria would surface as a failed R04
assertion and count under P4_PREMATURE_OPEN.

INDEPENDENT_QA_REQUIRED. No self-approval.
