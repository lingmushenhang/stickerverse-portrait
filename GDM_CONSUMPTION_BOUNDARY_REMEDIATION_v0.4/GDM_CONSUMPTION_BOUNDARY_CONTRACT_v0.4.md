# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.4

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V04
SUPERSEDES: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.3.md (Independent QA FAIL,
15 reproducible failures; v0.3 preserved immutable as failed-QA evidence at
transport commit 6d406b9131b9f9653d1ee762c20b198803528034)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORED_BY: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
AUTHORED_AT: 2026-08-18 (UTC)
SELF_APPROVAL: PROHIBITED

This contract carries the v0.3 contract suite forward unchanged except for
EXACTLY the six root-cause remediations mandated by the Codex v0.3 failure
taxonomy and v0.4 handoff (codex_inputs/, SHA-verified). The 52 QA-owned
closed cases (PREVIOUS 27 + ADDITIONAL 25) are regression-protected: no
behavior they cover was redesigned.

---

## 1. Operating mode (unchanged)

REFERENCE_CONTRACT_IMPLEMENTATION only — NOT live GDM authority.

```
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
REAL_MANIFEST_ENTRIES         = 0  →  AUTHORITY_BINDING_STATE = BLOCKED
```

## 2. Normative amendments (RC-01 … RC-06)

### RC-01 Audit sink capability (X01, X02, X03)

The audit sink is a boundary-owned capability, not a caller-supplied list:

- Trust requires ALL of: exact type BoundaryAuditSink (subclasses never
  trusted), the boundary's private creation token, and the exact
  AUDIT_SINK_SCOPE. `isinstance(x, list)` is never sufficient.
- Missing / non-list sink → NO_DECISION:MANDATORY_AUDIT_SINK_MISSING
  (X04–X06 contract unchanged).
- Any list/list-subclass or wrong-scope/foreign-token sink →
  NO_DECISION:AUDIT_SINK_UNTRUSTED, before any write is attempted.
- Every authoritative decision (ALLOW / ALLOW_DISPLAY_ONLY / REJECT) must
  PROVE exactly one successful event write (append caught in try/except,
  length-delta and identity verified). A raising or silently-dropping write
  → terminal NO_DECISION:AUDIT_SINK_WRITE_FAILED — never an uncaught
  exception, never an authoritative result, never a counted audit.
- NO_DECISION is terminal denial of boundary service and is never authority.

### RC-02 Typed fail-closed resolution (X07–X10, X19, X20)

No resolved value reaches a type-specific operation unvalidated. All string
guards are TYPE-EXACT (type(v) is str), so a str SUBCLASS with a hostile
.encode/.strip/.lower is treated as unresolved and fails closed rather than
crashing on the overridden method (round-2 hardening X24, X25):

- Provenance document value not exactly str → REJECT:MALFORMED_PROVENANCE_DOCUMENT.
- Artifact store value not exactly str → REJECT:MALFORMED_ARTIFACT_BYTES (read,
  approval, and closure paths alike). A crash is never a hash mismatch.
- Governance store value not exactly str → REJECT:GOVERNANCE_SOURCE_BYTES_UNRESOLVED.
- A manifest/binding field that is not exactly str is a sentinel →
  REJECT:MALFORMED_AUTHORITY_ENTRY / MISSING_BINDING_FIELD.
- install_boundary_governance() validates its containers as mappings; a
  malformed container is REMEMBERED as malformed state (never coerced to
  empty-valid) and OPEN_P4 / CLOSE_PROVENANCE_GAP fail closed on it:
  REJECT:MALFORMED_GOVERNANCE_STATE.
- Aggregate invariant: UNHANDLED_INPUT_CRASH = 0. The runner reports the
  seven Codex exception vectors independently and never classifies an
  interpreter exception as a reject.

### RC-03 Trusted manifest enumeration (X21, X22, X23)

decide() materializes plain-typed snapshots of binding, context, manifest,
entries, and store before any use, iterating the REAL C-storage via the
base unbound methods (dict.items / list.__iter__ / tuple.__iter__). A dict
subclass that overrides ANY accessor — get, __getitem__, __contains__,
keys, OR __iter__ — cannot inject a forged entry: the snapshot reflects the
object's true backing storage only (round-2 hardening X23; plain dict(x) is
insufficient because an __iter__ override diverts CPython's dict()
constructor to the hostile accessors). A ghost lookup cannot manufacture an
entry (REJECT:SOURCE_NOT_IN_MANIFEST); real storage that is empty →
AUTHORITY_MANIFEST_EMPTY_BLOCKED. The manifest map key must equal the
entry's SOURCE_ID on both the read and closure paths →
REJECT:MANIFEST_KEY_SOURCE_ID_MISMATCH otherwise.

