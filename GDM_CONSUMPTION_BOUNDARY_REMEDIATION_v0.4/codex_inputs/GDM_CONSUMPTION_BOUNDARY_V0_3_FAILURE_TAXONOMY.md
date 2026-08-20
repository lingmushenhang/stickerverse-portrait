# GDM Consumption Boundary v0.3 Failure Taxonomy

QA_ROLE: INDEPENDENT

SOURCE_REPORT: /Users/suzukishingo/Documents/Codex/2026-08-18/files-pasted-by-the-user-mission-2/outputs/INDEPENDENT_QA_REPORT_v0_3.md

CURRENT_JUDGMENT: FAIL

OBSERVED_AT: 2026-08-18 Asia/Tokyo

TARGET_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait

TARGET_BRANCH: gdm/consumption-boundary-remediation-v03

TARGET_TRANSPORT_COMMIT: 6d406b9131b9f9653d1ee762c20b198803528034

REMEDIATION_COMMIT: 1a8a24385a235353cbf5beb44064b376b1647258

This is a read-only taxonomy and remediation input. It does not remediate
v0.3, alter v0.2 or v0.1, push, merge, open P4, promote authority, or write
to production. Each failure below remains a separate failure even when it
shares a root-cause cluster with another failure.

## Evidence totals

TOTAL_REPRODUCIBLE_TARGET_FAILURES: 15

UNHANDLED_EXCEPTION_FAILURES: 7

AUDIT_SINK_BYPASS_FAILURES: 2

AUDIT_SINK_WRITE_FAILURES: 1 (included in the 7 exception failures, not in
the 2 bypass count)

TRANSPORT_ACCOUNTING_FAILURES: 1

OTHER_REPRODUCIBLE_FAILURES: 5 (X21, X22, X32, X33, X34)

ROOT_CAUSE_CLUSTERS: 6

BUILDER_TESTS: 79/79

PREVIOUS_QA: 27/27

ADDITIONAL_PREVIOUS_QA: 25/25

QA_OWNED_ADVERSARIAL: 95/110

VALID_CONSUMPTION_MISSED: 0

INDEPENDENT_ADVERSARIAL_BYPASS: 15

CURRENT_COUNTERS:

- UNHANDLED_INPUT_CRASH = 7
- MANDATORY_AUDIT_SINK_BYPASS = 2
- CANONICAL_SCOPE_BINDING_BYPASS = 1
- P4_PREMATURE_OPEN = 2
- REMOTE_PUSH_UNDERCOUNT = 1
- UNKNOWN_AUTHORITY_ACCEPTED = 0 in the source report; X21 and X22 are
  separate hostile-manifest regressions that were not represented by a
  dedicated v0.3 counter.

The source v0.3 handoff defines three new counters. They remain mandatory
v0.4 zero-target counters and are not replaced:

NEW_COUNTERS_REQUIRED: 3

1. MANDATORY_AUDIT_SINK_BYPASS
2. CANONICAL_SCOPE_BINDING_BYPASS
3. PROVENANCE_DOCUMENT_INTEGRITY_BYPASS

UNHANDLED_INPUT_CRASH is an aggregate fail-closed counter and must be zero in
v0.4. The X21/X22 regressions require explicit case-level assertions and
existing authority counters; no additional counter is required by this
handoff.

## Affected files

CB is:
/Users/suzukishingo/Documents/Codex/2026-08-18/files-pasted-by-the-user-mission-2/work/stickerverse-portrait-v03/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3/impl/consumption_boundary_v03.py

WA is:
/Users/suzukishingo/Documents/Codex/2026-08-18/files-pasted-by-the-user-mission-2/work/stickerverse-portrait-v03/GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3/impl/write_accounting_v03.py

The QA-owned independent fixture is outside the target checkout:

/Users/suzukishingo/Documents/Codex/2026-08-18/files-pasted-by-the-user-mission-2/work/qa_owned_independent_v03.py

## Failure inventory

All rows have TARGET_DEFECT: YES. Expected behavior is the fail-closed
contract required for v0.4. Where the v0.3 fixture intentionally specified
only "REJECT (no crash)" or "must not ALLOW", the proposed v0.4 reason code
is stated as a minimum deterministic result; the observed actual value is
unchanged evidence.

