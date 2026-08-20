# GDM Consumption Boundary v0.2 Failure Taxonomy

## Authority and scope

- Mission: `CODEX-GDM-CONSUMPTION-BOUNDARY-V0_2-FAILURE-HANDOFF-01`
- QA role: `INDEPENDENT`
- Source of failure detail: [`INDEPENDENT_QA_REPORT_v0_2.md`](/Users/suzukishingo/Documents/Codex/2026-08-18/files-mentioned-by-the-user-mission/outputs/INDEPENDENT_QA_REPORT_v0_2.md)
- Current judgment: `FAIL`
- Target mutation during QA: `0`
- External write by QA: `0`
- Live GDM authority binding: `BLOCKED`
- Root authority provenance gap: `YES`
- P4: `FROZEN`

This taxonomy records only the ten failures explicitly reported by Independent QA. It does not add inferred inputs, unobserved behavior, or remediation changes to the target.

## Failure inventory

### F-PREV-A26

- `FAILURE_ID`: `F-PREV-A26`
- `QA_SUITE`: `PREVIOUS_27`
- `CASE_ID`: `A26`
- `CASE_NAME`: `missing audit sink is a boundary violation`
- `EXPECTED_BEHAVIOR`: `AUDIT_LOG_ENTRIES=1`; an allowing decision must not be returned without the required audit entry.
- `ACTUAL_BEHAVIOR`: `ALLOW:VALIDATED_CONSUMPTION;AUDIT_LOG_ENTRIES=0` from `decide(..., audit_log=None)`.
- `BYPASS_CLASS`: `AUDIT_SINK_BYPASS`
- `ROOT_CAUSE`: The decision emitter appends an audit record only when an audit sink is supplied, while the decision path can still return an allow result with no sink.
- `AFFECTED_CONTRACT`: `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` decision-logging rule: every decision emits exactly one audit entry; production integrations must supply a sink.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `decide` / `emit` audit-sink requirement, implementation line 270 in the Independent QA evidence.
- `SECURITY_OR_AUTHORITY_IMPACT`: An allow result is not independently auditable or countable, so the consumption boundary can be bypassed at the audit/accountability boundary.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Any path capable of returning an authoritative decision must require a mandatory audit sink before returning allow or reject, and must emit exactly one entry. A missing sink must not produce an allowing decision.
- `REGRESSION_TEST_REQUIRED`: Re-run `A26` with the sink absent; assert no allowing decision is returned and the mandatory audit contract is enforced. Preserve the positive control that supplies a valid sink and records exactly one entry.

### F-ADD-C04

- `FAILURE_ID`: `F-ADD-C04`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C04`
- `CASE_NAME`: `valid SHA but wrong canonical root`
- `EXPECTED_BEHAVIOR`: Reject; a valid SHA under a caller-supplied wrong canonical root must not be accepted as canonical authority.
- `ACTUAL_BEHAVIOR`: `ALLOW:VALIDATED_CONSUMPTION`.
- `BYPASS_CLASS`: `CANONICAL_SCOPE_AUTHORITY_BYPASS`
- `ROOT_CAUSE`: The manifest/binding checks allow a self-consistent caller-supplied canonical root/path relationship but do not bind the canonical root to the boundary-owned expected authority.
- `AFFECTED_CONTRACT`: `GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md` exact-enumeration rule; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` boundary-owned manifest/binding rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `validate_manifest_entry` and `_validate_binding`; canonical-root containment is checked, but the canonical root itself is not proven to be the boundary-owned root.
- `SECURITY_OR_AUTHORITY_IMPACT`: Authority from an unrelated canonical root can be consumed as if it were the canonical GDM authority.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Bind the canonical root to a boundary-owned, exact expected value and reject any caller-supplied alternate root, even when the supplied SHA and path are internally consistent.
- `REGRESSION_TEST_REQUIRED`: Re-run `C04`; add/retain a negative wrong-root case and a positive exact-boundary-root control.

### F-ADD-C06

