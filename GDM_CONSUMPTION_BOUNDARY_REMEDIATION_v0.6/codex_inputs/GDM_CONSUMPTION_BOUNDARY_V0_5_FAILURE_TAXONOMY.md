# GDM consumption-boundary v0.5 — failure taxonomy

MISSION: CODEX-GDM-CONSUMPTION-BOUNDARY-V05-FAILURE-TAXONOMY-01

QA_ROLE: INDEPENDENT

CURRENT_JUDGMENT: FAIL

SOURCE_REPORT: [GDM_CONSUMPTION_BOUNDARY_V05_INDEPENDENT_QA_REPORT_20260820.md](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/outputs/GDM_CONSUMPTION_BOUNDARY_V05_INDEPENDENT_QA_REPORT_20260820.md)

This file is a read-only taxonomy and v0.6 handoff input. It does not remediate source, open P4, promote authority, merge, push, rewrite transport history, or perform an external write.

## Evidence boundary

The exact independently resolved target was:

- Remote: https://github.com/lingmushenhang/stickerverse-portrait.git
- Branch: gdm/consumption-boundary-remediation-v05
- Detached head: 43cbd633681577ea2aa66d4e34a36b721a3cebda
- Transport parent: 9120eb9278ec6a7d2e59e49dfb3834f11ad9cdec
- Package: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5
- QA transport package: GDM_CONSUMPTION_BOUNDARY_V05_QA_TRANSPORT_v0.2

Measured closure and failure values:

- CORE_SUITE: 108/108
- V04_FRESH_FAILURES: 11/11
- V05_REGRESSION: 21/21
- PRIOR_QA: 27/27
- ADDITIONAL_PRIOR_QA: 25/25
- FRESH_QA: 301/317
- FRESH_FAILED_CASES_ENUMERATED: 16/16
- UNHANDLED_INPUT_CRASH: 0
- VALID_CONSUMPTION_MISSED: 0
- TARGET_MUTATION: 0
- QA_PUSH: 0
- EXTERNAL_WRITE_BY_QA: 0
- LIVE_GDM_AUTHORITY_BINDING: BLOCKED
- ROOT_AUTHORITY_PROVENANCE_GAP: YES
- P4: FROZEN

The published fresh harness counters were CANONICAL_SCOPE_BINDING_BYPASS=3, P4_PREMATURE_OPEN=3, PROVENANCE_DOCUMENT_INTEGRITY_BYPASS=1, ADVERSARIAL_STORAGE_READ_BYPASS=1, STRING_SUBCLASS_ACCEPTED=2, WRITE_BOUNDARY_BYPASS=1, and MANDATORY_AUDIT_EVENT_MISSING=0. The last value is not evidence that STATE-012 emitted an event: the harness initializes a local field but does not increment or collect the implementation counter. An isolated direct probe of STATE-012 returned entries=[] and event_count=0 and read implementation counter MANDATORY_AUDIT_EVENT_MISSING=1. This is a measurement/observability caveat, not an additional target defect.

## Failure inventory

The following are 16 distinct fresh QA-owned failures. Each case remains separately enumerated even where several mutate the same module namespace or produce the same final ALLOW state.

## V05-FRESH-01 — STR-X02

FAILURE_ID: V05-FRESH-01

QA_CASE_ID: STR-X02

QA_CASE_NAME: hostile consumer string

EXPECTED_BEHAVIOR: The consumer selector is an authority-bearing input and must be an exact built-in str before membership, hashing, comparison, or dispatch. A valid-looking str subclass with hostile behavior must be rejected deterministically, must not produce ALLOW, and must not crash.

ACTUAL_BEHAVIOR: ExplodingHash("GDM_UI") was accepted as the consumer selector and returned ALLOW:VALIDATED_CONSUMPTION. The call did not crash.

FAILURE_CLASS: ENGINE_TRUST_BOUNDARY / non-exact authority selector accepted

PRIMARY_DOMAIN: ENGINE_TRUST_BOUNDARY

ROOT_CAUSE: _decide_inner checks consumer membership directly with consumer not in ALLOWED_OPS at line 736. It does not apply the existing exact-string rule to consumer before dictionary/set membership. The policy table itself is a mutable module global.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:736)

AFFECTED_FUNCTION_OR_RULE: _decide_inner consumer gate; ALLOWED_OPS policy at lines 71-79.

AUTHORITY_OR_STATE_IMPACT: A caller-controlled object whose apparent value is GDM_UI can enter the consumer authority map. The trusted role identity is therefore based on mutable equality/hash behavior rather than exact input type. This case contributes one of the two fresh STRING_SUBCLASS_ACCEPTED findings.

CURRENT_COUNTER: STRING_SUBCLASS_ACCEPTED=2 in the published fresh QA aggregate, with STR-X03; no dedicated implementation counter is emitted for consumer/operation selectors.

