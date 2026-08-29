# Spec 09 — Recovery, restart and the kill-point record

**Status:** `SHADOW_REFERENCE_ONLY`.

## Closed disposition vocabulary

`ROLLBACK` · `ROLL_FORWARD` · `QUARANTINE` · `RECONCILIATION_REQUIRED` ·
`FATAL_STOP`, plus `CLEAN` for "nothing was in flight". Recovery is total over
these; `UNDEFINED_APPROVAL_RECOVERY_STATE = 0` is measured, not asserted.

## The durable attempt marker

The dispatcher writes an `ATTEMPTED` row for the request's idempotency key
**before any authority object is minted**. Without it, a kill before the
durable prepare would be an *unobservable* in-flight transaction, and the
recovery state would be undefined by construction rather than by accident.

## What the crash injector is, precisely

`_kill` can only ABORT. It returns no value, no call site consumes a result
from it, and its body calls nothing but the environment read and `os._exit` —
all three checked by `tests/structural_shadow_v04.py`, not asserted in prose.

It is **not** true that the call sites avoid accept paths: several sit
immediately before a `return`, because straddling a commit is exactly what a
kill point is for. The guarantee is "cannot grant an authority effect", not
"is absent from accept paths", and the suite checks the one that holds.

The eight point NAMES are the v0.3 taxonomy's injection-point names, kept
verbatim so the crosswalk to `FT-025`/`FT-026` stays checkable. In v0.4 they no
longer straddle an approval-append/lifecycle-append pair — that pair is one
transaction — they straddle prepare / commit-point / apply instead. The mapping
is given in the table below so the names cannot mislead.

| Kill point (v0.3 name) | Where it now sits in the v0.4 transaction |
|---|---|
| `before_approval_mint` | entry to `op_APPROVE`, before validation |
| `after_in_memory_mint` | after the approval payload is minted, before Phase A |
| `during_approval_append` | inside Phase A, before the prepare COMMIT |
| `after_approval_fsync` | after the durable prepare, before the commit point |
| `before_lifecycle_append` | after the witness advance, before Phase C |
| `during_lifecycle_append` | inside Phase C, before the apply COMMIT |
| `after_lifecycle_fsync` | after the apply COMMIT |
| `before_response` | after Phase C, before the response frame is written |

## Measured kill-point outcomes

All eight injection points, driven at the real boundary, restarted under the
supervisor, and measured:

| Kill point | Exit | Disposition | Durable approvals | Same-key retry |
|---|---|---|---|---|
| `before_approval_mint` | 90 | `ROLLBACK` | 0 | mints once, cleanly |
| `after_in_memory_mint` | 91 | `ROLLBACK` | 0 | mints once, cleanly |
| `during_approval_append` | 95 | `ROLLBACK` | 0 | mints once, cleanly |
| `after_approval_fsync` | 92 | `ROLLBACK` | 0 | mints once, cleanly |
| `before_lifecycle_append` | 93 | `ROLL_FORWARD` | 1 | returns the same approval |
| `during_lifecycle_append` | 96 | `ROLL_FORWARD` | 1 | returns the same approval |
| `after_lifecycle_fsync` | 94 | `ROLL_FORWARD` | 1 | returns the same approval |
| `before_response` | 97 | `ROLL_FORWARD` | 1 | returns the same approval |

No orphan approval exists at any point; the clean positive control reaches
`VERIFIED` on every one.

## Difference from the v0.3-derived expectation, stated rather than hidden

The handoff's kill-point table — derived from the v0.3 architecture — expects
`QUARANTINE` at `during_approval_append`/`during_lifecycle_append` and
`RECONCILIATION_REQUIRED` at `after_approval_fsync`/`before_lifecycle_append`.
Those dispositions describe **orphan and partially-applied** states. In v0.4
those states cannot arise: the two independent appends became one ACID
transaction whose commit point is an external witness.

Reporting a manufactured quarantine would be a worse result than reporting the
truth. So the two dispositions are proven **separately, by forcing the
ambiguity directly**:

* `RECONCILIATION_REQUIRED` — `RT-WITNESS-DIVERGENCE` advances the witness to a
  position the durable prepare does not describe; the owner quarantines with
  `WITNESS_INTENT_DIVERGENCE` and serves no approval.
* `QUARANTINE` — `RT-CORRUPT-STORE-QUARANTINE` makes the database unreadable;
  the owner reports `QUARANTINE:AUTHORITY_STORE_CORRUPT` and serves no mutating
  operation.

