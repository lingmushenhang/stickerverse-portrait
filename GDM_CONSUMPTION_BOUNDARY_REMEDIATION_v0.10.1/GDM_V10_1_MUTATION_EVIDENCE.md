# GDM v0.10.1 Mutation Evidence

```
MUTATION_EXECUTION_COUNT    : 35
MUTATION_ID_UNIQUE_COUNT    : 35
MUTATION_DUPLICATE_ID_COUNT : 0
MUTATION_DISTINCT_BODY_COUNT: 35
REPEAT_EXECUTIONS           : 0
MUTATIONS_KILLED            : 35
MUTATIONS_SURVIVED          : 0
EQUIVALENT_MUTANTS          : 4  (documented, not counted as kills)
FALSE_ZERO_RISK             : NO
BASELINE                    : 75/75 passing
```

`MUTATION_EXECUTION_COUNT (35) = MUTATION_ID_UNIQUE_COUNT (35) + REPEAT_EXECUTIONS (0)`

## Why the counters are separated (findings F19 / F22)

v0.10 reported `MUTATIONS_APPLIED: 23` while only **22** entries were
distinct: `policy_digest_unbound` and `policy_digest_self_declared` were
byte-identical — same file, same find, same replace. One repeated execution
was presented as a distinct mutation, inflating claimed coverage by one, and
the mutation evidence document inherited the inflated number.

v0.10.1 assigns every mutation a unique stable ID and refuses to start if any
ID **or** any `(file, find, replace)` body repeats. Execution count and
distinct count are reported as separate numbers, so a repeat can never again
read as coverage.

## Equivalent mutants — documented, with reproducible text

An equivalent mutant changes which typed finding is produced but cannot change
the defended property, so no case can kill it and none should pretend to.
Each was **applied and measured**, not assumed:

| ID | File | Mutation | Evidence |
|---|---|---|---|
| `EQ-SEAL-CONTENT-READ` | `policy_v101.py` | `_SEALED.policy()` → `OC.CANONICAL_POLICY` | applied; `UNRATIFIED_ACCEPTANCE_BYPASS = 0` across the rebinding and substituted-policy families. The two values differ only after a rebinding, which `_SEALED.intact()` rejects first. |
| `EQ-SEAL-DIGEST-READ` | `policy_v101.py` | `_SEALED.policy_digest()` → `OC.CANONICAL_POLICY_DIGEST` | applied; `UNRATIFIED_ACCEPTANCE_BYPASS = 0`. Same guard ordering. |
| `EQ-SNAP-EXACT-TYPE` | `snapshot_v101.py` | `type(handle) is not` → `not isinstance(handle,` | applied; `SNAPSHOT_FORGERIES = 0` across stolen-token, subclass and revived-handle probes. A subclass instance is never the registered object. |
| `EQ-PARSER-INNER-HANDLER` | `parser_v101.py` | inner `json.loads` handler `return` → `raise` | 411 hostile inputs, 0 exceptions escaped; the outer guard carries totality. |

Each is guarded by a neighbouring check, and **that guard is mutated
separately and killed**: `MUT-SEAL-02`, `MUT-SNAP-01`, `MUT-PARSE-02`. The
exact find/replace text for every equivalent is in
`qa_harness/mutation_probe_v101.py` so QA can re-apply it and check the claim
rather than trusting it.

## How the survivors were driven to zero

The first battery killed 28 of 38. Ten survived. Diagnosing them mattered more
than the number:

- **One was a malformed mutation.** `MUT-TXN-02` replaced the head of a
  multi-line `or` condition, so Python evaluated `(False and X) or Y or Z` and
  the remaining clauses still fired. It changed nothing. Retargeted at the
  whole condition.
- **Three were equivalent** (above) and were moved out of the executable list.
- **Six needed isolation cases.** `V101-B22`–`B27` each defeat every other
  defence so exactly one check remains standing.

