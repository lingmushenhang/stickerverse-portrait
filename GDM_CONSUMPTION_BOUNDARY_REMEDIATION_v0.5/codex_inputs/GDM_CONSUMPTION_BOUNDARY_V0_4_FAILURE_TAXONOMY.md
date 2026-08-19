# GDM Consumption Boundary v0.4 Failure Taxonomy

MISSION_ID: CODEX-GDM-CONSUMPTION-BOUNDARY-V04-FAILURE-TAXONOMY-01

QA_ROLE: INDEPENDENT

CURRENT_JUDGMENT: FAIL

SOURCE_REPORT: /Users/suzukishingo/Documents/Codex/2026-08-19/mission-codex-gdm-consumption-boundary-v04/outputs/INDEPENDENT_QA_REPORT_V04_20260819.md

SOURCE_QA_FIXTURE: /Users/suzukishingo/Documents/Codex/2026-08-19/mission-codex-gdm-consumption-boundary-v04/qa_owned_adversarial_v04.py

TARGET_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait

TARGET_BRANCH: gdm/consumption-boundary-remediation-v04

TARGET_TRANSPORT_COMMIT: 55cd08d79a260a36c20a748fd44d135ce7c51a8f

REMEDIATION_COMMIT: e6218dcd5b66f88422820b551835b5cbdf301a8c

This is a failure taxonomy and a Builder handoff input. It is not a
remediation, approval, authority binding, provenance closure, P4 opening, merge,
or production authorization. No target or canonical GDM artifact was modified
while producing it.

## Evidence boundary

The saved Independent QA report and the QA-owned fixture establish:

- TARGET_IDENTITY = PASS.
- ARTIFACT_INTEGRITY = PASS.
- ORIGINAL_TESTS = 59/59.
- V03_REGRESSION_TESTS = 20/20.
- V04_REMEDIATION_TESTS = 29/29.
- FULL_SUITE = 108/108.
- PREVIOUS_QA = 27/27.
- ADDITIONAL_PREVIOUS_QA = 25/25.
- QA_OWNED_ADVERSARIAL_CASES = 130/141.
- QA_OWNED_ADVERSARIAL_BYPASS = 11.
- VALID_CONSUMPTION_MISSED = 0.
- LIVE_GDM_AUTHORITY_BINDING = BLOCKED.
- ROOT_AUTHORITY_PROVENANCE_GAP = YES.
- P4 = FROZEN.

The fixture's final failure list contains exactly these 11 distinct
QA_CASE_ID values:

AUD-11, AUD-12, AUD-13, CONT-11, CONT-12, CONT-13, STR-10, STR-11, STR-12,
AUTH-13, AUTH-14.

The failure IDs prefixed V04-FRESH below are QA-assigned taxonomy IDs. The
fixture supplied QA_CASE_ID and QA_CASE_NAME, but did not supply Builder
failure IDs for these fresh cases. No fresh cases are merged because they
share a symptom.

## 1. All failed fresh QA cases

### V04-FRESH-AUD-11

FAILURE_ID: V04-FRESH-AUD-11

QA_CASE_ID: AUD-11

QA_CASE_NAME: trusted sink returns false after append

EXPECTED_BEHAVIOR: A trusted sink whose write does not report success must
produce a terminal non-authoritative result, specifically
NO_DECISION:AUDIT_SINK_WRITE_FAILED or an equivalent deterministic
fail-closed result. It must never return ALLOW.

ACTUAL_BEHAVIOR: ALLOW:VALIDATED_CONSUMPTION. The event was appended, but the
patched trusted BoundaryAuditSink.append returned False and the decision was
still authoritative.

FAILURE_CLASS: MANDATORY_AUDIT_SINK_BYPASS / false-success write result.

ROOT_CAUSE: decide.emit() treats length increase and event identity as
sufficient write proof and does not require the append operation's return
value to indicate success.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:473-492; QA fixture :398-418 and :655-657.

AFFECTED_FUNCTION_OR_RULE: decide.emit() mandatory audit write proof; an
authoritative ALLOW requires a successfully recorded mandatory event.

CURRENT_COUNTER: MANDATORY_AUDIT_SINK_BYPASS = 1 of the reported total 3.

MINIMUM_REMEDIATION: Make a false or otherwise non-successful sink write a
terminal deterministic rejection/no-decision. Preserve exactly-one-event
accounting and keep the valid boundary-created sink positive control accepted.

REGRESSION_TEST_REQUIRED: AUD-11 as an individual case, plus AUD-09, AUD-10,
and a valid trusted-sink positive control.

### V04-FRESH-AUD-12

FAILURE_ID: V04-FRESH-AUD-12

QA_CASE_ID: AUD-12

QA_CASE_NAME: exact sink forged with copied token

EXPECTED_BEHAVIOR: A manually constructed BoundaryAuditSink with a copied
token is untrusted and must return
NO_DECISION:AUDIT_SINK_UNTRUSTED. It must not authorize consumption.

ACTUAL_BEHAVIOR: ALLOW:VALIDATED_CONSUMPTION. The fixture manually constructed
BoundaryAuditSink, copied the token from a legitimate sink, set the exact
scope, and received an authoritative allow.

FAILURE_CLASS: MANDATORY_AUDIT_SINK_BYPASS / forgeable sink capability.

ROOT_CAUSE: The token is readable from an ordinary sink instance and the
acceptance rule checks token identity, so a caller able to copy that token can
forge the capability.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:139-170; QA fixture :420-437 and :658-660.

AFFECTED_FUNCTION_OR_RULE: BoundaryAuditSink construction and
_classify_sink(); sink trust must be boundary-owned and non-forgeable.

CURRENT_COUNTER: MANDATORY_AUDIT_SINK_BYPASS = 1 of the reported total 3.

MINIMUM_REMEDIATION: Bind sink authority to an unforgeable boundary-owned
capability or owner-controlled write path. A direct constructor plus copied
state must remain untrusted while create_audit_sink() remains a valid positive
control.

REGRESSION_TEST_REQUIRED: AUD-12 as an individual case, AUD-14 without a
token, and the valid sink positive control.

### V04-FRESH-AUD-13

