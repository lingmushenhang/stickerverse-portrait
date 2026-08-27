# GUI v0.2 — Adapter Identity Redesign Spec (RC-02)

**Domain:** `ADAPTER_IDENTITY_REDESIGN`
**Implements:** `impl/gui_owner_v02.py` (adapter registry closure,
`ShadowAdapterCapability`, `_check_adapter_result`) and
`impl/shadow_adapters_v02.py` (`ShadowSimulator`).
**Closes:** F-019–F-026, root cause RC-02.

## Owner-registered, identity-bound adapters

At owner bootstrap exactly one `ShadowSimulator` instance is registered per
execution class (`API, MCP, CLI, BROWSER, COMPUTER_GUI`) in a **private
closure dict**, and a registry digest is computed over each instance's
identity. `_adapter_for` re-derives the digest at use time and fails closed
if it changed, and additionally checks `type(instance) is ShadowSimulator`.

The authority-bearing `execute()` API accepts an opaque
`ShadowAdapterCapability`, **never an arbitrary object with a `simulate()`
method**. The capability is owner-issued and bound to adapter identity,
action, target, intent fingerprint, execution class, GUI mode, policy digest
and registry digest; it is single-use. A caller-supplied fake adapter, a
duck-typed object, a subclass, a proxy, a copied or deserialized capability,
and a rebinding of any module symbol are all refused (`R-ADAPTER-FAKE-00..04`,
`R-ADAPTER-DISPATCH-REBIND-00..02`). There is no public dispatch symbol,
registration hook, or plugin path.

## Shadow result contract

`ShadowSimulator.simulate` is a pure function of primitives and returns a
closed record the owner re-validates field-by-field:

```
ADAPTER_ID, ACTION_ID, TARGET_IDENTITY, INTENT_FINGERPRINT, EXECUTION_CLASS,
GUI_MODE, SIMULATED = True, REAL_ACTION_PERFORMED = False, EXTERNAL_WRITE = 0,
AUTHORITY_EFFECT = "NONE", WOULD_HAVE_SUMMARY, CREATED_AT, PRODUCER_IDENTITY,
SCHEMA_VERSION
```

Unexpected fields, wrong types, a non-simulated flag, a nonzero external
write, or a claimed external action are typed failures
(`MK-ADAPTER-RESULT-EXTWRITE`, `MK-ADAPTER-RESULT-SIM`). The simulator is
`final` (subclassing raises), immutable, and non-copyable.

## No live driver in the reachable graph

`ShadowSimulator` opens no browser, drives no desktop, reads no screen, sends
no packet, launches no process and writes no file. This is proven mechanically
by `tests/structural_shadow_v02.py`, which parses every `impl/` module's AST:

```
REAL_DRIVER_IMPORT_COUNT = 0
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
LIVE_EXECUTION_PATH_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0
NETWORK_EXECUTION_PATH_COUNT = 0
STRUCTURAL_SHADOW_GUARANTEE = PASS
```

## Enforced counters (measured 0)

```
FAKE_ADAPTER_ACCEPTED = 0
CALLER_INJECTED_ADAPTER_ACCEPTED = 0
ADAPTER_REGISTRY_REBINDING_BYPASS = 0
ADAPTER_DISPATCH_BYPASS = 0
ADAPTER_POST_REGISTRATION_MUTATION_BYPASS = 0
REAL_BROWSER_ACTION = 0
REAL_COMPUTER_ACTION = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
```
