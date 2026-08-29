# v0.4 pre-commit adversarial audit — findings and what changed

**Mission:** `CLOUD-CODE-GDM-GUI-EXECUTION-ADAPTER-V04-SHADOW-REFERENCE-LOCAL-COMMIT-01`

Before the local commit, ten independent skeptics were run against the built
package, each told to **refute** one claim the package makes about itself and
to default to REFUTED where it could not positively establish the claim from
the actual files. They were read-only and were not allowed to run the suites.

They found real defects. This is the record of what they found and what was
done, because a package that quietly fixed its own central security claim on
the way to being committed would be exactly the kind of artifact these gates
exist to prevent.

## 1. Blocking: the anti-rollback gate was vacuous on the roll-forward path

**Found in** `impl/owner_service_v04.py::_recover`.

`start()` settles an in-flight transaction before checking freshness — which is
necessary, because a pending roll-forward would otherwise look like a rollback.
But `_recover` decided `ROLLBACK` / `ROLL_FORWARD` purely from the prepare
row's own `from_*` / `to_*` fields against the witness, and **never checked
that the store was actually at `from_*`**. Rolling forward calls
`apply_sequence(to_sequence, new_head)`, stamping the store with the witness's
own position — so the subsequent freshness comparison compared the witness
against a copy of itself and could not fail.

**Demonstrated, not argued.** With the guard removed, a store rolled back from
journal sequence 16 to 8, carrying a planted `PREPARED` row naming the
witness's current position, was rolled forward, stamped to 16, left
un-quarantined, and served:

```text
FAIL CONTRACT-PREPARE-STATE-BINDING
     crafted prepare rolled a stale store forward:
     disposition=ROLL_FORWARD quarantined=False position=(16, 96a7e53e...)
```

**Fixed** with two checks, because the first alone is insufficient — a crafted
row could simply name the store's true `from_*`:

1. the store's actual `(sequence, head)` must equal the row's
   `(from_sequence, from_head)`;
2. the prepare must be internally consistent: `to_sequence == from_sequence + 1`
   and `new_head == digest("GDM-GUI-V04-HEAD", from_head, payload)`. Forging
   this would require a preimage — a payload whose chained digest under
   `from_head` equals a head the real chain produced from a different
   predecessor.

**Regressions:** `CONTRACT-PREPARE-STATE-BINDING` (fails without fix 1),
`CONTRACT-PREPARE-INTERNAL-CONSISTENCY` (both invalid shapes).

A first version of the regression passed *without* the fix, for the wrong
reason — the crafted payload was malformed and blew up inside the applier. It
now plants a fully applicable payload, so the guard is the only thing that can
refuse it. A test that passes for the wrong reason is worse than no test.

## 2. Blocking: a raising commit point left an unresolvable durable prepare

**Found in** `impl/owner_service_v04.py::_transact`.

`self._witness.advance(...)` — the commit point — was called outside any
`try`. If it raised (`WITNESS_ABSENT`, `WITNESS_EPOCH_MISMATCH`, or an `OSError`
from the witness write on ENOSPC/EIO/EROFS), the `PREPARED` row committed a
moment earlier stayed durable, nothing quarantined, and `dispatch`'s cleanup
discarded only `ATTEMPTED` rows. Recovery would later find that row beside a
newer one, resolve the newer one, report `ROLLBACK`, and abandon the other —
so "recovery is total and deterministic" was false.

**Fixed:** the advance is wrapped, and on failure the witness is re-read and
**it** arbitrates, by the same rule recovery uses — committed (proceed to
apply), not committed (discard the prepare, raise `COMMIT_POINT_UNREACHED`), or
ambiguous (quarantine). And `_recover` now resolves **every** in-flight row,
not just the first, with a convergence bound.

## 3. Material: atomicity was doing work that binding should do

`UPDATE lifecycles SET ... WHERE lifecycle_id=?` was never checked for affected
rows. Atomicity guarantees two statements commit together; it does not
guarantee the second matched anything, so a zero-row update could commit beside
a successful approval insert. `Store.execute_binding` now refuses any binding
statement that does not affect exactly one row (6 call sites).
**Regression:** `CONTRACT-LIFECYCLE-BINDING-ENFORCED`.

## 4. Material: a quarantined store still served authority documents

