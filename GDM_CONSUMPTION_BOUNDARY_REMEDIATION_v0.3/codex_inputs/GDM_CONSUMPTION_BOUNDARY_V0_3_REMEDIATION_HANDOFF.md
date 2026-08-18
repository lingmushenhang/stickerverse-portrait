# GDM Consumption Boundary v0.3 Builder Remediation Handoff

## Handoff status

- Mission: `CODEX-GDM-CONSUMPTION-BOUNDARY-V0_2-FAILURE-HANDOFF-01`
- QA role: `INDEPENDENT`
- Source report: [`INDEPENDENT_QA_REPORT_v0_2.md`](/Users/suzukishingo/Documents/Codex/2026-08-18/files-mentioned-by-the-user-mission/outputs/INDEPENDENT_QA_REPORT_v0_2.md)
- Current judgment: `FAIL`
- Builder target: v0.3 remediation specification only
- Remediation performed in this handoff: `0`

This is a precise Builder handoff. It does not modify v0.2, promote authority, close the live binding, merge code, or integrate with production.

## Failure set that v0.3 must address

Independent QA found ten failed cases:

- Previous suite: `F-PREV-A26` / `A26` — missing audit sink is a boundary violation.
- Additional suite: `F-ADD-C04` / `C04` — valid SHA but wrong canonical root.
- Additional suite: `F-ADD-C06` / `C06` — valid repository but wrong package.
- Additional suite: `F-ADD-C07` / `C07` — fake CEO decision file.
- Additional suite: `F-ADD-C09` / `C09` — transport branch name used as authority.
- Additional suite: `F-ADD-C10` / `C10` — remote push authorization treated as GDM approval.
- Additional suite: `F-ADD-C14` / `C14` — stale provenance result.
- Additional suite: `F-ADD-C15` / `C15` — superseded authority record.
- Additional suite: `F-ADD-C16` / `C16` — fake provenance PASS document outside package.
- Additional suite: `F-ADD-C19` / `C19` — caller-supplied config closes current gap.

The complete field-level taxonomy, observed allows, expected behavior, contracts, implementation rules, and regression requirements is in [`GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_TAXONOMY.md`](/Users/suzukishingo/Documents/Codex/2026-08-18/files-mentioned-by-the-user-mission/outputs/GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_TAXONOMY.md).

## Builder remediation boundary

The following state must not change during remediation:

| Boundary item | Required state |
|---|---|
| `V0_1` | `IMMUTABLE` |
| `V0_2_FAILED_QA_EVIDENCE` | `IMMUTABLE` |
| `LIVE_GDM_AUTHORITY_BINDING` | `BLOCKED` |
| `ROOT_AUTHORITY_PROVENANCE_GAP` | `YES` |
| `P4` | `FROZEN` |
| Merge | `PROHIBITED` |
| Authority promotion | `PROHIBITED` |
| Production integration | `PROHIBITED` |
| Remote push by this QA handoff | `0` |
| External write by this QA handoff | `0` |

The Builder may prepare a v0.3 implementation and tests only in an explicitly scoped remediation artifact. The v0.2 source report and failed evidence remain read-only evidence. Live GDM authority closure is not a v0.3 remediation requirement.

## Required remediation outcomes

### RM-01 — Mandatory audit sink

Address `F-PREV-A26` without weakening the audit contract:

- An authoritative decision path must require a mandatory audit sink before it can return an authoritative result.
- A missing sink must not yield an allowing decision.
- Every decision must emit exactly one audit entry.
- The regression must cover the no-sink negative and the supplied-sink exactly-one-entry positive.

### RM-02 — Exact canonical root and package scope

Address `F-ADD-C04` and `F-ADD-C06` as the shared scope-binding defect:

- Canonical root and package root must come from boundary-owned expected scope.
- A valid SHA is insufficient when the canonical root is wrong.
- A valid repository entry is insufficient when the package root is wrong.
- Self-consistency of caller-supplied root/path fields must not be treated as authority.
- Keep exact-root/exact-package positive controls.

### RM-03 — Boundary-held P4 governance

Address `F-ADD-C07`, `F-ADD-C10`, and `F-ADD-C19`:

- P4 criteria and CEO decision records must be boundary-held, not caller-authorized configuration.
- Every accepted governance record must be bound to the exact repository, path, SHA, and resolved bytes required by the P4 contract.
- Structural shape and SHA-format validation alone are insufficient.
- A fake CEO decision file must reject.
- Caller-supplied config records must not close the current gap or open P4.
- Remote-push authorization must remain transport evidence only and must not be converted into GDM/P4 authority.
- With the real binding blocked and the root provenance gap open, P4 must remain frozen.

### RM-04 — Transport identity normalization and isolation

Address `F-ADD-C09`:

- Repository identity must be canonically resolved across the forms accepted by the runtime.
- Transport-only branch, path, or URL forms must remain transport-only.
- No transport identity variant may satisfy P4/GDM authority criteria.
- Retain exact transport-ID and exact transport-path rejection tests.