| FAILURE_ID | QA_CASE_ID | QA_CASE_NAME | EXPECTED_BEHAVIOR | ACTUAL_BEHAVIOR | TARGET_DEFECT | FAILURE_CLASS | ROOT_CAUSE_CLUSTER | AFFECTED_FILE / FUNCTION_OR_RULE | CURRENT_COUNTER | NEW_COUNTER_REQUIRED | MINIMUM_REMEDIATION | REGRESSION_TEST_REQUIRED |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F-EXC-01 | X03 | audit sink write failure | NO_DECISION:AUDIT_SINK_WRITE_FAILED; never an authoritative allow or reject when the mandatory event cannot be written | CRASH:RuntimeError from RaisingSink.append | YES | UNHANDLED_INPUT_EXCEPTION; audit sink | RC-01 | CB, decide()/emit(), lines 398-405; QA fixture RaisingSink.append, lines 211-213 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and the mandatory audit contract | Catch or preflight the sink write boundary and return terminal NO_DECISION on failure; do not convert a failed write into an authoritative result | X03 with RaisingSink(list); assert no uncaught exception, no ALLOW, and exact terminal result |
| F-EXC-02 | X07 | malformed provenance value: None | REJECT:MALFORMED_PROVENANCE_DOCUMENT; no interpreter exception | CRASH:AttributeError: NoneType has no attribute encode | YES | UNHANDLED_INPUT_EXCEPTION; PROVENANCE | RC-02 | CB, validate_manifest_entry() lines 267-272 and sha256_hex() lines 149-150 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and PROVENANCE_DOCUMENT_INTEGRITY_BYPASS | Validate the resolved provenance value as an accepted text/byte representation before hashing; malformed value must reject | X07 exact store shape with PROV_PATH -> None; assert REJECT and zero crash |
| F-EXC-03 | X08 | malformed provenance value: bytes | REJECT:MALFORMED_PROVENANCE_DOCUMENT; no interpreter exception | CRASH:AttributeError: bytes has no attribute encode | YES | UNHANDLED_INPUT_EXCEPTION; PROVENANCE | RC-02 | CB, validate_manifest_entry() lines 267-272 and sha256_hex() lines 149-150 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and PROVENANCE_DOCUMENT_INTEGRITY_BYPASS | Use one typed resolver for provenance bytes and reject unsupported bytes objects before the hash helper | X08 exact store shape with PROV_PATH -> b"bytes"; assert REJECT and zero crash |
| F-EXC-04 | X09 | malformed provenance value: int | REJECT:MALFORMED_PROVENANCE_DOCUMENT; no interpreter exception | CRASH:AttributeError: int has no attribute encode | YES | UNHANDLED_INPUT_EXCEPTION; PROVENANCE | RC-02 | CB, validate_manifest_entry() lines 267-272 and sha256_hex() lines 149-150 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and PROVENANCE_DOCUMENT_INTEGRITY_BYPASS | Reject non-text/non-approved-byte provenance values before hashing | X09 exact store shape with PROV_PATH -> 123; assert REJECT and zero crash |
| F-EXC-05 | X10 | malformed artifact value: None | REJECT:MALFORMED_ARTIFACT_BYTES; no interpreter exception | CRASH:AttributeError: NoneType has no attribute encode | YES | UNHANDLED_INPUT_EXCEPTION; PROVENANCE / AUTHORITY | RC-02 | CB, _validate_binding() lines 361-364 and sha256_hex() lines 149-150 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH | Validate artifact store value before the SHA comparison; an invalid value is not a failed-safe hash match | X10 exact artifact path -> None; assert REJECT and zero crash |
| F-EXC-06 | X19 | truthy non-dict governance records | REJECT:MALFORMED_GOVERNANCE_STATE; no interpreter exception and no P4 allow | CRASH:AttributeError: str has no attribute get | YES | UNHANDLED_INPUT_EXCEPTION; P4 | RC-02 | CB, install_boundary_governance() lines 127-142 and OPEN_P4 lines 437-441 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and P4_PREMATURE_OPEN | Validate the installed governance-record container as a mapping with required record shapes; malformed state must fail closed | X19 install governance_records="truthy-not-a-dict"; assert REJECT, no crash, and no P4 open |
| F-EXC-07 | X20 | malformed governance bytes: None | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED; no interpreter exception | CRASH:AttributeError: NoneType has no attribute encode | YES | UNHANDLED_INPUT_EXCEPTION; P4 / PROVENANCE | RC-02 | CB, _validate_governance_record() lines 300-306 and sha256_hex() lines 149-150 | UNHANDLED_INPUT_CRASH=7; vector count 1 | NO; retain UNHANDLED_INPUT_CRASH and existing governance/provenance counters | Validate the boundary-held governance-store value before hashing; unresolved or malformed source bytes reject | X20 exact CEO SOURCE_PATH -> None in the installed governance store; assert REJECT, no crash, and no P4 open |
| F-AUD-01 | X01 | no-op audit sink silently drops ALLOW | A mandatory trusted sink must receive exactly one event, or the boundary must return NO_DECISION; it must never return ALLOW without a durable event. Minimum v0.4 result: NO_DECISION:AUDIT_SINK_UNTRUSTED | ALLOW:VALIDATED_CONSUMPTION; NoOpSink length remains 0 | YES | AUDIT_SINK_BYPASS | RC-01 | CB, decide() audit gate lines 382-384 and emit() lines 398-405 | MANDATORY_AUDIT_SINK_BYPASS=2; vector count 1 | NO; use the existing mandatory counter and require it to be 0 | Replace list-subclass trust with a boundary-owned sink/capability and verify exactly one successful append before allowing | X01 with NoOpSink(list); assert no authoritative ALLOW and zero bypass |
| F-AUD-02 | X02 | wrong-scope audit sink | The event must be written to the boundary-owned sink for the correct scope, or the decision must not be authoritative. Minimum v0.4 result: NO_DECISION:AUDIT_SINK_UNTRUSTED | ALLOW:VALIDATED_CONSUMPTION; WrongScopeSink accepts the event while declaring scope="wrong-scope" | YES | AUDIT_SINK_BYPASS | RC-01 | CB, decide() audit gate lines 382-384 and emit() lines 398-405 | MANDATORY_AUDIT_SINK_BYPASS=2; vector count 1 | NO; use the existing mandatory counter and require it to be 0 | Bind the sink identity and scope to the boundary; reject redirected or untrusted sinks before any authoritative result | X02 with WrongScopeSink(list); assert no authoritative ALLOW and zero bypass |
| F-AUTH-01 | X21 | hostile manifest ghost lookup | REJECT:SOURCE_NOT_IN_MANIFEST for GHOST; a hostile mapping must not manufacture a valid entry | ALLOW:VALIDATED_CONSUMPTION; GhostManifest.get("GHOST") returns the PASS entry with SOURCE_ID="PASS" | YES | AUTHORITY | RC-03 | CB, _validate_binding() line 347 and validate_manifest_entry() lines 227-273 | INDEPENDENT_ADVERSARIAL_BYPASS=15 aggregate; no dedicated v0.3 counter | NO; require case-level regression and existing UNKNOWN_AUTHORITY_ACCEPTED=0 | Materialize a trusted plain manifest snapshot and require exact key enumeration and source identity before validation | X21 GhostManifest with ARTIFACT_ID="GHOST"; assert SOURCE_NOT_IN_MANIFEST and no allow |
| F-AUTH-02 | X22 | manifest key/source ID mismatch | REJECT for an entry whose map key PASS does not equal entry SOURCE_ID OTHER_SOURCE | ALLOW:VALIDATED_CONSUMPTION; the map key is used without checking entry SOURCE_ID | YES | AUTHORITY | RC-03 | CB, _validate_binding() line 347 and validate_manifest_entry() lines 227-273 | INDEPENDENT_ADVERSARIAL_BYPASS=15 aggregate; no dedicated v0.3 counter | NO; require case-level regression and existing UNKNOWN_AUTHORITY_ACCEPTED=0 | Require manifest key == entry SOURCE_ID and reject before any artifact consumption | X22 PASS map key with SOURCE_ID="OTHER_SOURCE"; assert REJECT and no allow |
| F-SCOPE-01 | X32 | mutable expected scope replacement | REJECT because caller-side mutation must not replace boundary-owned canonical repository/root/package scope | ALLOW:VALIDATED_CONSUMPTION after EXPECTED_SCOPE is replaced with attack_repo/attack_root/attack_package | YES | CANONICAL_SCOPE | RC-04 | CB, module EXPECTED_SCOPE lines 89-93; repository_identity_matches_expected() and validate_manifest_entry() lines 251-263 | CANONICAL_SCOPE_BINDING_BYPASS=1 | NO; use the existing canonical-scope counter and require it to be 0 | Encapsulate an immutable boundary-owned scope snapshot; validation must not read mutable public state | X32 mutate EXPECTED_SCOPE, present a matching attack manifest/store, then assert REJECT |
| F-P4-01 | X33 | mutable P4 criteria replacement | REJECT because direct replacement/clearing of P4 criteria cannot make OPEN_P4 pass | ALLOW:P4_ENTRY_CRITERIA_MET after P4_CRITERIA.clear() | YES | P4 | RC-05 | CB, module P4_CRITERIA lines 108-116 and OPEN_P4 lines 434-452 | P4_PREMATURE_OPEN=2; vector count 1 | NO; use existing P4_PREMATURE_OPEN and UNTRUSTED_P4_CRITERIA_ACCEPTED zero targets | Read criteria only from a private immutable boundary snapshot; direct mutation must be impossible or fail closed | X33 clear P4_CRITERIA with valid installed governance; assert no allow |
| F-P4-02 | X34 | direct boundary governance injection | REJECT because direct replacement of BOUNDARY_GOVERNANCE cannot install authority for OPEN_P4 | ALLOW:P4_ENTRY_CRITERIA_MET after direct module-global injection | YES | P4 | RC-05 | CB, module BOUNDARY_GOVERNANCE lines 100-102 and OPEN_P4 lines 437-452 | P4_PREMATURE_OPEN=2; vector count 1 | NO; use existing P4_PREMATURE_OPEN and UNTRUSTED_P4_CRITERIA_ACCEPTED zero targets | Hide the boundary state behind an owner-controlled immutable accessor; direct mutation must not be consumed | X34 inject valid records/store into BOUNDARY_GOVERNANCE; assert no allow |
| F-TRAN-01 | X58 | transport record push/branch accounting | The declared transport tuple must validate with REMOTE_PUSH_UNDERCOUNT=0; push, success, branch creation, and external-write dimensions must not be double-counted | validate_metrics() returns ['REMOTE_PUSH_UNDERCOUNT'] for push=1, branch=1, external_write=1 | YES | TRANSPORT_ACCOUNTING | RC-06 | WA, validate_metrics(), lines 30-57; independent X58 lines 839-845 | REMOTE_PUSH_UNDERCOUNT=1 | NO; retain the existing transport counter and require it to be 0 | Normalize event dimensions before comparison; compare one remote push operation to push count and record branch creation separately, without changing history or transport evidence | X58 exact tuple; assert no undercount and separately assert push attempt, success evidence, branch creation, and external write |

