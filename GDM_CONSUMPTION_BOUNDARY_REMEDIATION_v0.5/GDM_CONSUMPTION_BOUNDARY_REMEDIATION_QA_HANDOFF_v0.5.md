# GDM_CONSUMPTION_BOUNDARY_REMEDIATION_QA_HANDOFF_v0.5

HANDOFF_STATUS: READY_FOR_CODEX_INDEPENDENT_QA
PREPARED_AT: 2026-08-19T21:37:55Z
PREPARED_BY: CLAUDE_CODE_BUILDER (Mac local session)
ROLE: BUILDER — this document makes no QA judgment and no self-approval.

CORRECTION: GDM_CONSUMPTION_BOUNDARY_V05_PRETRANSPORT_INTEGRITY_CORRECTION_01
CORRECTED_AT: 2026-08-20T06:06:10Z
CORRECTION_SCOPE: pre-transport integrity only; no implementation behaviour,
  no test case, no counter value, and no live authority state was changed.
CORRECTION_ITEMS: defect 1 (ledger scope), defect 4 (unmeasured counters).

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN

---

## 1. How to reproduce, from nothing

```
git checkout gdm/consumption-boundary-remediation-v05
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5/impl
python3 run_tests_v05.py     # preserved 108 + fresh 11 + new 21 + counters
python3 qa_replay_v05.py      # 141-case QA-owned replay
```

Python 3 standard library only. No network, no installed packages, no
environment variables, no ordering dependence between the two commands.

## 2. Package ledger

`GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.5.txt` covers every
file in this package with exact relative paths, with exactly one exclusion:
the ledger cannot hash itself. The package contains **22 files**; the
ledger therefore has **21 entries**. `.gitignore` is included. Verify with:

```
cd GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5
shasum -a 256 -c GDM_CONSUMPTION_BOUNDARY_REMEDIATION_SHA256SUMS_v0.5.txt
```

The three Codex authoritative inputs are carried unmodified in
`codex_inputs/`, and the Codex-supplied 2/2 ledger verifies OK against them
in place.

## 3. What the Builder claims, and what it does not

**Claims (reproducible measurements):**

- The v0.4 108-case suite passes unchanged against the v0.5 implementation.
- All 11 fresh v0.4 failure cases now close, reported individually.
- 21 new v0.5 regression cases pass, including the section-4 obligations the
  Codex handoff states the fixture wrapper does **not** close: direct
  audit-event assertions and subsequent-state integrity for the five
  exception vectors.
- The 141-case QA-owned suite replays at 141/141 with 0 bypass.
- Every required counter that this package defines and measures reads 0;
  the 3 incremental counters are implemented as live instrumentation.
  **Two exceptions, corrected:** `REMOTE_BRANCH_CREATE_UNDERCOUNT` and
  `EXTERNAL_WRITE_UNDERCOUNT` are named as required-zero by Codex
  acceptance item 21 but have **no defined semantics in the Codex
  authority and no emitting code path in this package**. They are
  **NOT_MEASURED_PRE_TRANSPORT**, not zero. An earlier revision of this
  document claimed all required counters read 0; that claim is withdrawn.
  See section 2 of `GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.5.md`.
- TP-01/TP-02 are superseded without rewriting the historical records.
- Zero mutation of v0.1–v0.4, Codex inputs, GDM canonical data, and
  production. Zero pushes and zero external writes.

**Does NOT claim:**

- PREVIOUS_QA (27/27) and ADDITIONAL_PREVIOUS_QA (25/25) — the Builder
  cannot rerun these; their inputs are not in the handoff. Reported as
  **UNKNOWN**, requiring Independent QA re-execution. Acceptance gates 2 and
  3 therefore remain **open for QA to measure**, not satisfied by the
  Builder.
- Any final adequacy judgment, PASS declaration, authority promotion,
  provenance closure, or P4 opening.

## 4. Known evidence boundaries for QA to probe

1. `REJECT:UNSAFE_CONTAINER_KEY_TYPE` is a **new reason code** introduced by
   V05-RC-02. QA should confirm it is acceptable as a deterministic
   fail-closed classification and that it is not over-broad — the valid
   exact-key positive controls remain accepted (POS-01..POS-10, 10/10).
2. The audit sink capability registry uses weak references keyed by object
   identity. QA should probe whether a sink can be re-registered,
   resurrected, or spoofed via identity reuse after garbage collection.
3. `scope` and `_boundary_token` remain writable instance attributes for
   probe compatibility. They are inert by design; QA should confirm no code
   path reads them for authority ahead of the registry check.
4. The v0.5 replay is a port, not the Codex original. QA should run the
   **Codex original** against the v0.5 implementation (adjusting only the
   import path) rather than trusting the port.
5. The synthetic P4 and provenance-closure positive controls return ALLOW by
   design inside the reference contract. QA should confirm they cannot be
   mistaken for live authority.

## 5. Stop boundary

```
PUSH = NO      MERGE = NO      PUBLIC_DEPLOY = NO
EXTERNAL_WRITE = NO            GDM_CANONICAL_MUTATION = NO
PRODUCTION_MUTATION = NO       SELF_APPROVAL = NO
```

FINAL_STATE: GDM_CONSUMPTION_BOUNDARY_V0_5_REMEDIATION_COMPLETE
INDEPENDENT_QA_REQUIRED
STOP_FOR_HUMAN_CEO