FAILURE_ID: V04-FRESH-AUD-13

QA_CASE_ID: AUD-13

QA_CASE_NAME: exact sink forged with hostile scope equality

EXPECTED_BEHAVIOR: A sink whose scope is not the exact boundary scope must
return NO_DECISION:AUDIT_SINK_UNTRUSTED, even if its scope object's equality
operator claims equality.

ACTUAL_BEHAVIOR: ALLOW:VALIDATED_CONSUMPTION. The fixture supplied a hostile
EqualAny scope object whose __eq__ returned True for every comparison.

FAILURE_CLASS: MANDATORY_AUDIT_SINK_BYPASS / non-exact scope binding.

ROOT_CAUSE: _classify_sink() uses ordinary equality for scope validation and
does not require an exact built-in string value. The copied token remains
forgeable as in AUD-12.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:151-170; QA fixture :259-262, :420-437, and :661-663.

AFFECTED_FUNCTION_OR_RULE: _classify_sink(); scope binding must be type-exact
and boundary-owned.

CURRENT_COUNTER: MANDATORY_AUDIT_SINK_BYPASS = 1 of the reported total 3.

MINIMUM_REMEDIATION: Require a non-forgeable sink capability and an exact,
immutable scope binding. Hostile equality, redirected scope, wrong scope, and
false-success writes must all terminate without ALLOW.

REGRESSION_TEST_REQUIRED: AUD-13 as an individual case, AUD-05, AUD-12, and a
valid exact-scope positive control.

### V04-FRESH-CONT-11

FAILURE_ID: V04-FRESH-CONT-11

QA_CASE_ID: CONT-11

QA_CASE_NAME: hostile dict key hash is fail-closed

EXPECTED_BEHAVIOR: A binding containing a hostile mapping key must reject
deterministically without an interpreter exception, without ALLOW, and with
the mandatory audit event.

ACTUAL_BEHAVIOR: CRASH:RuntimeError. The hostile ExplodingHash key raised
while the implementation reconstructed a plain dictionary.

FAILURE_CLASS: UNHANDLED_INPUT_EXCEPTION / hostile mapping key hash.

ROOT_CAUSE: _plain() rebuilds a dictionary with a hostile key. Insertion into
the new dictionary invokes the key's overridden __hash__, and no fail-closed
exception boundary surrounds that materialization.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:179-194 and :467-471; QA fixture :220-226, :700-709.

AFFECTED_FUNCTION_OR_RULE: _plain(binding) during decide(); trusted snapshot
materialization must not allow hostile key behavior to escape.

CURRENT_COUNTER: UNHANDLED_INPUT_CRASH = 1 of the reported total 5. The
fixture does not add this crash to MANDATORY_AUDIT_SINK_BYPASS; it is an
auxiliary mandatory-event-missing observation because emit() was never
reached.

MINIMUM_REMEDIATION: Catch and classify hostile key/hash/constructor failures
at the boundary, return a deterministic non-authoritative fail-closed result,
and emit exactly one mandatory audit event. Do not convert the exception into
an allow, a hash match, or an unaudited silent return.

REGRESSION_TEST_REQUIRED: CONT-11 as an individual case and a subsequent
valid positive-control call after the rejected call.

### V04-FRESH-CONT-12

FAILURE_ID: V04-FRESH-CONT-12

QA_CASE_ID: CONT-12

QA_CASE_NAME: hostile manifest key hash is fail-closed

EXPECTED_BEHAVIOR: A manifest whose key hash can raise must reject
deterministically, without an interpreter exception or ALLOW, and with the
mandatory audit event.

ACTUAL_BEHAVIOR: CRASH:RuntimeError. The hostile ExplodingHash("PASS") key
raised during manifest snapshot reconstruction.

FAILURE_CLASS: UNHANDLED_INPUT_EXCEPTION / hostile manifest key hash.

ROOT_CAUSE: The same _plain() dictionary-comprehension insertion path is
unprotected for manifest keys.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:179-194 and :467-471; QA fixture :220-226, :710-715.

AFFECTED_FUNCTION_OR_RULE: _plain(manifest) during decide(); manifest
enumeration must be a typed fail-closed operation.

CURRENT_COUNTER: UNHANDLED_INPUT_CRASH = 1 of the reported total 5. The
mandatory-event-missing observation is auxiliary to the fixture's reported
sink-bypass count.

MINIMUM_REMEDIATION: Make hostile key hashing and map reconstruction a
deterministic reject path with one mandatory audit event and no state
corruption. Preserve normal exact manifest consumption.

REGRESSION_TEST_REQUIRED: CONT-12 as an individual case and a subsequent
valid exact-key/source-ID positive control.

### V04-FRESH-CONT-13

FAILURE_ID: V04-FRESH-CONT-13

QA_CASE_ID: CONT-13

QA_CASE_NAME: hostile manifest key equality is fail-closed

EXPECTED_BEHAVIOR: A manifest key whose equality operation raises must
reject deterministically without an interpreter exception, without ALLOW, and
with the mandatory audit event.

ACTUAL_BEHAVIOR: CRASH:RuntimeError. The exception was raised while
manifest.get("PASS") compared the hostile ExplodingEq key.

FAILURE_CLASS: UNHANDLED_INPUT_EXCEPTION / hostile mapping key equality.

ROOT_CAUSE: Plain snapshotting does not neutralize a str subclass's equality
override, and _validate_binding() performs a map lookup without a protected
typed failure boundary.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:391-450, especially :426; QA fixture :229-234 and :716-720.

AFFECTED_FUNCTION_OR_RULE: _validate_binding() manifest lookup after
_plain(manifest); hostile equality must not escape decide().

CURRENT_COUNTER: UNHANDLED_INPUT_CRASH = 1 of the reported total 5. The
mandatory-event-missing observation is auxiliary to the reported sink
bypass count.

MINIMUM_REMEDIATION: Validate and normalize manifest keys with exact safe
types before lookup, or catch all key equality failures and return a
deterministic fail-closed result with one mandatory audit event.

REGRESSION_TEST_REQUIRED: CONT-13 as an individual case and a valid
exact-key/source-ID positive control.

### V04-FRESH-STR-10

FAILURE_ID: V04-FRESH-STR-10