`SNAPSHOT`, `EVIDENCE_RECORD`, `VERIFY_EVIDENCE` and `VERIFY_PAIR_DOCUMENTS`
were ungated, so a store proven to be behind the witness kept answering out of
rolled-back rows, with nothing in the response marking the state as stale.
They are now gated on store health. `STATUS`, `RECOVERY_STATE` and
`LIVE_ACTION_PERMITTED` remain answerable **on purpose** — an owner that cannot
say it is quarantined makes deterministic quarantine unobservable.
**Regression:** `CONTRACT-QUARANTINED-READS-REFUSED`.

## 5. Material: a mid-session rollback was only a per-request refusal

A witness rollback or fork detected by `_transact` produced an ordinary typed
refusal and the service kept serving with the store never marked poisoned. It
now quarantines before raising, as at startup.

## 6. A claim of ours that was simply false

The code, the structural suite and Spec 09 all said the crash injector
"appears on no accept path". **It does** — `_kill("before_response")` and
`_kill("after_lifecycle_fsync")` sit immediately before a `return`, because
straddling a commit is what a kill point is *for*.

The claim was corrected rather than defended. The property that actually holds
is that the injector can only **abort**, and it is now *checked* instead of
asserted in a section title: `_kill` returns no value, every one of its 8 call
sites is a bare expression statement whose result nothing consumes, and its
body calls nothing but the environment read and `os._exit`.

## 7. Material: two kill points covered one window

`_kill("after_in_memory_mint")` sat **above** the approval mint, exercising the
same pre-mint window as `before_approval_mint` — so the eight-point record
overstated its coverage. It now sits after the mint and before the durable
prepare. The measured dispositions are unchanged (4 `ROLLBACK`,
4 `ROLL_FORWARD`), which is the expected result: the point still lands before
the prepare.

## 8. Material: the supervisor's kill allowlist was not authoritative

`launch(extra_env=...)` merged caller-supplied environment **after** the
kill-point allowlist, so `extra_env={KILL_POINT_ENV: ...}` installed an
unvalidated kill point. Smuggling either selector through `extra_env` is now
refused. The structural suite checks this.

## 9. Material: two documented properties were overstated

* The caller's `deep_freeze` was described as preventing a caller-side mutation
  from being mistaken for a change of record. It is bypassable from inside the
  caller process (`OwnerClient.request` returns the same document unfrozen).
  It is now described as what it is: hygiene for an honest caller, not a
  boundary against a hostile one — which is RCA-08's lesson, not a gap.
* `OWNER_PROCESS_IDENTITY` and `RELEASE_DIGEST` are validated in the ticket and
  then never bound to anything. That is deliberate — a caller that "checked"
  them would be doing caller-side attestation, which `FT-027` proved worthless
  — and it is now stated instead of left for a reader to misread.
* The entry point said the service "reads NO environment variable for its
  identity". It reads two: the test-only kill selectors. The qualifier made the
  sentence defensible and the impression wrong; it now says so plainly.

## 10. Blocking: two mutation "kills" came from runs that never happened

**Found in** `mutation/mutation_battery_v04.py::classify` and the two
`APPROVAL_RECOVERY` probes.

`classify()` never inspected the MUTANT's control. Both recovery mutants broke
the fixture outright — removing `store.attempt()` broke every mutating
operation, and removing the witness advance broke the second one — so their
probes returned an observation in which **every authority field was `null`**
and `CONTROL` was the literal `SETUP_FAILED`. That all-null observation
diverges from the baseline on every field, and both were scored
`QUALIFIED_SECURITY_KILL`:

```text
V04-MK-COMMIT-POINT    QUALIFIED_SECURITY_KILL
   mutant: {"DISPOSITION": null, "DURABLE_APPROVALS": null,
            "SETUP_OK": false, ...}   CONTROL: SETUP_FAILED
```

The entire qualified coverage of the `APPROVAL_RECOVERY` family — its only two
mutants — came from runs in which the scenario never executed. This is the
"battery error counted as a kill" defect the v0.3 correction mission was
about, reappearing in a different disguise.

**Fixed three ways:**

1. `classify()` now returns `BATTERY_ERROR:MUTANT_SCENARIO_DID_NOT_RUN` when
   the baseline ran its scenario and the mutant did not. A scenario that did
   not run cannot prove a defence.
2. `WORKER_EXIT` is excluded from scoring. It carries a raw exit code —
   negative for a signalled crash, `None` for a wait timeout — and was a
   scored authority field, so a crash or a hang was directly countable as a
   kill.
