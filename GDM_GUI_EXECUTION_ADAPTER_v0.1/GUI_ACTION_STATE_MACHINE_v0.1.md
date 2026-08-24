# GUI Action State Machine v0.1

```
DISCOVERED ──▶ OBSERVED ──▶ DRAFTED ──▶ CEO_REVIEW_REQUIRED
                                              │
                                              ▼
                              APPROVED_FOR_SINGLE_ACTION
                                              │
                                              ▼
                                          EXECUTED ──▶ VERIFIED
```

Forward only. No skipping. No backward edge. Seven states, six edges.

## Transition table

| From | Legal next | Guard |
|---|---|---|
| `DISCOVERED` | `OBSERVED` | boundary intact · valid intent · **known target identity** · before-evidence captured |
| `OBSERVED` | `DRAFTED` | shadow mode sealed · draft summary is a string |
| `DRAFTED` | `CEO_REVIEW_REQUIRED` | — (unconditional stop) |
| `CEO_REVIEW_REQUIRED` | `APPROVED_FOR_SINGLE_ACTION` | boundary intact · approval **consumed** (verified, scope-bound, unspent, not a prohibited class) |
| `APPROVED_FOR_SINGLE_ACTION` | `EXECUTED` | shadow mode · live execution not permitted · classification not prohibited · adapter simulates · after-evidence captured |
| `EXECUTED` | `VERIFIED` | complete matching before/after evidence pair |
| `VERIFIED` | — | terminal |

## Why rule 6 is a graph property

The mission requires stopping at `CEO_REVIEW_REQUIRED` before any irreversible
or external action. That is enforced by the **absence of an edge**:
`LEGAL_TRANSITIONS[DRAFTED] == (CEO_REVIEW_REQUIRED,)`.

There is no condition to evaluate and therefore no condition to
mis-evaluate — for any classification, including a reversible one. `V01-R06`
asserts the graph shape directly and then attempts `DRAFTED → EXECUTED`
behaviourally; `MUT-STATE-01` adds the missing edge and is killed.

## Refusal semantics

A refused transition changes **nothing**. Every case that asserts a refusal
also compares `lifecycle.fingerprint()` — a digest over state, history,
classification, target, evidence phases and approval — before and after. There
is no partial advance.

`V01-SM01` drives a lifecycle to each of the six reachable states and attempts
every transition that is not legal from there, asserting refusal and an
unchanged fingerprint each time.

## The approval is consumed at APPROVE, not at EXECUTE

Deliberate. An approval that is verified but never executed is still spent, so
it cannot be held and replayed against a later action. The single-use property
belongs to the *approval*, not to the execution.

## Observed during construction

The first version of the test fixture reused one approval identity across
lifecycles, and `V01-SM01` failed at setup with `APPROVAL_TOKEN_ALREADY_SPENT`.
That was rule 1 working correctly and the fixture being wrong. The fixture now
mints a fresh approval per lifecycle. Recorded because a test harness that
depends on replaying an approval would have quietly weakened the very rule it
was there to check.