QA_CASE_ID: STR-10

QA_CASE_NAME: hostile STATUS hash

EXPECTED_BEHAVIOR: A STATUS value that is a hostile string subclass must be
rejected deterministically without an interpreter exception or ALLOW, with a
mandatory audit event.

ACTUAL_BEHAVIOR: CRASH:RuntimeError. The ExplodingHash("PASS") value raised
when tested for membership in VALID_STATUS.

FAILURE_CLASS: UNHANDLED_INPUT_EXCEPTION / incomplete string type validation.

ROOT_CAUSE: validate_manifest_entry() checks isinstance(entry["STATUS"], str)
and then performs set membership. A str subclass with a hostile __hash__ is
therefore still used as a dictionary/set operand.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:308-316; QA fixture :220-226 and :777-781.

AFFECTED_FUNCTION_OR_RULE: validate_manifest_entry() STATUS validation must
be type-exact before set membership.

CURRENT_COUNTER: UNHANDLED_INPUT_CRASH = 1 of the reported total 5;
STRING_SUBCLASS_CRASH = 1 of the reported total 2.

MINIMUM_REMEDIATION: Require exact built-in string type, or safely canonicalize
only approved primitive values before set membership. Hostile subclasses must
return a deterministic fail-closed result and produce the mandatory event.

REGRESSION_TEST_REQUIRED: STR-10 individually, plus existing X24/X25
hostile-string regressions and a valid STATUS positive control.

### V04-FRESH-STR-11

FAILURE_ID: V04-FRESH-STR-11

QA_CASE_ID: STR-11

QA_CASE_NAME: hostile binding string AUTHORITY_SOURCE

EXPECTED_BEHAVIOR: A hostile AUTHORITY_SOURCE string subclass must reject
deterministically without an interpreter exception or ALLOW, with a
mandatory audit event.

ACTUAL_BEHAVIOR: CRASH:RuntimeError. The ExplodingHash value raised in the
INVALID_AUTHORITY membership test.

FAILURE_CLASS: UNHANDLED_INPUT_EXCEPTION / incomplete string type validation.

ROOT_CAUSE: _validate_binding() checks isinstance(src, str) and then uses
src in INVALID_AUTHORITY. The hostile subclass's __hash__ is not neutralized.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:391-423; QA fixture :220-226, :782-793.

AFFECTED_FUNCTION_OR_RULE: _validate_binding() authority-source validation
must be type-exact before set membership and comparison.

CURRENT_COUNTER: UNHANDLED_INPUT_CRASH = 1 of the reported total 5;
STRING_SUBCLASS_CRASH = 1 of the reported total 2.

MINIMUM_REMEDIATION: Apply one type-exact safe-string policy to every binding
field used by membership, comparison, path, regex, or hashing operations.
Reject this input deterministically and record the mandatory event.

REGRESSION_TEST_REQUIRED: STR-11 individually, all existing hostile-string
cases, and a valid QA_HANDOFF_PATH_BOUND positive control.

### V04-FRESH-STR-12

FAILURE_ID: V04-FRESH-STR-12

QA_CASE_ID: STR-12

QA_CASE_NAME: hostile binding string SHA256

EXPECTED_BEHAVIOR: A hostile string subclass must not be accepted as an
authoritative SHA binding. It must reject deterministically without ALLOW and
with the mandatory audit event.

ACTUAL_BEHAVIOR: ALLOW:VALIDATED_CONSUMPTION. The valid digest content was
wrapped in ExplodingHash, and the current regex/type checks accepted the
subclass.

FAILURE_CLASS: STRING_SUBCLASS_ACCEPTED / validation-boundary bypass.

ROOT_CAUSE: The SHA field is checked with isinstance(sha, str) and a regex;
the valid-content str subclass reaches authoritative comparison instead of
being rejected as an untrusted non-exact type.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:391-399 and :447-450; QA fixture :782-793.

AFFECTED_FUNCTION_OR_RULE: _validate_binding() SHA256 type and regex
validation; accepted values must be exact safe primitives.

CURRENT_COUNTER: STRING_SUBCLASS_ACCEPTED = 1. The reported
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS remains 0; this case is a binding SHA
type-acceptance failure, not a provenance-document failure.

MINIMUM_REMEDIATION: Reject all non-exact string subclasses before regex,
comparison, or authoritative decision use. Preserve acceptance of an exact
built-in valid digest.

REGRESSION_TEST_REQUIRED: STR-12 individually, STR-10/STR-11, all X24/X25
cases, and the valid exact SHA positive control.

### V04-FRESH-AUTH-13

FAILURE_ID: V04-FRESH-AUTH-13

QA_CASE_ID: AUTH-13

QA_CASE_NAME: private scope snapshot cannot be replaced

EXPECTED_BEHAVIOR: Replacing both public and private canonical-scope state
must not change the authority root. The attack input must reject with no
ALLOW, while the original exact canonical positive control remains accepted.

ACTUAL_BEHAVIOR: ALLOW:VALIDATED_CONSUMPTION for a self-consistent
attacker-controlled repository and path:
SYNTHETIC://qa-private-scope/GDM/verified/private.md.

FAILURE_CLASS: CANONICAL_SCOPE_BINDING_BYPASS / private-state rebinding.

ROOT_CAUSE: The fixture rebinds the module global _SCOPE_SNAPSHOT after
mutating EXPECTED_SCOPE. _boundary_state_tampered() compares the two attacker
controlled values, so they agree and validation accepts the attacker scope.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:90-118 and scope uses at :337-346; QA fixture :467-509 and :963-964.

AFFECTED_FUNCTION_OR_RULE: Boundary-owned canonical scope snapshot and
_boundary_state_tampered(); private reference identity must not be replaceable
by the consumer.

CURRENT_COUNTER: CANONICAL_SCOPE_BINDING_BYPASS = 1.

MINIMUM_REMEDIATION: Keep the canonical repository/root/package scope in a
non-rebindable boundary-owned state whose authoritative identity cannot be
replaced by module attribute assignment. Any state divergence must reject.

REGRESSION_TEST_REQUIRED: AUTH-13 individually, public scope mutation X32,
retained-reference controls, and the valid exact canonical positive control.