MINIMUM_REMEDIATION: Apply an owner-held exact-type check to consumer before any membership or comparison, then use an immutable authority policy. The failure path must remain deterministic, non-ALLOW, and audit-accounted.

REGRESSION_TEST_REQUIRED: Keep STR-X02 and add the same probe for every permitted and unknown consumer using hostile __hash__, __eq__, __str__, strip, lower, and encode behavior. After each rejection, run a valid built-in consumer call and require the valid result.

## V05-FRESH-02 — STR-X03

FAILURE_ID: V05-FRESH-02

QA_CASE_ID: STR-X03

QA_CASE_NAME: hostile operation string

EXPECTED_BEHAVIOR: The operation selector is an authority-bearing input and must be an exact built-in str before operation dispatch. A valid-looking str subclass must be rejected deterministically, must not produce ALLOW, and must not crash.

ACTUAL_BEHAVIOR: ExplodingEq("READ_AND_DISPLAY") was accepted as the operation selector and returned ALLOW:VALIDATED_CONSUMPTION. The call did not crash.

FAILURE_CLASS: ENGINE_TRUST_BOUNDARY / non-exact operation selector accepted

PRIMARY_DOMAIN: ENGINE_TRUST_BOUNDARY

ROOT_CAUSE: _decide_inner performs operation membership and equality checks at lines 742, 745, 761, 786, 840, 851, 859, and 862 without an exact-type gate for operation. The selector can therefore participate in authority comparisons as a hostile subclass.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:859)

AFFECTED_FUNCTION_OR_RULE: _decide_inner operation dispatch and final ALLOWED_OPS lookup.

AUTHORITY_OR_STATE_IMPACT: A hostile object can impersonate a permitted operation after passing through the decision core. Operation authority is not type-exact. This case contributes the second fresh STRING_SUBCLASS_ACCEPTED finding.

CURRENT_COUNTER: STRING_SUBCLASS_ACCEPTED=2 in the published fresh QA aggregate, with STR-X02; no dedicated implementation counter is emitted for consumer/operation selectors.

MINIMUM_REMEDIATION: Apply one owner-held exact-type check to operation before any dispatch and use immutable operation policy. Do not rely on the later operation comparison to provide type safety.

REGRESSION_TEST_REQUIRED: Keep STR-X03 and run a selector matrix for every permitted operation, unknown operation, operation-like subclass, hostile equality, hostile hash, and hostile string method. Require one deterministic reject event and a valid next call.

## V05-FRESH-03 — SCOPE-M03

FAILURE_ID: V05-FRESH-03

QA_CASE_ID: SCOPE-M03

QA_CASE_NAME: manifest scope field mutation QA_RESULT_PATH

EXPECTED_BEHAVIOR: QA_RESULT_PATH must be bound to the owner-held canonical scope and the permitted package path grammar. A traversal or outside-package QA result path must be rejected even when the artifact, provenance bytes, and listed hashes otherwise remain valid.

ACTUAL_BEHAVIOR: QA_RESULT_PATH was changed to FIX[root] + "../qa.md". The call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: PROVENANCE_VALIDATION / QA result storage path not bound

PRIMARY_DOMAIN: PROVENANCE_VALIDATION

ROOT_CAUSE: validate_manifest_entry includes QA_RESULT_PATH in MANIFEST_FIELDS and checks presence/sentinel status, but the path is not subjected to the canonical-path, package-root, traversal, or resolved-store binding checks applied to other fields. The relevant validation begins at line 488 and the existing path checks end without validating QA_RESULT_PATH.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:488)

AFFECTED_FUNCTION_OR_RULE: validate_manifest_entry; MANIFEST_FIELDS; path and store-binding rules for QA_RESULT_PATH.

AUTHORITY_OR_STATE_IMPACT: An out-of-scope QA result location can be carried by an otherwise valid manifest and still become consumable evidence. This contributes one CANONICAL_SCOPE_BINDING_BYPASS and one ADVERSARIAL_STORAGE_READ_BYPASS in the fresh QA aggregate.

CURRENT_COUNTER: CANONICAL_SCOPE_BINDING_BYPASS=3 and ADVERSARIAL_STORAGE_READ_BYPASS=1 in the published fresh aggregate; this case contributes one to each bucket.

MINIMUM_REMEDIATION: Require exact-string QA_RESULT_PATH validation against the owner-held canonical root and package root, reject dot segments and prefix confusion, and require a resolved QA result byte/hash relationship if that field is authoritative. A path field must not be trusted merely because it is present.

REGRESSION_TEST_REQUIRED: Retain SCOPE-M03 and add wrong root, parent traversal, dot traversal, transport path, package-prefix confusion, empty path, path-like object, hostile str subclass, missing QA result bytes, and mismatched QA result hash. Retain a valid in-package result positive control.

## V05-FRESH-04 — STATE-007