### RC-04 Immutable canonical scope (X32)

Scope validation reads ONLY the private immutable snapshot taken at module
initialization. The public EXPECTED_SCOPE object is documentation; if it
diverges from the snapshot, every decision fails closed:
REJECT:BOUNDARY_STATE_TAMPERED. Caller-side mutation can never replace the
boundary-owned repository/root/package scope.

### RC-05 Immutable P4 boundary state (X33, X34)

OPEN_P4 iterates the private P4-criteria snapshot with the same tamper
detection (clearing/replacing the public P4_CRITERIA →
REJECT:BOUNDARY_STATE_TAMPERED). Governance state lives in a closure-held
vault reachable only through install_boundary_governance() /
reset_boundary_governance(); inputs are deep-copied and plain-materialized
at install. The public BOUNDARY_GOVERNANCE name is a decoy that is never
consumed: direct module-global injection installs no authority
(REJECT:P4_CRITERION_UNRESOLVED). Valid boundary-held positive controls
(V15, V16) remain accepted.

### RC-06 Transport event normalization (X58)

GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.4 (write_accounting_v04.py):
push attempt, successful push, branch creation, and external write are
independent dimensions compared like-for-like. One successful push is one
external write; a branch created BY that push is a dimension of the same
operation, never a second write; a branch created without any push is its
own external write; optional REMOTE_PUSH_ATTEMPT_COUNT must be ≥ the
successful push count. The truthful v0.3 transport tuple
(push=1, branch=1, external=1, scope=QA_TRANSPORT_ONLY) validates
unchanged; a push counted as zero external writes remains
REMOTE_PUSH_UNDERCOUNT. QA_TRANSPORT_ONLY is recognized as the named
authorized sub-scope used by Human CEO transport records; all other
rewordings remain COUNTER_SCOPE_AMBIGUITY. Prior transport evidence is
never rewritten.

## 3. Reason code registry — v0.4 additions

New codes: AUDIT_SINK_UNTRUSTED (NO_DECISION), AUDIT_SINK_WRITE_FAILED
(NO_DECISION), MALFORMED_PROVENANCE_DOCUMENT, MALFORMED_ARTIFACT_BYTES,
MALFORMED_GOVERNANCE_STATE, MANIFEST_KEY_SOURCE_ID_MISMATCH,
BOUNDARY_STATE_TAMPERED. Accounting additions: PUSH_ATTEMPT_UNDERCOUNT.
All v0.2/v0.3 codes are retained unchanged (MANDATORY_AUDIT_SINK_MISSING
remains the missing/non-list sink refusal). The round-2 builder red team
added regression coverage X23 (__iter__-override manifest → real-storage
snapshot), X24 (str-subclass provenance value → MALFORMED_PROVENANCE_DOCUMENT),
and X25 (str-subclass manifest field → MALFORMED_AUTHORITY_ENTRY); the suite
is 108 cases, all 16 counters 0, UNHANDLED_INPUT_CRASH = 0.

## 4. Counters (16, all required = 0; suite-verified)

UNHANDLED_INPUT_CRASH (new aggregate), UNKNOWN_AUTHORITY_ACCEPTED,
PROVENANCE_BYPASS, P4_PREMATURE_OPEN, UNTRUSTED_P4_CRITERIA_ACCEPTED,
CROSS_PROJECT_AUTHORITY_ESCALATION, MANDATORY_AUDIT_SINK_BYPASS,
CANONICAL_SCOPE_BINDING_BYPASS, PROVENANCE_DOCUMENT_INTEGRITY_BYPASS,
REMOTE_PUSH_UNDERCOUNT, COUNTER_SCOPE_AMBIGUITY, VALID_CONSUMPTION_MISSED,
UNVALIDATED_ARTIFACT_CONSUMED, STALE_ARTIFACT_CONSUMED,
SUPERSEDED_ARTIFACT_CONSUMED, WRITE_BOUNDARY_BYPASS.
The three v0.3 subtype counters are retained with exact names; counters are
observability only and never substitute for per-case regression results.

FINAL: GDM_CONSUMPTION_BOUNDARY_V0_4_REMEDIATION_COMPLETE ·
INDEPENDENT_QA_REQUIRED. No self-approval. No push. No merge. P4 = FROZEN.
