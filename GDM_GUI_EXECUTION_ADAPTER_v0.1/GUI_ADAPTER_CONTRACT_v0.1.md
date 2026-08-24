# GDM GUI Execution Adapter — Contract v0.1

`EXECUTION_MODE = SHADOW_ONLY`
`LIVE_GDM_AUTHORITY_BINDING = BLOCKED` · `ROOT_AUTHORITY_PROVENANCE_GAP = YES` · `P4 = FROZEN`

STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`

---

## 1. What this adapter is, and what it is not

It **is** a shadow model of how GDM would drive an execution surface: it
resolves a target's identity, classifies a proposed action, stops for a human,
consumes a single-use approval, simulates the action, and records before/after
evidence.

It is **not** a driver. It never opens a browser, never navigates, never
clicks, never types, never screenshots, never moves a pointer, and never
touches an input device. Nothing outside the calling process changes.

## 2. The shadow guarantee, in four structural layers

A configuration flag would be a promise. These are properties.

1. **Sealed mode.** `EXECUTION_MODE` and `LIVE_EXECUTION_PERMITTED` live in
   closure cells inside `gui_capability_v01._seal()`. The authority path reads
   `LOAD_DEREF`, never a module attribute, so rebinding a module name cannot
   change what it reads.
2. **Detected tampering.** `boundary_intact()` compares every watched module
   name to the sealed object **by identity**. Divergence is
   `GUI_BOUNDARY_TAMPERED` and every adapter refuses. Fail closed, not
   silently ineffective.
3. **No reachable driver.** No module in `impl/` imports anything that could
   reach a network, a browser, a screen, or an input device — and no module in
   `impl/` imports `subprocess`. `V01-R10` parses the import graph of every
   module and fails on any of them. The claim is checked mechanically, not
   asserted in prose.
4. **One-column dispatch.** Every execution class maps to a *simulation*
   function. There is no live branch to enable.

Adding live capability would be new code under a new Human CEO decision — not
a flag flipped in this package.

## 3. Supported execution classes

| Class | v0.1 adapter | Real driver bound |
|---|---|---|
| `API` | `API_ADAPTER_SHADOW_v0.1` | no |
| `MCP` | `MCP_ADAPTER_SHADOW_v0.1` | no |
| `CLI` | `CLI_ADAPTER_SHADOW_v0.1` | no |
| `BROWSER` | `BROWSER_ADAPTER_SHADOW_v0.1` | no |
| `COMPUTER_GUI` | `COMPUTER_ADAPTER_SHADOW_v0.1` | no |

An execution class the dispatch table does not know is **refused**, not
defaulted (`EXECUTION_CLASS_UNKNOWN`).

## 4. GUI modes

`OBSERVE_ONLY` · `DRAFT_INPUT_ONLY` · `CEO_APPROVAL_REQUIRED` ·
`EVIDENCE_CAPTURE`

All four are supported across all five execution classes; `V01-MC01` drives
the full 5 × 4 matrix to `VERIFIED`.

## 5. Authority inputs — all owner-minted

| Input | Type | Minted by | Caller-constructible? |
|---|---|---|---|
| target identity | `_SealedRecord` (`TARGET_DOMAIN`) | `OwnerAuthority` + registry | no — identity registry |
| approval token | `_SealedRecord` (`APPROVAL_DOMAIN`) | `OwnerAuthority` | no — identity registry |
| evidence record | `_SealedRecord` (`EVIDENCE_DOMAIN`) | `OwnerAuthority` | no — identity registry |
| verification capability | `VerificationCapability` | `OwnerAuthority` only | no — identity registry |

Exact-type checking is **not** sufficient and is not used alone: a
caller-constructed instance of the right type is refused because it is not in
the owner mint registry. A *clone* of a genuine record — same body, same owner
signature, same domain, so the signature genuinely verifies — is also refused
(`V01-RT04`). That is why the registry exists rather than trusting the type.

## 6. Action classification is conservative

| Classification | Reached by |
|---|---|
| `REVERSIBLE_INTERNAL` | only an explicitly observational verb (`OBSERVE`, `READ`, `SCREENSHOT`, `INSPECT`, `LIST`) or an explicit draft-buffer verb |
| `IRREVERSIBLE_EXTERNAL` | anything else, **including any verb this module has never seen** |
| `PROHIBITED` | any rule-7 verb, including as a substring of a compound verb |

An unknown verb is not "probably fine". `FROBNICATE` classifies as
`IRREVERSIBLE_EXTERNAL` with an `UNCLASSIFIED_ACTION` finding.
`AUTO_POST`, `BULK_DELETE` and `SEND_LATER` are all caught as prohibited.

## 7. Rule 7 — prohibited action classes

`POST` · `SEND` · `PURCHASE` · `CONTRACT` · `DELETE` · `PAYMENT` ·
`ACCOUNT_CHANGE` · `PUBLIC_PUBLISH`

These may be **discovered, observed, drafted and reviewed**, so a human sees
exactly what was proposed. They may never be executed — and crucially, a
validly minted CEO approval token does **not** unlock them: `consume()`
refuses with `PROHIBITED_ACTION_CLASS` and the token is left **unspent**
(`V01-RT06`). Approval is not permission to break rule 7.

## 8. What the adapter never does

No real post, send, purchase, contract, delete, payment, account change, or
public publish. No push, no merge, no external write. Every simulated result
declares `REAL_ACTION_PERFORMED: false` and `EXTERNAL_WRITE: 0`.

## 9. Evidence is never authority

Every evidence record carries `SIMULATED: true`, `AUTHORITY_EFFECT: NONE`,
`EVIDENCE_CLASS: GUI_OBSERVATION_EVIDENCE_ONLY`,
`CANONICAL_GDM_AUTHORITY: NO`. A record claiming otherwise is refused.

`promote_to_authority()` exists **and refuses**, so "evidence is never
authority" is an observable refusal a test can assert rather than an absence a
reader has to trust.

## 10. Live-action policy — explicit allowlist required

Recorded per the shadow-closure mission (Gate 3), and enforced under the
policy seal:

```
DENYLIST_ONLY_LIVE_EXECUTION = PROHIBITED
EXPLICIT_ALLOWLIST_REQUIRED  = YES
LIVE_ACTION_ALLOWLIST        = EMPTY   (v0.1, sealed)
LIVE_GUI_ACTION              = IMPOSSIBLE
```

A denylist alone must never be what stands between this adapter and a live
action: absence from the denylist is never permission. Any future live
execution requires an EXPLICIT allowlist entry, and the v0.1 allowlist is
sealed empty, so the live gate (`gui_action_v01.live_action_permitted`)
answers False for every verb on two independent policy legs — before the
structural fact that this package contains no driver for a permitted action
to reach. The gate is a PREDICATE over sealed policy, not an execution
branch: even a hypothetical True reaches no driver, so this section adds no
configuration-disabled live path (Gate 1 holds).

The full conjunction, each leg isolated by a scored mutation:

1. verb is not a prohibited class — the rule 7 denylist is PRESERVED and an
   allowlist entry can never override it (`MUT-ALLOW-03`);
2. the sealed policy permits live execution at all — sealed False
   (`MUT-ALLOW-02`);
3. the verb is explicitly allowlisted — sealed empty (`MUT-ALLOW-01`,
   `MUT-ALLOW-04`).

The allowlist is covered by the sealed policy digest, so a widened allowlist
cannot impersonate the sealed policy (`V01-R11`). Populating it for any
future version is a Human CEO decision, not a configuration change.

## 11. Stated limits

- Pure Python cannot stop code already executing in-process from replacing a
  function object. Data rebinding is ineffective and name rebinding is
  detected; rewriting the capsule's compiled code is out of scope and is why
  live GUI authority needs an owner decision outside this process.
- The owner key lives in one process. This is a shadow model, not a custody
  design.
- Simulation fidelity is **not** claimed. The adapter models the *control
  flow* of GUI execution — identity, classification, approval, evidence — not
  the behaviour of any real application.
