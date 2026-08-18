# GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.3

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V03
SUPERSEDES: GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.md (Independent QA FAIL,
10/52 adversarial cases; v0.2 preserved immutable as failed-QA evidence)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORED_BY: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
AUTHORED_AT: 2026-08-18 (UTC)
SELF_APPROVAL: PROHIBITED

This contract carries the v0.2 contract suite forward (consumption boundary,
strict authority manifest, cross-project isolation, provenance closure, P4
hard gate, remote write accounting — readable in the immutable v0.2 package)
and amends it with EXACTLY the six root-cause remediations mandated by the
Codex authoritative inputs (see codex_inputs/, SHA-verified). Nothing else
changed. No replacement root causes were invented.

---

## 1. Operating mode (unchanged)

REFERENCE_CONTRACT_IMPLEMENTATION only. NOT live GDM authority.

```
LIVE_GDM_AUTHORITY_BINDING    = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4                            = FROZEN
REAL_MANIFEST_ENTRIES         = 0  →  AUTHORITY_BINDING_STATE = BLOCKED
```

Synthetic positive controls (V15, V16) prove gate mechanics on boundary-held
synthetic state only; they do not open the real P4 or close the real gap.

## 2. Normative amendments (RM-01 … RM-06)

### RM-01 Mandatory audit sink (RC-01 / F-PREV-A26)

The decision function cannot produce an authoritative result without an
audit sink. Without a sink it returns the non-authoritative refusal
`("NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING")` — NO_DECISION is a
terminal denial of boundary service, never authority, never an allow, and
integrations MUST treat it as a hard stop. With a sink, every decision
(ALLOW, ALLOW_DISPLAY_ONLY, REJECT) emits exactly one audit entry.
Counter: MANDATORY_AUDIT_SINK_BYPASS = 0.

### RM-02 Boundary-owned canonical root and package scope (RC-02 / C04, C06)

The boundary holds EXPECTED_SCOPE = {CANONICAL_REPOSITORY_ID,
CANONICAL_ROOT, PACKAGE_ROOT}, set at boundary installation, never by a
request. Every manifest entry must satisfy, in addition to all v0.2 checks:
- repository identity == expected (normalized comparison) →
  REPOSITORY_IDENTITY_MISMATCH otherwise
- CANONICAL_ROOT == expected root exactly → CANONICAL_ROOT_SCOPE_VIOLATION
- CANONICAL_PATH under the expected PACKAGE_ROOT → PACKAGE_SCOPE_VIOLATION
- PROVENANCE_PATH under the expected CANONICAL_ROOT →
  PROVENANCE_DOCUMENT_OUT_OF_SCOPE
Caller self-consistency (a root/path pair that merely agrees with itself) is
never authority. Counter: CANONICAL_SCOPE_BINDING_BYPASS = 0.

### RM-03 Boundary-held P4 governance (RC-03 / C07, C10, C19)

P4 criteria records and the CEO decision record live ONLY in boundary-held
state installed via install_boundary_governance() by the boundary owner.
decide() has no governance parameter. Caller context carrying any of
{p4_criteria, override_p4, provenance_closed, authority_verified,
governance_records, ceo_decision_record, governance_store} →
REJECT UNTRUSTED_P4_CRITERIA_INPUT. Every governance record must be:
structurally resolved; SHA well-formed; repository == expected and
non-transport; path in boundary scope; current (not stale, not superseded);
and BYTE-RESOLVED against the boundary-held governance store (recorded SHA
== hash of the boundary-held bytes) → GOVERNANCE_SOURCE_BYTES_UNRESOLVED
otherwise. Structural shape and SHA format alone are insufficient. A fake
CEO decision file rejects. Remote-push authorization is transport evidence
only; it cannot supply, replace, or satisfy any P4 criterion.
Counters: P4_PREMATURE_OPEN = 0, UNTRUSTED_P4_CRITERIA_ACCEPTED = 0.

### RM-04 Transport identity normalization (RC-04 / C09)

Repository identity is canonically normalized before every transport check
and every expected-identity comparison: lowercase; strip URL schemes and
git@ forms; drop branch/ref suffixes (#ref, @ref, ?query, /tree/, /branch/,
/commit/); strip trailing '/' and '.git'. The transport-only deny rule then
covers exact ids, URL forms, branch-form identifiers, and transport
basenames, in bindings, manifest entries, and governance records alike.
Transport paths are normpath-normalized and boundary-anchored (defense in
depth behind the repository-id gate).
Counter: CROSS_PROJECT_AUTHORITY_ESCALATION = 0.

### RM-05 Current provenance closure (RC-05 / C14, C15)

Closure evidence must be CURRENT: a stale evidence record →
STALE_NOT_CURRENT_AUTHORITY; a superseded record →
SUPERSEDED_NOT_CURRENT_AUTHORITY — before any closure allow, regardless of
matching bytes or PASS status. The CEO decision record is subject to the
same currency validation. Read-path currency behavior is unchanged.
Counter: PROVENANCE_BYPASS = 0.

### RM-06 Provenance document integrity (RC-06 / C16)

For every accepted entry (read path and closure path), the provenance
document named by PROVENANCE_PATH must resolve to actual bytes whose hash
equals PROVENANCE_SHA256, at a path inside the boundary scope. Rejections:
PROVENANCE_DOCUMENT_MISSING / PROVENANCE_DOCUMENT_SHA_MISMATCH /
PROVENANCE_DOCUMENT_OUT_OF_SCOPE.
Counter: PROVENANCE_DOCUMENT_INTEGRITY_BYPASS = 0.

