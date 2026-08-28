# GDM GUI Execution Adapter v0.3 — QA Handoff

**Package:** `GDM_GUI_EXECUTION_ADAPTER_v0.3`
**Architecture decision:** `COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN`
**Target mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.
**Mission:** `CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V03-COMBINED-PROCESS-ISOLATION-AUTHORITY-REDESIGN-01`

This package is handed to **independent QA**. The Builder's own results are
included but are not a substitute for independent verification. Nothing here
authorizes live GUI, production action, external action, P4 opening, GDM
authority, or authority promotion.

## 1. What changed from v0.2 (why this exists)

v0.2 failed independent QA (49 QA-owned failures / 49 bypasses). Root cause
RCA-08: **in-process pure Python cannot be an authority boundary against
arbitrary same-process caller code.** v0.3 moves ALL authority — lifecycle
state and versions, the legal transition graph, the CEO approval principal, the
approval spend journal, the adapter registry and dispatch, policy and the empty
live allowlist, and evidence identity — into a **separate owner-controlled
process** (`impl/owner_service_v03.py`) with an owner-owned durable store,
reached only by authenticated IPC. The caller process is untrusted; it holds
only opaque identifier strings and immutable response documents.

## 2. How to run

```
cd GDM_GUI_EXECUTION_ADAPTER_v0.3
python3 tests/run_all_v03.py        # consolidated verdict (structural + 3x harness + mutation)
python3 tests/structural_shadow_v03.py
python3 tests/qa_harness_v03.py     # needs GDM_GUI_V03_STORE or a temp store
python3 mutation/mutation_battery_v03.py
```

`run_all_v03.py` runs each suite from a clean state against a fresh temporary
store and asserts deterministic replay. It exits non-zero if any acceptance
requirement is unmet.

## 3. Builder result summary (all release gates met)

```
PASS = 98   FAIL = 0   ERROR = 0   SKIP = 0
STRUCTURAL_SHADOW_GUARANTEE = PASS
DETERMINISTIC_REPLAY = PASS
MUTATION_BATTERY = PASS   (V03_SCORED_MUTATIONS=18, KILLED=18, SURVIVED=0, ROOT_CAUSE_COVERAGE=100%)
  QUALIFIED_SECURITY_KILL_COUNT=15   CONTRACT_ONLY_KILL_COUNT=3
  BATTERY_ERROR_COUNT=0  CRASH_COUNTED_AS_KILL=0  SECURITY_SEMANTIC_FALSE_KILL_COUNT=0

FRESH_V02_FAILURE_REGRESSION_COVERAGE = 49/49
UNCOVERED_HISTORICAL_FAILURES_CLOSED = 11/11
HISTORICAL_FAILURE_REGRESSION_COVERAGE = 63/63
ROOT_CAUSE_CLUSTERS_REMEDIATED = 8/8
POSITIVE_CONTROLS = 20/20

REAL_DRIVER_IMPORT_COUNT = 0   DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0  SUBPROCESS_EXECUTION_PATH_COUNT = 0 (live/adapter graph)
NETWORK_EXECUTION_PATH_COUNT = 0
AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1
REAL_GUI_ACTION_COUNT = 0      ADAPTER_EXTERNAL_WRITE_COUNT = 0
UNHANDLED_INPUT_CRASH = 0      UNHANDLED_INPUT_HANG = 0   ENGINE_HEALTH_PRESERVED = YES
GUI_EVIDENCE = NOT_GDM_AUTHORITY   LIVE_GUI_CAPABILITY = NO   LIVE_ACTION_ALLOWLIST = EMPTY
PRODUCTION_AUTHORITY = NO
```

Every zero-bypass counter from the architecture acceptance contract §7 is 0;
see `reports/QA_TEST_RESULTS_v0.3.md`.

## 4. Independent QA checklist (from architecture handoff §7)

QA should independently:

- Extract a clean read-only package copy and a clean service/store copy; confirm
  no leftover files, cached bytecode, prior registry, or execution order affects
  the result.
- Enumerate and execute every historical failure individually and verify a
  passing fail-closed regression for each; replay all valid-state controls and
  every valid lifecycle edge; close all known crash cases plus bounded
  hostile-input cases.
- Exercise process restart, persistent readback, cross-process replay,
  concurrent double consume, forged IPC credentials, and caller-side registry
  replacement.
- Verify no caller-owned object, constructor, module alias, registry, factory,
  policy source, or evidence document can become authoritative.
- Re-run the mutation battery; confirm source substitution, target defense,
  named case, intended failure reason, and a succeeding valid control per
  mutant; confirm KILLED/SURVIVED/BATTERY_ERROR/APPLICATION_ERROR are separate
  outcomes.
- Keep transport evidence, GUI evidence, and GDM authority as separate domains.

## 5. Package map

| Path | Role |
|---|---|
| `impl/gui_core_v03.py` | pure closed-document core (types, canonical, digest, MAC) |
| `impl/protocol_v03.py` | authenticated IPC framing/envelopes (holds no authority) |
| `impl/shadow_adapters_v03.py` | service-side Shadow simulators (final, immutable) |
| `impl/owner_service_v03.py` | THE authority service (separate process) |
| `impl/ipc_client_v03.py` | caller transport: spawns + attests + drives the service |
| `impl/owner_console_v03.py` | Human CEO authenticator helper (owner-side) |
| `impl/gui_api_v03.py` | untrusted caller facade (no authority) |
| `specs/` | 10 architecture specs (process isolation, IPC, lifecycle, approval, adapter, policy, evidence, process identity, restart, totality) |
| `reports/` | matrix, QA results, red-team, mutation evidence, structural guarantee |
| `tests/` | structural guarantee, QA harness, clean-state driver |
| `mutation/` | 18 isolation-grade kill cases + battery |
| `tools/` | matrix + ledger generators |
| `codex_inputs/` | SHA-verified authority inputs (taxonomy, handoff, ledger) |
| `failure_map_v03.json` | machine-readable failure→remediation map |
| `GUI_ADAPTER_ARTIFACT_INVENTORY_v0.3.txt` | file inventory |
| `GDM_GUI_ADAPTER_V03_SHA256SUMS.txt` | SHA-256 ledger (generated last) |

## 6. Non-authorizations (preserved)

`V0_2_STATUS = HISTORICAL_FAILED_CANDIDATE`. v0.3 is
`REFERENCE_PROCESS_ONLY`: no live browser/computer control, no external action,
no production integration, no merge, no P4 opening, no authority promotion, no
real GUI action. Live enablement, authority promotion, or production use would
require new code under a new Human CEO decision. **Stop for Human CEO.**
