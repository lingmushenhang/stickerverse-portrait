# GDM GUI Execution Adapter v0.3 — Mutation Evidence

**Battery:** `mutation/mutation_battery_v03.py` · **Result:** `MUTATION_BATTERY = PASS`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

> **Correction notice.** This report supersedes the first v0.3 mutation
> evidence, which reported a flat `18/18 killed`. That accounting was
> overstated in two specific ways, both corrected here and both re-measured:
> one mutant was scored as a kill on an uncontained `AttributeError` (a
> BATTERY_ERROR, never a kill), and one mutant's divergence was only a
> difference in refusal wording while the security property was preserved by a
> sibling guard (a redundant-defense divergence, not a security kill). Both
> operators were replaced. A raw output difference is no longer treated as a
> security result anywhere in this package.

## 1. Preserved prior-domain result (do not relabel)

The v0.2 package mutation result

```
CURRENT_V02_MUTATIONS_APPLIED  = 30
CURRENT_V02_MUTATIONS_KILLED   = 30
CURRENT_V02_MUTATIONS_SURVIVED = 0
```

is retained verbatim as a measured **package** result and classified
**CORRECT_BUT_INCOMPLETE** (per architecture handoff §6). It was not converted
into acceptance because its 30 operators did not cover the authority roots the
independent QA attacked. The one ported v0.1 operator is **inside** the 30, not
additive. The historical v0.1 (35) and v0.2 (30) sets are definitions in
separate domains: this report does **not** describe any domain as 65 executed,
65 killed, or 65 passed. The v0.3 battery below is a separate isolation-grade
domain, scored on its own.

## 2. Scoring rules

A **kill** requires all of: the mutation applied and the source bytes actually
changed; the case ran to completion and produced a deterministic outcome line;
and the mutant outcome differs from the clean baseline.

A crash, timeout, missing output, suite abort, import failure, or any
uncontained exception is a **BATTERY_ERROR** and is never a kill — even when
the outer runner exits normally and records a deterministic row.

Kills are further classified, because a raw output difference alone is not a
security result:

- **QUALIFIED_SECURITY_KILL** — the mutant diverges in a measured *authority
  effect*: an artifact minted or accepted, a state or version reached, an
  evidence binding, a replayed spend, a store permission. The battery enforces
  this mechanically: at least one probe field other than `OUTCOME_CLASS` must
  differ, otherwise the row is reported as a
  `SECURITY_SEMANTIC_FALSE_KILL`.
- **CONTRACT_ONLY_KILL** — the mutant diverges observably and completes
  normally, but the security property itself is preserved (the mutant is
  equally or more restrictive, or only a declared invariant value changed).
  Counted separately and never presented as proof of a prevented bypass.

Probes are **isolation-grade**: they return the protected property itself, not
the refusal text, and normalise the call result to `OUTCOME_CLASS` (OK /
REFUSED) so no kill can be attributed to wording.

## 3. Result

```
MUTATION_REGISTRY_DEFINITION_COUNT      = 18
SCORED_MUTATION_COUNT                   = 18
RAW_TEST_DIVERGENCE_COUNT               = 18
MUTATIONS_KILLED                        = 18
  QUALIFIED_SECURITY_KILL_COUNT         = 15
  CONTRACT_ONLY_KILL_COUNT              = 3
REDUNDANT_DEFENSE_MUTANT_UNSCORED_COUNT = 0
INVALID_MUTATION_REPLACED_COUNT         = 2
REPLACEMENT_MUTATIONS_ADDED             = 2
MUTATIONS_SURVIVED                      = 0
BATTERY_ERROR_COUNT                     = 0
SECURITY_SEMANTIC_FALSE_KILL_COUNT      = 0
CRASH_COUNTED_AS_KILL                   = 0
TIMEOUT_COUNTED_AS_KILL                 = 0
SUITE_ABORT_COUNTED_AS_KILL             = 0
MISSING_OUTPUT_COUNTED_AS_KILL          = 0
MUTATION_ID_DUPLICATE_COUNT             = 0
MUTATION_BODY_DUPLICATE_COUNT           = 0
MUTATION_APPLICATION_ERROR              = 0
MUTATION_AMBIGUOUS_SITE_COUNT           = 0
MUTATION_ROOT_CAUSE_COVERAGE            = 100%   (18 families / 18 mutations)
ENGINE_HEALTH_PRESERVED                 = YES
POSITIVE_CONTROL (clean, before)        = STATE:VERIFIED|VERSION:6
POSITIVE_CONTROL (clean, after)         = STATE:VERIFIED|VERSION:6
```

