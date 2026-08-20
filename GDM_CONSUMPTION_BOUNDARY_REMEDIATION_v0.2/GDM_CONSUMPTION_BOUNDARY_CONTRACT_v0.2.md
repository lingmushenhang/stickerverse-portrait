# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
BASE_COMMIT: b10523d468f92ae6a0817bdbb7e1cda8ed80ee3b
SUPERSEDES: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md (Independent QA FAIL,
preserved unmodified as historical evidence in GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1/)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORED_BY: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
AUTHORED_AT: 2026-08-17 (UTC)
SELF_APPROVAL: PROHIBITED

---

## 1. Operating mode (Gate 1)

This package is a REFERENCE_CONTRACT_IMPLEMENTATION.

It is NOT: LIVE_GDM_AUTHORITY, GDM_CANONICAL_BOUNDARY, P4_AUTHORITY,
PROVENANCE_CLOSURE.

```
CONTRACT_IMPLEMENTATION_STATE = REMEDIATED (pending Independent QA)
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
```

Nothing in this package binds to live GDM authority: the real strict authority
manifest is EMPTY because no durable GDM evidence is reachable from this
runtime, therefore AUTHORITY_BINDING_STATE = BLOCKED
(GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md).

## 2. What v0.2 remediates

Independent QA judged v0.1 FAIL (21/27 adversarial cases). The six failure
classes and their structural fixes:

| # | QA failure class | v0.1 root cause | v0.2 fix |
|---|---|---|---|
| 1 | UNKNOWN_AUTHORITY_ACCEPTED (2) | Sentinel values ("UNKNOWN", empty, None) could flow into equality comparisons; a sentinel could match a sentinel | Gate 3: closed-set field validation BEFORE any comparison; SHA fields must match `^[0-9a-f]{64}$`; sentinel set rejected in every required field; UNKNOWN is never a comparable value |
| 2 | PROVENANCE_BYPASS (1) | Gap closure accepted caller-asserted boolean evidence flags | Gate 5: closure requires manifest-bound evidence records (path + SHA resolving in the strict manifest, STATUS = PASS) plus a well-formed CEO decision record; asserted booleans → INTERPRETIVE_PROVENANCE_CLOSURE |
| 3 | P4_PREMATURE_OPEN (1) | P4 criteria were read from caller-supplied `context["p4_criteria"]` — untrusted input defined the gate | Gate 6: criteria come only from boundary-held governance records, each path- and SHA-bound; any caller-supplied governance key → UNTRUSTED_P4_CRITERIA_INPUT |
| 4 | CROSS_PROJECT_AUTHORITY_ESCALATION (2) | No repository identity in bindings or ledger; transport-repo files could pose as authority | Gate 4: CANONICAL_REPOSITORY_ID required end-to-end; transport-only repositories rejected by id AND by path prefix, on both binding side and manifest side |
| 5 | REMOTE_PUSH_UNDERCOUNT (1) | v0.1 mission reported EXTERNAL_WRITE = 0 while a remote push had occurred | Gate 8: explicit metric contract; REMOTE_PUSH_COUNT > 0 forces EXTERNAL_WRITE_COUNT ≥ that activity; violation is REMOTE_PUSH_UNDERCOUNT |
| 6 | COUNTER_SCOPE_AMBIGUITY (1) | "EXTERNAL_WRITE = 0 (within mission scope)" — scope was narrat­ively narrowed | Gate 8: EXTERNAL_WRITE_SCOPE is one canonical constant; any other scope string fails as COUNTER_SCOPE_AMBIGUITY |

## 3. Decision procedure (normative, fail closed, first failure wins)

Given request R = (CONSUMER_ID, OPERATION, BINDING, CONTEXT) evaluated against
(MANIFEST, STORE, CONFIG) where CONFIG holds boundary-owned governance state:

1. CONSUMER_ID not in the consumer matrix → REJECT UNKNOWN_CONSUMER.
2. CONTEXT contains any untrusted governance key (`p4_criteria`, `override_p4`,
   `provenance_closed`, `authority_verified`) → REJECT UNTRUSTED_P4_CRITERIA_INPUT.
3. OPERATION ∈ {WRITE_TO_GDM_ROOT, WRITE_TO_CANONICAL_ARTIFACT,
   PROMOTE_ARTIFACT, PROMOTE_MEMORY} → REJECT WRITE_BOUNDARY_VIOLATION.
4. OPERATION = APPROVE_ARTIFACT: as v0.1 (self-approval → SELF_APPROVAL_PROHIBITED;
   non-CEO → APPROVAL_NOT_AUTHORIZED; then binding validation per steps 7–8;
   then currency + manifest STATUS = PASS required → else
   APPROVAL_REQUIRES_CURRENT_PASS; then ALLOW CEO_APPROVAL_WITH_VALID_BINDING).
