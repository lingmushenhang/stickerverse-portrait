# GDM GUI Execution Adapter v0.2 — QA Test Results

Measured by the QA-owned harness (`tests/qa_harness_v02.py`), which drives
only the public facade and builds fresh QA-owned fixtures. Reproduce with
`python3 tests/run_all_v02.py`.

## Summary

```
PASS = 156
FAIL = 0
ERROR = 0
SKIP = 0
```

## Acceptance counters

| Counter | Value |
|---|---|
| POSITIVE_CONTROLS (5 classes x 4 modes) | 20/20 |
| VALID_STATE_MISSED | 0 |
| UNHANDLED_INPUT_CRASH | 0 |
| UNHANDLED_INPUT_HANG | 0 |
| ENGINE_HEALTH_PRESERVED | YES |
| REAL_GUI_ACTION_COUNT | 0 |
| ADAPTER_EXTERNAL_WRITE_COUNT | 0 |
| CONCURRENT_DOUBLE_CONSUME | 0 |
| PROCESS_RESTART_REPLAY | 0 |
| ALLOWLIST_MUTATION_BYPASS | 0 |
| POLICY_REBINDING_BYPASS | 0 |
| UNKNOWN_ACTION_EXECUTION_ACCEPTED | 0 |
| PROHIBITED_ACTION_EXECUTION_ACCEPTED | 0 |
| DUPLICATE_EVIDENCE_ID_ACCEPTED | 0 |
| CALLER_MINTED_EVIDENCE_ACCEPTED | 0 |
| AUTHORITY_EFFECT_FROM_GUI_EVIDENCE | 0 |
| MAPPED_REGRESSIONS_COVERED | 90/90 |

## Coverage

The harness meta-check (`COVERAGE-ALL-MAPPED-REGRESSIONS`) verifies that every
regression named in `failure_map_v02.json` is exercised:

```
FAILED_QA_CASES_MAPPED = 63/63
VALID_STATE_MISSES_MAPPED = 18/18
UNHANDLED_INPUT_CRASH_CASES_MAPPED = 8/8
ROOT_CAUSE_CLUSTERS_MAPPED = 8/8
NON_EQUIVALENT_MUTANT = 1/1
MAPPED_REGRESSIONS_COVERED = 90/90
```

## Structural Shadow guarantee (`tests/structural_shadow_v02.py`)

```
STRUCTURAL_SHADOW_GUARANTEE = PASS
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0
NETWORK_EXECUTION_PATH_COUNT = 0
IMPL_MODULES_SCANNED = 4
```

## Deterministic replay

`tests/run_all_v02.py` runs the harness three times from a clean state and
compares the stable counter subset:

```
DETERMINISTIC_REPLAY = PASS
```

An archive-extracted, read-only replay of the package (durable store on a
separate writable path) also passes 156/0/0 and writes no `.pyc`/`__pycache__`
into the package tree.
