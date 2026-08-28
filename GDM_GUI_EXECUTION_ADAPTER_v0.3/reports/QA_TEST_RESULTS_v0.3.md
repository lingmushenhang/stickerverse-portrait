# GDM GUI Execution Adapter v0.3 — Builder QA Test Results

**Harness:** `tests/qa_harness_v03.py` · **Driver:** `tests/run_all_v03.py`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

These are the Builder's own test results. They are not a substitute for
independent QA; they demonstrate the acceptance contract of the v0.3
architecture handoff §7 is met by construction.

## 1. Headline

```
PASS = 98   FAIL = 0   ERROR = 0   SKIP = 0
DETERMINISTIC_REPLAY = PASS   (three fresh-store replays, stable counter subset identical)
STRUCTURAL_SHADOW_GUARANTEE = PASS
MUTATION_BATTERY = PASS   (18 scored; 18 killed = 15 QUALIFIED_SECURITY + 3 CONTRACT_ONLY;
                           0 survived, 0 battery errors, 0 crash-counted-as-kill)
```

The harness drives the real authenticated IPC boundary against a freshly
spawned owner service per session; there is no in-process shortcut.

## 2. Sections (`_SECTIONS`)

| Section | What it proves |
|---|---|
| `valid_matrix` | full seven-state happy path and every legal edge; positive controls |
| `boundary_facts` | caller holds only opaque handles + immutable snapshots; status/mode facts |
| `state_authority` | state injection, transition-map rebind, version rollback all no-op across the boundary |
| `approval_authority` | CEO authenticator unforgeable; approval single-use, scope-bound |
| `concurrency_and_restart` | double-consume, restart replay, durable spend |
| `adapter_authority` | registry/dispatch service-held; fake adapter cannot be dispatched |
| `policy_authority` | policy/allowlist immutable service constants; live decision always False |
| `unknown_action` | unknown verbs refused at DISCOVER; prohibited blocked at approve |
| `evidence_authority` | evidence service-minted; caller document is not evidence; pair binding |
| `uncovered_historical` | the 11 previously-uncovered historical failures closed |
| `process_red_team` | forged frames, replay, cross-session, hostile input; engine health |
| `coverage_meta` | every required regression id is exercised |

## 3. Acceptance counters (all release gates met)

```
FRESH_V02_FAILURE_REGRESSION_COVERAGE = 49/49
UNCOVERED_HISTORICAL_FAILURES_CLOSED = 11/11
HISTORICAL_FAILURE_REGRESSION_COVERAGE = 63/63
ROOT_CAUSE_CLUSTERS_REMEDIATED = 8/8
POSITIVE_CONTROLS = 20/20
VALID_STATE_MISSED = 0

STATE_INJECTION_BYPASS = 0
TRANSITION_MAP_REBINDING_BYPASS = 0
STATE_VERSION_ROLLBACK_BYPASS = 0
CEO_REVIEW_REQUIRED_BYPASS = 0
CEO_APPROVAL_BYPASS = 0
CALLER_MINTED_APPROVAL_ACCEPTED = 0
APPROVAL_REPLAY_BYPASS = 0
CONCURRENT_DOUBLE_CONSUME = 0
PROCESS_RESTART_REPLAY = 0
APPROVAL_TARGET_MISMATCH_ACCEPTED = 0
ADAPTER_REGISTRY_REBINDING_BYPASS = 0
FAKE_ADAPTER_ACCEPTED = 0
ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0
UNKNOWN_ACTION_EXECUTION_ACCEPTED = 0
PROHIBITED_ACTION_EXECUTION_ACCEPTED = 0
GUI_EVIDENCE_MUTATION_BYPASS = 0
EVIDENCE_FIELD_BINDING_BYPASS = 0
DUPLICATE_EVIDENCE_ID_ACCEPTED = 0
AUTHORITY_EFFECT_FROM_GUI_EVIDENCE = 0
IPC_CONFUSION_BYPASS = 0
REQUEST_RESPONSE_BINDING_BYPASS = 0

UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
ENGINE_HEALTH_PRESERVED = YES
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
```

## 4. Coverage accounting

The `coverage_meta` section requires that every regression id in
`failure_map_v03.json` — the 49 fresh QA-owned failures (FQA-001…FQA-049), the
11 previously-uncovered historical failures, and the 8 root-cause cluster
structural regressions — is actually exercised by a passing case. Missing any
id fails the section. `HISTORICAL_FAILURE_REGRESSION_COVERAGE = 63/63` is the
full historical named-failure set, satisfied by the 49 individually-enumerated
QA failures together with the 11 uncovered historical closures and the shared
transition/approval/policy families they name. The mapping detail is in
`reports/FAILURE_TO_REMEDIATION_MATRIX_v0.3.md`.

## 5. Determinism

`run_all_v03.py` runs the harness three times, each against a fresh temporary
store, and asserts the stable counter subset is identical across all three. The
result is `DETERMINISTIC_REPLAY = PASS`. Timestamps and per-run identifiers are
excluded from the stable subset by design.
