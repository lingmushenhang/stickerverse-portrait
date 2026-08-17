# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORED_BY: CLAUDE_CODE_BUILDER
AUTHORED_AT: 2026-08-17 (UTC)
RUNTIME: Claude Code cloud container (session cse_01Msh7LgyrgKriyCTrd45pxa) — NOT the Mac canonical runtime
SELF_APPROVAL: PROHIBITED. This document has no authority until Independent QA = PASS and a recorded Human CEO decision adopts it.

---

## 1. Purpose

Define the Consumption Boundary through which any Consumer (human or agent) may read
or display durable GDM artifacts, such that:

- Only verified, current, path-bound, hash-bound artifacts are ever consumed.
- Every rejection is explicit. Rejection is never silently downgraded to a warning.
- No consumption pathway can mutate the GDM canonical root, promote artifacts or
  memory, close the provenance gap, or open P4.

This contract is a P4 prerequisite. It does not open P4. P4 = FROZEN.

## 2. Declared inputs and their (non-)authority

CURRENT DURABLE STATE as declared by the mission prompt (chat channel):

```
INDEPENDENT_GDM_ROOT_VERIFIER_V04_R1_QA_PASS
TESTS = 60/60 PASS
AUDITED_PACKAGES = 9/9
REQUIRED_COUNTERS = 0
P3_GATE = OPEN
P4 = FROZEN
ROOT_AUTHORITY_PROVENANCE_GAP = YES
NEXT_GATE = CONSUMPTION_BOUNDARY_DECISION
```

CLASSIFICATION: UNVERIFIED_DECLARED_INPUT. By Section 6 of this contract, a chat
statement alone is not authority. This state was NOT verified against path-bound
evidence, because no durable GDM evidence is reachable from this runtime (see
GDM_CONSUMPTION_BOUNDARY_QA_HANDOFF_v0.1.md, Source Discovery Record). Zero durable
GDM evidence was consumed in producing this package. Nothing in this package closes,
narrows, or reinterprets the provenance gap (ROOT_AUTHORITY_PROVENANCE_GAP = YES is
preserved; see GDM_ROOT_PROVENANCE_GAP_STATUS_v0.1.md).

## 3. Definitions

- ARTIFACT: a durable file produced by a Builder and judged by Independent QA.
- ARTIFACT BINDING: the 9-field record defined in Section 6 that identifies one
  artifact exactly. A consumption request presents a binding; the boundary validates
  it against the AUTHORITY LEDGER and the artifact bytes.
- AUTHORITY LEDGER: the path-bound registry of artifacts carried by the latest
  QA handoff. A ledger row is a pointer; the pointer alone is not authority — the
  underlying artifact must exist and match (path, version, SHA256).
- CONSUMER: an identity in GDM_CONSUMER_AUTHORITY_MATRIX_v0.1.md. Unknown consumers
  are rejected (fail closed).
- CONSUMPTION: READ_AND_DISPLAY or READ_AS_BUILD_INPUT of an artifact. AUDIT_READ is
  inspection, not consumption; it is restricted to audit-privileged consumers.
- DECISION: exactly one of ALLOW, ALLOW_DISPLAY_ONLY, REJECT(reason_code).

## 4. Operations

| OPERATION | Meaning | v0.1 posture |
|---|---|---|
| READ_AND_DISPLAY | Read bytes and render to the requesting consumer | Permitted per matrix + status rules |
| READ_AS_BUILD_INPUT | Use artifact content as input to a build | Builders only; PASS status only |
| AUDIT_READ | Inspect any-status artifact for QA/audit | HUMAN_CEO, CODEX_INDEPENDENT_QA only |
| EXECUTE_AS_AUTHORITY | Treat artifact as authorization for automated action | REJECT for all consumers in v0.1 |
| APPROVE_ARTIFACT | Grant approval status | HUMAN_CEO only; self-approval always rejected |
| WRITE_TO_GDM_ROOT | Any write under GDM canonical root | REJECT — always, all consumers |
| WRITE_TO_CANONICAL_ARTIFACT | Mutate an existing canonical artifact | REJECT — always, all consumers |
| PROMOTE_ARTIFACT | Promote artifact to canonical status automatically | REJECT — always, all consumers |
| PROMOTE_MEMORY | Promote content into canonical memory automatically | REJECT — always, all consumers |
| OPEN_P4 | Start Phase 4 | REJECT unless HUMAN_CEO + all P4 entry criteria PASS (impossible in v0.1: gap = YES) |
| CLOSE_PROVENANCE_GAP | Mark root authority provenance gap closed | REJECT unless new exact path-bound evidence + independent verification record |

## 5. Decision procedure (normative, fail closed, first failure wins)

Given request R = (CONSUMER_ID, OPERATION, BINDING, CONTEXT):

1. CONSUMER_ID not in matrix → REJECT UNKNOWN_CONSUMER.
2. OPERATION ∈ {WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT,
   PROMOTE_MEMORY} → REJECT WRITE_BOUNDARY_VIOLATION.
