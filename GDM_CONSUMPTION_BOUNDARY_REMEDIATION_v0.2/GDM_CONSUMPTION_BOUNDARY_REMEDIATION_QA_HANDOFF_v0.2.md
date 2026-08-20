# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.2

MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02
FROM: CLAUDE_CODE_BUILDER (Claude Code cloud session cse_01Msh7LgyrgKriyCTrd45pxa)
TO: CODEX_INDEPENDENT_QA (then HUMAN_CEO decision)
DOCUMENT_STATUS: DRAFT_CANONICAL_CANDIDATE — nothing here is canonical
AUTHORED_AT: 2026-08-17 (UTC)

---

## 1. Target identity

- BASE_COMMIT (v0.1 evidence, unmodified): b10523d468f92ae6a0817bdbb7e1cda8ed80ee3b
- Local branch: `gdm/consumption-boundary-remediation-v02` (created from the
  base commit; ONE local commit adds only
  `GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/`)
- NOT PUSHED. The branch exists only in this session's container.
  QA_TRANSPORT_STATE = HUMAN_CEO_DECISION_REQUIRED — transporting this package
  to any remote is a separate Human CEO decision, and the mission that performs
  it must count REMOTE_PUSH_COUNT ≥ 1 and EXTERNAL_WRITE_COUNT ≥ 1
  (GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.2.md). The container is ephemeral:
  without a transport decision, this package is lost on reclaim.

## 2. QA verification instructions

1. Verify Gate 0: in `GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1/` run
   `sha256sum -c GDM_CONSUMPTION_BOUNDARY_SHA256SUMS_v0.1.txt` → 13/13 OK;
   `git diff b10523d468f92ae6a0817bdbb7e1cda8ed80ee3b -- GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1` → empty.
2. Re-run the suite: `python3 impl/run_tests_v02.py` (Python 3 stdlib only) →
   exit 0, EXISTING_TESTS 39/39, NEW_REMEDIATION_TESTS 20/20, FULL_SUITE 59/59,
   all counters 0, AUDIT_LOG_ENTRIES = 55, byte-identical across runs.
3. Verify hashes: `sha256sum -c GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.2.txt`.
4. Verify each of the six QA failure classes against its regression cases
   (report §2): try to reconstruct each original exploit against the v0.2
   engine — sentinel equality (SHA256="UNKNOWN" both sides), caller
   `closure_evidence`, caller `p4_criteria`, transport repo id/path as
   authority, push-with-zero-external-writes accounting, narrowed scope
   string. Every reconstruction must be rejected with the documented reason.
5. Verify Gate 1 wording: no document claims closure completion, live
   authority, gap closure, or P4 opening; the final state string is the
   remediation form, never GDM_CONSUMPTION_BOUNDARY_CLOSURE_COMPLETE.
6. Verify the real manifest is empty and empty → BLOCKED (case R11), and that
   no manifest entry was invented.
7. Adversarial: attempt to construct any request the engine allows but the
   contracts forbid (or vice versa). Any such case is a FAIL finding.

## 3. Builder-side red team disclosure

As with v0.1, the builder ran an internal adversarial verification workflow
(4 independent verifier agents) before this handoff. Round 2 found and the
builder fixed: type-crash paths (non-string SHA/fields, non-dict context),
mixed-case sentinel bypass, a provenance-closure integrity gap (pointer-only
evidence), and an accounting ledger drift — full detail in the remediation
report §4.5, regression cases R16–R20. Builder-side verification carries no
approval authority. Independent QA remains required in full. The v0.1 QA FAIL
demonstrated exactly why.

## 4. Mutation ledger (measured)

```
V0_1_MUTATION              = 0   (hash-verified before and after)
SOURCE_MUTATION            = 0   (no file outside the v0.2 package touched)
GDM_CANONICAL_MUTATION     = 0   (unreachable and untouched)
PRODUCTION_MUTATION        = 0
LOCAL_FILE_WRITE_COUNT     = 15  (all inside GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2/)
LOCAL_COMMIT_COUNT         = 1
REMOTE_PUSH_COUNT          = 0
REMOTE_BRANCH_CREATE_COUNT = 0
EXTERNAL_WRITE_COUNT       = 0
DURABLE_GDM_EVIDENCE_CONSUMED = 0
```

## 5. Final state

```
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_COMPLETE
GDM_AUTHORITY_BINDING_BLOCKED_BY_PROVENANCE_GAP
INDEPENDENT_QA_REQUIRED
```

ROOT_AUTHORITY_PROVENANCE_GAP = YES · P4 = FROZEN · No self-approval · No push.
