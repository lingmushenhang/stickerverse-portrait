# GDM GUI Execution Adapter v0.2 — Structural Shadow Guarantee

`tests/structural_shadow_v02.py` parses the AST of every `impl/` module (no
import, no execution) and proves there is no path to a live driver in the
reachable production graph.

## Result

```
STRUCTURAL_SHADOW_GUARANTEE = PASS
IMPL_MODULES_SCANNED = 4
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0
NETWORK_EXECUTION_PATH_COUNT = 0
```

## What is forbidden in the production graph

- browser/desktop/automation drivers (selenium, playwright, pyppeteer,
  pyautogui, pynput, uiautomation, mss, keyboard, mouse, …);
- network clients (socket, http, urllib, requests, httpx, aiohttp, smtplib,
  ftplib, telnetlib, asyncio);
- subprocess / process control (subprocess, multiprocessing, pty, ctypes,
  cffi, os.system/popen/exec*/spawn*/fork);
- dynamic code / import (`eval`, `exec`, `compile`, `__import__`,
  `importlib`);
- an impl module importing a test/mutation module (which would extend the
  production graph into orchestration code).

The four scanned production modules — `gui_core_v02.py`,
`shadow_adapters_v02.py`, `gui_owner_v02.py`, `gui_api_v02.py` — import only
`ast`-clean standard-library primitives (`hashlib`, `hmac`, `json`, `os`,
`secrets`, `tempfile`, `threading`, `time`, `fcntl`, `types`). The `os` and
`fcntl` use is confined to the durable approval/evidence journal (open, write,
fsync, flock, replace); no `os` process/exec primitive is reachable.

Test harnesses may use `subprocess` for mutation orchestration, but they are
outside the production graph and no adapter can reach them.