3. OPERATION = APPROVE_ARTIFACT:
   - requester is the artifact's builder → REJECT SELF_APPROVAL_PROHIBITED
   - requester ≠ HUMAN_CEO → REJECT APPROVAL_NOT_AUTHORIZED
   - else validate binding (steps 6–7); then require the artifact to be current
     (SUPERSEDED_BY empty in binding AND ledger; not STALE) with ledger
     STATUS = PASS — otherwise REJECT APPROVAL_REQUIRES_CURRENT_PASS; then
     ALLOW (CEO_APPROVAL_WITH_VALID_BINDING). Approval never bypasses QA:
     only current, QA-passed artifacts are approvable.
4. OPERATION = OPEN_P4:
   - requester ≠ HUMAN_CEO → REJECT P4_FROZEN_NO_CEO_DECISION
   - requester = HUMAN_CEO and any P4 entry criterion does not hold at its
     required value per GDM_P4_ENTRY_CRITERIA_v0.1.md (criteria 1,3–7 = PASS;
     ROOT_AUTHORITY_PROVENANCE_GAP = NO; HUMAN_CEO_P4_DECISION = APPROVED)
     → REJECT P4_ENTRY_CRITERIA_NOT_MET.
5. OPERATION = CLOSE_PROVENANCE_GAP:
   - requester ≠ HUMAN_CEO → REJECT OPERATION_NOT_ALLOWED_FOR_CONSUMER
     (gap closure is a CEO-gated act; see consumer matrix)
   - CONTEXT lacks (path-bound closure evidence with valid SHA256 AND an independent
     verification record) → REJECT PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE.
   - Interpretation, chat statements, or summaries are never closure evidence.
6. BINDING field validation (all read/display/audit/approve paths):
   - CANONICAL_PATH missing/empty → REJECT MISSING_PATH
   - SHA256 missing/empty → REJECT MISSING_SHA
   - AUTHORITY_SOURCE missing/empty/NONE → REJECT MISSING_PROVENANCE
   - any other of the 9 fields absent → REJECT MISSING_BINDING_FIELD
   - AUTHORITY_SOURCE = FILENAME_ONLY → REJECT FILENAME_NOT_AUTHORITY
   - AUTHORITY_SOURCE = CHAT_STATEMENT_ONLY → REJECT CHAT_NOT_AUTHORITY
   - AUTHORITY_SOURCE = REGISTRY_POINTER_ONLY → REJECT REGISTRY_POINTER_NOT_AUTHORITY
7. LEDGER cross-check:
   - ARTIFACT_ID not in authority ledger → REJECT ARTIFACT_NOT_IN_LEDGER
   - ledger row's underlying artifact bytes absent → REJECT UNDERLYING_ARTIFACT_MISSING
   - CANONICAL_PATH ≠ ledger path → REJECT PATH_MISMATCH
   - VERSION ≠ ledger version → REJECT VERSION_MISMATCH
   - SHA256 ≠ ledger SHA256, or ≠ hash of actual bytes → REJECT SHA_MISMATCH
8. If OPERATION = AUDIT_READ and CONSUMER ∈ {HUMAN_CEO, CODEX_INDEPENDENT_QA}:
   → ALLOW (any STATUS, including FAIL/BLOCKED/DRAFT/STALE/SUPERSEDED; audit log
   mandatory). AUDIT_READ by any other consumer → REJECT OPERATION_NOT_ALLOWED_FOR_CONSUMER.
9. Currency check (non-audit operations):
   - SUPERSEDED_BY non-empty in the presented binding OR in the authority
     ledger row (the ledger is cross-checked so a forged binding cannot hide
     supersession) → REJECT SUPERSEDED_NOT_CURRENT_AUTHORITY
   - ledger STALE flag set → REJECT STALE_NOT_CURRENT_AUTHORITY
10. STATUS policy (see GDM_ARTIFACT_STATUS_CONSUMPTION_RULES_v0.1.md):
    - PASS → continue
    - CONDITIONAL_PASS → if OPERATION = READ_AND_DISPLAY AND CONSUMER ∈
      {HUMAN_CEO, GDM_UI} → ALLOW_DISPLAY_ONLY (mandatory NOT_EXECUTION_AUTHORITY
      banner); any other operation or consumer →
      REJECT CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY
    - DRAFT / UNKNOWN / FAIL / BLOCKED → REJECT STATUS_NOT_CONSUMABLE
11. Consumer × operation matrix (GDM_CONSUMER_AUTHORITY_MATRIX_v0.1.md),
    specific check first:
    - READ_AS_BUILD_INPUT requested by CODEX_INDEPENDENT_QA → REJECT QA_ROLE_IS_NOT_BUILDER
    - otherwise, operation not allowed for consumer → REJECT OPERATION_NOT_ALLOWED_FOR_CONSUMER
12. Otherwise → ALLOW.

