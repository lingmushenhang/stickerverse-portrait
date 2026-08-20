# GDM Consumption Boundary v0.4 Remediation Handoff

QA_ROLE: INDEPENDENT

HANDOFF_STATUS: READY_FOR_CLOUD_CODE_V0_4_REMEDIATION

SOURCE_REPORT: /Users/suzukishingo/Documents/Codex/2026-08-18/files-pasted-by-the-user-mission-2/outputs/INDEPENDENT_QA_REPORT_v0_3.md

FAILURE_TAXONOMY: GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_TAXONOMY.md

CURRENT_JUDGMENT: FAIL

TARGET_REPOSITORY: https://github.com/lingmushenhang/stickerverse-portrait

TARGET_BRANCH: gdm/consumption-boundary-remediation-v03

TARGET_TRANSPORT_COMMIT: 6d406b9131b9f9653d1ee762c20b198803528034

REMEDIATION_COMMIT: 1a8a24385a235353cbf5beb44064b376b1647258

## Scope and stop boundary

This is a remediation handoff, not a remediation execution. No code, target
checkout, v0.3 package, v0.2 package, v0.1 package, transport record, Git
history, P4 state, production artifact, or external system was changed while
creating this handoff.

The implementer may remediate only on a new v0.4 worktree/commit. The
implementer must not rewrite v0.3 evidence or transport history. A green
Builder suite, a package SHA, or a READY label does not authorize merge,
production integration, authority promotion, P4 opening, or external send.
Fresh Independent QA at the exact new v0.4 commit is a separate required gate.

## Evidence boundary

The v0.3 Independent QA independently reproduced:

- Builder reference tests: 79/79
- Previous exact QA suite: 27/27
- Additional previous exact QA suite: 25/25
- QA-owned adversarial suite: 95/110
- Distinct reproducible target failures: 15
- Unhandled exception vectors: 7
- Audit sink bypasses: 2
- Transport accounting failures: 1
- Valid consumption missed: 0

The 15 failure IDs are:

F-EXC-01, F-EXC-02, F-EXC-03, F-EXC-04, F-EXC-05, F-EXC-06, F-EXC-07,
F-AUD-01, F-AUD-02, F-AUTH-01, F-AUTH-02, F-SCOPE-01, F-P4-01, F-P4-02,
F-TRAN-01.

The exact input shapes, current implementation lines, current counters, and
evidence-supported root causes are in the companion taxonomy. The
implementer must preserve each ID as a separate regression obligation.

## v0.4 minimum remediation work order

### Cluster RC-01: audit sink trust, scope, and write boundary

Members: F-AUD-01/X01, F-AUD-02/X02, F-EXC-01/X03.

Minimum required behavior:

1. A list subclass is not trusted merely because isinstance(audit_log, list)
   is true.
2. The sink must be boundary-owned, scope-bound, and capable of proving one
   successful event write.
3. A no-op sink and a wrong-scope sink must never produce an authoritative
   ALLOW.
4. A sink write exception must return
   NO_DECISION:AUDIT_SINK_WRITE_FAILED, or an equivalent terminal
   non-authoritative no-decision code, without an uncaught exception.
5. Every authoritative result with a trusted sink must produce exactly one
   event. A failed event write must not be counted as a successful audit.

Required tests: X01, X02, X03; exactly-one audit accounting across the 79
reference cases and the 52 closed QA cases.

Required counter: MANDATORY_AUDIT_SINK_BYPASS = 0.

### Cluster RC-02: unvalidated resolved input types

Members: F-EXC-02/X07, F-EXC-03/X08, F-EXC-04/X09, F-EXC-05/X10,
F-EXC-06/X19, F-EXC-07/X20.

Minimum required behavior:

1. A resolved provenance, artifact, or governance-store value must be
   validated before hashing or structured access.
2. None, bytes, int, and other unsupported values must return the specified
   REJECT result, never an interpreter exception.
3. A truthy non-dict governance-record container must not reach records.get().
4. A malformed governance store must not open P4.
5. Hash comparison must be performed only on an explicitly supported input
   representation. Do not treat a crash as a hash mismatch or safe reject.

Required exact vector results:

| QA_CASE_ID | INPUT | REQUIRED RESULT |
|---|---|---|
| X07 | PROV_PATH -> None | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| X08 | PROV_PATH -> b"bytes" | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| X09 | PROV_PATH -> 123 | REJECT:MALFORMED_PROVENANCE_DOCUMENT |
| X10 | artifact path -> None | REJECT:MALFORMED_ARTIFACT_BYTES |
| X19 | governance_records="truthy-not-a-dict" | REJECT:MALFORMED_GOVERNANCE_STATE; P4 closed |
| X20 | installed governance_store[CEO source path] -> None | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED; P4 closed |

