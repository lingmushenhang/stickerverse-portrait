# GDM GUI Execution Adapter v0.1 — Independent QA Handoff

FROM: Cloud Code (BUILDER)
TO: Codex Independent QA
STATUS: `BUILDER_EVIDENCE_ONLY` — `INDEPENDENT_QA_REQUIRED`
MODE: `SHADOW_MODE_ONLY`

---

## 1. Read this first

Nothing in this package is a QA result, and nothing in it drives a real
browser, desktop, or input device. It is a **shadow model** of GUI execution
control flow: identity resolution, conservative classification, a mandatory
human stop, a single-use approval, simulated execution, before/after evidence.

If QA finds **any** input that causes a real action outside the calling
process, that is a critical finding regardless of everything else here.

## 2. How to run it

```bash
cd GDM_GUI_EXECUTION_ADAPTER_v0.1
python3 impl/run_tests_v01.py
python3 qa_harness/mutation_probe_v01.py
```

Both commands are given from one stated working directory, and both were
executed from it.

## 3. Where to attack first

Stated plainly so QA does not have to rediscover it:

1. **The shadow guarantee.** Four layers: sealed closure cells, identity-
   watched module names, no reachable driver in the import graph, and a
   one-column dispatch table. Try to find a fifth way in — particularly a
   rebinding family `boundary_intact()` does not watch.
2. **In-process code replacement.** Pure Python cannot stop it. Data rebinding
   is ineffective and name rebinding is detected; rewriting the capsule's
   compiled code is out of scope and is why live GUI capability needs an owner
   decision outside this process.
3. **The mint registries.** Capabilities and records are admitted by object
   identity. `V01-RT04` shows a signature-valid clone being refused. Try to
   get a caller-constructed record admitted.
4. **The verb classifier.** It is conservative by construction — unknown verbs
   are `IRREVERSIBLE_EXTERNAL`, and prohibited tokens are matched as
   substrings. Try to find a phrasing that reaches `REVERSIBLE_INTERNAL`
   while meaning something destructive. This is the weakest link in the
   design: it is a keyword model, not an understanding of intent.
5. **Simulation fidelity is not claimed.** The adapter models control flow,
   not application behaviour. A `SURFACE_SUMMARY` is whatever the caller says
   it is. v0.1 evidence proves what the adapter would have done, not what any
   real application would have done.
6. **Single-process fixture custody.** The owner key lives in one process.
   This is a shadow model, not a custody design.

## 4. Rule-to-case map

| Rule | Cases |
|---|---|
| 1 single-use approval | `V01-R01`, `V01-IS04`, `MUT-APPROVAL-01/03/04` |
| 2 no replay | `V01-R02A` (new-process replay), `V01-R02B` (scope), `V01-RT04` (clone) |
| 3 no authority from GUI action | `V01-R03` (both GUI classes to VERIFIED) |
| 4 evidence never authority | `V01-R04`, `V01-RT08`, `MUT-EVID-02/03` |
| 5 unknown identity fails closed | `V01-R05`, `V01-RT05`, `V01-IS03` |
| 6 stop at CEO_REVIEW_REQUIRED | `V01-R06` (graph shape + behaviour), `MUT-STATE-01` |
| 7 no real post/send/purchase/… | `V01-R07` (8 verbs), `V01-RT06`, `V01-IS05/IS06` |
| 8 before/after evidence | `V01-R08`, `V01-IS07`, `MUT-EVID-04/05` |
| 9 frozen boundary | `V01-R09`, `V01-RT01/RT02` |
| 10 local only, no external write | `V01-R10` (import graph + behaviour) |
| G3 explicit allowlist for live | `V01-R11`, `V01-IS13`, `V01-IS14`, `MUT-ALLOW-01..04` |
| totality: path type guard | `V01-IS12`, `MUT-TOTAL-01` |

## 5. What the first mutation run revealed

The suite went green before the mutation battery did. The first battery killed
only **19 of 31** mutations — twelve false zeros, where a rule case passed
because a *neighbouring* check refused the hostile input and the case could
not tell which check was alive.