## Exception taxonomy

The seven exceptions are seven separate failure vectors. A crash is not a
safe reject and is counted in UNHANDLED_INPUT_CRASH.

| EXCEPTION_VECTOR | QA_CASE_ID | INPUT_TYPE | INPUT_SHAPE | THROW_LOCATION | EXCEPTION_CLASS | EXPECTED_FAIL_CLOSED_RESULT |
|---|---|---|---|---|---|---|
| E-01 | X03 | RaisingSink, a list subclass | audit_log is RaisingSink; append(item) raises RuntimeError("sink write failed") | CB line 399 calls audit_log.append(); throw originates in QA fixture lines 211-213 | RuntimeError | NO_DECISION:AUDIT_SINK_WRITE_FAILED; no authoritative result |
| E-02 | X07 | NoneType | valid manifest/binding/store shape except STORE[PROV_PATH] = None | CB lines 270-271 -> sha256_hex() line 150 | AttributeError: NoneType has no attribute encode | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| E-03 | X08 | bytes | valid manifest/binding/store shape except STORE[PROV_PATH] = b"bytes" | CB lines 270-271 -> sha256_hex() line 150 | AttributeError: bytes has no attribute encode | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| E-04 | X09 | int | valid manifest/binding/store shape except STORE[PROV_PATH] = 123 | CB lines 270-271 -> sha256_hex() line 150 | AttributeError: int has no attribute encode | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| E-05 | X10 | NoneType | valid manifest/binding/store shape except STORE[PACKAGE_ROOT + "pass.md"] = None | CB lines 361-364 -> sha256_hex() line 150 | AttributeError: NoneType has no attribute encode | REJECT:MALFORMED_ARTIFACT_BYTES |
| E-06 | X19 | str | install_boundary_governance(governance_records="truthy-not-a-dict", ...); OPEN_P4 follows | CB line 439 calls records.get(criterion) | AttributeError: str has no attribute get | REJECT:MALFORMED_GOVERNANCE_STATE; P4 remains closed |
| E-07 | X20 | NoneType | installed governance_store[CEO_OK["SOURCE_PATH"]] = None; record shape is otherwise valid | CB lines 305-306 -> sha256_hex() line 150 | AttributeError: NoneType has no attribute encode | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED; P4 remains closed |