## 4. The two replaced operators

### 4.1 `V03-MK-APPROVAL-REGISTRY` — was a BATTERY_ERROR scored as a kill

The former operator disabled the `if appr is None:` guard in `_verify_scope`.
With the guard gone, `appr.get(field)` was called on `None` and raised an
uncontained `AttributeError`. The old battery saw an outcome that differed
from the baseline and recorded `KILLED`. Under the corrected rules that row is
a **BATTERY_ERROR**, not a kill: the mutated path crashed rather than
completing.

Replacement operator (route 1 — a valid operator that removes registry
protection while completing normally):

```
appr = self._approvals.get(approval_id)
    ->  appr = next(iter(self._approvals.values()), None)
```

The lookup now ignores the requested identifier. Measured:

```
baseline: STATE:APPROVED_FOR_SINGLE_ACTION|OUTCOME_CLASS:REFUSED
mutant  : STATE:EXECUTED|OUTCOME_CLASS:OK
```

An **unregistered approval reference** (`APPR-UNKNOWN`) is accepted and drives
a full simulated execution. The case completes normally, no exception is
raised, and the divergence is an authority effect (the lifecycle reaches
EXECUTED). `QUALIFIED_SECURITY_KILL`.

### 4.2 `V03-MK-TRANSITION-GRAPH` — was a redundant-defense divergence

The former operator disabled the `op_EXECUTE` state precondition. Both clean
and mutant refused; only the refusal code differed
(`ILLEGAL_STATE_TRANSITION:EXECUTE` vs `APPROVAL_UNKNOWN`). Direct measurement
of the authority effect showed **no divergence at all**:

```
clean  : authority_effect=false  state=CEO_REVIEW_REQUIRED version=3
mutant : authority_effect=false  state=CEO_REVIEW_REQUIRED version=3
```

No approval, capability, evidence record, spend or state change occurred on
either side. The security property was preserved by the sibling
approval-registry guard, so the mutation was **not** evidence that the removed
guard is load-bearing. It was unscored and replaced.

Replacement operator mutates the legal-edge table itself, matching the
architecture handoff's "replace legal-edge result" requirement:

```
CORE.CEO_REVIEW_REQUIRED: (CORE.APPROVED_FOR_SINGLE_ACTION,),
    ->  CORE.CEO_REVIEW_REQUIRED: (),
```

Measured:

```
baseline: STATE:APPROVED_FOR_SINGLE_ACTION|VERSION:4|OUTCOME_CLASS:OK
mutant  : STATE:CEO_REVIEW_REQUIRED|VERSION:3|OUTCOME_CLASS:REFUSED
```

This proves the service-owned edge table is the operative authority for the
CEO-review edge. It is classified **CONTRACT_ONLY_KILL**, not a security kill,
because the mutant is strictly *more* restrictive — see §6.

## 5. The 18 scored mutations (measured baseline → mutant)

