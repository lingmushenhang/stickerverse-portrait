# GUI v0.2 — Total Fail-Closed Input Boundary Spec (RC-06)

**Domain:** `TOTAL_FAIL_CLOSED_BOUNDARIES`
**Implements:** `impl/gui_core_v02.py` (closed input contract, `Outcome`,
`Refusal`) and the `_total` wrapper in `impl/gui_api_v02.py`.
**Closes:** F-056–F-063, crash cases C-001–C-008, root cause RC-06.

## Closed input contract

Every public boundary validates inputs against a closed primitive contract
**before** any equality, hashing, string conversion, iteration or
canonicalization can touch a caller object:

- types checked by **identity** (`type(x) is str`), so a `str`/`int`/`dict`
  subclass carrying a hostile `__str__`/`__eq__`/`__hash__`/`__iter__` is
  refused without invoking any of those methods (`MK-TYPE-IDENTITY`);
- bounded string/bytes length, collection size (`MAX_ITEMS`), nesting depth
  (`MAX_DEPTH`) and canonical size;
- **cycle detection** before recursive canonicalization or freezing, for both
  dict and list branches (`MK-CANON-CYCLE-DICT`, `MK-CANON-CYCLE-LIST`);
- refusal codes built only from module constants — a hostile value is never
  formatted into a message.

## Total results

Public API functions return an immutable `Outcome`: `ok` with a value, or
`refused` with a non-empty tuple of typed codes. There is no third shape and
no ALLOW-by-default path (`MK-OUTCOME-OK-DEFAULT`). The `_total` wrapper
converts any unexpected exception into one deterministic typed refusal, and
`Refusal` carries a constant code. A refusal leaves lifecycle, authority,
policy, registry and evidence state unchanged.

## The eight v0.1 crash shapes

C-001..C-008 are direct regressions (`R-HOSTILE-*`): hostile `__eq__` into
evidence, hostile `__str__` into canonicalization/digest/target/intent,
self-referential containers into canonical/freeze, and a hostile approver
input — each now returns a typed refusal, and a valid Shadow positive control
passes immediately afterward (`ENGINE_HEALTH_PRESERVED = YES`). A broad
hostile matrix (`None`, bool, int, float, bytes, empty/oversized strings,
malformed containers, hostile magic methods, recursive/deep containers,
subclasses, Unicode confusables) runs against every total wrapper.

## Enforced counters (measured)

```
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
FALSE_ALLOW = 0
ENGINE_HEALTH_PRESERVED = YES
```

Do not read the zeros as "reject everything": the five-class x four-mode
valid Shadow matrix passes 20/20 with `VALID_STATE_MISSED = 0`.
