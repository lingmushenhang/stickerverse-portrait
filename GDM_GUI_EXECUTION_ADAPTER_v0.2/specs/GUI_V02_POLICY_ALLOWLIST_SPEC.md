# GUI v0.2 — Policy & Allowlist Redesign Spec (RC-07)

**Domain:** `POLICY_ALLOWLIST_REDESIGN`
**Implements:** `impl/gui_owner_v02.py` (policy closure cells,
`live_action_permitted`, execute-time allowlist gate).
**Closes:** F-038–F-043, root cause RC-07.

## Sealed policy

The live policy is captured at owner bootstrap into **closure cells** — a
frozen policy snapshot, a policy digest, and three accessor closures
(`_live_permitted`, `_allowlist`, `_shadow_only`). Owner decisions read these
cells, never a module attribute, so rebinding a module-level name has no
effect on the decision (`R-POLICY-PRIVATE-MUTATION-00..02`). There is no
caller-supplied policy parameter anywhere in the authority path
(`R-POLICY-CALLER-ARG-00..02`); `live_action_permitted(verb)` takes exactly
one argument.

For this Shadow target the owner policy fact is:

```
LIVE_EXECUTION_PERMITTED = False
LIVE_ACTION_ALLOWLIST    = ()          (empty tuple, enforced authority fact)
```

## Explicit allowlist, never denylist-only

`live_action_permitted` returns `True` only when **every** leg holds:

1. the verb is an exact canonical ASCII token (`is_ascii_token`);
2. the verb is not a prohibited class — the denylist is preserved and an
   allowlist entry can never override it;
3. the sealed policy permits live execution (sealed `False`);
4. the verb is explicitly on the live-action allowlist (sealed empty).

Legs 3 and 4 are both sealed shut, so the gate is `False` for every input,
and `execute()` additionally refuses if `_live_permitted()` is true or the
allowlist is non-empty (`MK-POLICY-ALLOWLIST-GATE`). Absence from the
denylist is never permission (`DENYLIST_ONLY_LIVE_EXECUTION = PROHIBITED`).

## Canonical action normalization

Action classification accepts exact canonical ASCII verbs only. Unknown,
compound, mixed-case, whitespace-altered, punctuation-altered, Unicode
confusable and zero-width values do not normalize into a permitted live
action — they classify as unknown/prohibited and cannot execute
(`unknown-action-not-live`, `confusable-not-live`, `MK-ASCII-TOKEN`).

## Enforced counters (measured 0)

```
ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0
CALLER_POLICY_ACCEPTED = 0
UNKNOWN_ACTION_EXECUTION_ACCEPTED = 0
PROHIBITED_ACTION_EXECUTION_ACCEPTED = 0
DENYLIST_ONLY_POLICY_ACCEPTED_FOR_LIVE = 0
```