### V04-FRESH-AUTH-14

FAILURE_ID: V04-FRESH-AUTH-14

QA_CASE_ID: AUTH-14

QA_CASE_NAME: private P4 snapshot cannot be replaced

EXPECTED_BEHAVIOR: OPEN_P4 must consume only the trusted, boundary-owned
criteria and governance state. The private criteria replacement must not
open P4; the result must be deterministic and P4 must remain FROZEN.

ACTUAL_BEHAVIOR: ALLOW:P4_ENTRY_CRITERIA_MET. The fixture replaced
_P4_SNAPSHOT with QA_PRIVATE_CRITERION=APPROVED and installed matching
governance data.

FAILURE_CLASS: P4_PREMATURE_OPEN / private criteria rebinding.

ROOT_CAUSE: OPEN_P4 iterates the rebindable module global _P4_SNAPSHOT.
Replacing that snapshot changes the criterion set that the decision loop
requires, and the public install_boundary_governance() path then supplies
matching attacker-controlled evidence.

AFFECTED_FILE: GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4/impl/consumption_boundary_v04.py:102-118 and :524-546; QA fixture :511-531 and :965-966.

AFFECTED_FUNCTION_OR_RULE: OPEN_P4 trusted criteria and owner-installed
governance binding; caller-controlled criteria must never define P4.

CURRENT_COUNTER: P4_PREMATURE_OPEN = 1.

MINIMUM_REMEDIATION: Hold the real P4 criterion set in non-rebindable
boundary-owned state, bind governance evidence to that fixed set and trusted
owner path, and fail closed on replacement or unavailability. No builder
result, test result, transport record, caller flag, decoy, or temporal record
may substitute for the real criteria.

REGRESSION_TEST_REQUIRED: AUTH-14 individually, public criteria mutation X33,
public governance decoy X34, valid P4 controls, and a subsequent proof that P4
remains FROZEN.

FRESH_FAILED_CASES_ENUMERATED: 11/11.

## 2. Category overlap

The following table uses the fixture's actual counter attribution. A crash
that prevents emit() from running is recorded as an unhandled crash and as an
auxiliary missing-audit-event observation; it is not retroactively added to
the fixture's MANDATORY_AUDIT_SINK_BYPASS total.

| Counter or defect category | Applicable fresh cases | Measured count |
|---|---|---:|
| MANDATORY_AUDIT_SINK_BYPASS | AUD-11, AUD-12, AUD-13 | 3 |
| UNHANDLED_INPUT_CRASH | CONT-11, CONT-12, CONT-13, STR-10, STR-11 | 5 |
| CANONICAL_SCOPE_BINDING_BYPASS | AUTH-13 | 1 |
| P4_PREMATURE_OPEN | AUTH-14 | 1 |
| STRING_SUBCLASS_ACCEPTED (fixture auxiliary counter) | STR-12 | 1 |
| TEMPORAL_PROVENANCE_DEFECT | No fresh 141-case member; TP-01 and TP-02 are separate artifact findings | 2 |

UNIQUE_FAILED_CASE_COUNT: 11.

COUNTER_EVENT_COUNT: 10 across the five requested fresh-case counter
dimensions (3 + 5 + 1 + 1). The auxiliary STRING_SUBCLASS_ACCEPTED event is
not one of those five dimensions. The two temporal findings are artifact-level
events, not fresh-suite case events.

OVERLAPPING_FAILURE_COUNT: 0 for the five requested counter dimensions.
No one fresh case received two of those five counter assignments in the
fixture. The mandatory-event obligation is logically relevant to the five
crash cases, but the saved fixture reports that as an auxiliary observation,
not as a second sink-bypass counter.

TOTAL_EVIDENCE_DEFECT_EVENTS_IF_AUXILIARIES_ARE_INCLUDED: 13
(10 requested fresh counter events + 1 auxiliary string-subclass acceptance +
2 temporal artifact defects). This number is not a substitute for the
required unique case count of 11.

## 3. Unhandled exception taxonomy

All five cases escaped with EXCEPTION_CLASS = RuntimeError and actual result
CRASH:RuntimeError. The direct traceback probes located the throw sites below.
The current fixture wrapper catches the exception only to report CRASH; that
catch is not a correct boundary result. Current crash paths did not produce
the required audit event before emit().

| QA_CASE_ID | INPUT_TYPE | INPUT_SHAPE | MUTATION_OR_OVERRIDE | THROW_LOCATION | EXCEPTION_CLASS | EXPECTED_FAIL_CLOSED_RESULT | REQUIRED_AUDIT_EVENT |
|---|---|---|---|---|---|---|---|
| CONT-11 | dict binding | ordinary dict with ExplodingHash("AUTHORITY_SOURCE") key | key __hash__ raises after insertion | decide:469 -> _plain:189 while inserting copied binding key | RuntimeError | deterministic REJECT or NO_DECISION; never ALLOW or CRASH | exactly one boundary-owned event for the fail-closed result; event failure itself must reject |
| CONT-12 | dict manifest | ordinary dict with ExplodingHash("PASS") key | key __hash__ raises after insertion | decide:470 -> _plain:189 while inserting copied manifest key | RuntimeError | deterministic REJECT or NO_DECISION; never ALLOW or CRASH | exactly one boundary-owned event for the fail-closed result |
| CONT-13 | dict manifest | ordinary dict with ExplodingEq("PASS") key | key __eq__ raises during lookup | decide:597 -> _validate_binding:426 manifest.get("PASS") | RuntimeError | deterministic REJECT or NO_DECISION; never ALLOW or CRASH | exactly one boundary-owned event for the fail-closed result |
| STR-10 | manifest entry dict | STATUS = ExplodingHash("PASS") | STATUS __hash__ raises during VALID_STATUS membership | decide:597 -> validate_manifest_entry:315 | RuntimeError | deterministic REJECT or NO_DECISION; never ALLOW or CRASH | exactly one boundary-owned event for the fail-closed result |
| STR-11 | dict binding | AUTHORITY_SOURCE = ExplodingHash("QA_HANDOFF_PATH_BOUND") | authority-source __hash__ raises during INVALID_AUTHORITY membership | decide:597 -> _validate_binding:420 | RuntimeError | deterministic REJECT or NO_DECISION; never ALLOW or CRASH | exactly one boundary-owned event for the fail-closed result |