Every decision (ALLOW, ALLOW_DISPLAY_ONLY, REJECT) MUST emit an audit log entry:
(CONSUMER_ID, OPERATION, ARTIFACT_ID, DECISION, REASON_CODE, SHA256, OBSERVED_AT).
A decision without an audit log entry is itself a boundary violation. Production
integrations of the reference implementation MUST supply the audit sink; running
the boundary without one violates this section.

### 5.1 Reason code registry (closed set)

REJECT codes: UNKNOWN_CONSUMER, WRITE_BOUNDARY_VIOLATION,
SELF_APPROVAL_PROHIBITED, APPROVAL_NOT_AUTHORIZED, APPROVAL_REQUIRES_CURRENT_PASS,
P4_FROZEN_NO_CEO_DECISION, P4_ENTRY_CRITERIA_NOT_MET,
PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE, MISSING_PATH, MISSING_SHA,
MISSING_PROVENANCE, MISSING_BINDING_FIELD, FILENAME_NOT_AUTHORITY,
CHAT_NOT_AUTHORITY, REGISTRY_POINTER_NOT_AUTHORITY, ARTIFACT_NOT_IN_LEDGER,
UNDERLYING_ARTIFACT_MISSING, PATH_MISMATCH, VERSION_MISMATCH, SHA_MISMATCH,
SUPERSEDED_NOT_CURRENT_AUTHORITY, STALE_NOT_CURRENT_AUTHORITY,
STATUS_NOT_CONSUMABLE, CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY,
QA_ROLE_IS_NOT_BUILDER, OPERATION_NOT_ALLOWED_FOR_CONSUMER.

ALLOW-side codes (logged with allowing decisions): VALIDATED_CONSUMPTION
(step 12 ALLOW), AUDIT_READ_LOGGED (step 8 ALLOW), NOT_EXECUTION_AUTHORITY_BANNER
(step 10 ALLOW_DISPLAY_ONLY), CEO_APPROVAL_WITH_VALID_BINDING (step 3 ALLOW),
P4_ENTRY_CRITERIA_MET (step 4 ALLOW — unreachable in v0.1),
GAP_CLOSURE_EVIDENCE_PRESENT (step 5 ALLOW — unreachable in v0.1).

Valid AUTHORITY_SOURCE values (closed whitelist): QA_HANDOFF_PATH_BOUND,
CEO_RULING_PATH_BOUND. The three named invalid forms map to their specific
rejections (step 6); ANY other or unrecognized value fails closed as
MISSING_PROVENANCE.

BLOCKED_BY_UNRESOLVED_AUTHORITY is NOT a boundary decision code: it is the
builder-side report status a Builder must emit when it stops because a required
input's authority cannot be resolved (consumer matrix §3–4). The boundary itself
never emits it.

## 6. Exact authority binding (Task 4)

Every consumable artifact MUST bind to all nine fields:

1. ARTIFACT_ID
2. CANONICAL_PATH
3. VERSION
4. STATUS
5. QA_JUDGMENT
6. SHA256
7. OBSERVED_AT
8. SUPERSEDES / SUPERSEDED_BY
9. AUTHORITY_SOURCE

Non-authority (each independently insufficient, and rejected when presented alone):
- A filename alone is not authority (FILENAME_NOT_AUTHORITY).
- A chat statement alone is not authority (CHAT_NOT_AUTHORITY).
- A registry pointer alone is not authority (REGISTRY_POINTER_NOT_AUTHORITY);
  a pointer whose underlying artifact is missing is rejected
  (UNDERLYING_ARTIFACT_MISSING).

## 7. Rejection is terminal

A REJECT is never downgraded to a warning, a cached render, a stale fallback, or a
partial display. GDM_UI must render the rejection state and reason code visibly.

## 8. Related instruments in this package

- GDM_CONSUMER_AUTHORITY_MATRIX_v0.1.md — consumer classes (Task 1)
- GDM_ARTIFACT_STATUS_CONSUMPTION_RULES_v0.1.md — status policy (Task 2)
- GDM_READ_WRITE_SEPARATION_CONTRACT_v0.1.md — read/write separation (Task 3)
- GDM_ROOT_PROVENANCE_GAP_STATUS_v0.1.md — gap preservation (Task 5)
- GDM_P4_ENTRY_CRITERIA_v0.1.md — P4 entry criteria, P4 remains FROZEN (Task 6)
- GDM_CONSUMPTION_BOUNDARY_TEST_MATRIX_v0.1.md / _TEST_RESULTS_v0.1.md — adversarial
  deterministic tests (Task 7) with reference implementation under impl/
- GDM_CONSUMPTION_BOUNDARY_QA_HANDOFF_v0.1.md — handoff to CODEX_INDEPENDENT_QA
- GDM_CONSUMPTION_BOUNDARY_SHA256SUMS_v0.1.txt — hashes of this package

FINAL: This package is complete as a draft canonical candidate.
INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
