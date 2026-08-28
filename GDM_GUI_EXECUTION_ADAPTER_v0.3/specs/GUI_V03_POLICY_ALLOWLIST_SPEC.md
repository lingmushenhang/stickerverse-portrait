# GUI v0.3 — Policy, Allowlist & Action Vocabulary Spec (RCA-05, RCA-06)

**Owner:** `impl/owner_service_v03.py` · **Version:** `GDM_GUI_V03_POLICY/1`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

## 1. Policy is a fixed service constant with a digest (RCA-05)

`_POLICY` is a module constant inside the owner service:

```
EXECUTION_MODE          = SHADOW_MODE_ONLY
LIVE_GUI_CAPABILITY     = NO
LIVE_EXECUTION_PERMITTED= False
LIVE_ACTION_ALLOWLIST   = []          (immutable empty set)
EXPLICIT_ALLOWLIST_REQUIRED = YES
DENYLIST_ONLY_LIVE_EXECUTION = PROHIBITED
PRODUCTION_AUTHORITY    = NO
GUI_EVIDENCE            = NOT_GDM_AUTHORITY
```

At bootstrap the service computes `POLICY_DIGEST = digest(canonical(_POLICY))`
and stamps it into every snapshot, approval, capability, and evidence record.
There is no caller policy object, policy source, classifier, accessor, module
alias, or facade global that a caller can replace to redirect a decision — the
v0.2 facade-accessor rebind and private policy-source mutations (FQA-036…
FQA-039) have no target in the caller process (`V03-MK-POLICY-ROOT`).

## 2. The empty live allowlist is enforced, never declared

`_live_permitted(verb)` returns `False` on every path: the verb must be an
ASCII token, must not be a prohibited verb, `LIVE_EXECUTION_PERMITTED` must be
`False`, and the allowlist must be empty — and after all of that the function
still returns `False`. Widening a caller-side list cannot reach the service
constant. Measurement of `V03-MK-ALLOWLIST-WIDEN` shows that even widening the
service constant itself to `["READ"]` leaves every verb non-permitted, because
the Shadow-mode leg and the unconditional refusal still deny every input; that
mutation is therefore scored CONTRACT_ONLY (the declared invariant changed, no
live action was enabled), not as evidence of a prevented live action.
`op_EXECUTE` re-asserts
`_live_permitted` and refuses `LIVE_EXECUTION_REFUSED` if it were ever true.
The live decision is allowlist-based, never denylist-only.

## 3. The action vocabulary is closed and service-owned (RCA-06)

`_classify(verb)` maps a verb to one of three outcomes over a **closed** known
set (`KNOWN_VERBS`):

- `PROHIBITED` — an exact prohibited verb, or a verb containing a prohibited
  token (POST, PUBLISH, SEND, PURCHASE, PAY, DELETE, ACCOUNT_CHANGE families);
- `REVERSIBLE_INTERNAL` — an observational or draft verb;
- `UNKNOWN_ACTION` — anything else.

An unknown verb is refused at `op_DISCOVER` with `UNKNOWN_ACTION_REFUSED`
**before any lifecycle is created**, so it never reaches approval or simulated
execution and never defaults to an executable class (FQA-040…FQA-046,
`V03-MK-UNKNOWN-DEFAULT`). Unicode confusables, zero-width characters,
whitespace, case variants, and punctuation never normalize into a known token —
`is_ascii_token` accepts only `A–Z 0–9 _` starting with a letter. Prohibited
compound verbs remain discoverable-for-review but are blocked at approve.

## 4. Counters

```
ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0
UNKNOWN_ACTION_EXECUTION_ACCEPTED = 0
PROHIBITED_ACTION_EXECUTION_ACCEPTED = 0
LIVE_GUI_CAPABILITY = NO
LIVE_ACTION_ALLOWLIST = EMPTY
```