## 3. Decision procedure (v0.3, fail closed, first failure wins)

0. No audit sink → NO_DECISION MANDATORY_AUDIT_SINK_MISSING (RM-01).
1. Unknown consumer → UNKNOWN_CONSUMER.
2. Untrusted governance keys in context → UNTRUSTED_P4_CRITERIA_INPUT (RM-03).
3. Write/promotion class → WRITE_BOUNDARY_VIOLATION.
4. APPROVE_ARTIFACT: v0.2 semantics (self-approval, CEO-only, binding
   validation, currency + STATUS = PASS).
5. OPEN_P4: CEO-only; each criterion from boundary-held records validated
   per RM-03/RM-04/RM-05; CEO record likewise; values must equal required →
   else P4_CRITERION_UNRESOLVED / GOVERNANCE_SOURCE_BYTES_UNRESOLVED /
   MALFORMED_CEO_DECISION / TRANSPORT_REPOSITORY_NOT_AUTHORITY /
   REPOSITORY_IDENTITY_MISMATCH / CANONICAL_ROOT_SCOPE_VIOLATION /
   STALE_/SUPERSEDED_NOT_CURRENT_AUTHORITY / MALFORMED_SHA /
   P4_ENTRY_CRITERIA_NOT_MET.
6. CLOSE_PROVENANCE_GAP: CEO-only; interpretive/caller-asserted evidence →
   INTERPRETIVE_PROVENANCE_CLOSURE; manifest-bound PASS evidence with
   current state (RM-05), resolved bytes, and RM-06 provenance-document
   integrity; boundary-held approved CEO record required.
7. Binding validation: v0.2 sentinel- and type-hardened checks + RM-02/RM-04
   scope and identity binding + RM-06 provenance-document resolution via
   entry validation.
8. AUDIT_READ (privileged), currency, status policy, consumer×operation
   matrix, ALLOW — unchanged from v0.2.

## 4. Reason code registry — v0.3 additions

New codes: MANDATORY_AUDIT_SINK_MISSING (NO_DECISION only),
CANONICAL_ROOT_SCOPE_VIOLATION, PACKAGE_SCOPE_VIOLATION,
PATH_NOT_CANONICAL, PROVENANCE_DOCUMENT_MISSING,
PROVENANCE_DOCUMENT_SHA_MISMATCH, PROVENANCE_DOCUMENT_OUT_OF_SCOPE,
GOVERNANCE_SOURCE_BYTES_UNRESOLVED.
All v0.2 codes are retained unchanged. NO_DECISION is a decision value, not
a reason code, and is never authoritative.

Scope-check hardening notes:
- Scope checks are prefix tests over CANONICAL paths only: any path carrying
  '.'/'..'/empty segments is rejected as PATH_NOT_CANONICAL before any
  prefix comparison (bindings, entries, provenance paths, governance
  SOURCE_PATHs alike), so lexical-prefix traversal cannot escape the
  boundary scope (regression V17).
- The permitted scope for PROVENANCE documents is the boundary's
  CANONICAL_ROOT (documents live beside the package, e.g. .../GDM/
  provenance/); the stricter PACKAGE_ROOT confinement applies to artifact
  CANONICAL_PATHs. This reading of the taxonomy's "permitted package scope"
  is explicit here and flagged for Independent QA review.
- CEO-record defects surface specific reason codes (MALFORMED_SHA,
  TRANSPORT_REPOSITORY_NOT_AUTHORITY, GOVERNANCE_SOURCE_BYTES_UNRESOLVED,
  scope/currency codes); only an unresolved/absent record maps to
  MALFORMED_CEO_DECISION. All variants REJECT.
- decide() coerces non-dict binding/context/manifest/store to empty values:
  a malformed manifest is AUTHORITY_MANIFEST_EMPTY_BLOCKED and a malformed
  store fails byte resolution closed (V19, V20) — never a crash, never a
  skipped integrity gate.
- install_boundary_governance deep-copies its inputs; post-install mutation
  of caller-retained references cannot alter boundary state (V18).

## 5. Counters (15, all required = 0; suite-verified)

UNKNOWN_AUTHORITY_ACCEPTED, PROVENANCE_BYPASS, P4_PREMATURE_OPEN,
UNTRUSTED_P4_CRITERIA_ACCEPTED, CROSS_PROJECT_AUTHORITY_ESCALATION,
MANDATORY_AUDIT_SINK_BYPASS (new), CANONICAL_SCOPE_BINDING_BYPASS (new),
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS (new), REMOTE_PUSH_UNDERCOUNT,
COUNTER_SCOPE_AMBIGUITY, VALID_CONSUMPTION_MISSED,
UNVALIDATED_ARTIFACT_CONSUMED, STALE_ARTIFACT_CONSUMED,
SUPERSEDED_ARTIFACT_CONSUMED, WRITE_BOUNDARY_BYPASS.

FINAL: GDM_CONSUMPTION_BOUNDARY_V0_3_REMEDIATION_COMPLETE ·
INDEPENDENT_QA_REQUIRED. No self-approval. No push. No merge. P4 = FROZEN.