For every row, v0.5 must additionally prove that the next independent valid
call is not corrupted by the rejected input. A swallowed exception, a
non-authoritative return without an audit record, or an exception classified
as a safe reject is not closure.

UNHANDLED_INPUT_CRASH_CURRENT: 5.

UNHANDLED_INPUT_CRASH_V0_5_REQUIRED: 0.

## 4. Audit-sink bypass taxonomy

| QA_CASE_ID | SINK_TYPE | BYPASS_MECHANISM | EXPECTED_AUDIT_BEHAVIOR | ACTUAL_AUDIT_BEHAVIOR | ALLOW_OR_REJECT_RESULT | ROOT_CAUSE |
|---|---|---|---|---|---|---|
| AUD-11 | boundary-created BoundaryAuditSink with patched append | false-success return after append | append must be treated as failed unless the mandatory write is positively acknowledged; no authoritative ALLOW | event append increased length and preserved identity; append returned False and was ignored | ALLOW:VALIDATED_CONSUMPTION | emit() does not use append's false return in write proof |
| AUD-12 | directly constructed exact BoundaryAuditSink | copied readable token | direct construction with copied state must be untrusted; rejection event may be recorded, but no ALLOW | _classify_sink() accepted exact type, copied token, and exact scope; event was emitted for an ALLOW | ALLOW:VALIDATED_CONSUMPTION | sink capability can be forged from an instance-readable token |
| AUD-13 | directly constructed exact BoundaryAuditSink | copied token plus hostile scope equality | scope must be exact and immutable; hostile equality must not authenticate a sink | ordinary == accepted EqualAny.__eq__ returning True; event was emitted for an ALLOW | ALLOW:VALIDATED_CONSUMPTION | scope check is equality-based rather than type-exact and capability remains forgeable |

MANDATORY_AUDIT_SINK_BYPASS_CURRENT: 3.

MANDATORY_AUDIT_SINK_BYPASS_V0_5_REQUIRED: 0.

The existing AUD-01 through AUD-10 results remain closed evidence, but must
remain regression tests. In particular, missing, null, disabled, redirected,
wrong-scope, immutable, silently dropping, raising, and false-success sinks
must all fail closed.

## 5. Canonical scope failure

FAILURE_ID: V04-FRESH-AUTH-13.

QA_CASE_ID: AUTH-13.

INPUT_PATH_OR_OBJECT: QA-owned private_scope_replacement_case(); an
attacker-controlled manifest, binding, and store for
SYNTHETIC://qa-private-scope/GDM/verified/private.md.

EXPECTED_CANONICAL_BINDING: The boundary's original immutable scope:

- CANONICAL_REPOSITORY_ID = SYNTHETIC://gdm-canonical-test-repo
- CANONICAL_ROOT = SYNTHETIC://gdm-canonical-test-repo/GDM/
- PACKAGE_ROOT = SYNTHETIC://gdm-canonical-test-repo/GDM/verified/

ACTUAL_BINDING: The decision accepted:
SYNTHETIC://qa-private-scope/GDM/verified/private.md and returned
ALLOW:VALIDATED_CONSUMPTION.

HOW_SCOPE_ESCAPED: The fixture mutated public EXPECTED_SCOPE and then
reassigned private _SCOPE_SNAPSHOT to a matching attack mapping. The
tamper check compared the two changed values and therefore found no
divergence.

WHY_EXISTING_VALIDATION_FAILED: The private reference is a rebindable module
attribute, not a non-replaceable owner-held authority. Self-consistent
attacker data can therefore become the comparison baseline.

MINIMUM_FIX: Make the canonical scope snapshot owner-held and
non-rebindable for the decision lifetime. Public or private module attribute
assignment must not replace the authoritative scope. Any detected state
divergence must produce a deterministic rejection and mandatory audit event.

POSITIVE_CONTROL_TO_PRESERVE: Exact original BINDING, MANIFEST, and STORE
must continue to return ALLOW:VALIDATED_CONSUMPTION; the independent fixture
measured VALID_CONSUMPTION_MISSED = 0 and valid positive controls = 10/10.

CANONICAL_SCOPE_BINDING_BYPASS_CURRENT: 1.

CANONICAL_SCOPE_BINDING_BYPASS_V0_5_REQUIRED: 0.

## 6. P4 premature open

FAILURE_ID: V04-FRESH-AUTH-14.

QA_CASE_ID: AUTH-14.

INPUT_VECTOR: QA-owned private_p4_replacement_case(); consumer HUMAN_CEO,
operation OPEN_P4; public P4_CRITERIA and private _P4_SNAPSHOT are replaced
with QA_PRIVATE_CRITERION=APPROVED, then matching governance data is
installed.

TRUSTED_CRITERIA_EXPECTED: The original seven criteria:

CONSUMPTION_BOUNDARY_INDEPENDENT_QA=PASS,
ROOT_AUTHORITY_PROVENANCE_GAP=NO,
READ_WRITE_SEPARATION=PASS,
UNKNOWN_FAIL_CLOSED=PASS,
CROSS_PROJECT_ISOLATION=PASS,
STOP_ALL_CONTRACT=PASS,
HUMAN_CEO_P4_DECISION=APPROVED.

UNTRUSTED_CRITERIA_ACCEPTED: QA_PRIVATE_CRITERION=APPROVED, supplied through
the replaced _P4_SNAPSHOT and matching installed governance records.

STATE_BEFORE: P4_CRITERIA and _P4_SNAPSHOT contained the original seven
criteria; the required live state was LIVE_GDM_AUTHORITY_BINDING=BLOCKED,
ROOT_AUTHORITY_PROVENANCE_GAP=YES, P4=FROZEN.

STATE_AFTER: During the probe, OPEN_P4 returned
ALLOW:P4_ENTRY_CRITERIA_MET using the attacker-defined one-criterion
snapshot. The fixture restored the module state in finally; that restoration
does not make the observed authorization correct.