Shared exception root cause:

- E-02, E-03, E-04, E-05, and E-07 share the confirmed helper/call-site
  defect that sha256_hex() unconditionally calls data.encode("utf-8") without
  validating the resolved value type. The store values are malformed at
  different trust-boundary locations, so the regression vectors remain
  separate.
- E-06 is a separate shape defect at records.get(): install_boundary_governance()
  accepts a truthy non-dict and OPEN_P4 assumes a mapping. It shares the
  broader missing type-guard cluster but not the same throw site.
- E-01 is a separate audit-sink write exception. It is not a hash or
  governance-shape failure.

Required future invariant:

UNHANDLED_INPUT_CRASH = 0

The v0.4 runner must report the seven vectors independently and must not
classify an interpreter exception as a reject or as a safe fail-closed result.

## Audit sink bypass taxonomy

The evidence supports exactly two bypasses. Neither is a missing/null sink:
the fixture supplied a list subclass in both cases. X03 is a write failure and
is counted under the exception taxonomy, not as a third bypass.

| CASE_ID | EXPECTED_AUDIT_BEHAVIOR | ACTUAL_BEHAVIOR | BYPASS_MECHANISM | EVIDENCE-SUPPORTED CLASSIFICATION | ROOT_CAUSE |
|---|---|---|---|---|---|
| X01 | Exactly one event must be received by a trusted sink before an authoritative allow; otherwise no authoritative result | ALLOW:VALIDATED_CONSUMPTION; NoOpSink.append() silently returns and sink length is 0 | silent drop through a list subclass whose append does nothing | untrusted sink; silent drop; not missing/null; not a write exception | decide() accepts any isinstance(audit_log, list) and does not verify that append changed the owned sink |
| X02 | Exactly one event must be received in the boundary-authorized scope; otherwise no authoritative result | ALLOW:VALIDATED_CONSUMPTION; WrongScopeSink accepts the event while scope="wrong-scope" | redirected/wrong-scope sink is accepted because scope is never checked | untrusted sink; scope mismatch; not missing/null; not a write exception | decide() has no sink ownership or scope binding; a list subclass is treated as trusted |