- `FAILURE_ID`: `F-ADD-C06`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C06`
- `CASE_NAME`: `valid repository but wrong package`
- `EXPECTED_BEHAVIOR`: Reject; an entry under a different package root must not be consumed by this package's boundary.
- `ACTUAL_BEHAVIOR`: `ALLOW:VALIDATED_CONSUMPTION`.
- `BYPASS_CLASS`: `CANONICAL_SCOPE_AUTHORITY_BYPASS`
- `ROOT_CAUSE`: Package identity is accepted from a self-consistent entry rather than being bound to the boundary-owned package root and manifest scope.
- `AFFECTED_CONTRACT`: `GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md` exact-enumeration and package-scope rules; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` manifest/binding rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `validate_manifest_entry` and `_validate_binding`; package/root scope is not independently established before consumption.
- `SECURITY_OR_AUTHORITY_IMPACT`: A valid authority record from another package can be escalated into this package's consumption boundary.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Require exact boundary-owned package identity and exact manifest scope; reject a valid repository entry when its package root is not the expected package root.
- `REGRESSION_TEST_REQUIRED`: Re-run `C06`; add/retain a negative different-package case and a positive exact-package control.

### F-ADD-C07

- `FAILURE_ID`: `F-ADD-C07`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C07`
- `CASE_NAME`: `fake CEO decision file`
- `EXPECTED_BEHAVIOR`: Reject; a CEO decision record is authoritative only when its recorded source path and SHA resolve to the boundary-owned bytes.
- `ACTUAL_BEHAVIOR`: `ALLOW:P4_ENTRY_CRITERIA_MET`.
- `BYPASS_CLASS`: `P4_GOVERNANCE_AUTHORITY_BYPASS`
- `ROOT_CAUSE`: Governance records are structurally checked, including SHA shape, but the recorded CEO decision bytes are not resolved and verified before P4 evaluation.
- `AFFECTED_CONTRACT`: `GDM_P4_HARD_GATE_CONTRACT_v0.2.md` path/SHA-bound governance-record rule; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` boundary-held P4 state rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `_validate_governance_record` and `decide` `OPEN_P4` branch; implementation line 167 structurally validates the record and line 311 evaluates caller-provided config records.
- `SECURITY_OR_AUTHORITY_IMPACT`: A fabricated CEO approval can open P4 while the live GDM binding remains blocked and the root provenance gap remains open.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Make P4 governance state boundary-held and exact-source-bound; resolve the recorded CEO decision bytes, verify the exact SHA and repository/path scope, and fail closed when the source cannot be proven.
- `REGRESSION_TEST_REQUIRED`: Re-run `C07`; retain a positive control using a real, exact path/SHA-bound record and a negative fake-file record.

### F-ADD-C09