A second battery then killed 34 of 38 with four survivors — three of which were
the equivalents I had mistakenly left in **both** lists, and one, `MUT-CAP-01`,
a genuine gap.

### The finding that matters most

`MUT-CAP-01` had been "killed" in the first battery **only by accident**. The
test helper `_no_acceptance()` enumerated the finding codes it expected, and
`V101-B06`'s rejection under that mutation was correct but differently typed,
so the case failed and the mutation scored as killed. When the helper was
corrected to assert the invariant directly — acceptance withheld and a reason
present — the accidental discrimination disappeared and the gap surfaced.

**Fixing a test helper turned a passing mutation score into a failing one.**
The earlier green was partly measuring the Builder's own predictions rather
than the code. `V101-B28` now isolates the check properly: an attestation
issued by an **attacker** `OwnerAuthority` (so it *is* registered — the mint
registry is per-module, not per-owner), carrying the exact canonical policy
content and the correct sealed digest, with an intact boundary, paired with a
hand-built capability that approves every signature. Everything is satisfied
except the signature, so only the owner-minted-capability requirement can
refuse it.

This is the same failure mode as F33's derived counter and F19's duplicate
mutation: a number that could not have come out differently.

## Full result

```
MUT-SEAL-01A     KILLED by V101-B22
MUT-SEAL-01B     KILLED by V10-RT-17,V101-B10,V101-B17,V101-B18
MUT-SEAL-02      KILLED by V101-B23
MUT-SEAL-05      KILLED by V101-B04
MUT-CAP-01       KILLED by V101-B28
MUT-CAP-02       KILLED by V101-B24
MUT-CAP-03       KILLED by V101-B25
MUT-SNAP-01      KILLED by V101-B08
MUT-SNAP-03      KILLED by V10-SNAP-04
MUT-SNAP-04      KILLED by V10-SNAP-01,V101-B17
MUT-REF-01       KILLED by V10-EPOCH-03,V10-KC-01,V10-RT-04,V10-RT-06
MUT-REF-02       KILLED by V101-B11
MUT-TXN-01       KILLED by V101-B12
MUT-TXN-02       KILLED by V101-B12
MUT-TXN-03       KILLED by V10-RT-16,V10-TXN-04,V10-TXN-06,V10-TXN-07
MUT-TXN-04       KILLED by V10-POL-04,V10-RT-16,V10-TXN-02,V10-TXN-03
MUT-TXN-05       KILLED by V10-RT-06,V10-TXN-02,V10-TXN-03,V10-TXN-04
MUT-TXN-06       KILLED by V10-RT-10
MUT-TOTAL-01     KILLED by V101-B10
MUT-TOTAL-02     KILLED by V101-B10
MUT-PARSE-03     KILLED (suite aborted)
MUT-PARSE-02     KILLED by V10-RT-19
MUT-WIT-01       KILLED by V10-WIT-01
MUT-WIT-02       KILLED by V10-WIT-01
MUT-WIT-03       KILLED by V10-WIT-01
MUT-WIT-04       KILLED by V10-WIT-01,V101-B16
MUT-WIT-05       KILLED by V10-WIT-02
MUT-DEC-01       KILLED by V10-EPOCH-04,V10-TXN-01
MUT-DEC-02       KILLED by V10-EPOCH-01,V10-EPOCH-02,V10-RT-13
MUT-EVT-01       KILLED by V10-RT-05
MUT-EVT-02       KILLED by V10-RT-06
MUT-ANC-01       KILLED by V10-RT-07
MUT-IMM-01       KILLED by V101-B26
MUT-IMM-02       KILLED by V101-B13
MUT-IMM-03       KILLED by V101-B27
```

## What this establishes, and what it does not

It establishes that each listed defence is load-bearing: deleting it turns at
least one case red, and the cases that do the killing were built to isolate
one check at a time.

It does **not** establish that the defences are sufficient, that the threat
model is complete, or that any of this is Independent QA.
