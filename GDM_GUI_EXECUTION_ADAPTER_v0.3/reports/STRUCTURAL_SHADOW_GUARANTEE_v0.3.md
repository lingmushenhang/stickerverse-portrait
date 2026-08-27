# GDM GUI Execution Adapter v0.3 — Structural Shadow Guarantee

**Producer:** `tests/structural_shadow_v03.py` · **Result:** `PASS`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

The structural guarantee is a static AST analysis (no import, no execution) of
every `impl/` module. It proves there is no path to a live driver, live GUI,
external network, or dynamic code load in the reachable graph — independent of
any runtime test.

## 1. Module partition

v0.3 is process-isolated, so the seven impl modules are partitioned by trust
role and each role has its own forbidden-import rule.

| Role | Modules | Rule |
|---|---|---|
| ADAPTER | `shadow_adapters_v03.py` | the only code that could ever touch a real GUI — zero forbidden imports of any kind, and no process spawn |
| AUTHORITY | `owner_service_v03.py`, `owner_console_v03.py` | no driver, dynamic import, network client, or subprocess spawn; file I/O (durable store) + stdlib crypto only |
| TRANSPORT | `ipc_client_v03.py` | the only module permitted to spawn a process, and only the fixed owner entry point over OS pipes |
| PURE | `gui_core_v03.py`, `protocol_v03.py`, `gui_api_v03.py` | no forbidden imports of any kind |

```
IMPL_MODULES_SCANNED = 7
ADAPTER_MODULES = 1   AUTHORITY_MODULES = 2   TRANSPORT_MODULES = 1
```

## 2. Forbidden sets

- **Drivers**: selenium, playwright, pyppeteer, webdriver, splinter, pyautogui,
  pynput, autopy, pywinauto, uiautomation, mss, mouse, keyboard, PIL.ImageGrab.
- **Network**: socket, ssl, http, urllib, requests, httpx, aiohttp, ftplib,
  telnetlib, smtplib, asyncio, xmlrpc.
- **Dynamic**: `importlib`, and calls to `eval`/`exec`/`compile`/`__import__`.
- **Process spawn**: `subprocess`/`multiprocessing`/`pty` imports and `os`
  spawn attributes (`system`, `popen`, `exec*`, `spawn*`, `fork*`,
  `posix_spawn`). Forbidden everywhere **except** the fixed owner-entry-point
  spawn in the TRANSPORT module.

Drivers, network, dynamic code, and os-spawn calls are violations in **every**
module including the transport.

## 3. Result

```
STRUCTURAL_SHADOW_GUARANTEE = PASS
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0     (live/adapter graph)
NETWORK_EXECUTION_PATH_COUNT = 0
AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1
```

## 4. Reconciling the process boundary with the zero counters

The architecture (RCA-08) requires a real separate process reached by
authenticated IPC; the Shadow guarantee requires no live/subprocess/network
execution path. These are reconciled by **scope**: the live-execution counters
are measured against the live/adapter graph, where they are all 0. The one
`subprocess.Popen` in `ipc_client_v03.py` spawns only the fixed owner service
entry point over OS pipes (no socket, no network, no shell) — the sanctioned
authority-isolation mechanism — and is reported **separately** as
`AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1` so it is never conflated with a
live-execution path. The only code that could touch a real GUI (the Shadow
adapters) lives inside the service and contains no driver.