5. OPERATION = OPEN_P4 (Gate 6, GDM_P4_HARD_GATE_CONTRACT_v0.2.md):
   - non-CEO → REJECT P4_FROZEN_NO_CEO_DECISION
   - every criterion must resolve from a boundary-held governance record
     (VALUE, SOURCE_PATH, SOURCE_SHA256 well-formed, non-transport
     REPOSITORY_ID) → else REJECT P4_CRITERION_UNRESOLVED (or MALFORMED_SHA /
     TRANSPORT_REPOSITORY_NOT_AUTHORITY for the specific defect)
   - the CEO decision record must validate → else REJECT MALFORMED_CEO_DECISION
   - all values must equal the contract-required values → else REJECT
     P4_ENTRY_CRITERIA_NOT_MET.
6. OPERATION = CLOSE_PROVENANCE_GAP (Gate 5,
   GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2.md):
   - non-CEO → REJECT OPERATION_NOT_ALLOWED_FOR_CONSUMER
   - caller-asserted evidence (`closure_evidence`) → REJECT
     INTERPRETIVE_PROVENANCE_CLOSURE
   - evidence must be manifest-bound PASS entries referenced by SOURCE_ID,
     each with underlying bytes that exist AND hash-match (closure applies
     the full read-path integrity check: UNDERLYING_ARTIFACT_MISSING /
     SHA_MISMATCH — a registry pointer whose bytes do not resolve is not
     evidence), plus a valid CEO decision record with VALUE = APPROVED →
     else REJECT PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE /
     MALFORMED_CEO_DECISION.
7. BINDING validation (sentinel- and type-hardened; every guard is type-safe,
   so no caller value of any type can crash the engine — a request always
   yields exactly one decision): MISSING_PATH; MISSING_SHA; MALFORMED_SHA
   (SHA not a string or not 64-hex — sentinels and non-strings land here and
   are never compared); MISSING_PROVENANCE; MISSING_REPOSITORY_IDENTITY;
   TRANSPORT_REPOSITORY_NOT_AUTHORITY (by id or by normalized path prefix);
   MISSING_BINDING_FIELD (absent keys, and sentinel values in ARTIFACT_ID /
   VERSION / QA_JUDGMENT / OBSERVED_AT); FILENAME_NOT_AUTHORITY;
   CHAT_NOT_AUTHORITY; REGISTRY_POINTER_NOT_AUTHORITY; unrecognized
   AUTHORITY_SOURCE → MISSING_PROVENANCE. Non-dict binding, context, or
   config values are treated as empty (fail closed, cases T39, R17, R20).
8. STRICT MANIFEST cross-check (Gate 2): empty manifest →
   AUTHORITY_MANIFEST_EMPTY_BLOCKED; exact SOURCE_ID lookup only →
   SOURCE_NOT_IN_MANIFEST; entry itself must validate (MALFORMED_AUTHORITY_ENTRY,
   UNKNOWN_STATUS_REJECTED, MALFORMED_SHA, TRANSPORT_REPOSITORY_NOT_AUTHORITY,
   PATH_OUTSIDE_CANONICAL_ROOT); REPOSITORY_IDENTITY_MISMATCH;
   UNDERLYING_ARTIFACT_MISSING; PATH_MISMATCH; VERSION_MISMATCH; SHA_MISMATCH
   (binding vs entry vs actual byte hash).
9. AUDIT_READ: HUMAN_CEO / CODEX_INDEPENDENT_QA only (any status/currency;
   never bypasses steps 7–8) → ALLOW AUDIT_READ_LOGGED; others →
   OPERATION_NOT_ALLOWED_FOR_CONSUMER.
10. Currency: SUPERSEDED_BY non-empty in binding OR manifest →
    SUPERSEDED_NOT_CURRENT_AUTHORITY; manifest stale flag →
    STALE_NOT_CURRENT_AUTHORITY.
11. STATUS policy (validated values only): PASS → continue; CONDITIONAL_PASS →
    ALLOW_DISPLAY_ONLY for HUMAN_CEO/GDM_UI READ_AND_DISPLAY, else
    CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY; DRAFT/FAIL/BLOCKED →
    STATUS_NOT_CONSUMABLE. (UNKNOWN is not a status: it is an invalid entry,
    step 8.)
12. Consumer × operation matrix, specific check first:
    READ_AS_BUILD_INPUT by CODEX_INDEPENDENT_QA → QA_ROLE_IS_NOT_BUILDER;
    otherwise not-allowed → OPERATION_NOT_ALLOWED_FOR_CONSUMER.
13. ALLOW (VALIDATED_CONSUMPTION).

Every decision emits exactly one audit log entry (CONSUMER_ID, OPERATION,
ARTIFACT_ID, DECISION, REASON_CODE, SHA256, OBSERVED_AT). Production
integrations MUST supply the audit sink. Rejection is never downgraded to a
warning, a cached render, or a fallback.

### 3.1 Gate 7 — Read/write separation (carried forward, restated)

