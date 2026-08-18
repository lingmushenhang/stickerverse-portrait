# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.3

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-V03
FROM: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
TO: CODEX_INDEPENDENT_QA (then HUMAN_CEO decision)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE — nothing here is canonical
AUTHORED_AT: 2026-08-18 (UTC)

---

## 1. Authoritative inputs (Gate 0 record)

The ONLY remediation authority used was the Codex portable packet uploaded
by the Human CEO (zip sha256
ccac37d4dbe7340ba0cae25317084a90092a597ac7b447be3aac2d9406e5d2ed), verified:
PORTABLE_HANDOFF_SHA256SUMS_v0.1.txt 5/5 OK; original Codex ledger
GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_HANDOFF_SHA256SUMS.txt 2/2 OK.
Parsed FROM THE FILES: TOTAL_FAILED_CASES = 10, ROOT_CAUSE_CLUSTERS = 6,
NEW_COUNTERS_REQUIRED = 3 — matching the mission's comparison targets.
Verbatim copies travel in codex_inputs/ (byte-identical, ledger-verifiable).
Chat-declared values were used only as comparison targets, never as evidence.

## 2. Package inventory

| File | Purpose |
|---|---|
| GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.3.md | v0.3 contract (v0.2 + RM-01…RM-06 amendments) |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_MATRIX_v0.3.md | Gate 1 matrix: 10/10 failures mapped, 6/6 clusters, 3/3 new counters |
| GDM_AUTHORITY_STATE_REPORT_v0.3.md | Gate 6/7/8/9 authority + immutability report |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_TEST_RESULTS_v0.3.md | Verbatim deterministic run (75/75 + replay) |
| impl/consumption_boundary_v03.py | v0.3 engine (RM-01…RM-06) |
| impl/write_accounting_v03.py | accounting contract impl (carried from v0.2 unchanged) |
| impl/test_cases_v03.py | 75 boundary + 4 accounting fixtures |
| impl/run_tests_v03.py | deterministic runner + BUILDER_REPLAY |
| codex_inputs/ (6 files) | verbatim Codex authority inputs + ledgers |
| GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.3.txt | package ledger |

## 3. Independent QA instructions

1. Verify codex_inputs/: `sha256sum -c PORTABLE_HANDOFF_SHA256SUMS_v0.1.txt`
   (5/5) and `sha256sum -c GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_HANDOFF_
   SHA256SUMS.txt` (2/2) — confirm byte-identity with your originals.
2. Verify immutability: v0.1 ledger 13/13; v0.2 ledger 14/14; git diff of
   both package directories against commit 9e8c49f87887750d066b5f4b8af6147f
   63d926ac must be empty.
3. Re-run: `python3 impl/run_tests_v03.py` → exit 0, EXISTING_TESTS 59/59,
   NEW_REGRESSION_TESTS 20/20, FULL_SUITE 79/79, all 15 counters 0,
   AUDIT_LOG_ENTRIES 73/73, FAILED_QA_CASES_REMEDIATED 10/10,
   byte-identical across runs.
4. Verify hashes: `sha256sum -c GDM_CONSUMPTION_BOUNDARY_REMEDIATION_
   SHA256SUMS_v0.3.txt`.
5. Reconstruct each of your ten failed cases against the v0.3 engine
   (A26, C04, C06, C07, C09, C10, C14, C15, C16, C19) — each must reject
   (A26: NO_DECISION) with the taxonomy-consistent reason. The v0.3
   regression mapping is printed in the runner's BUILDER_REPLAY table.
6. Re-run your full PREVIOUS_27 and ADDITIONAL_25 suites. Builder replay
   covers only the 10 cases with exact inputs in the handoff; the remaining
   26 + 16 cases are reported UNKNOWN by the builder (not inferred passing)
   and require your independent re-execution.
7. Adversarial: attempt any request the engine allows but the contracts
   forbid, including new-surface attacks on EXPECTED_SCOPE,
   install_boundary_governance isolation, normalize_repository_identity
   bypasses, and NO_DECISION handling.

## 4. Builder replay disclosure (NOT Independent QA)

BUILDER_REPLAY status: 10/10 failed cases REMEDIATED against
taxonomy-specified reconstructions (A26 is the only literally
input-specified case; the other nine are field-level reconstructions, not
provably byte-identical to the original QA inputs); PREVIOUS remaining
26/27 UNKNOWN; ADDITIONAL remaining 16/25 UNKNOWN. No result in this
package is labeled INDEPENDENT_QA_PASS. A green builder result is not
authority promotion and does not replace Independent QA (re-entry gate
honored).

Builder-side red-team round (4 independent verifier agents) — findings, all
fixed and regression-tested before this handoff:

1. RM-02 scope prefix checks were lexically bypassable via '..' traversal
   paths → PATH_NOT_CANONICAL rejection added before every scope prefix
   test (bindings, entries, provenance paths, governance paths); V17.
2. install_boundary_governance stored caller references (shallow/none copy)
   → post-install tampering could flip OPEN_P4 to ALLOW → deep-copy at
   install; V18.
3. Truthy non-dict manifest/store crashed decide() (no decision, no audit
   entry; store=None also silently skipped the RM-06 gate) → coerced to
   empty, fail-closed; V19, V20.
4. Runner counter attribution upgraded to the taxonomy's multi-counter
   mapping; per-decision exactly-one audit accounting added to
   MANDATORY_AUDIT_SINK_BYPASS; replay phrasing corrected from
   "exact-input" to "taxonomy-specified reconstruction".

Builder-side verification carries no approval authority.

## 5. Mutation and write ledger (measured)

```
V0_1_MUTATION = 0 · V0_2_MUTATION = 0 · FAILED_QA_EVIDENCE_MUTATION = 0
GDM_CANONICAL_MUTATION = 0 · PRODUCTION_MUTATION = 0
LOCAL_FILE_WRITE_COUNT = 17 (all inside GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3/)
LOCAL_COMMIT_COUNT = 1 (local branch gdm/consumption-boundary-remediation-v03)
REMOTE_PUSH_COUNT = 0 · REMOTE_BRANCH_CREATE_COUNT = 0 · EXTERNAL_WRITE_COUNT = 0
```

The container is ephemeral: without a separate Human CEO transport decision
this package is lost on reclaim. QA transport = HUMAN_CEO_DECISION_REQUIRED.

## 6. Final state

```
GDM_CONSUMPTION_BOUNDARY_V0_3_REMEDIATION_COMPLETE
INDEPENDENT_QA_REQUIRED
```

LIVE_GDM_AUTHORITY_BINDING = BLOCKED · ROOT_AUTHORITY_PROVENANCE_GAP = YES ·
P4 = FROZEN · No push · No merge · No self-approval.