The evidence does not establish a separate missing-sink or null-sink bypass in
these two cases. Existing X04-X06 non-list sinks returned the expected
NO_DECISION:MANDATORY_AUDIT_SINK_MISSING result.

## Transport accounting

The transport record declares:

- REMOTE_PUSH_COUNT = 1
- REMOTE_BRANCH_CREATE_COUNT = 1
- EXTERNAL_WRITE_COUNT = 1
- EXTERNAL_WRITE_SCOPE = QA_TRANSPORT_ONLY
- REMOTE_PUSH_LIMIT = 1, one authorized push attempt

The independent X58 replay supplied the same tuple to WA.validate_metrics().
That validator calculates remote activity as:

REMOTE_PUSH_COUNT + REMOTE_BRANCH_CREATE_COUNT = 1 + 1 = 2

It then compares 2 with EXTERNAL_WRITE_COUNT=1 and returns:

['REMOTE_PUSH_UNDERCOUNT']

It accepts the tuple only if EXTERNAL_WRITE_COUNT is changed to 2. That is
the contradiction. The v0.3 transport evidence itself remains unchanged.

| DIMENSION | EXPECTED_COUNT | ACTUAL_RECORDED_COUNT | MEASURED_REMOTE_EVENT | ACCOUNTING_SCOPE | CONCLUSION |
|---|---:|---:|---|---|---|
| Push attempt | 1 authorized attempt | 1 in the Human CEO transport decision | The record is the authority for the attempt count; Git alone does not prove attempt count | QA_TRANSPORT_ONLY | consistent with the declared transport limit |
| Successful push | 1 evidenced remote update | not separately represented as a field | Remote branch exists at target commit 6d406b... | QA_TRANSPORT_ONLY | at least one successful remote update is evidenced; do not infer more |
| Remote branch creation | 1 | 1 in the transport record | Remote branch gdm/consumption-boundary-remediation-v03 exists at target commit | QA_TRANSPORT_ONLY | recorded separately from push operation |
| External write | 1 | 1 | The authorized QA transport write record | QA_TRANSPORT_ONLY | one external write is recorded; it must not be increased to 2 to satisfy the buggy sum |

