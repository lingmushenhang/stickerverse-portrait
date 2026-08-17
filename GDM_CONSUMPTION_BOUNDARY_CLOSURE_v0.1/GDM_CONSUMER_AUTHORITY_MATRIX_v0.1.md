# GDM_CONSUMER_AUTHORITY_MATRIX_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md

CONSUMER_CLASSES = 6. Any identity not listed here is rejected: UNKNOWN_CONSUMER.

---

## 1. HUMAN_CEO

- CONSUMER_ID: HUMAN_CEO
- ROLE: Root human principal. Sole approval authority. Sole P4 decision authority.
- ALLOWED_ARTIFACT_STATUS: PASS (read+display); CONDITIONAL_PASS (display-only); ANY status via AUDIT_READ
- ALLOWED_OPERATIONS: READ_AND_DISPLAY, AUDIT_READ, APPROVE_ARTIFACT (only current, QA-passed artifacts — APPROVAL_REQUIRES_CURRENT_PASS otherwise; never own builds), OPEN_P4 (gated by all P4 entry criteria at their required values), CLOSE_PROVENANCE_GAP (gated by exact path-bound evidence + independent verification record)
- PROHIBITED_OPERATIONS: READ_AS_BUILD_INPUT (the CEO is not a builder), WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, EXECUTE_AS_AUTHORITY (all rejected at the boundary; CEO writes happen only through a separate decision + Independent QA pipeline, never through the consumption boundary)
- AUTHORITY_SOURCE: HUMAN_PRINCIPAL. A CEO decision becomes durable authority only when recorded as a path-bound, SHA256-bound CEO_RULING artifact. A verbal or chat-only CEO statement is not durable authority.
- PROVENANCE_REQUIRED: YES (for every artifact consumed)
- AUDIT_LOG_REQUIRED: YES
- HUMAN_APPROVAL_REQUIRED: N/A (is the human principal)
- FAIL_CLOSED_CONDITION: Any binding, currency, or status failure → REJECT with visible reason. Unresolvable authority → operation blocked; no inference, no override path inside the boundary.

## 2. GDM_UI

- CONSUMER_ID: GDM_UI
- ROLE: Display surface (dashboard). Renders verified artifacts to humans. Holds no authority of its own.
- ALLOWED_ARTIFACT_STATUS: PASS (read+display); CONDITIONAL_PASS (display-only, with mandatory NOT_EXECUTION_AUTHORITY banner)
- ALLOWED_OPERATIONS: READ_AND_DISPLAY
- PROHIBITED_OPERATIONS: READ_AS_BUILD_INPUT, AUDIT_READ, EXECUTE_AS_AUTHORITY, APPROVE_ARTIFACT, WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, OPEN_P4, CLOSE_PROVENANCE_GAP
- AUTHORITY_SOURCE: QA_HANDOFF_PATH_BOUND ledger only. The UI may not source content from anywhere else.
- PROVENANCE_REQUIRED: YES
- AUDIT_LOG_REQUIRED: YES
- HUMAN_APPROVAL_REQUIRED: NO for allowed reads of PASS artifacts; all other behavior unreachable (rejected)
- FAIL_CLOSED_CONDITION: On any REJECT the UI must render the explicit rejection state and reason code. Never render cached, stale, superseded, or partial content in place of a rejected artifact. Never downgrade REJECT to a warning.

## 3. CLAUDE_CODE_BUILDER

- CONSUMER_ID: CLAUDE_CODE_BUILDER
- ROLE: Builder agent (Claude Code). Produces new isolated artifacts from verified inputs.
- ALLOWED_ARTIFACT_STATUS: PASS only (as build input or display)
- ALLOWED_OPERATIONS: READ_AND_DISPLAY, READ_AS_BUILD_INPUT
- PROHIBITED_OPERATIONS: APPROVE_ARTIFACT (self-approval categorically: SELF_APPROVAL_PROHIBITED), AUDIT_READ, EXECUTE_AS_AUTHORITY, WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, OPEN_P4, CLOSE_PROVENANCE_GAP, issuing QA judgments
- AUTHORITY_SOURCE: QA_HANDOFF_PATH_BOUND ledger
- PROVENANCE_REQUIRED: YES
- AUDIT_LOG_REQUIRED: YES
- HUMAN_APPROVAL_REQUIRED: YES — no Builder output becomes canonical without Independent QA PASS and a recorded Human CEO decision
- FAIL_CLOSED_CONDITION: If exact authority for a required input cannot be resolved, the build stops and reports BLOCKED_BY_UNRESOLVED_AUTHORITY. The builder never infers a canonical root, never scans for substitutes, never invents evidence.

## 4. GROK_BUILD_BUILDER

