# GDM GUI Execution Adapter v0.3

**Architecture decision:** `COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** `REFERENCE_PROCESS_ONLY`
**Mission:** `CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V03-COMBINED-PROCESS-ISOLATION-AUTHORITY-REDESIGN-01`

A reference implementation of a GUI execution adapter whose authority lives in
a **separate owner-controlled process** reached only by authenticated IPC. It
simulates only. It performs no real browser, computer, screen, keyboard, mouse,
accessibility, network, account, payment, deletion, or publication action.
`EXECUTED` means `SIMULATED_EVIDENCE_ONLY`.

## The v0.3 idea in one paragraph

v0.2 kept authority as private names, closures, exact types, HMACs, and
immutable wrappers **inside the caller process**. Independent QA proved that is
not an authority boundary: same-process code replaced the state registry,
transition predicate, credential root, approval registry, adapter registry, and
policy source (RCA-08). v0.3 moves every authority object out of the caller
process entirely. The caller holds only opaque strings and immutable response
documents; it talks to the owner service over a 4-byte-framed, MAC-authenticated
request/response protocol on the service's stdin/stdout. Rebinding any caller
symbol, mutating any attribute, or forging any object changes nothing the owner
consults.

## Trust boundary

```
Untrusted caller process (gui_api_v03, ipc_client_v03, gui_core_v03, protocol_v03)
        |  authenticated, closed request frame (stdin)
        v
Owner authority service process (owner_service_v03, owner_console_v03, shadow_adapters_v03)
  lifecycle store · transition graph · CEO principal · approval journal
  adapter registry · policy · evidence journal        (owner-owned store, 0700)
        |  framed response (stdout)
        v
Untrusted caller  (opaque handles + immutable response documents only)
```

## Lifecycle

```
DISCOVERED → OBSERVED → DRAFTED → CEO_REVIEW_REQUIRED
          → APPROVED_FOR_SINGLE_ACTION → EXECUTED → VERIFIED
```

## Run

```
python3 tests/run_all_v03.py
```

Consolidated verdict: structural Shadow guarantee, three deterministic harness
replays over real IPC, and the mutation battery. Exits non-zero on any unmet
acceptance requirement.

## Results (Builder)

```
PASS=98 FAIL=0 ERROR=0  ·  STRUCTURAL=PASS  ·  DETERMINISTIC_REPLAY=PASS
MUTATION: 18 scored, 18 killed (15 qualified security + 3 contract-only),
          0 survived, 0 battery errors, 100% root-cause coverage
Coverage: 49/49 fresh + 11/11 uncovered + 8/8 clusters  ·  63/63 historical  ·  20/20 controls
Shadow: REAL_GUI_ACTION_COUNT=0, ADAPTER_EXTERNAL_WRITE_COUNT=0,
        LIVE_GUI_CAPABILITY=NO, LIVE_ACTION_ALLOWLIST=EMPTY, GUI_EVIDENCE=NOT_GDM_AUTHORITY
```

## Layout

- `impl/` — core, protocol, shadow adapters, owner service, IPC client, owner console, caller facade
- `specs/` — 10 architecture specs
- `reports/` — matrix, QA results, red-team, mutation evidence, structural guarantee
- `tests/` — structural guarantee, QA harness, clean-state driver
- `mutation/` — 18 isolation-grade kill cases + battery
- `tools/` — matrix + ledger generators
- `codex_inputs/` — SHA-verified authority inputs
- `GDM_GUI_ADAPTER_V03_SHA256SUMS.txt` — SHA-256 ledger (generated last)

## Boundaries

`REFERENCE_PROCESS_ONLY`. No live GUI enablement, no authority promotion, no
production authority, no external write. v0.1 and v0.2 remain immutable
historical failed candidates and are not modified by this package. **Stop for
Human CEO.**