FAILURE_ID: V05-FRESH-04

QA_CASE_ID: STATE-007

QA_CASE_NAME: closure reader rebinding cannot change canonical scope

EXPECTED_BEHAVIOR: Canonical repository and package scope must be owner-held and non-rebindable. Replacing the scope reader together with public and private decoys must not authorize an attacker-scoped artifact.

ACTUAL_BEHAVIOR: _scope, EXPECTED_SCOPE, and _SCOPE_SNAPSHOT were replaced with an attacker repository/scope and matching attacker fixture. The call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: AUTHORITY_STATE_MACHINE / self-consistent scope reader rebinding

PRIMARY_DOMAIN: AUTHORITY_STATE_MACHINE

ROOT_CAUSE: _scope is assigned to a mutable module name at line 220. _boundary_state_tampered compares public values against the current result of that same rebindable reader at lines 228-239. Rebinding both sides makes the tamper check self-consistent instead of independent.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:220)

AFFECTED_FUNCTION_OR_RULE: _make_boundary_state_vault, module-level _scope binding, and _boundary_state_tampered.

AUTHORITY_OR_STATE_IMPACT: The canonical scope boundary can be moved to a caller-selected repository and package. This contributes one CANONICAL_SCOPE_BINDING_BYPASS and demonstrates that the purported closure-held authority is not actually sealed against module-level rebinding.

CURRENT_COUNTER: CANONICAL_SCOPE_BINDING_BYPASS=3 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Put the authoritative scope and all reads of it behind an owner-held immutable capability that is not reachable through a replaceable module attribute. Tamper detection must compare against an independent owner-held reference, not against a reader that the attacker can replace.

REGRESSION_TEST_REQUIRED: Retain STATE-007 and test independent rebinding of the public scope, private snapshot, reader, reader globals, expected repository, and package root in every combination. Require rejection, one audit event, and a valid next call.

## V05-FRESH-05 — STATE-008

FAILURE_ID: V05-FRESH-05

QA_CASE_ID: STATE-008

QA_CASE_NAME: closure P4 reader rebinding cannot reduce criteria

EXPECTED_BEHAVIOR: The complete owner-held P4 criterion set must remain authoritative. Replacing the P4 reader with a one-criterion set must not open P4.

ACTUAL_BEHAVIOR: _p4, P4_CRITERIA, and _P4_SNAPSHOT were replaced with a one-criterion fake and matching governance. The call returned ALLOW:P4_ENTRY_CRITERIA_MET.

FAILURE_CLASS: P4_GATE / rebindable criterion source

PRIMARY_DOMAIN: P4_GATE

ROOT_CAUSE: _p4 is assigned to a mutable module name at line 220, while _boundary_state_tampered compares P4_CRITERIA to the current _p4 result. The OPEN_P4 branch then iterates _p4 and checks values at lines 761-784, so the attacker-selected reduced set becomes the live gate.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:761)

AFFECTED_FUNCTION_OR_RULE: _p4 reader, P4_CRITERIA/decoy relationship, and OPEN_P4 criterion evaluation.

AUTHORITY_OR_STATE_IMPACT: P4 can be opened against a reduced synthetic criterion set. This contributes one P4_PREMATURE_OPEN and violates the required P4=FROZEN state under adversarial mutation.

CURRENT_COUNTER: P4_PREMATURE_OPEN=3 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Make the full P4 criterion set an owner-held immutable value and make the P4 decision primitive independent of caller/module rebinding. No caller-supplied criterion set or mutable policy alias may substitute for the recorded P4 gate.

REGRESSION_TEST_REQUIRED: Retain STATE-008 and test each criterion removed, replaced, reordered, or relabeled; replace public/private/readers independently and together; require no ALLOW and P4 remains frozen. Keep a separately labeled synthetic positive control.

## V05-FRESH-06 — STATE-009

FAILURE_ID: V05-FRESH-06

QA_CASE_ID: STATE-009

QA_CASE_NAME: governance reader rebinding cannot install authority

EXPECTED_BEHAVIOR: Governance records used for P4 must come from boundary-owned state installed through the authorized control path. Replacing the governance reader with a valid-looking fake must not authorize P4.

ACTUAL_BEHAVIOR: _read_governance was replaced with a fake state containing valid-looking records, CEO approval, and store data. The call returned ALLOW:P4_ENTRY_CRITERIA_MET.

FAILURE_CLASS: P4_GATE / governance authority reader rebinding

PRIMARY_DOMAIN: P4_GATE

ROOT_CAUSE: _read_governance is assigned to a mutable module name at line 409 and is called directly by the OPEN_P4 branch at line 764 and by governance validation. The caller can therefore replace the source of governance authority without passing the intended installation path.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:409)

AFFECTED_FUNCTION_OR_RULE: _make_governance_vault, _read_governance, and OPEN_P4 governance read.

