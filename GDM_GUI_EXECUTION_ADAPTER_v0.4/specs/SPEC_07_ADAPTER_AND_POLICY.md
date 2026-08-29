# Spec 07 — Adapter registry, policy and the empty allowlist

**Status:** `SHADOW_REFERENCE_ONLY`.

## Adapters

`ShadowSimulator` is final (`__init_subclass__` raises), immutable
(`__setattr__`/`__delattr__` raise), and `__slots__`-bound. One instance per
execution class, built once inside the service, covered by the pinned release
digest, and summarised by a registry digest the owner reports and the
capability record binds.

`simulate()` is a pure function of primitives. It opens no browser, drives no
desktop, reads no screen, sends no packet, launches no process and writes no
file. The structural suite asserts by AST that the adapter module names **no
I/O primitive at all**.

Every result is re-validated by the owner against eight bound fields plus
`SIMULATED is True`, `REAL_ACTION_PERFORMED is False`, `EXTERNAL_WRITE == 0`
(and of type `int`), `AUTHORITY_EFFECT == "NONE"`.

## Policy

A service constant with a digest, and the digest is bound into the **witness
record**. Widening the policy changes the digest, and a changed policy digest
is `WITNESS_POLICY_MISMATCH` — so a widened policy is not a configuration
change, it is a different release the owner may not run.

```
EXECUTION_MODE            SHADOW_MODE_ONLY
TARGET_MODE               SHADOW_REFERENCE_ONLY
LIVE_GUI_CAPABILITY       NO
LIVE_EXECUTION_PERMITTED  False
LIVE_ACTION_ALLOWLIST     []            (empty, explicit-allowlist-required)
DENYLIST_ONLY_LIVE_EXEC   PROHIBITED
PRODUCTION_AUTHORITY      NO
GUI_EVIDENCE              NOT_GDM_AUTHORITY
```

`_live_permitted()` has **no returning-`True` path**; the structural suite
proves it by AST rather than by testing a sample of verbs.
