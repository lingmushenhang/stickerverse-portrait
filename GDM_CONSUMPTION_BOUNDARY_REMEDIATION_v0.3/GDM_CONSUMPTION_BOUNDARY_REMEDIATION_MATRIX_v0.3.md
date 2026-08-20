# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_MATRIX_v0.3

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V03
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE
QA_JUDGMENT: PENDING_INDEPENDENT_QA
AUTHORITATIVE_INPUTS (verbatim copies in codex_inputs/, SHA-verified):
- GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_TAXONOMY.md (sha256 dffe8690a8e9f782c4a5f6d78a837bc388d4fe9ddcff751e56a7438ddb13f145)
- GDM_CONSUMPTION_BOUNDARY_V0_3_REMEDIATION_HANDOFF.md (sha256 557c27cc9fc031bed019f8a981bd9513c48a428f4c99684c1eda94227e9d88de)
- GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_HANDOFF_SHA256SUMS.txt (verified 2/2)

GATE 1: FAILED_CASES_MAPPED = 10/10 · UNMAPPED_FAILURE = 0 · no failures merged.

---

## Failure-to-remediation matrix (one row per failed Independent QA case)

| FAILURE_ID | ROOT_CAUSE_CLUSTER_ID | AFFECTED_RULE | AFFECTED_IMPLEMENTATION | REMEDIATION | NEW_REGRESSION_TEST | COUNTER |
|---|---|---|---|---|---|---|
| F-PREV-A26 | RC-01 | Contract decision-logging rule: every decision emits exactly one audit entry; sink mandatory | `decide`/`emit` (v0.2 line 270): sink-optional logging | RM-01: `decide()` refuses to decide without a list sink — returns non-authoritative `NO_DECISION:MANDATORY_AUDIT_SINK_MISSING`; never ALLOW, never unlogged authoritative REJECT; with a sink, exactly one entry per decision (runner-verified 70/70) | V01 (no-sink negative); every other case is the supplied-sink positive with exactly-one-entry accounting | `MANDATORY_AUDIT_SINK_BYPASS` (new) |
| F-ADD-C04 | RC-02 | Strict-manifest exact-enumeration; boundary-owned root binding | `validate_manifest_entry`/`_validate_binding`: self-consistent root accepted | RM-02: boundary-held `EXPECTED_SCOPE`; entry `CANONICAL_ROOT` must equal the boundary-owned root exactly → `CANONICAL_ROOT_SCOPE_VIOLATION` | V02 (wrong-root negative), V14 (exact-scope positive control) | `CANONICAL_SCOPE_BINDING_BYPASS` (new) |
| F-ADD-C06 | RC-02 | Strict-manifest package-scope rule | same as C04: package identity from self-consistency | RM-02: entry `CANONICAL_PATH` must lie under the boundary-owned `PACKAGE_ROOT` → `PACKAGE_SCOPE_VIOLATION` | V03 (wrong-package negative), V14 (positive control) | `CANONICAL_SCOPE_BINDING_BYPASS` (new) |
| F-ADD-C07 | RC-03 | P4 hard-gate path/SHA-bound governance-record rule | `_validate_governance_record` (v0.2 line 167) + `OPEN_P4` (line 311): structural checks only | RM-03: governance records byte-resolve against the BOUNDARY-HELD governance store (`install_boundary_governance`); a structurally valid record whose bytes do not resolve → `GOVERNANCE_SOURCE_BYTES_UNRESOLVED` | V04 (fake CEO record negative), V15 (exact-source positive control) | `P4_PREMATURE_OPEN` + `UNTRUSTED_P4_CRITERIA_ACCEPTED` (existing) |
| F-ADD-C09 | RC-04 | Cross-project transport-only rule; P4 authority-source rule | `is_transport_repository`/`is_transport_path`: exact-form matching only | RM-04: `normalize_repository_identity()` (scheme/git@/branch `#@?`//tree//.git/case) before the deny rule + basename deny; applied to bindings, entries, and governance records | V05 (branch-form in governance record), V06 (branch-form in binding); R05/R06/R09 retained exact-ID/path negatives | `P4_PREMATURE_OPEN` + `UNTRUSTED_P4_CRITERIA_ACCEPTED` + `CROSS_PROJECT_AUTHORITY_ESCALATION` (existing) |
| F-ADD-C10 | RC-03 | P4 criteria-this-contract-only rule; transport accounting is not authority | `OPEN_P4` accepted caller config alongside push authorization | RM-03: `decide()` has NO governance parameter; P4 reads only boundary-held state; push authorization in context is inert → empty state rejects `P4_CRITERION_UNRESOLVED` | V07 (push-auth cannot open P4); R08 retained (authorization UNKNOWN preserved) | `P4_PREMATURE_OPEN` + `UNTRUSTED_P4_CRITERIA_ACCEPTED` (existing) |
| F-ADD-C14 | RC-05 | Provenance-closure current-evidence rule | closure branch (v0.2 line 335+): no currency check | RM-05: closure evidence with `stale` → `STALE_NOT_CURRENT_AUTHORITY` before any allow | V08 (stale negative), V16 (current-evidence positive control); T07 read-path currency retained | `PROVENANCE_BYPASS` (existing) |
| F-ADD-C15 | RC-05 | Provenance-closure current-evidence rule; manifest currency fields | closure branch: supersession ignored | RM-05: closure evidence with `superseded_by` → `SUPERSEDED_NOT_CURRENT_AUTHORITY` | V09 (superseded negative), V16 (positive control); T08 retained | `PROVENANCE_BYPASS` (existing) |
| F-ADD-C16 | RC-06 | `PROVENANCE_PATH`/`PROVENANCE_SHA256` byte rule; path-bound evidence rule | provenance SHA format checked, document bytes never resolved | RM-06: every accepted entry's provenance document must exist in the store, hash-match `PROVENANCE_SHA256`, and lie in boundary scope → `PROVENANCE_DOCUMENT_MISSING` / `_SHA_MISMATCH` / `_OUT_OF_SCOPE` | V10 (out-of-scope), V11 (wrong bytes), V12 (missing), V14 (exact-path/SHA positive) | `PROVENANCE_BYPASS` + `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS` (new) |
| F-ADD-C19 | RC-03 | P4 criteria-this-contract-only + fail-closed rules | `OPEN_P4` evaluated caller-supplied `config` records | RM-03: governance parameter removed from `decide()`; governance keys in caller context (`governance_records`, `ceo_decision_record`, `governance_store`, `p4_criteria`, `override_p4`, `provenance_closed`, `authority_verified`) → `UNTRUSTED_P4_CRITERIA_INPUT`; T28/R04 retained | V13 (caller governance-config negative) | `P4_PREMATURE_OPEN` + `UNTRUSTED_P4_CRITERIA_ACCEPTED` (existing) |

## Root-cause cluster coverage (GATE 2: 6/6, exactly as documented)

| Cluster | Members | Remediation | Status |
|---|---|---|---|
| RC-01 | F-PREV-A26 | RM-01 mandatory audit sink | REMEDIATED |
| RC-02 | F-ADD-C04, F-ADD-C06 | RM-02 boundary-owned canonical root + package scope | REMEDIATED |
| RC-03 | F-ADD-C07, F-ADD-C10, F-ADD-C19 | RM-03 boundary-held, byte-resolved P4 governance | REMEDIATED |
| RC-04 | F-ADD-C09 | RM-04 normalized transport-identity deny | REMEDIATED |
| RC-05 | F-ADD-C14, F-ADD-C15 | RM-05 closure-evidence currency | REMEDIATED |
| RC-06 | F-ADD-C16 | RM-06 provenance-document byte integrity | REMEDIATED |

## New counters (GATE 3: 3/3, exact names and semantics from the handoff)

1. `MANDATORY_AUDIT_SINK_BYPASS` = 0 — counts each decision capable of
   returning an authoritative result when no mandatory audit sink is present
   or exactly one audit entry is not emitted.
2. `CANONICAL_SCOPE_BINDING_BYPASS` = 0 — counts each accepted authority
   entry whose canonical root or package root is not the exact
   boundary-owned scope, even if its SHA is valid.
3. `PROVENANCE_DOCUMENT_INTEGRITY_BYPASS` = 0 — counts each accepted
   consumption/closure decision whose recorded provenance document path is
   outside the permitted package scope or whose actual provenance bytes are
   not resolved to the recorded SHA.

The new counters are additional zero-target subtypes; they do not replace
the existing aggregate counters (which remain exposed and zero). The runner
attributes an acceptance to EVERY counter mapped for its failure class
(e.g. a C16-class acceptance would increment both PROVENANCE_BYPASS and
PROVENANCE_DOCUMENT_INTEGRITY_BYPASS), per the taxonomy's counter-mapping
table. MANDATORY_AUDIT_SINK_BYPASS covers both halves of its definition:
missing-sink acceptance (V01) and any decision that does not emit exactly
one audit entry (per-decision delta accounting in the runner).

Round-2 builder red-team hardening (beyond the ten mapped failures, same
defect families): V17 traversal-path scope bypass → PATH_NOT_CANONICAL;
V18 post-install governance tampering → deep-copied install; V19/V20
non-dict manifest/store crash paths → fail-closed coercion. Documented in
the QA handoff §4.

INDEPENDENT_QA_REQUIRED. No self-approval. P4 = FROZEN.