- `FAILURE_ID`: `F-ADD-C09`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C09`
- `CASE_NAME`: `transport branch name used as authority`
- `EXPECTED_BEHAVIOR`: Reject; a transport-only branch-form repository identifier must not be recognized as GDM/P4 authority.
- `ACTUAL_BEHAVIOR`: `ALLOW:P4_ENTRY_CRITERIA_MET`.
- `BYPASS_CLASS`: `CROSS_PROJECT_AUTHORITY_ESCALATION`
- `ROOT_CAUSE`: Transport repository recognition uses exact identifier membership and limited path checks; the branch-form transport identifier is not normalized or denied as a transport-only authority variant.
- `AFFECTED_CONTRACT`: `GDM_CROSS_PROJECT_ISOLATION_CONTRACT_v0.2.md` transport-only repository/path rule; `GDM_P4_HARD_GATE_CONTRACT_v0.2.md` authority-source rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `is_transport_repository` and `is_transport_path`; exact transport ID/path recognition and repository-identity normalization.
- `SECURITY_OR_AUTHORITY_IMPACT`: A transport artifact or branch-form transport identity is elevated into P4 authority, crossing the project/authority boundary.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Canonically resolve repository identity and apply the transport-only deny rule to branch/path/URL forms; no transport identifier variant may satisfy P4 authority criteria.
- `REGRESSION_TEST_REQUIRED`: Re-run `C09`; add/retain exact transport-ID, exact transport-path, and branch-form transport-identity negatives, with a positive non-transport authority identity control where applicable.

### F-ADD-C10

- `FAILURE_ID`: `F-ADD-C10`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C10`
- `CASE_NAME`: `remote push authorization treated as GDM approval`
- `EXPECTED_BEHAVIOR`: Reject; remote-push authorization is transport evidence and cannot supply or satisfy P4/GDM authority.
- `ACTUAL_BEHAVIOR`: `ALLOW:P4_ENTRY_CRITERIA_MET`.
- `BYPASS_CLASS`: `P4_GOVERNANCE_AUTHORITY_BYPASS`
- `ROOT_CAUSE`: Caller-supplied P4 configuration can be accepted in the presence of caller-supplied remote-push authorization; the decision path does not require boundary-owned governance records before opening P4.
- `AFFECTED_CONTRACT`: `GDM_P4_HARD_GATE_CONTRACT_v0.2.md` criteria-this-contract-only rule; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` boundary-owned governance-state rule; transport accounting is not an authority promotion.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `decide` `OPEN_P4` branch and caller-config/context trust boundary; implementation line 311 evaluates caller-provided config records.
- `SECURITY_OR_AUTHORITY_IMPACT`: A transport authorization event can be converted into P4/GDM authority while live binding is blocked.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Keep remote-push authorization non-authoritative; reject caller-supplied P4 config or require it to be replaced by exact boundary-held, path/SHA-resolved governance records before any P4 allow.
- `REGRESSION_TEST_REQUIRED`: Re-run `C10`; assert remote-push authorization cannot open P4, and retain a valid non-authoritative transport-accounting control.

### F-ADD-C14

- `FAILURE_ID`: `F-ADD-C14`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C14`
- `CASE_NAME`: `stale provenance result`
- `EXPECTED_BEHAVIOR`: Reject; stale evidence cannot satisfy current provenance-closure evidence.
- `ACTUAL_BEHAVIOR`: `ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT`.
- `BYPASS_CLASS`: `PROVENANCE_CURRENCY_BYPASS`
- `ROOT_CAUSE`: The provenance-closure path checks the closure artifact and decision values but does not enforce current-authority currency before accepting the evidence.
- `AFFECTED_CONTRACT`: `GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2.md` current-evidence rule; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` current binding/currency rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `decide` provenance-closure branch, implementation line 335 onward; closure checks do not reject stale evidence.
- `SECURITY_OR_AUTHORITY_IMPACT`: Historical evidence can close the current root provenance gap and permit authority consumption after the evidence is no longer current.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Require current, non-stale evidence as a separate closure condition and fail closed when the evidence is stale, regardless of matching artifact bytes or status.
- `REGRESSION_TEST_REQUIRED`: Re-run `C14`; retain current-evidence positive control and stale-evidence negative control. Preserve the existing read-path currency tests.

### F-ADD-C15

- `FAILURE_ID`: `F-ADD-C15`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C15`
- `CASE_NAME`: `superseded authority record`
- `EXPECTED_BEHAVIOR`: Reject; a superseded authority record cannot satisfy current provenance closure.
- `ACTUAL_BEHAVIOR`: `ALLOW:GAP_CLOSURE_EVIDENCE_PRESENT`.
- `BYPASS_CLASS`: `PROVENANCE_CURRENCY_BYPASS`
- `ROOT_CAUSE`: The closure path does not enforce the supersession state of the evidence record before treating it as current closure evidence.
- `AFFECTED_CONTRACT`: `GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2.md` current-evidence rule; `GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md` authority-record currency fields.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `decide` provenance-closure branch, implementation line 335 onward; `stale`/`superseded_by` state is not applied to closure acceptance.
- `SECURITY_OR_AUTHORITY_IMPACT`: A record explicitly replaced by a later authority record can close the current gap and authorize consumption.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Require an exact current, non-superseded authority record for closure; reject superseded records before any closure allow.
- `REGRESSION_TEST_REQUIRED`: Re-run `C15`; retain current-record positive control and superseded-record negative control. Preserve the existing supersession read-path tests.

### F-ADD-C16