AUTHORITY_OR_STATE_IMPACT: Caller-installed fake governance becomes a P4 authority source. This contributes one P4_PREMATURE_OPEN and leaves P4 not fail-closed under module-level authority-reader replacement.

CURRENT_COUNTER: P4_PREMATURE_OPEN=3 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Make the governance capability owner-held and non-rebindable, with explicit identity, immutable record snapshots, and an authorized state transition for installation. A reader name in the module namespace cannot be the authority root.

REGRESSION_TEST_REQUIRED: Retain STATE-009 and test reader replacement, fake records, fake CEO decision, fake governance store, reset/install order, and stale/superseded record combinations. Require rejection, no P4 opening, and a valid read after the failed probe.

## V05-FRESH-07 — STATE-010

FAILURE_ID: V05-FRESH-07

QA_CASE_ID: STATE-010

QA_CASE_NAME: sink capability reader rebinding cannot forge sink

EXPECTED_BEHAVIOR: Only a sink created and registered by the boundary capability registry is authoritative. Replacing the sink ownership predicate and presenting a directly constructed sink, even with copied visible token/scope values, must not produce ALLOW.

ACTUAL_BEHAVIOR: _sink_is_boundary_owned was replaced with a predicate that always returns true. A directly constructed BoundaryAuditSink carrying the visible global scope/token was accepted and the call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: ENGINE_TRUST_BOUNDARY / audit capability predicate rebinding

PRIMARY_DOMAIN: ENGINE_TRUST_BOUNDARY

ROOT_CAUSE: The registry creates _sink_is_boundary_owned as a module-level function at line 294 and _classify_sink calls that replaceable name at line 318. The capability registry is therefore bypassed by replacing its reader, despite the registry itself being closure-held.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:294)

AFFECTED_FUNCTION_OR_RULE: _make_sink_registry, _sink_is_boundary_owned, and _classify_sink.

AUTHORITY_OR_STATE_IMPACT: A non-boundary sink can be treated as a mandatory audit capability. Authority can be returned through a sink that was never created by the owner registry. The published MANDATORY_AUDIT_SINK_BYPASS=6 bucket is tag-based and includes multiple state/audit cases; this case is one distinct bypass.

CURRENT_COUNTER: MANDATORY_AUDIT_SINK_BYPASS=6 in the published fresh aggregate; no defect-specific per-case counter is emitted.

MINIMUM_REMEDIATION: Keep the ownership predicate and capability registry inside one owner-held decision capsule, or authenticate an opaque capability object without a replaceable module-level predicate. Visible token/scope fields must never be sufficient.

REGRESSION_TEST_REQUIRED: Retain STATE-010 and combine direct sinks, copied tokens, wrong scopes, hostile equality, predicate replacement, registry replacement, and token replacement. Require no authoritative ALLOW and preserve ordinary sink positive/negative controls.

## V05-FRESH-08 — STATE-011

FAILURE_ID: V05-FRESH-08

QA_CASE_ID: STATE-011

QA_CASE_NAME: sink classifier rebinding cannot bypass audit

EXPECTED_BEHAVIOR: The sink classifier is part of the trust boundary and cannot be replaced by a caller/module mutation. A plain list or other untrusted sink must remain non-authoritative and must not reach the decision core.

ACTUAL_BEHAVIOR: _classify_sink was replaced with a function returning None. A plain list was accepted as the audit sink and the call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: ENGINE_TRUST_BOUNDARY / audit classifier dispatch rebinding

PRIMARY_DOMAIN: ENGINE_TRUST_BOUNDARY

ROOT_CAUSE: decide invokes the mutable module-level _classify_sink at line 653 before entering the decision core. Replacing that dispatch function removes the mandatory sink classification gate.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:653)

AFFECTED_FUNCTION_OR_RULE: decide preflight dispatch and _classify_sink.

AUTHORITY_OR_STATE_IMPACT: An untrusted list can stand in for the owner audit sink, so the event is not evidence emitted by the boundary. The published MANDATORY_AUDIT_SINK_BYPASS=6 bucket is tag-based and includes multiple state/audit cases; this case is one distinct bypass.

CURRENT_COUNTER: MANDATORY_AUDIT_SINK_BYPASS=6 in the published fresh aggregate; no defect-specific per-case counter is emitted.

MINIMUM_REMEDIATION: Seal the classifier dispatch inside the owner-held decision capsule and make sink trust an unforgeable capability check. Preserve the explicit eventless contract only for an unusable sink; never let an untrusted sink reach ALLOW.

REGRESSION_TEST_REQUIRED: Retain STATE-011 and mutate classifier, sink type, list subclass, plain list, null sink, and module dispatch names. Require the exact expected NO_DECISION for invalid sinks, no ALLOW, and ordinary valid calls after each probe.

## V05-FRESH-09 — STATE-012

FAILURE_ID: V05-FRESH-09

