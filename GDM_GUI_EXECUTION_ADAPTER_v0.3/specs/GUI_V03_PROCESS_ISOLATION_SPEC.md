# GUI v0.3 — Process Isolation & Authority Boundary Spec (RCA-08)

**Decision:** `COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY, no production/GDM authority.

## Why v0.2 failed

Independent QA proved (RCA-08) that a pure in-process Python design cannot be
an authority boundary against arbitrary same-process caller code: the QA
directly replaced the state registry, transition predicate, credential root,
approval registry, adapter registry, policy source, and facade accessor. No
private name, closure, exact-type check, HMAC, or immutable wrapper is a
process or OS trust boundary.

## v0.3 boundary

The authority — lifecycle state and versions, the legal transition graph, the
CEO approval principal, the approval spend journal, the adapter registry and
dispatch, policy and the empty live allowlist, and evidence identity — lives
in a **separate owner-controlled process** (`impl/owner_service_v03.py`) with
an owner-owned persistent store. The untrusted caller reaches it only by
sending closed, typed, authenticated frames over the service's stdin and
reading framed responses on its stdout.

```
Untrusted caller process (gui_api_v03, ipc_client_v03)
        |  authenticated, closed request frame (stdin)
        v
Owner authority service process (owner_service_v03)
  lifecycle store · transition graph · CEO principal · approval journal
  adapter registry · policy · evidence journal   (owner-owned store, 0700)
        |  framed response (stdout)
        v
Untrusted caller  (opaque handles + immutable response documents only)
```

No authority-bearing Python object crosses the boundary. The caller holds
opaque identifier strings and immutable response documents. Rebinding any
symbol, mutating any attribute, or forging any object in the caller process
changes nothing the owner consults — the QA harness demonstrates this by
rebinding caller-side globals and asserting the owner still enforces the full
sequence (`boundary_facts`, `state_authority`, `policy_authority`).

## Reachable-graph partition (see reports/STRUCTURAL_SHADOW_GUARANTEE_v0.3.md)

- **ADAPTER** (`shadow_adapters_v03.py`) — the only code that could ever touch
  a real GUI. Zero forbidden imports of any kind.
- **AUTHORITY** (`owner_service_v03.py`, `owner_console_v03.py`) — no live
  driver, no dynamic import, no network client, no subprocess; file I/O and
  stdlib crypto only.
- **TRANSPORT** (`ipc_client_v03.py`) — the only module permitted to spawn a
  process, and only the fixed owner entry point over OS pipes. This is the
  sanctioned isolation mechanism (Gate 4), NOT a live-driver/GUI/network path,
  and is reported separately as `AUTHORITY_TRANSPORT_PROCESS_SPAWN`.

## Counters

```
OWNER_PROCESS_BOUNDARY_IMPLEMENTED = YES
IN_PROCESS_FINAL_AUTHORITY = NO
REFERENCE_PROCESS_ONLY = YES
PRODUCTION_AUTHORITY = NO
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0   (live/adapter graph)
NETWORK_EXECUTION_PATH_COUNT = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
```
