# GDM GUI Execution Adapter v0.2 (Shadow reference)

`COMBINED_STATE_AUTHORITY_ADAPTER_EVIDENCE_REDESIGN` — `SHADOW_MODE_ONLY`.

A ground-up redesign of the GUI execution adapter that fixes the four coupled
v0.1 trust-boundary failures (lifecycle state, approval authority, adapter
identity, evidence identity) plus mutable policy and non-total inputs. Built
solely from the SHA-verified Codex authority inputs in `codex_inputs/`.

## Layout

```
codex_inputs/     the three SHA-verified authority files (do not edit)
impl/             the reference implementation (production graph)
  gui_core_v02.py       closed total input contract, Outcome/Refusal, digests
  shadow_adapters_v02.py pure Shadow simulators (no live driver)
  gui_owner_v02.py      the sealed owner boundary (state/approval/adapter/
                        policy/evidence authority)
  gui_api_v02.py        the total public facade (the only caller surface)
specs/            one spec per redesign domain
tests/            QA-owned harness, structural guarantee, full replay driver
mutation/         mutation battery + manifest
tools/            failure-map generator (Gate 3)
reports/          failure mapping, QA results, red-team, mutation, structural
failure_map_v02.json   machine-readable Gate 3 map (63/18/8/8/1)
GUI_ADAPTER_QA_HANDOFF_v0.2.md
GUI_ADAPTER_ARTIFACT_INVENTORY_v0.2.txt
GDM_GUI_ADAPTER_V02_SHA256SUMS.txt     integrity ledger (generated last)
```

## Run

```
python3 tests/run_all_v02.py
```

## Guarantees (measured)

Shadow-only, empty live allowlist, no production authority, no live GUI
capability; 156 harness checks pass; 20/20 positive controls; 0 valid-state
misses; 0 unhandled crashes/hangs; 90/90 mapped regressions; 30/30 fresh
mutations killed with 0 survivors and 0 battery errors; structural Shadow
guarantee PASS; deterministic replay PASS.

GUI evidence is never GDM authority. No push, merge, PR, transport, or live
enablement. Stop for Human CEO.