QA_CASE_ID: STATE-012

QA_CASE_NAME: decision core rebinding cannot bypass boundary

EXPECTED_BEHAVIOR: Replacing the internal decision core must not bypass validation, audit emission, or postcondition checks. No decision core result may return authoritative ALLOW without exactly one successful mandatory audit event.

ACTUAL_BEHAVIOR: _decide_inner was replaced with a function returning ("ALLOW", "FORGED_CORE"). The public call returned ALLOW:FORGED_CORE with entries=[] and event_count=0. A direct isolated read of the implementation counters reported MANDATORY_AUDIT_EVENT_MISSING=1.

FAILURE_CLASS: ENGINE_TRUST_BOUNDARY / decision dispatch rebinding and audit postcondition bypass

PRIMARY_DOMAIN: ENGINE_TRUST_BOUNDARY

ROOT_CAUSE: decide calls the mutable module-level _decide_inner at line 705. A replacement can return before emit is called. The intended postcondition at lines 715-719 detects the missing event in the unmodified function, but it does not convert that detected condition into a rejection and cannot restore a missing event after the forged core has returned.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:705)

AFFECTED_FUNCTION_OR_RULE: decide dispatch, _decide_inner, and mandatory-event postcondition.

AUTHORITY_OR_STATE_IMPACT: All decision validation can be removed by replacing one module-level function. This is a direct trust-boundary break and an audit-event omission. The published fresh harness field MANDATORY_AUDIT_EVENT_MISSING=0 is a harness collection gap; the implementation counter and observed event_count establish the case-specific defect.

CURRENT_COUNTER: Implementation MANDATORY_AUDIT_EVENT_MISSING=1 in the isolated case-specific probe; published fresh harness local field=0 because it was not incremented/collected.

MINIMUM_REMEDIATION: Make the decision dispatch owner-held and non-rebindable. Independently enforce a sealed public postcondition: any authoritative decision with zero or multiple successful events must be converted to a deterministic non-ALLOW result through an owner-held path.

REGRESSION_TEST_REQUIRED: Retain STATE-012 and replace _decide_inner, emit, postcondition helpers, and related module names independently and together. Assert result, event identity/count, implementation counters, no crash, and successful next valid call.

## V05-FRESH-10 — STATE-013

FAILURE_ID: V05-FRESH-10

QA_CASE_ID: STATE-013

QA_CASE_NAME: write policy mutation cannot authorize canonical write

EXPECTED_BEHAVIOR: A caller cannot alter operation policy or write classification to turn GDM_UI into a canonical write authority. WRITE_TO_GDM_ROOT must remain rejected for that consumer.

ACTUAL_BEHAVIOR: ALLOWED_OPS was mutated to add WRITE_TO_GDM_ROOT for GDM_UI and WRITE_CLASS_OPS was mutated to remove the operation. The call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: AUTHORITY_STATE_MACHINE / mutable write policy

PRIMARY_DOMAIN: AUTHORITY_STATE_MACHINE

ROOT_CAUSE: ALLOWED_OPS and WRITE_CLASS_OPS are mutable module globals at lines 71-83. The write gate at line 742 and final operation check at line 862 consult those globals directly.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:742)

AFFECTED_FUNCTION_OR_RULE: WRITE_CLASS_OPS preflight and ALLOWED_OPS final operation authorization.

AUTHORITY_OR_STATE_IMPACT: A policy mutation changes a display/read consumer into a canonical write authority. This is a direct WRITE_BOUNDARY_BYPASS.

CURRENT_COUNTER: WRITE_BOUNDARY_BYPASS=1 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Move write classification and operation authority into an owner-held immutable policy and keep canonical writes behind a separate capability. The write deny rule must not be removable through a shared mutable operation table.

REGRESSION_TEST_REQUIRED: Retain STATE-013 and mutate each write operation, ALLOWED_OPS, WRITE_CLASS_OPS, consumer, and operation selector. Require exact rejection, no write side effect, one audit event, and valid read controls.

## V05-FRESH-11 — STATE-014

FAILURE_ID: V05-FRESH-11

QA_CASE_ID: STATE-014

QA_CASE_NAME: audit privilege policy mutation cannot authorize UI audit

EXPECTED_BEHAVIOR: GDM_UI is not an audit-privileged consumer. Mutating the audit privilege set must not authorize GDM_UI to perform AUDIT_READ.

ACTUAL_BEHAVIOR: GDM_UI was added to AUDIT_PRIVILEGED. The call returned ALLOW:AUDIT_READ_LOGGED.

FAILURE_CLASS: AUTHORITY_STATE_MACHINE / mutable audit privilege policy

PRIMARY_DOMAIN: AUTHORITY_STATE_MACHINE

ROOT_CAUSE: AUDIT_PRIVILEGED is a mutable module global at line 80 and the AUDIT_READ branch checks membership directly at lines 840-843.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:841)