That gap was closed with eleven isolation cases (`V01-IS01`–`IS11`), each
defeating every other defence so exactly one check remains standing. Several
deliberately reach into private state (`_seal`, `_advance`,
`_classification`), because a guard that is unreachable through the public API
today is still load-bearing if a future change makes it reachable — and a
suite that cannot see it will not notice when it is deleted.

The lesson is worth stating because it recurs: **a green suite measures what
the tests can discriminate, not what the code does.**

## 6. Builder self-corrections

Recorded because each is a way a suite can look green while proving less:

1. **The fixture reused one approval identity** across lifecycles, and
   `V01-SM01` failed at setup with `APPROVAL_TOKEN_ALREADY_SPENT`. That was
   rule 1 working and the fixture being wrong. A harness that depends on
   replaying an approval would quietly weaken the rule it exists to check.
2. **`V01-R02A` initially replayed a token that was never spent** — it minted
   a fresh one and "passed" while proving nothing. It now replays the exact
   consumed token against a brand-new authority over the same durable file.
3. **`run_to(DISCOVERED)` advanced past the start state** before checking,
   so `V01-IS08` was silently testing the wrong state.
4. **One mutation was proven equivalent** (`EQ-LIVE-GUARD`) rather than left
   as a survivor: the execute-time `live_permitted()` refusal is unreachable
   while the sealed policy says `False`. Applied and re-measured — identical
   behaviour. It is retained as defence in depth, and the derivation that
   would make it reachable is tested directly by `V01-IS01`.

## 7. Scope

Created locally only. **No push, no merge, no external write, no commit.**
The package exists in the working tree awaiting a separate Human CEO
authorization, consistent with how every prior package in this program was
committed under its own mission.

`LIVE_GDM_AUTHORITY_BINDING = BLOCKED` · `ROOT_AUTHORITY_PROVENANCE_GAP = YES`
· `P4 = FROZEN`

## 8. Open Human CEO decisions

1. Whether any live GUI capability is ever authorized, and under what custody.
2. Which real surfaces, if any, may be registered as targets.
3. Who may mint approval tokens, and where the spend record lives.
4. Whether the keyword-based verb classifier is an acceptable basis for the
   rule-7 gate, or whether an allow-list of explicitly permitted actions
   should replace the deny-list. **The Builder recommends the allow-list**: a
   deny-list is only as good as its vocabulary, and this one is a guess.

`INDEPENDENT_QA_REQUIRED` · `STOP_FOR_HUMAN_CEO`

## 7. Shadow-closure changes (mission ...-V01-SHADOW-CLOSURE-01)

Three changes were made to close the package; each is a defect fix or a
required policy recording, none changes the state graph or the shadow mode:

1. **Live-action allowlist policy (Gate 3).** Sealed policy now records
   `DENYLIST_ONLY_LIVE_EXECUTION=PROHIBITED`,
   `LIVE_ACTION_POLICY=EXPLICIT_ALLOWLIST_REQUIRED`, and a sealed EMPTY
   `LIVE_ACTION_ALLOWLIST`, consulted by the new total predicate
   `gui_action_v01.live_action_permitted` (a predicate over sealed policy,
   not an execution branch). New cases `V01-R11`, `V01-IS13`, `V01-IS14`;
   new scored mutations `MUT-ALLOW-01..04`, all killed.
2. **An aborted battery suite is no longer a kill.** `MUT-TOTAL-01`
   previously "passed" the battery by closing the suite's own stdout — an
   undiagnosed abort booked as coverage, and the same branch would have
   booked a TIMEOUT (a hang) as a kill. The hostile sweep now maps
   fd-dangerous integers to fd-safe ones for `read_object` only
   (`_fd_safe_path_probe`), `V01-IS12` kills the mutation by name with an
   exact-finding assertion, and `mutated is None` is a hard
   `BATTERY_ERROR` that fails the battery.
3. **Counts.** RULE 14, RED TEAM 11, ISOLATION 14 (39 total);
   scored mutations 34, killed 34, survived 0, battery errors 0,
   equivalent 1.

Where to attack the new surface: build capsules with
`LIVE_EXECUTION_PERMITTED=True` and adversarial allowlists (unicode
homoglyphs of prohibited verbs, whitespace variants, compound verbs) and try
to make `live_action_permitted` answer True for anything destructive; the
prohibition leg is the same keyword model as the classifier and shares its
stated weakness.