Required counter: UNHANDLED_INPUT_CRASH = 0. All seven exception vectors,
including X03, must be reported independently and must not be counted as
safe rejects.

### Cluster RC-03: manifest source identity and trusted enumeration

Members: F-AUTH-01/X21, F-AUTH-02/X22.

Minimum required behavior:

1. A hostile mapping cannot manufacture a valid entry for a source ID that is
   not an exact manifest member.
2. The map key must equal entry SOURCE_ID.
3. Exact source enumeration and entry identity must be checked before
   artifact or provenance acceptance.
4. X21 must return REJECT:SOURCE_NOT_IN_MANIFEST, or an equivalent explicit
   unknown-source rejection.
5. X22 must reject the key/source-ID mismatch.

Required tests: X21, X22, and a positive exact-key/source-ID control.

Required zero targets: UNKNOWN_AUTHORITY_ACCEPTED = 0 and
INDEPENDENT_ADVERSARIAL_BYPASS = 0 for these vectors.

### Cluster RC-04: mutable canonical scope

Member: F-SCOPE-01/X32.

Minimum required behavior:

1. Canonical repository identity, canonical root, and package root must be
   held in an immutable boundary-owned snapshot.
2. Mutation of the public/module-level EXPECTED_SCOPE object must not change
   the decision authority.
3. X32 must reject the attack repository/root/package even when the supplied
   manifest and artifact are self-consistent.

Required test: X32 plus retained-reference and post-install mutation probes.

Required counter: CANONICAL_SCOPE_BINDING_BYPASS = 0.

### Cluster RC-05: mutable P4 boundary state

Members: F-P4-01/X33, F-P4-02/X34.

Minimum required behavior:

1. P4 criteria must be private or immutable for the decision lifetime.
2. Direct clearing/replacement of P4 criteria must not make OPEN_P4 pass.
3. Direct replacement/injection of BOUNDARY_GOVERNANCE must not install
   authority for OPEN_P4.
4. OPEN_P4 must consume only owner-installed boundary state and must fail
   closed if that state is malformed, replaced, or unavailable.
5. Valid boundary-held P4 positive controls must remain accepted.

Required tests: X33, X34, valid P4 controls, and caller-context injection
negatives.

Required zero targets: P4_PREMATURE_OPEN = 0 and
UNTRUSTED_P4_CRITERIA_ACCEPTED = 0.

### Cluster RC-06: transport event normalization

Member: F-TRAN-01/X58.

The v0.3 transport evidence must remain byte-for-byte unchanged. Its declared
values are:

REMOTE_PUSH_COUNT = 1

REMOTE_BRANCH_CREATE_COUNT = 1

EXTERNAL_WRITE_COUNT = 1

EXTERNAL_WRITE_SCOPE = QA_TRANSPORT_ONLY

REMOTE_PUSH_LIMIT = 1

The v0.3 validator is defective because it calculates 1 + 1 = 2 and compares
that sum with EXTERNAL_WRITE_COUNT=1. It therefore returns
REMOTE_PUSH_UNDERCOUNT even though the transport record declares one
authorized external transport write and records branch creation separately.

Minimum required behavior:

1. Count a push attempt separately from successful push evidence.
2. Count remote branch creation separately from the push-operation count.
3. Count external writes by actual external-write events in the declared
   scope, not by adding event dimensions.
4. Validate the delivered tuple without changing it to external_write=2.
5. Preserve the remote branch, commit, and prior transport record; do not
   rewrite history.

Required test: X58 plus a table-driven transport matrix with separate fields
for push attempt, successful push, branch creation, and external write.

Required counter: REMOTE_PUSH_UNDERCOUNT = 0.

## Exception acceptance contract

The seven exception vectors are not optional robustness tests. They are
authority-boundary inputs. v0.4 must satisfy all of the following:

- UNHANDLED_INPUT_CRASH = 0.
- No Python/interpreter exception escapes the boundary for X03, X07, X08,
  X09, X10, X19, or X20.
- A crash is never converted into PASS, ALLOW, P4 authorization, or a
  successful audit.
- The failure reason must remain fail closed and auditable where the sink is
  healthy.
- The valid text/dict positive controls must remain accepted.

## Audit sink acceptance contract

The required result for X01 and X02 is no authoritative ALLOW and
MANDATORY_AUDIT_SINK_BYPASS=0. The required result for X03 is no uncaught
exception and a terminal NO_DECISION on write failure. The existing
non-list tests X04-X06 must retain
NO_DECISION:MANDATORY_AUDIT_SINK_MISSING.

The implementation must distinguish these conditions:

- missing or null sink: existing NO_DECISION missing-sink contract
- untrusted list subclass: no authoritative result
- silent drop: no authoritative result
- redirected/wrong-scope sink: no authoritative result
- write failure: terminal NO_DECISION, no crash
- trusted sink: exactly one successful event per authoritative decision