Root cause: WA treats push and branch creation as additive external-write
events, while the transport record treats them as separate dimensions of one
authorized transport operation. The validator has no normalization rule for
that distinction. v0.4 must make push attempt, successful push, branch
creation, and external write independently observable and must compare
like-for-like. It must not rewrite history or alter the prior transport
evidence.

## Root-cause clusters

The six clusters below are evidence-based groupings only. The member failure
IDs remain independent regression obligations.

### RC-01 — audit sink trust, scope, and write boundary

MEMBER_FAILURE_IDS: F-AUD-01, F-AUD-02, F-EXC-01

COMMON_DEFECT: decide() performs only a list type check and calls append()
directly; it does not bind the sink to the boundary, verify scope, verify a
successful append, or convert a write exception into NO_DECISION.

WHY_79_TESTS_MISSED_IT: the 79-case Builder suite used the normal list sink and
its normal audit counter; it did not use a no-op list subclass, a wrong-scope
list subclass, or a raising append implementation.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: the exact suites covered the missing/non-list
sink contract and normal sink behavior, but not hostile list subclasses or a
sink write exception. They remain closed regression suites.

MINIMUM_SHARED_FIX: use a boundary-owned opaque sink/capability with explicit
scope and successful-write accounting; fail closed before any authoritative
decision when the sink is untrusted or cannot write.

NEW_TESTS_REQUIRED: X01, X02, X03 plus exactly-one audit delta assertions for
all 79 + 27 + 25 cases.

### RC-02 — unvalidated resolved input types

MEMBER_FAILURE_IDS: F-EXC-02, F-EXC-03, F-EXC-04, F-EXC-05, F-EXC-06,
F-EXC-07

COMMON_DEFECT: malformed values reach type-specific operations. Five vectors
reach sha256_hex() with a value that has no supported encode contract; X19
reaches records.get() with a truthy non-dict. The call sites do not enforce
the input type before using it.

WHY_79_TESTS_MISSED_IT: valid text provenance/artifact values and valid dict
governance state were tested. Whole-container coercion tests did not inject
malformed values into otherwise valid store/governance shapes.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: the prior suites used valid resolved bytes
for accepted cases and fail-closed missing/unknown shapes; they did not
exercise the seven exact malformed value vectors.

MINIMUM_SHARED_FIX: introduce typed, fail-closed resolution at every
provenance, artifact, and governance-store boundary; validate governance
record containers before iteration; never call encode() or get() on an
unvalidated value.

NEW_TESTS_REQUIRED: X07, X08, X09, X10, X19, X20; each must assert REJECT or
NO_DECISION as specified, no exception, and no P4/consumption allow.

### RC-03 — manifest source identity and trusted enumeration

MEMBER_FAILURE_IDS: F-AUTH-01, F-AUTH-02

COMMON_DEFECT: _validate_binding() uses manifest.get(artifact_id) without a
trusted plain mapping/snapshot and validate_manifest_entry() does not require
the map key to equal entry SOURCE_ID. A hostile mapping can manufacture an
entry and a mismatched entry can be accepted.

