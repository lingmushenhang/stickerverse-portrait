# GDM GUI Execution Adapter v0.2 — QA Handoff

**Decision:** `COMBINED_STATE_AUTHORITY_ADAPTER_EVIDENCE_REDESIGN`
**Mode:** `SHADOW_MODE_ONLY`
**Base commit:** `ba3826016860a3b433e73056d7196036f628c233`
**Branch:** `gdm/gui-execution-adapter-v02-shadow`
**Status:** local shadow build complete; awaiting Human CEO commit
authorization. No push, merge, PR, transport, or live capability.

## What this package is

A ground-up v0.2 reference implementation of the GUI execution adapter, built
only from the SHA-verified Codex authority inputs in `codex_inputs/`. It
replaces the v0.1 public object model (which made authority ordinary
caller-mutable data) with a single sealed owner boundary that hands callers
opaque handles and immutable snapshots. It simulates GUI actions and records
non-authority evidence; it drives no real browser, computer, network, or
subprocess, and it is built so that it cannot.

## Authority inputs (Gate 0, verified)

```
codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_TAXONOMY.md
codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_2_ARCHITECTURE_HANDOFF.md
codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_HANDOFF_SHA256SUMS.txt
```

Archive SHA-256 `0bbb8c66c7e31f84bcda9564225be770cbe86c710f6e4f4304b30de79b52eb03`
matched on receipt; the included ledger verified both Markdown inputs
byte-exactly (`AUTHORITATIVE_INPUT_SHA = PASS`), and the copies in
`codex_inputs/` are byte-identical (`CODEX_INPUT_SHA = PASS`).

## How to reproduce

```
cd GDM_GUI_EXECUTION_ADAPTER_v0.2
python3 tests/run_all_v02.py          # structural + 3x harness + battery
```

Individual suites:

```
python3 tests/structural_shadow_v02.py
python3 tests/qa_harness_v02.py
python3 mutation/mutation_battery.py
python3 tools/gen_failure_map.py       # regenerates failure_map + report
```

The durable owner store defaults to a fresh temp dir; set `GDM_GUI_V02_STORE`
to pin it. The package tree needs no write access (read-only replay verified).

## Results

| Acceptance family | Required | Measured |
|---|---|---|
| Structural Shadow guarantee | PASS | PASS |
| Live/driver/dynamic/subprocess/network paths | 0 | 0 |
| Positive controls (5 classes x 4 modes) | all pass | 20/20 |
| VALID_STATE_MISSED | 0 | 0 |
| Lifecycle / approval / adapter / policy / evidence bypasses | 0 | 0 |
| Concurrent double consume / restart replay | 0 / 0 | 0 / 0 |
| Unhandled input crash / hang | 0 / 0 | 0 / 0 |
| Mapped regressions covered | 90/90 | 90/90 |
| Mutations survived / battery errors | 0 / 0 | 0 / 0 |
| Real GUI actions / external writes | 0 / 0 | 0 / 0 |
| Deterministic replay (3x) | PASS | PASS |
| Harness cases | — | 156 PASS, 0 FAIL, 0 ERROR |

Mutation accounting (domains kept separate; see
`reports/MUTATION_EVIDENCE_v0.2.md`):

- **Executed against v0.2 in this build:** 30 scored, 30 applied, 30
  killed, 0 survivors, 0 application errors, 0 battery errors.
- **Historical v0.1 baseline (not executed here):** 35 scored, 34 killed,
  1 survived (`EQ-LIVE-GUARD`), 97.14%.
- **Ported:** 1 — the `EQ-LIVE-GUARD` operator re-authored against v0.2
  source and executed (killed); included within the 30, not additive.
- `COMBINED_REFERENCE_MUTATION_COUNT = 65` counts **definitions across
  both domains** (35 historical + 30 current). It is not 65 executed.

## Independent QA scope (recommended next step, not performed here)

A fresh detached QA checkout with independently authored fixtures should
re-measure the acceptance contract in section 11 of the architecture handoff.
This package's harness is the Builder's own red-team, not a substitute for
independent QA.

## Authority boundary

GUI evidence is not GDM authority. This build grants no live GUI capability,
no production authority, and does not open P4. Nothing here is self-approved.
Stop for Human CEO.
