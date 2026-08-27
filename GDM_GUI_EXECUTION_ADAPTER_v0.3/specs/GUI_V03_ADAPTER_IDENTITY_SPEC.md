# GUI v0.3 — Adapter Identity & Dispatch Spec (RCA-04)

**Owner:** `impl/owner_service_v03.py`, `impl/shadow_adapters_v03.py`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

## 1. The registry lives in the service, not the caller

`shadow_adapters_v03.build_registry()` runs once, inside the owner service at
bootstrap, and returns an immutable mapping `execution_class → ShadowSimulator`
plus a registry digest bound to each instance's adapter id. The mapping and the
digest are held in service memory (`self._adapters`, `self._registry_digest`).
The caller process never imports `shadow_adapters_v03`, never holds an adapter
object, and has no `_capabilities`, `_adapter_for`, or dispatch symbol to
mutate — closing the v0.2 registry-rebind class (FQA-024…FQA-027,
`V03-MK-ADAPTER-REGISTRY`, `V03-MK-ADAPTER-DISPATCH`).

## 2. Dispatch is by fixed id, on owner code

`op_ISSUE_CAPABILITY` selects the adapter for the cell's execution class from
the service registry and mints an opaque capability reference (`CAP-<hex>`)
bound to adapter id, execution class, GUI mode, target identity, intent
fingerprint, policy digest, and registry digest. `op_EXECUTE` re-selects the
same service adapter by execution class and calls its `simulate`. There is no
module-name rebinding, plugin load, entry-point load, factory replacement, or
caller callback anywhere on the path. The caller can send only the opaque
capability reference; it can never inject an object that has `simulate()`.

## 3. The simulator is final and immutable

`ShadowSimulator` has `__slots__`, raises on subclassing
(`__init_subclass__`), and raises on any attribute set or delete
(`SHADOW_SIMULATOR_IMMUTABLE`). `simulate` is a pure function of already-
validated primitives: it opens no browser, drives no desktop, reads no screen,
sends no packet, launches no process, and writes no file. There is no live
capability behind any flag.

## 4. The result schema is re-validated

`_check_adapter_result` re-checks every field the service will trust before it
commits evidence: `ADAPTER_ID`, `ACTION_ID`, `TARGET_IDENTITY`,
`INTENT_FINGERPRINT`, `EXECUTION_CLASS`, `GUI_MODE`, `PRODUCER_IDENTITY`,
`CREATED_AT`, and the Shadow invariants:

```
SIMULATED = True
REAL_ACTION_PERFORMED = False
EXTERNAL_WRITE = 0          (exact int)
AUTHORITY_EFFECT = "NONE"
```

Any deviation is `ADAPTER_RESULT_INVALID:<field>`. These four fields are the
Shadow guarantee at the result boundary and are the mutation targets that prove
it.

## 5. Counters

```
ADAPTER_REGISTRY_REBINDING_BYPASS = 0
FAKE_ADAPTER_ACCEPTED = 0
REAL_GUI_ACTION_COUNT = 0
ADAPTER_EXTERNAL_WRITE_COUNT = 0
```