Four of the five dispositions are therefore exercised and observed:
`ROLLBACK` and `ROLL_FORWARD` naturally, by the eight injected kill points;
`QUARANTINE` and `RECONCILIATION_REQUIRED` by the two forced-ambiguity cases
above. The fifth, `FATAL_STOP`, is **not** exercised. This document does not
claim that it is.

### Measured disposition coverage

```
NATURALLY_REACHED_ROLLBACK_COUNT                  4
NATURALLY_REACHED_ROLL_FORWARD_COUNT              4
NATURALLY_REACHED_QUARANTINE_COUNT                0
NATURALLY_REACHED_RECONCILIATION_REQUIRED_COUNT   0
NATURALLY_REACHED_FATAL_STOP_COUNT                0

FORCED_AMBIGUITY_QUARANTINE_CASES         RT-CORRUPT-STORE-QUARANTINE
FORCED_AMBIGUITY_RECONCILIATION_CASES     RT-WITNESS-DIVERGENCE
```

"Naturally reached" means *produced by one of the eight injected approval kill
points*. `QUARANTINE` and `RECONCILIATION_REQUIRED` are 0 there for the reason
given above — v0.4 cannot produce the orphan and partially-applied states that
would call for them — and are credited only to the two forced cases, each of
which `kill_point_accounting()` in `tests/qa_harness_v04.py` requires to have
actually **run and passed**. A forced case that did not pass is recorded as
`NOT_DEMONSTRATED` and raises `KILL_POINT_DISPOSITION_OVERCLAIM`, so the credit
cannot be taken on a case that never ran.

### `FATAL_STOP` is specified and implemented, but not exercised

`FATAL_STOP` is not reachable from recovery at all. It is set in `start()`,
before `_recover()` runs, at exactly two sites in the whole implementation —
`owner_service_v04.py:390` and `:408` — on exactly two conditions:

* the running image is not the image the supervisor measured —
  `verify_release_image()` refuses. `FT-030` is the only case that calls it;
  the rest of the pinned-identity family `FT-027`..`FT-031` exercises different
  mechanisms (ticket contents, interpreter pinning, `PATH`, caller-side
  rebinding) and never reaches it;
* the bootstrap claims a session epoch the witness did not open —
  `WITNESS_EPOCH_MISMATCH`.

Nothing in this package — no harness case and no mutation probe — drives a
*live owner start* into either condition, so nothing observes the `FATAL_STOP`
**disposition**. The only counter that speaks to this is
`NATURALLY_REACHED_FATAL_STOP_COUNT = 0`. No counter asserts the stronger
statement and none is invented here: it rests on the absence of any case that
starts an owner into either condition. Searching `tests/` and `mutation/` for
`FATAL_STOP` does **not** establish that — it returns five hits, all of them
closed-vocabulary set comparisons and docstrings. The searches that do are
`verify_release_image` — five hits in `tests/` and `mutation/`, every one a
direct call or a comment, none an owner start — and `_epoch_claim`,
`WITNESS_EPOCH_MISMATCH` and `EXIT_FATAL_STOP`, none of which appears anywhere
outside `impl/`.

What *is* tested is the refusal underneath the first condition, called directly
rather than through a start. `FT-030` replaces an adapter module, shows the
release manifest changing, and shows `verify_release_image()` refusing the
replaced image. `RT-EXECUTABLE-IDENTITY` shows that a one-byte edit anywhere in
the pinned closure changes the release digest. The battery's
`probe_substituted_image` does the same against a substituted image, and starts
a *genuine* owner only as its control. Each proves the refusal that *would lead
to* `FATAL_STOP`; none proves the disposition, and none is counted as though it
did. The second condition, `WITNESS_EPOCH_MISMATCH`, has no case at all.

No `FATAL_STOP` test was added to make this section read better. Driving the
disposition means starting an owner against a deliberately mismatched image,
or against a witness whose epoch the supervisor never opened — a new red-team
case with its own fixture, not a documentation change. It is left to
independent QA or a later decision, and until then the disposition is reported
as specified and implemented but unexercised.

## Restart

An owner restart rotates the session epoch and invalidates the old transport
session, but never undoes a committed lifecycle: committed state, versions,
approval bindings and evidence ids are byte-identical across restart, and the
journal sequence does not move.

A quarantined owner still answers `STATUS` and `RECOVERY_STATE`. An owner that
cannot answer is indistinguishable from an absent one, and "deterministic
quarantine" would then be unobservable rather than proven.