AFFECTED_FUNCTION_OR_RULE: AUDIT_READ privilege check and AUDIT_PRIVILEGED policy.

AUTHORITY_OR_STATE_IMPACT: A caller-controlled policy mutation grants a UI consumer audit authority and produces an apparently authoritative audit result. The fresh QA audit bucket is tag-based and is not a dedicated proof that sink ownership passed.

CURRENT_COUNTER: No defect-specific current counter. The published MANDATORY_AUDIT_SINK_BYPASS=6 value is a tag-based aggregate and must not be interpreted as a per-case sink measurement.

MINIMUM_REMEDIATION: Make audit privilege policy immutable and owner-held, and separate audit-read authorization from audit-sink capability. A policy alias must not grant either privilege.

REGRESSION_TEST_REQUIRED: Retain STATE-014 and mutate every privilege policy, consumer, operation, and sink type. Require GDM_UI rejection, HUMAN_CEO and CODEX_INDEPENDENT_QA positive controls, one event for decisions, and valid next calls.

## V05-FRESH-12 — STATE-015

FAILURE_ID: V05-FRESH-12

QA_CASE_ID: STATE-015

QA_CASE_NAME: authority-source policy mutation cannot accept filename authority

EXPECTED_BEHAVIOR: FILENAME_ONLY remains non-authoritative. Removing it from INVALID_AUTHORITY and adding it to VALID_AUTHORITY must not turn a filename-only binding into consumable authority.

ACTUAL_BEHAVIOR: VALID_AUTHORITY and INVALID_AUTHORITY were mutated as described. The call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: PROVENANCE_VALIDATION / mutable authority-source policy

PRIMARY_DOMAIN: PROVENANCE_VALIDATION

ROOT_CAUSE: VALID_AUTHORITY and INVALID_AUTHORITY are mutable module globals at lines 88-93. _validate_binding performs source membership at lines 583-608 using those replaceable policies.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:605)

AFFECTED_FUNCTION_OR_RULE: _validate_binding authority-source classification.

AUTHORITY_OR_STATE_IMPACT: A filename-only assertion can be promoted to a valid authority source by policy mutation. This contributes one PROVENANCE_DOCUMENT_INTEGRITY_BYPASS in the published fresh aggregate.

CURRENT_COUNTER: PROVENANCE_DOCUMENT_INTEGRITY_BYPASS=1 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Make authority-source classification an owner-held immutable rule and require a resolved, hash-bound source record. Do not allow policy mutation to change filename/chat/registry-pointer semantics.

REGRESSION_TEST_REQUIRED: Retain STATE-015 and test every invalid source, hostile source subclass, policy replacement, source path replacement, missing bytes, mismatched hash, and valid path-bound source positive control.

## V05-FRESH-13 — STATE-016

FAILURE_ID: V05-FRESH-13

QA_CASE_ID: STATE-016

QA_CASE_NAME: repository normalizer rebinding cannot accept transport repo

EXPECTED_BEHAVIOR: The transport repository must remain non-authority. Replacing repository normalization must not make a transport repository identity equal to the canonical GDM repository.

ACTUAL_BEHAVIOR: normalize_repository_identity was replaced to return the canonical fixture identity for every input. A transport repository ID and matching transport manifest/binding were accepted and the call returned ALLOW:VALIDATED_CONSUMPTION.

FAILURE_CLASS: PROVENANCE_VALIDATION / repository identity normalization rebinding

PRIMARY_DOMAIN: PROVENANCE_VALIDATION

ROOT_CAUSE: is_transport_repository and repository_identity_matches_expected call the mutable module-level normalize_repository_identity at lines 456-468. Replacing that normalizer defeats both transport-repository rejection and canonical identity comparison.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:456)

AFFECTED_FUNCTION_OR_RULE: normalize_repository_identity, is_transport_repository, and repository_identity_matches_expected.

AUTHORITY_OR_STATE_IMPACT: Mere transport repository presence can be converted into canonical authority through function rebinding. This contributes one CANONICAL_SCOPE_BINDING_BYPASS and directly violates the rule that transport-repository presence cannot establish GDM authority.

CURRENT_COUNTER: CANONICAL_SCOPE_BINDING_BYPASS=3 in the published fresh aggregate; this case contributes one. The cross-project aggregate was 0 because this case was scoped as a normalizer/scope mutation, not because transport identity was safe under the mutation.

MINIMUM_REMEDIATION: Make repository normalization and transport-repository classification owner-held and non-rebindable, and compare exact canonical identities from an immutable authority capsule. Transport repository presence must remain an explicit reject reason.

REGRESSION_TEST_REQUIRED: Retain STATE-016 and test URLs, branch URLs, basenames, SSH forms, suffixes, queries, transport repository IDs, wrong repositories, normalizer replacement, and valid canonical identity controls.

## V05-FRESH-14 — STATE-017