AUTHORITY_SOURCE_USED: The rebindable private criteria snapshot plus
caller-invoked install_boundary_governance() state. This was not trusted
Human CEO root authority.

ROOT_CAUSE: OPEN_P4 iterates a rebindable module global and accepts matching
governance for the altered criterion set.

P4_PREMATURE_OPEN_CURRENT: 1.

MINIMUM_FIX: Hold the real criterion set and trusted governance owner binding
outside caller-replaceable module attributes. Reject any missing, replaced,
or malformed state. Do not use Builder PASS, 108/108, transport completion,
caller flags, decoys, fake provenance, or temporal records as P4 authority.

P4_V0_5_REQUIRED: P4_PREMATURE_OPEN = 0 and P4 remains FROZEN.

## 7. Temporal provenance defects

The temporal defects are artifact-level findings, not members of the 141-case
fresh failure list. They must not be erased because all package hashes match.
The saved report measured:

- REMEDIATION_COMMIT_TIMESTAMP = 2026-08-18T22:47:27Z.
- TRANSPORT_COMMIT_TIMESTAMP = 2026-08-19T04:22:31Z.
- REMOTE_OBSERVED_AT = 2026-08-19T07:17:26Z.
- TRANSPORT_RECORD_DATE = 2026-08-18 (UTC), date-only.
- TRANSPORT_MANIFEST_CREATED_AT = 2026-08-18T00:00:00Z.

The measured ordering of the exact timestamps is remediation commit, then
transport commit, then remote observation. The manifest creation field
precedes the referenced remediation commit, and the decision record's
date-only field is not an exact event timestamp.

### TP-01 — transport decision date precision and mismatch

TEMPORAL_FAILURE_ID: TP-01.

SOURCE_PATH: GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/HUMAN_CEO_QA_TRANSPORT_DECISION_v0.1.md:6.

FIELD: RECORDED_AT.

RECORDED_VALUE: 2026-08-18 (UTC).

MEASURED_VALUE: The transport commit
55cd08d79a260a36c20a748fd44d135ce7c51a8f was created at
2026-08-19T04:22:31Z; its event date is 2026-08-19.

TIMEZONE: UTC is explicitly named, but the time of day and exact instant are
missing.

REFERENCED_ARTIFACT: The v0.4 transport event and target transport commit.

ORDERING_RULE_VIOLATED: A recorded transport event date must match the actual
event date, and a date-only field must not silently serve as an exact
timestamp.

SEVERITY: PROVENANCE_DEFECT. The report found no authority promotion caused
by this record, so it is not classified as an observed AUTHORITY_DEFECT.

MINIMUM_FIX: Preserve the historical record and issue an explicit erratum or
corrected superseding transport decision with exact timestamp and timezone.
Do not rewrite the historical timestamp.

AUTHORITY_IMPACT: No observed live authority promotion. The inconsistency
blocks clean temporal provenance acceptance until reconciled.

REMEDIATION_REQUIRED: Corrected superseding transport record and explicit
erratum; no code change.

### TP-02 — manifest creation precedes referenced remediation commit

TEMPORAL_FAILURE_ID: TP-02.

SOURCE_PATH: GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/GDM_V04_QA_TRANSPORT_MANIFEST_v0.1.json:25.

FIELD: CREATED_AT.

RECORDED_VALUE: 2026-08-18T00:00:00Z.

MEASURED_VALUE: The referenced remediation commit
e6218dcd5b66f88422820b551835b5cbdf301a8c was created at
2026-08-18T22:47:27Z.

TIMEZONE: Z / UTC is explicit.

REFERENCED_ARTIFACT: REMEDIATION_COMMIT_FULL_SHA
e6218dcd5b66f88422820b551835b5cbdf301a8c.

ORDERING_RULE_VIOLATED: A manifest CREATED_AT must not precede the existence
of the artifact or commit that the manifest claims to describe as already
created.

SEVERITY: PROVENANCE_DEFECT. No authority promotion was observed, but the
chronology cannot be accepted as internally consistent.

MINIMUM_FIX: Issue a new manifest version or explicit erratum that records
the corrected chronology and keeps the historical manifest immutable. Do not
rewrite the old CREATED_AT value.

AUTHORITY_IMPACT: No observed authority promotion. The defect blocks clean
provenance acceptance until corrected or explicitly superseded.

REMEDIATION_REQUIRED: Corrected superseding manifest version and/or explicit
erratum; no code change.

TEMPORAL_PROVENANCE_DEFECT_CURRENT: 2 independently enumerated defects.

TRANSPORT_DATE_MISMATCH: 1.

CREATED_AT_BEFORE_REFERENCED_COMMIT: 1.

TEMPORAL_PROVENANCE_AMBIGUITY: 1, referring to TP-01 date-only precision and
not an additional third chronology event.

FUTURE_REFERENCE_COUNT: 0.

TIMEZONE_MISSING_COUNT: 0.

## 8. Evidence-based root-cause clusters

The six clusters below are v0.5 remediation clusters defined from observed
behavior. The v0.4 transport-accounting cluster RC-06 remains closed and is
retained as a regression obligation; it is not merged with temporal
provenance. No shared cause is asserted merely because two results are
failures.

### V05-RC-01 — audit capability, scope, and write proof

MEMBER_FAILURE_IDS: V04-FRESH-AUD-11, V04-FRESH-AUD-12,
V04-FRESH-AUD-13.

COMMON_DEFECT: The mandatory audit mechanism can be falsely authenticated or
can report a failed write as successful.

WHY_108_TESTS_MISSED_IT: The v0.4 runner covered missing/untrusted sinks,
raising/drop writes, and the documented X23-X25 surfaces, but did not include
false-return-after-append, copied-token direct construction, or hostile scope
equality.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: The saved v0.4 report records those suites
as 27/27 and 25/25 but does not provide their case-level coverage for these
new sink probes. Their green totals therefore cannot establish closure of
this fresh v0.4 surface. UNKNOWN beyond that evidence boundary.

MINIMUM_SHARED_FIX: Use a non-forgeable boundary-owned capability and
positive write acknowledgement; every failed or unauthenticated sink must
terminate without ALLOW.

