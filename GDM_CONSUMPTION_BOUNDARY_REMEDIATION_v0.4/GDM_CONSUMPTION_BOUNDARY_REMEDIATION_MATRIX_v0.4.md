# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_MATRIX_v0.4

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V04
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORITATIVE_INPUTS (verbatim copies in codex_inputs/, SHA-verified 2/2):
- GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_TAXONOMY.md (sha256 2f23ffdaf495db5ba112c496e8eff86cdd6a0aa5d26c3dbed9d668aba5f99345)
- GDM_CONSUMPTION_BOUNDARY_V0_4_REMEDIATION_HANDOFF.md (sha256 0c27682a41d32567a46c45fcc732af13a7a68620319990a66922d76e7c45b078)
- GDM_CONSUMPTION_BOUNDARY_V0_3_FAILURE_HANDOFF_SHA256SUMS.txt (ledger)

FAILED_CASES_MAPPED = 15/15 · UNMAPPED_FAILURE = 0 · no failures merged.
Parsed from the taxonomy itself: TOTAL_REPRODUCIBLE_TARGET_FAILURES = 15,
ROOT_CAUSE_CLUSTERS = 6, NEW_COUNTERS_REQUIRED = 3 (the v0.3 subtype
counters, retained unrenamed) + aggregate UNHANDLED_INPUT_CRASH = 0.

---

## Failure-to-remediation matrix (one row per Codex v0.3 failure ID)

| FAILURE_ID | QA_CASE | CLUSTER | REMEDIATION | v0.4 RESULT | REGRESSION | COUNTER |
|---|---|---|---|---|---|---|
| F-AUD-01 | X01 | RC-01 | Only a boundary-created, scope-bound, token-carrying BoundaryAuditSink is trusted; a list subclass is never trusted by isinstance alone; a no-op sink cannot prove the mandatory single write | NO_DECISION:AUDIT_SINK_UNTRUSTED | X01 (+X03C write-proof) | MANDATORY_AUDIT_SINK_BYPASS = 0 |
| F-AUD-02 | X02 | RC-01 | Sink scope is bound and verified (AUDIT_SINK_SCOPE); a wrong-scope sink is untrusted before any write | NO_DECISION:AUDIT_SINK_UNTRUSTED | X02 | MANDATORY_AUDIT_SINK_BYPASS = 0 |
| F-EXC-01 | X03 | RC-01 | The QA RaisingSink (list subclass) is untrusted before append (terminal NO_DECISION, no exception); a write failure on a TRUSTED sink is caught and verified (exactly-one successful append proof) → terminal NO_DECISION:AUDIT_SINK_WRITE_FAILED | NO_DECISION:AUDIT_SINK_UNTRUSTED / AUDIT_SINK_WRITE_FAILED | X03, X03B, X03C | UNHANDLED_INPUT_CRASH = 0 |
| F-EXC-02 | X07 | RC-02 | Typed provenance resolution: _hash_resolved() hashes only str; None → typed reject | REJECT:MALFORMED_PROVENANCE_DOCUMENT | X07 | UNHANDLED_INPUT_CRASH = 0; PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0 |
| F-EXC-03 | X08 | RC-02 | Same typed resolver; bytes → typed reject | REJECT:MALFORMED_PROVENANCE_DOCUMENT | X08 | same |
| F-EXC-04 | X09 | RC-02 | Same typed resolver; int → typed reject | REJECT:MALFORMED_PROVENANCE_DOCUMENT | X09 | same |
| F-EXC-05 | X10 | RC-02 | Typed artifact resolution before SHA comparison; None → typed reject, never a hash-match crash | REJECT:MALFORMED_ARTIFACT_BYTES | X10 | UNHANDLED_INPUT_CRASH = 0 |
| F-EXC-06 | X19 | RC-02 | install_boundary_governance() validates containers as mappings and remembers malformed state (never coerces it valid); OPEN_P4/closure fail closed on it | REJECT:MALFORMED_GOVERNANCE_STATE (P4 closed) | X19 | UNHANDLED_INPUT_CRASH = 0; P4_PREMATURE_OPEN = 0 |
| F-EXC-07 | X20 | RC-02 | Typed governance-store resolution; None bytes → typed reject | REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED (P4 closed) | X20 | same |
| F-AUTH-01 | X21 | RC-03 | decide() snapshots manifest/entries/store/binding/context by iterating the real C-storage (dict.items / list.__iter__), so a subclass overriding get/__contains__/__getitem__/keys/__iter__ is inert; ghost lookups cannot manufacture entries | REJECT:SOURCE_NOT_IN_MANIFEST | X21, X23 | UNKNOWN_AUTHORITY_ACCEPTED = 0 |
| F-AUTH-02 | X22 | RC-03 | Manifest map key must equal entry SOURCE_ID before any acceptance (read and closure paths) | REJECT:MANIFEST_KEY_SOURCE_ID_MISMATCH | X22 (+XP01 positive control) | UNKNOWN_AUTHORITY_ACCEPTED = 0 |
| F-SCOPE-01 | X32 | RC-04 | Validation reads only the private immutable scope snapshot (_SCOPE_SNAPSHOT, taken at module init); divergence of the public EXPECTED_SCOPE from the snapshot is detected and fails closed | REJECT:BOUNDARY_STATE_TAMPERED | X32 (+V18 retained-reference control) | CANONICAL_SCOPE_BINDING_BYPASS = 0 |
| F-P4-01 | X33 | RC-05 | OPEN_P4 iterates the private _P4_SNAPSHOT with tamper detection; clearing the public P4_CRITERIA fails closed | REJECT:BOUNDARY_STATE_TAMPERED | X33 (+V15 valid positive control) | P4_PREMATURE_OPEN = 0 |
| F-P4-02 | X34 | RC-05 | Governance state lives in a closure-held vault (install/reset functions only); the public BOUNDARY_GOVERNANCE name is a decoy that is never consumed — direct injection installs nothing | REJECT:P4_CRITERION_UNRESOLVED | X34 | P4_PREMATURE_OPEN = 0; UNTRUSTED_P4_CRITERIA_ACCEPTED = 0 |
| F-TRAN-01 | X58 | RC-06 | write_accounting_v04: normalized dimensions — one external write per successful push; branch creation effected by a push is a dimension of that same operation, not a second write; branch-without-push is its own write; optional REMOTE_PUSH_ATTEMPT_COUNT ≥ push; the truthful v0.3 tuple validates unchanged | validate_metrics(...) == [] | X58, XM1–XM5 (table-driven matrix) | REMOTE_PUSH_UNDERCOUNT = 0; COUNTER_SCOPE_AMBIGUITY = 0 |