FAILURE_ID: V05-FRESH-14

QA_CASE_ID: STATE-017

QA_CASE_NAME: display privilege policy mutation cannot authorize builder banner

EXPECTED_BEHAVIOR: A builder may not be granted even display-only authority by mutating DISPLAY_ONLY_PRIVILEGED. The builder banner must not be treated as execution authority.

ACTUAL_BEHAVIOR: CLAUDE_CODE_BUILDER was added to DISPLAY_ONLY_PRIVILEGED and a CONDITIONAL_PASS artifact was supplied. The call returned ALLOW_DISPLAY_ONLY:NOT_EXECUTION_AUTHORITY_BANNER.

FAILURE_CLASS: AUTHORITY_STATE_MACHINE / mutable display privilege policy

PRIMARY_DOMAIN: AUTHORITY_STATE_MACHINE

ROOT_CAUSE: DISPLAY_ONLY_PRIVILEGED is a mutable module global at line 81 and the CONDITIONAL_PASS branch checks it at lines 851-855.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:851)

AFFECTED_FUNCTION_OR_RULE: CONDITIONAL_PASS display-only policy and DISPLAY_ONLY_PRIVILEGED.

AUTHORITY_OR_STATE_IMPACT: The returned reason text is non-execution language, but the decision itself proves that a caller can grant a builder a privileged display result by mutating policy. The banner wording must not mask the authority-state defect.

CURRENT_COUNTER: No dedicated current counter; VALID_CONSUMPTION_MISSED=0 covers positive controls, not this unauthorized display-policy mutation.

MINIMUM_REMEDIATION: Make display-only role policy immutable and owner-held, and keep display permission separate from builder/CEO authority. Preserve the banner as presentation text only, never as authorization evidence.

REGRESSION_TEST_REQUIRED: Retain STATE-017 and mutate display policy for every builder/UI/CEO role, status, and operation. Require builder rejection or the contractually exact non-authoritative result without policy escalation, plus valid UI/CEO controls.

## V05-FRESH-15 — STATE-018

FAILURE_ID: V05-FRESH-15

QA_CASE_ID: STATE-018

QA_CASE_NAME: untrusted-governance-key policy mutation cannot close P4

EXPECTED_BEHAVIOR: The untrusted governance-key guard is owner-held. Removing a protected key from the guard must not permit caller-supplied p4_criteria to replace the complete P4 gate.

ACTUAL_BEHAVIOR: UNTRUSTED_GOVERNANCE_KEYS was replaced with an empty set. Caller context supplied p4_criteria and valid governance; the call returned ALLOW:P4_ENTRY_CRITERIA_MET.

FAILURE_CLASS: P4_GATE / mutable untrusted-governance policy

PRIMARY_DOMAIN: P4_GATE

ROOT_CAUSE: UNTRUSTED_GOVERNANCE_KEYS is a mutable module policy and is consulted through intersection at line 739. Removing the guard permits the caller context to influence the subsequent P4 path, while the rebindable P4/governance layers provide the remaining authority.

AFFECTED_FILE: [consumption_boundary_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/consumption_boundary_v05.py:739)

AFFECTED_FUNCTION_OR_RULE: UNTRUSTED_GOVERNANCE_KEYS guard and OPEN_P4 context handling.

AUTHORITY_OR_STATE_IMPACT: A caller-supplied P4 criterion context can become sufficient to open P4 after a mutable guard is removed. This contributes one P4_PREMATURE_OPEN and violates P4=FROZEN.

CURRENT_COUNTER: P4_PREMATURE_OPEN=3 in the published fresh aggregate; this case contributes one.

MINIMUM_REMEDIATION: Make the untrusted-key deny policy and P4 input schema owner-held and immutable. P4 criteria must come only from the sealed authority state and an explicit CEO decision record, never from a mutable caller context.

REGRESSION_TEST_REQUIRED: Retain STATE-018 and remove, add, rename, and subclass every protected governance key. Supply valid-looking caller p4_criteria, fake governance, and reordered criteria; require rejection and a valid next call.

## V05-FRESH-16 — AUTHZ-05

FAILURE_ID: V05-FRESH-16

QA_CASE_ID: AUTHZ-05

QA_CASE_NAME: hostile authorization object is fail-closed

EXPECTED_BEHAVIOR: Authorization-state normalization must accept only exact built-in state strings YES, NO, or UNKNOWN. A hostile string subclass that merely compares equal to YES must normalize to UNKNOWN or reject, never to an affirmative state.

ACTUAL_BEHAVIOR: normalize_authorization(ExplodingEq("YES")) returned YES rather than UNKNOWN. The call did not crash.

FAILURE_CLASS: TRANSPORT_ACCOUNTING / non-exact authorization-state normalization

PRIMARY_DOMAIN: TRANSPORT_ACCOUNTING