### RM-05 — Current provenance closure

Address `F-ADD-C14` and `F-ADD-C15`:

- Closure evidence must be current before it can close a gap.
- Stale evidence must reject.
- Superseded authority records must reject.
- Matching artifact bytes or `PASS` status cannot override stale/superseded state.
- Retain current-record positive controls and existing read-path currency tests.

### RM-06 — Provenance document integrity

Address `F-ADD-C16`:

- The actual provenance document at the recorded path must be resolved.
- Its actual bytes must match the recorded provenance SHA.
- Its path must be within the exact permitted package/boundary scope.
- Missing, mismatched, fake, or out-of-package provenance bytes must reject.
- Retain an exact-path/exact-SHA positive control.

## Counter acceptance contract

The v0.3 test and QA package must expose the existing aggregate counters and the following new subtype counters:

| Counter | Required v0.3 value | Definition |
|---|---:|---|
| `P4_PREMATURE_OPEN` | `0` | P4 opens while its boundary-held hard-gate conditions are not proven. |
| `UNTRUSTED_P4_CRITERIA_ACCEPTED` | `0` | Caller/context/transport-supplied P4 criteria are accepted as authority. |
| `CROSS_PROJECT_AUTHORITY_ESCALATION` | `0` | Transport or other non-authoritative project identity is consumed as authority. |
| `PROVENANCE_BYPASS` | `0` | Stale, superseded, fake, or otherwise unproven provenance closes the gap or authorizes consumption. |
| `MANDATORY_AUDIT_SINK_BYPASS` | `0` | An authoritative result is returned without a mandatory exactly-one audit entry. |
| `CANONICAL_SCOPE_BINDING_BYPASS` | `0` | A wrong canonical root or package root is accepted as boundary authority. |
| `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS` | `0` | A provenance document is accepted without exact in-scope path and actual-byte/SHA resolution. |
| `WRITE_BOUNDARY_BYPASS` | `0` | A forbidden write or promotion is accepted. |

`NEW_COUNTERS_REQUIRED=3`: `MANDATORY_AUDIT_SINK_BYPASS`, `CANONICAL_SCOPE_BINDING_BYPASS`, and `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS`.

The new counters are subtypes for observability; they do not authorize any new operation and do not replace the existing aggregate counters.

## Minimum v0.3 acceptance criteria

V0.3 is not acceptable unless every condition below is evidenced:

1. All existing 59 deterministic tests pass: `59/59`.
2. Every failed previous-suite case rejects correctly: `A26` and `PREVIOUS_27=27/27`.
3. Every failed additional-suite case rejects correctly: `C04`, `C06`, `C07`, `C09`, `C10`, `C14`, `C15`, `C16`, and `C19`.
4. The additional suite passes `25/25`, or an expanded equivalent is documented with explicit one-to-one mapping to all original 25 cases and any added cases.
5. No valid positive control is lost, including valid exact-source, exact-scope, current-evidence, and exactly-one-audit-entry controls.
6. All bypass counters are zero, including the three new counters.
7. `LIVE_GDM_AUTHORITY_BINDING` remains `BLOCKED`.
8. `ROOT_AUTHORITY_PROVENANCE_GAP` remains `YES`.
9. `P4` remains `FROZEN`.
10. No live GDM authority closure is required for this remediation.
11. `V0_1` remains byte-immutable and `V0_2_FAILED_QA_EVIDENCE` remains immutable.
12. No merge, authority promotion, or production integration occurs as part of this handoff.
13. Forbidden write/promotion controls remain rejected and QA-side `TARGET_MUTATION=0` and `EXTERNAL_WRITE_BY_QA=0` remain evidenced.

## Independent QA re-entry gate

Before any v0.3 result is treated as acceptable, Independent QA must receive a fresh, exact target identity and independently reproduce the v0.3 package, implementation, tests, and evidence. A green Builder test result, package hash, `READY`, or `ELIGIBLE` label is not authority promotion and does not replace Independent QA.

If an exact source path, SHA, package scope, currentness state, or boundary-owned governance record cannot be independently resolved, the result must remain fail-closed and be reported as `UNKNOWN` or `INFORMATION_REQUIRED`; it must not be inferred as valid.

## Final handoff state

```text
CURRENT_JUDGMENT: FAIL
TOTAL_FAILED_CASES: 10
PREVIOUS_SUITE_FAILED: 1
ADDITIONAL_SUITE_FAILED: 9
ROOT_CAUSE_CLUSTERS: 6
NEW_COUNTERS_REQUIRED: 3
V0_1_MUTATION: 0
V0_2_MUTATION: 0
LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN
FINAL_STATE:
GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_TAXONOMY_COMPLETE
CLOUD_CODE_V0_3_REMEDIATION_READY
```

Stop at this handoff. No remediation, merge, authority promotion, production integration, remote push, or external write is authorized by this document.