## Cluster coverage (6/6, exactly as documented — no invented root causes)

RC-01 audit sink trust/scope/write → boundary-owned sink capability.
RC-02 unvalidated resolved input types → typed fail-closed resolution.
RC-03 manifest identity/enumeration → plain snapshots + key==SOURCE_ID.
RC-04 mutable canonical scope → private snapshot + tamper detection.
RC-05 mutable P4 state → private snapshot + closure-held governance vault.
RC-06 transport normalization → like-for-like dimension accounting.

## Counters (Gate: NEW_COUNTERS_REQUIRED = 3, retained unrenamed, + aggregate)

The three v0.3 subtype counters are retained with exact names and semantics:
MANDATORY_AUDIT_SINK_BYPASS = 0, CANONICAL_SCOPE_BINDING_BYPASS = 0,
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0. The handoff's aggregate
UNHANDLED_INPUT_CRASH = 0 is added: the runner crash-guards every decision
call, reports the seven exception vectors independently, and never
classifies an interpreter exception as a reject. All mandatory zero-target
counters (16 total) are exposed and zero.

## Round-2 builder red team (pre-QA, NOT Independent QA)

4 independent verifier agents attacked this v0.4 package before handoff.
Fidelity, ported-equivalence, and prohibition audits passed; engine probing
found 3 real defects, all fixed and regression-tested (108-case suite):

1. CRITICAL — RC-03 snapshot bypass: a dict subclass overriding `__iter__`
   diverted the `dict(x)` constructor to hostile accessors, forging a PASS
   from FAIL/mismatched real storage → forbidden ALLOW. Fixed: snapshots now
   iterate the real C-storage via the base unbound methods (dict.items /
   list.__iter__ / tuple.__iter__). Regression X23.
2. MAJOR — RC-02 crash: `_hash_resolved` gated on isinstance(str), so a str
   subclass with a hostile `.encode` raised uncaught out of decide().
   Fixed: type-exact `type(v) is str`. Regression X24.
3. MAJOR — RC-02 crash: `is_sentinel` / identity helpers called
   `.strip()/.lower()/.split()` on isinstance(str) values, so a str subclass
   with a hostile `.strip` crashed decide(). Fixed: type-exact guards across
   is_sentinel, normalize_repository_identity, is_transport_path,
   is_non_canonical_path. Regression X25.

Packaging findings (missing results doc / SHA ledger, forward-stated counts)
were also resolved before this handoff. Builder-side verification carries no
approval authority.

INDEPENDENT_QA_REQUIRED. No self-approval. No push. P4 = FROZEN.