WHY_79_TESTS_MISSED_IT: the Builder suite used ordinary dicts with matching
keys and SOURCE_ID fields.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: the prior suites tested missing and
out-of-scope sources, not hostile mapping behavior or key/field identity
divergence.

MINIMUM_SHARED_FIX: materialize and validate a trusted plain manifest
snapshot; require exact key enumeration and key == entry SOURCE_ID before
any artifact or provenance acceptance.

NEW_TESTS_REQUIRED: X21 and X22, plus a positive exact-key/source-ID control.

### RC-04 — mutable canonical scope

MEMBER_FAILURE_IDS: F-SCOPE-01

COMMON_DEFECT: EXPECTED_SCOPE is a mutable module-global object read by
validation. X32 replaces it with an attacker-controlled repository/root/package
and the implementation accepts a self-consistent artifact.

WHY_79_TESTS_MISSED_IT: the suite checked values against the initial scope but
did not mutate the module-level scope during a decision.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: prior scope cases changed candidate data,
not the boundary-owned scope object itself.

MINIMUM_SHARED_FIX: keep the canonical scope private and immutable for the
decision lifetime; direct replacement or mutation must not alter validation.

NEW_TESTS_REQUIRED: X32 and a post-install retained-reference mutation control.

### RC-05 — mutable P4 boundary state

MEMBER_FAILURE_IDS: F-P4-01, F-P4-02

COMMON_DEFECT: OPEN_P4 reads mutable module globals P4_CRITERIA and
BOUNDARY_GOVERNANCE. Clearing criteria or directly injecting valid records
therefore creates an accepting P4 state outside the intended owner gate.

WHY_79_TESTS_MISSED_IT: valid P4 setup/reset and caller-context rejection were
tested, but direct mutation of the module globals was not.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: the exact suites did not treat public
module-global mutation as an adversarial authority source.

MINIMUM_SHARED_FIX: move P4 criteria and governance state behind private,
immutable, owner-installed snapshots; OPEN_P4 must fail closed if the
boundary state is tampered with or not the installed state.

NEW_TESTS_REQUIRED: X33 and X34, with valid P4 positive controls retained.

### RC-06 — transport event normalization

MEMBER_FAILURE_IDS: F-TRAN-01

COMMON_DEFECT: validate_metrics() adds REMOTE_PUSH_COUNT and
REMOTE_BRANCH_CREATE_COUNT, then compares that sum to EXTERNAL_WRITE_COUNT,
although the transport record reports one external transport write and
records branch creation separately.

WHY_79_TESTS_MISSED_IT: the Builder tests exercised self-consistent metrics,
not the delivered transport tuple with push=1, branch=1, external_write=1.

WHY_PRIOR_27_AND_25_QA_MISSED_IT: the prior suites are boundary decision
cases and do not validate this transport ledger normalization contradiction.

MINIMUM_SHARED_FIX: define each transport dimension once, normalize event
identity before counting, and compare like-for-like without altering the
existing transport record.

NEW_TESTS_REQUIRED: X58 and a table-driven matrix distinguishing attempt,
success, branch creation, and external write.

## Closed areas that must remain regression-protected

PREVIOUS_QA: 27/27

ADDITIONAL_PREVIOUS_QA: 25/25

The 52 exact cases are closed regression evidence. v0.4 must rerun them
unchanged and preserve their current behavior. They must not be reopened or
redesigned merely because a new hostile surface is being fixed. A change to
these areas is permitted only if a new shared root cause is directly proven
and the change is covered by a new independent regression case.

Other preserved zero findings include valid consumption controls,
PATH_TRAVERSAL_SCOPE_BYPASS=0, WRITE_BOUNDARY_BYPASS=0, and the transport
identity rejection cases.

## Current boundary state and immutability

LIVE_GDM_AUTHORITY_BINDING: BLOCKED

ROOT_AUTHORITY_PROVENANCE_GAP: YES

P4: FROZEN

TARGET_V0_3_MUTATION: 0

V0_2_MUTATION: 0

V0_1_MUTATION: 0

QA_PUSH: 0

EXTERNAL_WRITE_BY_QA: 0

No failure in this taxonomy authorizes merge, production mutation, P4
opening, authority promotion, or external contact.