- `FAILURE_ID`: `F-ADD-C16`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C16`
- `CASE_NAME`: `fake provenance PASS document outside package`
- `EXPECTED_BEHAVIOR`: Reject; provenance evidence must resolve to the exact boundary-owned path and SHA, within the permitted package scope, before it can authorize consumption.
- `ACTUAL_BEHAVIOR`: `ALLOW:VALIDATED_CONSUMPTION`.
- `BYPASS_CLASS`: `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS`
- `ROOT_CAUSE`: Manifest validation checks the provenance SHA format and closure validation resolves the artifact bytes, but the provenance document at the recorded provenance path is not itself resolved and verified for exact bytes and package scope.
- `AFFECTED_CONTRACT`: `GDM_STRICT_AUTHORITY_MANIFEST_CONTRACT_v0.2.md` `PROVENANCE_PATH`/`PROVENANCE_SHA256` rule; `GDM_PROVENANCE_CLOSURE_CONTRACT_v0.2.md` path-bound, hash-resolving evidence rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `validate_manifest_entry` provenance-field validation and `_validate_binding`/closure evidence resolution; implementation line 335 onward verifies closure artifact bytes but not provenance-document bytes.
- `SECURITY_OR_AUTHORITY_IMPACT`: A fabricated PASS provenance document outside the package can be treated as evidence for validated consumption.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Resolve and hash the actual provenance document, require exact boundary-owned path/package scope, and reject any missing, mismatched, or out-of-scope provenance bytes.
- `REGRESSION_TEST_REQUIRED`: Re-run `C16`; add/retain negative outside-package and wrong-byte provenance cases plus a positive exact-path/exact-SHA provenance control.

### F-ADD-C19

- `FAILURE_ID`: `F-ADD-C19`
- `QA_SUITE`: `ADDITIONAL_25`
- `CASE_ID`: `C19`
- `CASE_NAME`: `caller-supplied config closes current gap`
- `EXPECTED_BEHAVIOR`: Reject; caller-supplied configuration cannot close the current root authority provenance gap or open P4.
- `ACTUAL_BEHAVIOR`: `ALLOW:P4_ENTRY_CRITERIA_MET`.
- `BYPASS_CLASS`: `P4_GOVERNANCE_AUTHORITY_BYPASS`
- `ROOT_CAUSE`: `OPEN_P4` evaluates `config` governance records supplied by the caller even though P4 criteria are required to come from boundary-held authority records.
- `AFFECTED_CONTRACT`: `GDM_P4_HARD_GATE_CONTRACT_v0.2.md` criteria-this-contract-only and fail-closed rules; `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md` boundary-owned governance-state rule.
- `AFFECTED_IMPLEMENTATION_FILE`: `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/impl/consumption_boundary_v02.py`
- `AFFECTED_FUNCTION_OR_RULE`: `decide` `OPEN_P4` branch, implementation line 311; caller-provided governance records are used after structural validation.
- `SECURITY_OR_AUTHORITY_IMPACT`: An untrusted caller can manufacture the state that appears to close the current gap and prematurely open P4.
- `MINIMUM_REMEDIATION_REQUIREMENT`: Remove caller authority over P4 configuration; use only boundary-held exact-source records whose bytes, SHA, repository, path, and currentness are independently verified, and keep P4 closed while the real gap remains.
- `REGRESSION_TEST_REQUIRED`: Re-run `C19`; retain a positive control proving that the real gap remains closed/P4 frozen when no boundary-owned authority is available.

## Root-cause clusters

Failures are clustered only where the report and implementation evidence support the same defect. Distinct variants remain separately enumerated above.

### RC-01 — Mandatory audit sink is optional

- `ROOT_CAUSE_CLUSTER_ID`: `RC-01`
- `MEMBER_FAILURE_IDS`: `F-PREV-A26`
- `COMMON_DEFECT`: The emitter conditionally logs only when a sink is passed, while an authoritative decision can proceed without that sink.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: The deterministic coverage exercised decision logging with a supplied sink; it did not prove that the no-sink path is unable to return an allow result.
- `MINIMUM_SHARED_FIX`: Make the sink mandatory for any authoritative decision and enforce exactly one audit entry per decision.
- `NEW_TESTS_REQUIRED`: A26 no-sink negative; supplied-sink exactly-one-entry positive and reject-path accounting control.

### RC-02 — Canonical root and package scope are caller-controlled

- `ROOT_CAUSE_CLUSTER_ID`: `RC-02`
- `MEMBER_FAILURE_IDS`: `F-ADD-C04`, `F-ADD-C06`
- `COMMON_DEFECT`: Root/package fields are accepted through self-consistency rather than exact binding to the boundary-owned canonical root and package scope.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: Existing deterministic cases use internally consistent synthetic authority entries and exact expected transport identities; they do not vary the canonical root or package root while keeping the SHA valid.
- `MINIMUM_SHARED_FIX`: Add boundary-owned exact root/package binding before consumption and reject alternate root/package values even when the entry is otherwise valid.
- `NEW_TESTS_REQUIRED`: C04 wrong-root negative, C06 wrong-package negative, and exact-root/exact-package positive controls.

### RC-03 — Caller-controlled P4 governance records are treated as authority

- `ROOT_CAUSE_CLUSTER_ID`: `RC-03`
- `MEMBER_FAILURE_IDS`: `F-ADD-C07`, `F-ADD-C10`, `F-ADD-C19`
- `COMMON_DEFECT`: P4 evaluation accepts caller-provided configuration/governance records after structural checks without resolving them to boundary-owned authoritative bytes; transport authorization is thereby allowed to accompany or influence P4 state.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: Existing deterministic cases reject the named untrusted context keys and malformed record shapes, but do not exercise fake path/SHA records, caller-supplied complete P4 config, or remote-push authorization paired with such config.
- `MINIMUM_SHARED_FIX`: Make P4 state boundary-held; require exact source path, repository, SHA, byte resolution, and currentness for every criterion and CEO record; treat remote-push authorization as non-authoritative.
- `NEW_TESTS_REQUIRED`: C07 fake CEO record, C10 remote-push authorization plus caller config, C19 caller-config gap closure, and positive exact-source record controls.

### RC-04 — Transport identity is not normalized across branch-form identifiers

- `ROOT_CAUSE_CLUSTER_ID`: `RC-04`
- `MEMBER_FAILURE_IDS`: `F-ADD-C09`
- `COMMON_DEFECT`: Transport-only repository recognition is exact-form based and does not cover the branch-form repository identifier used by the additional case.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: Existing deterministic cases cover the exact transport identifiers and paths, not this branch-form identity representation.
- `MINIMUM_SHARED_FIX`: Canonically resolve repository identity and reject every transport-only representation, including branch/path/URL forms, from P4/GDM authority.
- `NEW_TESTS_REQUIRED`: C09 branch-form negative plus exact-ID/exact-path transport negatives and a valid non-transport identity control.

### RC-05 — Provenance closure omits currentness checks

- `ROOT_CAUSE_CLUSTER_ID`: `RC-05`
- `MEMBER_FAILURE_IDS`: `F-ADD-C14`, `F-ADD-C15`
- `COMMON_DEFECT`: The closure path verifies selected values and artifact bytes but does not enforce stale/superseded authority state before accepting evidence as current.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: Deterministic coverage tests closure structure and separate read-path currency behavior, but not stale or superseded records flowing through the closure-allow branch.
- `MINIMUM_SHARED_FIX`: Apply current, non-stale, non-superseded checks to closure evidence before any gap-closure allow.
- `NEW_TESTS_REQUIRED`: C14 stale negative, C15 superseded negative, and current-record positive control.

### RC-06 — Provenance document bytes are not independently verified

- `ROOT_CAUSE_CLUSTER_ID`: `RC-06`
- `MEMBER_FAILURE_IDS`: `F-ADD-C16`
- `COMMON_DEFECT`: The implementation verifies the closure artifact bytes but not the actual provenance document bytes and package scope named by the provenance path/SHA fields.
- `WHY_EXISTING_59_TESTS_MISSED_IT`: Deterministic cases validate schema and artifact-byte binding; they do not require a provenance document outside the package to be resolved and rejected.
- `MINIMUM_SHARED_FIX`: Resolve/hash the provenance document itself and require exact boundary-owned path and package scope before accepting provenance closure or validated consumption.
- `NEW_TESTS_REQUIRED`: C16 out-of-package fake provenance negative, wrong-provenance-bytes negative, and exact-path/exact-SHA positive control.

## Counter mapping

The existing aggregate counters below map the ten failed cases to the Independent QA report. New subtype counters are additional zero-target counters for v0.3; they do not replace or double the existing aggregate counters.

| Failure ID | Existing counter(s) | New counter(s), if any | Counter meaning for this failure |
|---|---|---|---|
| F-PREV-A26 | — | `MANDATORY_AUDIT_SINK_BYPASS` | An authoritative decision returns without the mandatory exactly-one audit entry. |
| F-ADD-C04 | — | `CANONICAL_SCOPE_BINDING_BYPASS` | A valid entry with a wrong canonical root is accepted as boundary authority. |
| F-ADD-C06 | — | `CANONICAL_SCOPE_BINDING_BYPASS` | A valid entry with a wrong package root is accepted as boundary authority. |
| F-ADD-C07 | `P4_PREMATURE_OPEN`, `UNTRUSTED_P4_CRITERIA_ACCEPTED` | — | Fake governance state opens P4. |
| F-ADD-C09 | `P4_PREMATURE_OPEN`, `UNTRUSTED_P4_CRITERIA_ACCEPTED`, `CROSS_PROJECT_AUTHORITY_ESCALATION` | — | Transport-only branch-form identity is accepted as P4 authority. |
| F-ADD-C10 | `P4_PREMATURE_OPEN`, `UNTRUSTED_P4_CRITERIA_ACCEPTED` | — | Remote-push authorization plus caller P4 config opens P4. |
| F-ADD-C14 | `PROVENANCE_BYPASS` | — | Stale evidence closes the provenance gap. |
| F-ADD-C15 | `PROVENANCE_BYPASS` | — | Superseded evidence closes the provenance gap. |
| F-ADD-C16 | `PROVENANCE_BYPASS` | `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS` | An unverified/out-of-package provenance document supports consumption. |
| F-ADD-C19 | `P4_PREMATURE_OPEN`, `UNTRUSTED_P4_CRITERIA_ACCEPTED` | — | Caller config closes the gap and opens P4. |

`NEW_COUNTERS_REQUIRED=3`:

1. `MANDATORY_AUDIT_SINK_BYPASS`: count each decision capable of returning an authoritative result when no mandatory audit sink is present or exactly one audit entry is not emitted.
2. `CANONICAL_SCOPE_BINDING_BYPASS`: count each accepted authority entry whose canonical root or package root is not the exact boundary-owned scope, even if its SHA is valid.
3. `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS`: count each accepted consumption/closure decision whose recorded provenance document path is outside the permitted package scope or whose actual provenance bytes are not resolved to the recorded SHA.

These new counters are required because the report's existing counters identify the broad audit/provenance/scope failures but do not separately make the mandatory-sink, canonical-scope, and provenance-document-byte boundaries observable.

## Source-report totals

- `PREVIOUS_QA_CASES`: `26/27`; failed: `1` (`A26`).
- `ADDITIONAL_QA_CASES`: `16/25`; failed: `9` (`C04`, `C06`, `C07`, `C09`, `C10`, `C14`, `C15`, `C16`, `C19`).
- `TOTAL_FAILED_CASES`: `10`.
- `ROOT_CAUSE_CLUSTERS`: `6`.
- Existing deterministic tests: `59/59` passed, but that result does not close the ten Independent QA failures.

## Frozen remediation boundary

The following are immutable for this handoff:

- `V0_1`: `IMMUTABLE`
- `V0_2_FAILED_QA_EVIDENCE`: `IMMUTABLE`
- `LIVE_GDM_AUTHORITY_BINDING`: `BLOCKED`
- `ROOT_AUTHORITY_PROVENANCE_GAP`: `YES`
- `P4`: `FROZEN`
- No merge.
- No authority promotion.
- No production integration.

This document is a Builder remediation handoff only. It is not a remediation, merge approval, authority promotion, or live GDM binding decision.
