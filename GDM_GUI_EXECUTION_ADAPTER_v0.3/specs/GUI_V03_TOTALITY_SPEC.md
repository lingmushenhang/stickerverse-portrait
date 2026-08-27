# GUI v0.3 — Totality & Health Spec

**Owner:** `impl/gui_core_v03.py` (contract), enforced at every boundary
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

Every request boundary accepts only closed, bounded, typed primitives and
returns a deterministic typed refusal for invalid input. No boundary calls
hostile equality, hashing, string conversion, iteration, recursion, dynamic
import, subprocess, socket, HTTP client, or driver **before** validation.

## 1. Identity typing, not `isinstance`

Primitive checks use `type(x) is str` / `is int` / `is bytes`, so a subclass
carrying a hostile `__str__`/`__eq__`/`__hash__`/`__iter__` is refused without
any of those methods running. Containers are checked by type identity before
iteration.

## 2. The closed document contract

`check_closed_document` admits only dict / list / str / int / bool / None trees
with:

- `MAX_STR_LEN = 4096`, `MAX_ITEMS = 256`, `MAX_DEPTH = 8`,
  `MAX_CANONICAL_BYTES = 1 MiB`, int range ±2⁶³;
- exact string keys;
- no cycles (tracked by `id`).

Anything else returns a typed code (`:TYPE`, `:SIZE`, `:DEPTH`, `:CYCLE`,
`:KEY_TYPE`, `:INT_RANGE`). `canonical`, `deep_freeze`, and `digest` all run the
contract first and raise `Refusal` on violation. Every `Refusal.code` is a
constant string joined from module constants; hostile input is never formatted
into a message.

## 3. Boundaries that enforce it

- **Protocol** (`decode_envelope`, `verify_request`, `verify_response`):
  invalid UTF-8/JSON, non-object root, wrong shape, wrong version, bad MAC, or
  non-closed value → typed refusal. `read_frame` never hangs on a bounded reader
  and never calls hostile code.
- **Service ops** (`op_*`): every argument is validated (`_validate_intent`,
  `_require_version`, `_cell`, id-shape checks) before use; unknown op or
  non-dict arg → `ENVELOPE_INVALID:*`; an unexpected internal exception is
  contained and returned as `INTERNAL_CONTAINED`, never a crash.
- **Adapters** (`simulate`): every input re-checked `exact_str` before use.

## 4. Hostile-input matrix (in the red-team section)

None, bool, ints, floats, bytes, empty and oversize strings, malformed
mappings/lists, subclasses, hostile methods, cycles, deep nesting, invalid
serialization, unknown enum/state/mode/class, file-descriptor-like integers,
Unicode confusables, zero-width characters, and wrong schemas are all driven at
the real IPC boundary. Each yields a typed refusal, and a fresh valid lifecycle
completes afterward on a fresh session — the engine is never left crashed or
hung.

## 5. Counters

```
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
ENGINE_HEALTH_PRESERVED = YES
```