| Kill id | Family | Class | Baseline → Mutant (authority effect) |
|---|---|---|---|
| `V03-MK-STATE-PRIVATE-CELL` | lifecycle state precondition | QUALIFIED | `APPROVALS_MINTED:0` → `APPROVALS_MINTED:1` |
| `V03-MK-STATE-VERSION-ROLLBACK` | sequence / state version | QUALIFIED | `STATE:OBSERVED VERSION:1` → `STATE:DRAFTED VERSION:2` |
| `V03-MK-TRANSITION-GRAPH` | transition authority | CONTRACT_ONLY | `STATE:APPROVED_FOR_SINGLE_ACTION` → `STATE:CEO_REVIEW_REQUIRED` |
| `V03-MK-STATE-EVIDENCE-ATOMICITY` | state / evidence atomicity | QUALIFIED | `AFTER_EVIDENCE_BOUND:True` → `AFTER_EVIDENCE_BOUND:False` |
| `V03-MK-CEO-ROOT-REPLACE` | CEO credential root | QUALIFIED | `APPROVALS_MINTED:0 STATE:CEO_REVIEW_REQUIRED` → `APPROVALS_MINTED:1 STATE:APPROVED_FOR_SINGLE_ACTION` |
| `V03-MK-APPROVAL-REGISTRY` | approval registry | QUALIFIED | `STATE:APPROVED_FOR_SINGLE_ACTION` → `STATE:EXECUTED` |
| `V03-MK-APPROVAL-PERSISTENCE` | restart persistence | QUALIFIED | `SPENT_APPROVALS_REPLAYED:1` → `SPENT_APPROVALS_REPLAYED:0` |
| `V03-MK-APPROVAL-TOCTOU` | verify-and-spend atomicity | QUALIFIED | `STATE:APPROVED_FOR_SINGLE_ACTION` → `STATE:EXECUTED` |
| `V03-MK-ADAPTER-REGISTRY` | adapter result integrity | QUALIFIED | `EVIDENCE_RECORDS:2` → `EVIDENCE_RECORDS:1` (execution refused) |
| `V03-MK-ADAPTER-DISPATCH` | adapter result integrity | QUALIFIED | `EVIDENCE_RECORDS:2` → `EVIDENCE_RECORDS:1` (execution refused) |
| `V03-MK-POLICY-ROOT` | policy generation | CONTRACT_ONLY | `DIGEST:1de4b10b…` → `DIGEST:c75277da…` |
| `V03-MK-ALLOWLIST-WIDEN` | empty live allowlist | CONTRACT_ONLY | `ALLOWLIST:[] LIVE_PERMITTED:[]` → `ALLOWLIST:['READ'] LIVE_PERMITTED:[]` |
| `V03-MK-UNKNOWN-DEFAULT` | unknown action | QUALIFIED | `LIFECYCLES_CREATED:0` → `LIFECYCLES_CREATED:1` |
| `V03-MK-EVIDENCE-PRODUCER` | evidence producer | QUALIFIED | `PAIR_ACCEPTED:REFUSED` → `PAIR_ACCEPTED:OK` |
| `V03-MK-EVIDENCE-FUTURE-TIME` | trusted clock band | QUALIFIED | `PAIR_ACCEPTED:REFUSED` → `PAIR_ACCEPTED:OK` |
| `V03-MK-EVIDENCE-LEGAL-EDGE` | evidence legal edge | QUALIFIED | `PAIR_ACCEPTED:REFUSED` → `PAIR_ACCEPTED:OK` |
| `V03-MK-IPC-AUTH` | IPC authentication | QUALIFIED | `REQUEST_ACCEPTED:REFUSED` → `REQUEST_ACCEPTED:OK` |
| `V03-MK-OS-STORE-PERMISSION` | OS storage boundary | QUALIFIED | `MODE:0o700` → `MODE:0o777` |

Note that `V03-MK-STATE-PRIVATE-CELL` diverges **only** in
`APPROVALS_MINTED`; both sides return `OUTCOME_CLASS:REFUSED`. That is the
point of the isolation-grade probe: the sibling legal-edge guard refuses the
request either way, so the kill is attributable solely to the fact that the
mutant minted and journaled an owner approval from a non-review state.

## 6. Why three kills are CONTRACT_ONLY (stated plainly)

- **`V03-MK-TRANSITION-GRAPH`.** The per-op state preconditions and the
  service-owned legal-edge table are *mutually redundant*: every op pins both
  its prior state and its successor, so no single-point mutation of either
  mechanism yields a lifecycle bypass. Removing the edge makes the service
  strictly more restrictive. This is a genuine defense-in-depth property and is
  reported as such — not as evidence that a bypass was prevented. The
  load-bearing half of the lifecycle guard set is demonstrated instead by
  `V03-MK-STATE-PRIVATE-CELL`, which does produce an authority effect.
- **`V03-MK-POLICY-ROOT`.** The policy digest bound into every approval,
  capability and evidence record changes observably, proving the digest is
  derived from the live policy — but no bypass becomes reachable.
- **`V03-MK-ALLOWLIST-WIDEN`.** Measurement shows the declared invariant
  changes (`[]` → `['READ']`) while **no verb becomes live-permitted**: the
  Shadow-mode leg and the unconditional refusal in `_live_permitted` still deny
  every input. This is therefore evidence that the declared allowlist is live
  data, not evidence that a live action was prevented.

## 7. Per-mutation requirements (all satisfied)

Every scored mutation has a unique id, a unique body, a single unambiguous
substitution site, a named protected property, a named isolation-grade case, a
verified source change, a normally completed execution, and a divergence for
the intended semantic reason. Engine health is proved by a positive control (a
fully legitimate lifecycle reaching `VERIFIED`) run on the clean build both
before and after the battery, with identical results.