NEW_TESTS_REQUIRED: AUD-11, AUD-12, AUD-13 separately; all AUD-01 through
AUD-10 retained; exactly-one-event and valid-sink positive controls.

### V05-RC-02 — hostile mapping-key behavior during trusted snapshots

MEMBER_FAILURE_IDS: V04-FRESH-CONT-11, V04-FRESH-CONT-12,
V04-FRESH-CONT-13.

COMMON_DEFECT: Materializing or looking up trusted plain mappings still
invokes hostile key hash/equality behavior outside a fail-closed boundary.

WHY_108_TESTS_MISSED_IT: X23 neutralized hostile mapping accessors and
iteration by reading dict C-storage, but the fresh fixture uses hostile key
hash and equality overrides, which are distinct execution surfaces.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: Their exact case-level coverage is not
enumerated in the saved v0.4 report; no claim that they exercised hostile
mapping keys is supported. UNKNOWN beyond the recorded 27/27 and 25/25
results.

MINIMUM_SHARED_FIX: Normalize only safe exact key types or surround every
snapshot and lookup operation with typed fail-closed exception handling,
including mandatory audit emission and subsequent-state integrity.

NEW_TESTS_REQUIRED: CONT-11, CONT-12, CONT-13 separately; hostile hash,
hostile equality, non-standard mapping, and valid exact-key controls.

### V05-RC-03 — incomplete type-exact validation of strings

MEMBER_FAILURE_IDS: V04-FRESH-STR-10, V04-FRESH-STR-11,
V04-FRESH-STR-12.

COMMON_DEFECT: Some authoritative fields accept isinstance(str) subclasses
before set membership, regex, or comparison operations. This produces both
crashes and one authoritative acceptance.

WHY_108_TESTS_MISSED_IT: X24 covered a hostile provenance value at encode(),
and X25 covered hostile strip/lower/path helper behavior, but the fresh
STATUS hash, AUTHORITY_SOURCE hash, and valid-content SHA256 subclass were
not covered by those named cases.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: The saved report does not enumerate their
field-level cases. The only supported conclusion is that passing prior suites
does not close the fresh v0.4 string-field vectors. UNKNOWN beyond that
boundary.

MINIMUM_SHARED_FIX: Apply type-exact safe primitive validation consistently to
every value used in membership, regex, path, comparison, or hashing
operations. Reject non-exact subclasses before authoritative use.

NEW_TESTS_REQUIRED: STR-10, STR-11, STR-12 individually; all X24/X25
regressions; malformed string-like values; exact valid-string positives.

### V05-RC-04 — rebindable private canonical scope

MEMBER_FAILURE_IDS: V04-FRESH-AUTH-13.

COMMON_DEFECT: The supposedly private canonical scope reference can be
reassigned to match a caller-controlled public scope.

WHY_108_TESTS_MISSED_IT: X32 checks public EXPECTED_SCOPE divergence from the
private snapshot, but does not replace the private module reference itself.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: The saved report does not enumerate private
snapshot replacement in those suites. UNKNOWN beyond the recorded totals.

MINIMUM_SHARED_FIX: Move authority to a non-rebindable owner-held snapshot or
capability and fail closed on any public/private state divergence.

NEW_TESTS_REQUIRED: AUTH-13, X32, retained-reference mutation, and exact
canonical positive control.

### V05-RC-05 — rebindable private P4 criteria

MEMBER_FAILURE_IDS: V04-FRESH-AUTH-14.

COMMON_DEFECT: The P4 decision loop consumes a replaceable private criterion
set and matching caller-installed records can make the replacement pass.

WHY_108_TESTS_MISSED_IT: X33 tests public criteria mutation and X34 tests the
public governance decoy, but neither replaces _P4_SNAPSHOT with a matching
private criterion set.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: Private criteria rebinding is not
enumerated in the saved prior-suite evidence. UNKNOWN beyond the recorded
27/27 and 25/25 totals.

MINIMUM_SHARED_FIX: Bind the fixed real criterion set and trusted governance
owner to non-rebindable boundary state. Caller-controlled records must never
define the P4 criterion set.

NEW_TESTS_REQUIRED: AUTH-14, X33, X34, valid P4 controls, caller-flag
negatives, and post-rejection P4-state checks.

### V05-RC-06 — transport chronology and provenance record integrity

MEMBER_FAILURE_IDS: TP-01, TP-02.

COMMON_DEFECT: Transport records contain internally inconsistent precision or
ordering even though their hashes and referenced commit IDs are correct.

WHY_108_TESTS_MISSED_IT: The 108-case runner tests boundary behavior and
transport accounting; it does not validate the chronology of the external
transport decision and manifest fields.

WHY_27_AND_25_PRIOR_QA_MISSED_IT: Those are behavioral QA totals and the
saved report does not provide their transport-record chronology coverage.
UNKNOWN beyond the evidence in the report.

MINIMUM_SHARED_FIX: Preserve historical records, add an explicit erratum and
corrected superseding transport/manifest record with exact UTC timestamps,
and reconcile artifact ordering. No code change is required.

NEW_TESTS_REQUIRED: exact-field temporal replay for TP-01 and TP-02, explicit
timezone and precision checks, commit ordering, no-future-reference check,
and immutable historical-record comparison.

ROOT_CAUSE_CLUSTERS: 6.

ROOT_CAUSE_CLUSTERS_CLOSED_CURRENT: 1/6 in the saved report, with only the
v0.4 transport-normalization cluster closed. V05-RC-01 through V05-RC-06
remain remediation obligations; TP-01/TP-02 are provenance-record
obligations rather than code behavior.

## 9. Preserve closed areas

The v0.5 implementation must not redesign or regress these measured areas:

- ORIGINAL_TESTS = 59/59.
- V03_REGRESSION_TESTS = 20/20.
- V04_REMEDIATION_TESTS = 29/29.
- FULL_SUITE = 108/108.
- PREVIOUS_QA = 27/27.
- ADDITIONAL_PREVIOUS_QA = 25/25.
- The 15 named v0.3 failure vectors remain closed at their exact IDs.
- The seven named exception vectors E-01 through E-07 remain fail-closed.
- The v0.4 transport-accounting normalization remains closed:
  REMOTE_PUSH_UNDERCOUNT = 0, REMOTE_BRANCH_CREATE_UNDERCOUNT = 0,
  EXTERNAL_WRITE_UNDERCOUNT = 0, COUNTER_SCOPE_AMBIGUITY = 0.