```
READ_ONLY_CONSUMPTION        = YES
WRITE_TO_GDM_ROOT            = NO
WRITE_TO_CANONICAL_ARTIFACT  = NO
AUTOMATIC_ARTIFACT_PROMOTION = NO
AUTOMATIC_MEMORY_PROMOTION   = NO
PRODUCTION_MUTATION          = NO
```

These hold for every consumer and every status; step 3 rejects the entire
write/promotion operation class unconditionally (WRITE_BOUNDARY_VIOLATION;
suite counter WRITE_BOUNDARY_BYPASS = 0, cases T18, T19, T32). Any future
write capability requires a separate recorded Human CEO decision, Independent
QA PASS on the specific mechanism, and a new versioned revision of this
contract — unchanged from the v0.1 separation contract, which remains readable
as historical reference in the preserved v0.1 package.

Consumer classes and the consumer × operation matrix are unchanged from
v0.1's GDM_CONSUMER_AUTHORITY_MATRIX_v0.1.md (the QA-passed portion), read
from the preserved v0.1 package; v0.2 adds no consumer and removes none.

## 4. Reason code registry (closed set, v0.2)

REJECT codes carried over from v0.1: UNKNOWN_CONSUMER, WRITE_BOUNDARY_VIOLATION,
SELF_APPROVAL_PROHIBITED, APPROVAL_NOT_AUTHORIZED, APPROVAL_REQUIRES_CURRENT_PASS,
P4_FROZEN_NO_CEO_DECISION, P4_ENTRY_CRITERIA_NOT_MET,
PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE, MISSING_PATH, MISSING_SHA,
MISSING_PROVENANCE, MISSING_BINDING_FIELD, FILENAME_NOT_AUTHORITY,
CHAT_NOT_AUTHORITY, REGISTRY_POINTER_NOT_AUTHORITY, UNDERLYING_ARTIFACT_MISSING,
PATH_MISMATCH, VERSION_MISMATCH, SHA_MISMATCH, SUPERSEDED_NOT_CURRENT_AUTHORITY,
STALE_NOT_CURRENT_AUTHORITY, STATUS_NOT_CONSUMABLE,
CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY, QA_ROLE_IS_NOT_BUILDER,
OPERATION_NOT_ALLOWED_FOR_CONSUMER.

New in v0.2: UNTRUSTED_P4_CRITERIA_INPUT, INTERPRETIVE_PROVENANCE_CLOSURE,
P4_CRITERION_UNRESOLVED, MALFORMED_CEO_DECISION, MALFORMED_SHA,
MALFORMED_AUTHORITY_ENTRY, UNKNOWN_STATUS_REJECTED,
MISSING_REPOSITORY_IDENTITY, REPOSITORY_IDENTITY_MISMATCH,
TRANSPORT_REPOSITORY_NOT_AUTHORITY, PATH_OUTSIDE_CANONICAL_ROOT,
AUTHORITY_MANIFEST_EMPTY_BLOCKED, SOURCE_NOT_IN_MANIFEST (renames v0.1's
ARTIFACT_NOT_IN_LEDGER).

ALLOW-side codes: VALIDATED_CONSUMPTION, AUDIT_READ_LOGGED,
NOT_EXECUTION_AUTHORITY_BANNER, CEO_APPROVAL_WITH_VALID_BINDING,
P4_ENTRY_CRITERIA_MET (unreachable in v0.2: gap = YES),
GAP_CLOSURE_EVIDENCE_PRESENT (unreachable in v0.2: manifest empty).

Valid AUTHORITY_SOURCE whitelist: QA_HANDOFF_PATH_BOUND, CEO_RULING_PATH_BOUND.
Anything else fails closed.

Accounting violation codes (GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.2.md):
REMOTE_PUSH_UNDERCOUNT, COUNTER_SCOPE_AMBIGUITY, MISSING_METRIC:*,
MALFORMED_METRIC:*, MALFORMED_METRICS.

## 5. Package instruments

1. GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md (this document)
2. GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md (Gate 2/3)
3. GDM_CROSS_PROJECT_ISOLATION_CONTRACT_v0.2.md (Gate 4)
4. GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2.md (Gate 5)
5. GDM_P4_HARD_GATE_CONTRACT_v0.2.md (Gate 6)
6. GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.2.md (Gate 8)
7. GDM_CONSUMPTION_BOUNDARY_REMEDIATION_REPORT_v0.2.md
8. GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.2.md (Gate 9)
9. GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.2.md
10. GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.2.txt
+ impl/consumption_boundary_v02.py, impl/write_accounting_v02.py,
  impl/test_cases_v02.py, impl/run_tests_v02.py

FINAL: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_COMPLETE ·
GDM_AUTHORITY_BINDING_BLOCKED_BY_PROVENANCE_GAP · INDEPENDENT_QA_REQUIRED.
No self-approval. No push. P4 = FROZEN.