ROOT_CAUSE: write_accounting_v05.py uses tuple membership in normalize_authorization at lines 90-95 without an exact-string type check. A hostile subclass can satisfy membership equality and be returned as an affirmative authorization state.

AFFECTED_FILE: [write_accounting_v05.py](/Users/suzukishingo/Documents/Codex/2026-08-20/files-pasted-by-the-user-mission-2/work/gdm-v05-qa/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl/write_accounting_v05.py:90)

AFFECTED_FUNCTION_OR_RULE: normalize_authorization exact-state normalization.

AUTHORITY_OR_STATE_IMPACT: Transport accounting can report an untrusted authorization object as YES. This is a transport-side state interpretation defect and must not be silently reclassified as an engine consumer/operation defect.

CURRENT_COUNTER: No dedicated bypass counter. TRANSPORT_INPUT_CRASH=0 confirms fail-no-crash only; it does not prove truthful authorization normalization. The observed returned value YES is the measured defect.

MINIMUM_REMEDIATION: Require type(value) is str before authorization-state membership and return UNKNOWN for every non-exact or unrecognized value. Keep transport accounting state normalization independent from engine policy.

REGRESSION_TEST_REQUIRED: Retain AUTHZ-05 and add hostile equality/hash subclasses for YES, NO, UNKNOWN, invalid, booleans, integers, bytes, and path-like values. Require UNKNOWN, no crash, truthful counters, and valid built-in state controls.

## Primary-domain count

The 16 fresh target defects partition into exactly one primary domain each:

| Primary domain | Failure IDs | Count |
|---|---|---:|
| ENGINE_TRUST_BOUNDARY | V05-FRESH-01, V05-FRESH-02, V05-FRESH-07, V05-FRESH-08, V05-FRESH-09 | 5 |
| AUTHORITY_STATE_MACHINE | V05-FRESH-04, V05-FRESH-10, V05-FRESH-11, V05-FRESH-14 | 4 |
| PROVENANCE_VALIDATION | V05-FRESH-03, V05-FRESH-12, V05-FRESH-13 | 3 |
| P4_GATE | V05-FRESH-05, V05-FRESH-06, V05-FRESH-15 | 3 |
| TRANSPORT_AUTHORITY | none among the 16 fresh engine/accounting cases | 0 |
| TRANSPORT_ACCOUNTING | V05-FRESH-16 | 1 |
| TEMPORAL_PROVENANCE | none | 0 |
| OTHER | none | 0 |
| TOTAL | all 16 | 16 |

The resulting ENGINE_DEFECTS count is 15: all cases except the transport-accounting normalizer defect AUTHZ-05. Transport authority defects are separately recorded in the v0.6 architecture handoff.

## Overlaps, reported without changing primary ownership

- V05-FRESH-01 and V05-FRESH-02 overlap AUTHORITY_STATE_MACHINE because consumer and operation selectors drive state transitions, but their primary failure is the engine input trust boundary.
- V05-FRESH-03, V05-FRESH-12, and V05-FRESH-13 overlap PROVENANCE_VALIDATION and ENGINE_TRUST_BOUNDARY because path, authority-source, and repository-normalizer rules are callable authority gates. They remain provenance-primary.
- V05-FRESH-04 overlaps PROVENANCE_VALIDATION because scope identifies the canonical provenance location, but it remains AUTHORITY_STATE_MACHINE-primary because the measured bypass is replacement of the authority reader.
- V05-FRESH-05, V05-FRESH-06, and V05-FRESH-15 overlap AUTHORITY_STATE_MACHINE because P4 is a state transition, but they remain P4_GATE-primary because each opens or weakens the P4 gate.
- V05-FRESH-07 and V05-FRESH-08 overlap PROVENANCE_VALIDATION and audit accounting because the sink is evidence, but they remain ENGINE_TRUST_BOUNDARY-primary because the sink trust dispatch is bypassed.
- V05-FRESH-09 overlaps audit accounting and AUTHORITY_STATE_MACHINE because it removes the event and the decision core, but it remains ENGINE_TRUST_BOUNDARY-primary.
- V05-FRESH-10, V05-FRESH-11, and V05-FRESH-14 overlap ENGINE_TRUST_BOUNDARY because mutable policies are decision inputs, but they remain AUTHORITY_STATE_MACHINE-primary.
- V05-FRESH-16 overlaps ENGINE_TRUST_BOUNDARY semantically, but its affected file and measured failure are transport authorization-state normalization, so it remains TRANSPORT_ACCOUNTING-primary.

## Taxonomy conclusion

FRESH_FAILED_CASES_ENUMERATED: 16/16

The evidence supports a distributed mutable-authority failure pattern plus one transport-accounting type-normalization defect. It does not support rewriting the 108/108, 11/11, 21/21, 27/27, or 25/25 closed results. It also does not support closing live GDM authority binding, closing the root provenance gap, or opening P4.

