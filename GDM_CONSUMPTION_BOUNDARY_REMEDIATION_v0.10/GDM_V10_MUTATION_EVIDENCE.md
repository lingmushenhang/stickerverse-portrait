# GDM v0.10 Mutation Evidence

`MUTATIONS_APPLIED: 23` · `MUTATIONS_KILLED: 23` · `MUTATIONS_SURVIVED: 0`
`EQUIVALENT_MUTANTS: 1 (documented)` · `FALSE_ZERO_RISK: NO`

## Why this exists

In v0.9, case `V09AC-B01` passed for the wrong reason: the hostile input was
rejected by a neighbouring check, so the check the case named could have been
deleted without turning the suite red. A counter reading `0` meant "nothing
observed", not "the defence works". Mutation testing is how that class of
false zero is found, and it is applied to every v0.10 defence.

## Method

`qa_harness/mutation_probe_v10.py` copies `impl/` to a scratch tree, applies
ONE targeted source mutation that removes ONE defence, and re-runs the full
v0.10 suite (28 failure-regression + 19 red-team cases). A mutation is
KILLED if at least one case that passed at baseline now fails. A SURVIVING
mutation means no case is actually testing that defence.

The package itself is never mutated: all edits are applied to a temp copy.

## Result of the first pass

The first run killed 13 of 22 mutations. NINE survived — nine false zeros.
The cause was defence in depth: hostile input was refused by a neighbouring
check, so the case could not discriminate. Example: tampering with a
persisted event was caught by the external witness head binding, so the
per-event digest check could be deleted with the suite still green.

The remedy was the Builder red-team suite (`v10_red_team_cases.py`), whose
cases are built for ISOLATION: each one defeats every other defence —
re-signing the checkpoint, the anchor AND the owner witness head to match
the tampered bundle — so exactly one check remains standing.

After adding those cases, and one further case (`V10-RT-19`) for the parser's
catch-all guard, all 23 mutations are killed.

## Equivalent mutant

One mutation is provably EQUIVALENT and is recorded rather than counted:

`parser_inner_json_handler_raises` — the inner `json.loads` handler in
`parse_bytes` sits inside that function's outer `except Exception` guard.
Replacing its typed return with `raise` re-routes the error to the outer
guard, which still returns a typed finding. Verified across 411 hostile
inputs (malformed JSON, non-UTF8, duplicate keys, non-finite numbers,
300-deep nesting, and 400 random byte strings): **0 exceptions escaped**.
The mutation changes which typed finding is produced for an exotic failure,
not whether the boundary is total.

Because totality is carried by the OUTER guard, that guard is mutated
directly instead (`parser_outer_guard_removed`), and it is killed by
`V10-RT-19`, which injects an unforeseen internal failure — the situation a
catch-all exists for, and the only way to show it is load-bearing rather
than decorative.

## Mutation-to-case map

| Mutation | Defence removed | Killed by |
|---|---|---|
| `custody_blocker_removed` | acceptance stays blocked while custody unratified | `V10-KC-01/02/04`, `V10-EPOCH-03` |
| `verifier_exact_type_relaxed` | hostile verifier subclass refused | `V10-RT-01` |
| `policy_digest_self_declared` | declared policy digest bound to the constant | `V10-RT-18` |
| `policy_digest_unbound` | substituted policy cannot self-authenticate | `V10-RT-18` |
| `policy_content_uncompared` | signed-but-substituted policy refused | `V10-RT-03` |
| `snapshot_registry_open` | caller-created snapshot non-authoritative | `V10-RT-04` |
| `snapshot_commitment_unchecked` | metadata-only alteration detected | `V10-SNAP-04` |
| `snapshot_not_frozen` | caller-owned object mutation cannot reach it | `V10-SNAP-01` |
| `witness_head_unbound` | rollback / fork rejected | `V10-WIT-01` |
| `witness_scope_unbound` | cross-epoch witness rejected | `V10-WIT-01` |
| `witness_prev_head_unbound` | mutated predecessor link rejected | `V10-WIT-01` |
| `witness_signature_unchecked` | forged witness fails signature | `V10-WIT-01` |
| `witness_reservation_is_head` | a reservation is not a head | `V10-WIT-02` |
| `decision_epoch_unbound` | cross-epoch decision replay rejected | `V10-EPOCH-04`, `V10-TXN-01` |
| `decision_spend_ignored` | consumed decision reuse rejected | `V10-EPOCH-01/02`, `V10-RT-13` |
| `append_failure_not_rolled_back` | failed append leaves nothing consumable | `V10-POL-04`, `V10-RT-16`, `V10-TXN-02/03` |
| `memory_published_early` | memory tracks the committed bundle | `V10-RT-06`, `V10-TXN-02/03/04` |
| `event_digest_unchecked` | persisted event-byte mutation detected | `V10-RT-05` |
| `chain_unchecked` | broken event chain detected | `V10-RT-06` |
| `anchor_signature_unchecked` | unsigned checkpoint refused | `V10-RT-07` |
| `witness_commit_before_readback` | commit not decided before exact readback | `V10-RT-16`, `V10-TXN-04/06/07` |
| `parser_outer_guard_removed` | malformed input never escapes as an exception | `V10-RT-19` |
| `recovery_always_rolls_forward` | recovery follows the witness decision | `V10-RT-10` |

## What this does and does not establish

It establishes that each listed defence is load-bearing: deleting it turns
the suite red. It does NOT establish that the defences are sufficient, that
the threat model is complete, or that any of this is Independent QA. Those
remain QA-owned measurements under handoff section 5.