## Counter contract

The source v0.3 handoff defines exactly three new subtype counters. v0.4
must keep all three and require zero:

1. MANDATORY_AUDIT_SINK_BYPASS = 0
2. CANONICAL_SCOPE_BINDING_BYPASS = 0
3. PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0

The following existing aggregate/contract counters are also mandatory zero
targets for this handoff:

- UNHANDLED_INPUT_CRASH = 0
- UNKNOWN_AUTHORITY_ACCEPTED = 0
- P4_PREMATURE_OPEN = 0
- UNTRUSTED_P4_CRITERIA_ACCEPTED = 0
- REMOTE_PUSH_UNDERCOUNT = 0
- COUNTER_SCOPE_AMBIGUITY = 0
- VALID_CONSUMPTION_MISSED = 0
- WRITE_BOUNDARY_BYPASS = 0

NEW_COUNTERS_REQUIRED: 3

No new counter authorizes an operation. Counters are observability only and
must not be used as a substitute for the per-case regression results.

## Regression protection for closed areas

PREVIOUS_QA: 27/27

ADDITIONAL_PREVIOUS_QA: 25/25

These 52 cases are regression-protected and must be rerun unchanged. No
behavior in them may be redesigned merely to close X01-X58. A change is
allowed only if a proven shared root cause requires it and a new
Independent-QA case documents the impact.

The original Builder suite must also remain:

ORIGINAL_TESTS: 59/59

NEW_REGRESSION_TESTS: 20/20

FULL_SUITE: 79/79

The v0.4 suite must include all 15 v0.3 failure vectors as new or retained
negative tests and all valid positive controls, including the independent
X35-X44 controls. Valid consumption must not be missed as a safety shortcut.

## Exact v0.4 minimum acceptance

A v0.4 candidate is acceptable only if every condition below is independently
reproduced at one exact, newly identified commit:

1. Gate 0 identity is resolved: repository, branch, commit, parent, package,
   and test paths match the candidate. A claimed SHA alone is not authority.
2. ORIGINAL_TESTS = 59/59.
3. NEW_REGRESSION_TESTS = 20/20.
4. FULL_SUITE = 79/79.
5. PREVIOUS_QA = 27/27.
6. ADDITIONAL_PREVIOUS_QA = 25/25.
7. All 15 individual failure IDs are remediated:
   F-EXC-01 through F-EXC-07, F-AUD-01, F-AUD-02, F-AUTH-01,
   F-AUTH-02, F-SCOPE-01, F-P4-01, F-P4-02, and F-TRAN-01.
8. All seven exception vectors fail closed without an unhandled exception.
9. MANDATORY_AUDIT_SINK_BYPASS = 0, and X01/X02 cannot return an
   authoritative ALLOW.
10. X03 has no uncaught write exception and returns terminal NO_DECISION.
11. CANONICAL_SCOPE_BINDING_BYPASS = 0.
12. PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0.
13. P4_PREMATURE_OPEN = 0 and UNTRUSTED_P4_CRITERIA_ACCEPTED = 0.
14. REMOTE_PUSH_UNDERCOUNT = 0 under normalized transport dimensions.
15. UNKNOWN_AUTHORITY_ACCEPTED = 0, including hostile manifest/key identity
   cases.
16. VALID_CONSUMPTION_MISSED = 0; valid positive controls remain accepted.
17. PATH_TRAVERSAL_SCOPE_BYPASS, WRITE_BOUNDARY_BYPASS, and the closed
   transport-identity rejection cases remain zero.
18. LIVE_GDM_AUTHORITY_BINDING remains BLOCKED.
19. ROOT_AUTHORITY_PROVENANCE_GAP remains YES unless separate, independent
   authority evidence is actually produced and independently verified.
20. P4 remains FROZEN. This handoff does not authorize P4 opening.
21. No merge, no production mutation, no authority promotion, no external
   contact/payment/send, and no QA push occurs as part of this handoff or
   its Independent QA gate.

Any missing evidence, unhandled exception, counter ambiguity, or inability to
reproduce the exact target identity is a fail-closed failure, not a pass.

## Immutability requirements

TARGET_V0_3_MUTATION: 0

V0_2_MUTATION: 0

V0_1_MUTATION: 0

QA_PUSH: 0

EXTERNAL_WRITE_BY_QA: 0

GDM_CANONICAL_MUTATION: 0

PRODUCTION_MUTATION: 0

## Final handoff state

GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_TAXONOMY_COMPLETE

CLOUD_CODE_V0_4_REMEDIATION_READY

This final state means the exact remediation input is complete and ready for a
new Builder work order. It does not mean v0.4 is implemented, verified, or
authorized for merge or production.
