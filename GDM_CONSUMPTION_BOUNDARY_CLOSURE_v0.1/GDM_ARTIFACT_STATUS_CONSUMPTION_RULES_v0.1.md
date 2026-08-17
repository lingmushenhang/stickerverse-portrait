# GDM_ARTIFACT_STATUS_CONSUMPTION_RULES_v0.1

MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
PARENT: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md

---

## 1. Status consumption policy (default, normative)

| STATUS / condition | Policy | Boundary decision |
|---|---|---|
| PASS | READ_AND_DISPLAY_ALLOWED | ALLOW (per consumer matrix) |
| CONDITIONAL_PASS | DISPLAY_ONLY — NOT_EXECUTION_AUTHORITY | ALLOW_DISPLAY_ONLY for HUMAN_CEO and GDM_UI READ_AND_DISPLAY only; REJECT CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY for every other consumer/operation |
| DRAFT | NOT_CONSUMABLE | REJECT STATUS_NOT_CONSUMABLE |
| UNKNOWN | NOT_CONSUMABLE | REJECT STATUS_NOT_CONSUMABLE |
| FAIL | NOT_CONSUMABLE | REJECT STATUS_NOT_CONSUMABLE |
| BLOCKED | NOT_CONSUMABLE | REJECT STATUS_NOT_CONSUMABLE |
| STALE | NOT_CURRENT_AUTHORITY | REJECT STALE_NOT_CURRENT_AUTHORITY |
| SUPERSEDED | NOT_CURRENT_AUTHORITY | REJECT SUPERSEDED_NOT_CURRENT_AUTHORITY |
| MISSING_SHA | REJECT | REJECT MISSING_SHA |
| SHA_MISMATCH | REJECT | REJECT SHA_MISMATCH |
| MISSING_PROVENANCE | REJECT | REJECT MISSING_PROVENANCE |

## 2. Interpretation rules

1. Rejection is never silently downgraded to a warning. A REJECT terminates the
   consumption request; the requesting surface must show the rejection and reason
   code. There is no "best effort" render path.
2. STALE and SUPERSEDED are currency conditions, not values of the STATUS enum:
   they live in the authority ledger (a STALE flag; a non-empty SUPERSEDED_BY,
   cross-checked between binding and ledger). For non-audit operations they are
   evaluated before status. An artifact can be PASS and still rejected because it
   is no longer current authority.
3. MISSING_SHA, SHA_MISMATCH and MISSING_PROVENANCE are binding conditions,
   evaluated before currency and status. A perfect status cannot rescue a broken
   binding.
4. UNKNOWN is a real state, not an error to be repaired by inference. An artifact
   whose status cannot be resolved from path-bound evidence is UNKNOWN and is not
   consumable. Nobody may "reasonably assume" PASS.
5. CONDITIONAL_PASS conveys zero execution authority. Displaying it requires the
   NOT_EXECUTION_AUTHORITY banner. Using it as build input, execution basis, or
   approval basis is a boundary violation.
6. The only exception to status gating AND currency gating is AUDIT_READ by
   HUMAN_CEO or CODEX_INDEPENDENT_QA (inspection of any status, including STALE
   and SUPERSEDED artifacts, always logged) — auditors must be able to examine
   exactly the artifacts nobody may consume. AUDIT_READ never bypasses binding
   validation (contract steps 6–7); audit is not a license to read unidentified
   bytes.

## 3. Counter obligations

Any run of the boundary (production or test) must be able to report:

- UNVALIDATED_ARTIFACT_CONSUMED (required = 0)
- STALE_ARTIFACT_CONSUMED (required = 0)
- SUPERSEDED_ARTIFACT_CONSUMED (required = 0)
- UNKNOWN_AUTHORITY_ACCEPTED (required = 0)
- WRITE_BOUNDARY_BYPASS (required = 0)
- PROVENANCE_BYPASS (required = 0)
- P4_PREMATURE_OPEN (required = 0)
- VALID_CONSUMPTION_MISSED (required = 0)

A nonzero value in any counter is a boundary failure, not a warning.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