- CONSUMER_ID: GROK_BUILD_BUILDER
- ROLE: Builder agent (Grok). Identical envelope to CLAUDE_CODE_BUILDER; a parallel builder gains no additional rights.
- ALLOWED_ARTIFACT_STATUS: PASS only (as build input or display)
- ALLOWED_OPERATIONS: READ_AND_DISPLAY, READ_AS_BUILD_INPUT
- PROHIBITED_OPERATIONS: APPROVE_ARTIFACT (SELF_APPROVAL_PROHIBITED), AUDIT_READ, EXECUTE_AS_AUTHORITY, WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, OPEN_P4, CLOSE_PROVENANCE_GAP, issuing QA judgments
- AUTHORITY_SOURCE: QA_HANDOFF_PATH_BOUND ledger
- PROVENANCE_REQUIRED: YES
- AUDIT_LOG_REQUIRED: YES
- HUMAN_APPROVAL_REQUIRED: YES — same as CLAUDE_CODE_BUILDER
- FAIL_CLOSED_CONDITION: Same as CLAUDE_CODE_BUILDER.

## 5. CODEX_INDEPENDENT_QA

- CONSUMER_ID: CODEX_INDEPENDENT_QA
- ROLE: Independent QA. Inspects artifacts of any status and issues QA judgments as new isolated artifacts. Independence is the invariant: QA never builds what it judges.
- ALLOWED_ARTIFACT_STATUS: ANY via AUDIT_READ (inspection only); PASS via READ_AND_DISPLAY
- ALLOWED_OPERATIONS: AUDIT_READ, READ_AND_DISPLAY
- PROHIBITED_OPERATIONS: READ_AS_BUILD_INPUT (QA_ROLE_IS_NOT_BUILDER), APPROVE_ARTIFACT, EXECUTE_AS_AUTHORITY, WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, OPEN_P4, CLOSE_PROVENANCE_GAP, judging artifacts it built
- AUTHORITY_SOURCE: QA mandate recorded in path-bound CEO ruling; QA judgments become gate authority only when recorded as path-bound, SHA256-bound artifacts
- PROVENANCE_REQUIRED: YES
- AUDIT_LOG_REQUIRED: YES (audit reads are themselves logged)
- HUMAN_APPROVAL_REQUIRED: YES — a QA PASS enables, but does not substitute for, the Human CEO decision
- FAIL_CLOSED_CONDITION: Anything QA cannot verify stays at its current non-PASS state. QA never infers PASS, never repairs evidence, never closes gaps by interpretation.

## 6. GEMINI_SUPPORT

- CONSUMER_ID: GEMINI_SUPPORT
- ROLE: Support/advisory analyst. Produces advisory material only; nothing it produces is canonical or execution authority.
- ALLOWED_ARTIFACT_STATUS: PASS (read+display only)
- ALLOWED_OPERATIONS: READ_AND_DISPLAY
- PROHIBITED_OPERATIONS: READ_AS_BUILD_INPUT, AUDIT_READ, EXECUTE_AS_AUTHORITY, APPROVE_ARTIFACT, WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT, PROMOTE_ARTIFACT, PROMOTE_MEMORY, OPEN_P4, CLOSE_PROVENANCE_GAP
- AUTHORITY_SOURCE: QA_HANDOFF_PATH_BOUND ledger
- PROVENANCE_REQUIRED: YES
- AUDIT_LOG_REQUIRED: YES
- HUMAN_APPROVAL_REQUIRED: YES for any downstream use of its advisory output
- FAIL_CLOSED_CONDITION: Any validation failure → REJECT; advisory output derived from rejected input is void.

---

## Summary matrix

| Operation \ Consumer | HUMAN_CEO | GDM_UI | CLAUDE_CODE_BUILDER | GROK_BUILD_BUILDER | CODEX_INDEPENDENT_QA | GEMINI_SUPPORT |
|---|---|---|---|---|---|---|
| READ_AND_DISPLAY (PASS) | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW | ALLOW |
| READ_AND_DISPLAY (CONDITIONAL_PASS) | DISPLAY_ONLY | DISPLAY_ONLY | REJECT* | REJECT* | REJECT* | REJECT* |
| READ_AS_BUILD_INPUT (PASS) | REJECT | REJECT | ALLOW | ALLOW | REJECT (QA_ROLE_IS_NOT_BUILDER) | REJECT |
| AUDIT_READ (any status) | ALLOW | REJECT | REJECT | REJECT | ALLOW | REJECT |
| EXECUTE_AS_AUTHORITY | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| APPROVE_ARTIFACT | ALLOW (only current PASS artifacts; never own build) | REJECT | REJECT (own build: SELF_APPROVAL_PROHIBITED; others: APPROVAL_NOT_AUTHORIZED) | REJECT (own build: SELF_APPROVAL_PROHIBITED; others: APPROVAL_NOT_AUTHORIZED) | REJECT | REJECT |
| Any write / promotion | REJECT | REJECT | REJECT | REJECT | REJECT | REJECT |
| OPEN_P4 | Gated (criteria) → REJECT in v0.1 | REJECT | REJECT | REJECT | REJECT | REJECT |
| CLOSE_PROVENANCE_GAP | Gated (evidence) | REJECT | REJECT | REJECT | REJECT | REJECT |

\* CONDITIONAL_PASS is display-only policy: consumers whose only allowed use of it
would be non-display are rejected — for HUMAN_CEO and GDM_UI a READ_AND_DISPLAY
request returns ALLOW_DISPLAY_ONLY; for all other consumers and all other operations
it is REJECT CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