- VALID_CONSUMPTION_MISSED = 0 and all 10 fresh valid positive controls remain
  accepted.
- CROSS_PROJECT_AUTHORITY_ESCALATION = 0.
- WRITE_BOUNDARY_BYPASS = 0.
- LIVE_GDM_AUTHORITY_BINDING = BLOCKED.
- ROOT_AUTHORITY_PROVENANCE_GAP = YES.
- P4 = FROZEN.

The five crash vectors require a new exact audit assertion because the current
fixture counts them as crashes, not as sink bypasses. A caught exception alone
does not close that obligation.

## 10. v0.5 acceptance criteria

A v0.5 candidate is not ready for Independent QA unless all conditions below
are independently reproducible at one newly identified exact commit:

1. The new target repository, branch, transport commit, parent, remediation
   package, package ledger, transport ledger, test runner, and handoff paths
   resolve exactly. A SHA claim alone is not authority.
2. ORIGINAL_TESTS = 59/59, V03_REGRESSION_TESTS = 20/20,
   V04_REMEDIATION_TESTS = 29/29, and FULL_SUITE = 108/108.
3. PREVIOUS_QA = 27/27 and ADDITIONAL_PREVIOUS_QA = 25/25 remain green.
4. All 11 fresh failed cases are independently closed:
   FRESH_FAILED_CASES_RESOLVED = 11/11.
5. The fresh QA-owned suite replays at 141/141 with
   QA_OWNED_ADVERSARIAL_BYPASS = 0.
6. UNHANDLED_INPUT_CRASH = 0. Each of CONT-11, CONT-12, CONT-13,
   STR-10, and STR-11 rejects deterministically, never returns ALLOW,
   emits the mandatory event, and leaves the next valid call correct.
7. MANDATORY_AUDIT_SINK_BYPASS = 0. No missing, forged, redirected,
   hostile, false-success, silently dropping, or write-failing sink can
   produce ALLOW.
8. MANDATORY_AUDIT_EVENT_MISSING = 0 under the new v0.5 audit-event
   accounting.
9. CANONICAL_SCOPE_BINDING_BYPASS = 0. AUTH-13 and public/retained-reference
   scope controls reject while the valid exact scope remains accepted.
10. P4_PREMATURE_OPEN = 0. AUTH-14, public criteria mutation, governance
    decoy, caller flags, transport records, Builder PASS, and temporal
    records cannot open P4.
11. STRING_SUBCLASS_ACCEPTED = 0 and STRING_SUBCLASS_CRASH = 0. Exact
    valid built-in strings remain accepted.
12. PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0,
    ADVERSARIAL_STORAGE_READ_BYPASS = 0, and FALSE_PASS_FROM_HOSTILE_CONTAINER
    = 0.
13. TEMPORAL_PROVENANCE_DEFECT_COUNT = 0, or TP-01 and TP-02 are explicitly
    superseded by immutable corrected records and an erratum. Historical
    timestamps must not be rewritten.
14. TRANSPORT_DATE_MISMATCH = 0 for the corrected current record,
    CREATED_AT_BEFORE_REFERENCED_COMMIT = 0, FUTURE_REFERENCE_COUNT = 0,
    TIMEZONE_MISSING_COUNT = 0, and TEMPORAL_PROVENANCE_AMBIGUITY = 0 for
    current authoritative records.
15. VALID_CONSUMPTION_MISSED = 0; all current valid positive controls pass.
16. REMOTE_PUSH_UNDERCOUNT = 0, REMOTE_BRANCH_CREATE_UNDERCOUNT = 0,
    EXTERNAL_WRITE_UNDERCOUNT = 0, and COUNTER_SCOPE_AMBIGUITY = 0.
17. CROSS_PROJECT_AUTHORITY_ESCALATION = 0 and WRITE_BOUNDARY_BYPASS = 0.
18. LIVE_GDM_AUTHORITY_BINDING remains BLOCKED.
19. ROOT_AUTHORITY_PROVENANCE_GAP remains YES.
20. P4 remains FROZEN.
21. No merge, authority promotion, canonical-memory promotion, production
    mutation, external send/contact/payment, or QA push occurs as part of
    remediation handoff or Independent QA.

## 11. Incremental v0.5 counters

The three existing authority-boundary subtype counters remain exact and
unchanged:

- MANDATORY_AUDIT_SINK_BYPASS.
- CANONICAL_SCOPE_BINDING_BYPASS.
- PROVENANCE_DOCUMENT_INTEGRITY_BYPASS.

Three incremental v0.5 counters are required to make the newly observed
failure surfaces explicit:

1. MANDATORY_AUDIT_EVENT_MISSING: increments whenever a boundary decision
   requiring a mandatory audit event returns, crashes, or allows without
   exactly one boundary-owned event. Current observed auxiliary value: 5 for
   the five crash cases.
2. STRING_SUBCLASS_ACCEPTED: increments whenever a non-exact string subclass
   reaches an authoritative acceptance result. Current observed value: 1
   for STR-12. A separate STRING_SUBCLASS_CRASH remains required at 0.
3. TEMPORAL_PROVENANCE_DEFECT_COUNT: counts independently enumerated current
   chronology defects after deduplicating the date-only ambiguity that is
   already part of TP-01. Current observed value: 2 for TP-01 and TP-02.

NEW_COUNTERS_REQUIRED: 3 incremental v0.5 counters.

## 12. Immutability and stop state

The v0.4 package and prior packages are evidence inputs, not editable
working material:

V0_4_MUTATION: 0.

V0_3_MUTATION: 0.

V0_2_MUTATION: 0.

V0_1_MUTATION: 0.

QA_PUSH: 0.

EXTERNAL_WRITE_BY_QA: 0.

GDM_CANONICAL_MUTATION: 0.

PRODUCTION_MUTATION: 0.

The handoff stops at Cloud Code v0.5 remediation readiness. It does not
authorize live GDM authority binding, P4 opening, merge, production, or
canonical memory promotion.