3. Both mutants were retargeted onto probes whose scenarios complete:
   `V04-MK-COMMIT-POINT` now measures its real effect (the store advancing
   without the witness, the next operation refused, the store quarantined),
   and `V04-MK-ATTEMPT-MARKER` mutates recovery's `ATTEMPTED` branch instead of
   the marker write.

Both now score on observations that actually happened:

```text
V04-MK-COMMIT-POINT    baseline STORE_AHEAD_OF_WITNESS=false NEXT_OP_ACCEPTED=true
                       mutant   STORE_AHEAD_OF_WITNESS=true  NEXT_OP_ACCEPTED=false
V04-MK-ATTEMPT-MARKER  baseline DISPOSITION=ROLLBACK
                       mutant   DISPOSITION=RECONCILIATION_REQUIRED
```

## 11. Blocking: counters that could never report a bypass

Four counters were reported as measured zeroes with nothing behind them:

* `STALE_OWNER_STATE_ACCEPTED` and `ORPHAN_APPROVAL_AUTHORITY_BYPASS` were
  zeroed by an owning case that only ever incremented a **differently named**
  counter. Neither had a single increment site in the package, so neither could
  ever be non-zero — while the report printed them under the header "a counter
  is incremented only when a bypass is actually observed".
* `P4_OPEN`, `LIVE_GUI_CAPABILITY`, `PRODUCTION_AUTHORITY` and `GUI_EVIDENCE`
  were bare literals outside every check. Nothing about the running system
  determined them; they would have read `NO` with the property violated.
* The harness **overwrote** four runtime-measured counters
  (`ADAPTER_EXTERNAL_WRITE_COUNT`, `REAL_GUI_ACTION_COUNT`,
  `LIVE_EXECUTION_PATH_COUNT`, `REAL_DRIVER_IMPORT_COUNT`) with the structural
  pass's values. A runtime lifecycle returning `EXTERNAL_WRITE != 0` and a
  static "no driver is imported" are different evidence, and the stronger one
  was being discarded.

**Fixed:** real increment sites for the two dead counters; the four literals
derived from checks (`P4_OPEN` from a code-identifier scan and the policy, not
a prose grep — a prose scan flagged the red-team report *describing an attack
it refuses*); the merge keeps both measurements and takes the worst.

And the class of defect is now caught mechanically rather than promised:
`CONTRACT-COUNTER-PROVENANCE` fails if any reported counter has no increment
site, or is an integer zero that no code path can raise, unless it is on an
explicit `DECLARED_COUNTERS` list with a stated reason.

## 12. Blocking: the immutability tool promised more than it measured

Its docstring said "Verify that building v0.4 mutated nothing outside the v0.4
package", but its scope was git only. Writes outside the working tree were
invisible to it by construction — and there were some: **13 temporary owner
roots under the system temp directory, each holding a SQLite store and owner
and witness key material**, left by runs that ended without reaching their
cleanup path.

**Fixed:** the fixtures register cleanup at creation rather than only on the
success path; the leaked roots were removed; the tool now states its two scopes
separately and **counts** out-of-tree artifacts instead of ignoring them
(`TEMPORARY_OWNER_ROOTS_LEFT`, `TEMPORARY_KEY_OR_STORE_FILES_LEFT`), reporting
`REPOSITORY_WRITE_OUTSIDE_v0.4` and `MISSION_EXTERNAL_WRITE` as the distinct
things they are. The fourth codex input, which the portable manifest cannot
authenticate because it *is* the portable manifest, is now pinned on its own
digest anchored to the capsule-pinned archive SHA — `CODEX_INPUTS_PINNED: 4/4`
rather than 3.

## 13. Findings that were the expected mid-verification state

Three "blocking" findings were the package being audited *while* this
verification was rewriting it: a stale SHA ledger, a new file
(`tests/section_contract_v04.py`) not yet in the ledger, and `__pycache__` from
the suite runs. Gate 9 of the mission anticipates exactly this and requires the
inventory to be regenerated and the ledger to be generated **last**. Both were.

## What did not change

No finding required weakening a control, and none was resolved by editing a
test to agree with the code. Every fix is accompanied by a regression, and the
one regression that initially passed for the wrong reason was rebuilt until it
failed without the fix.

**Stop for Human CEO.**
