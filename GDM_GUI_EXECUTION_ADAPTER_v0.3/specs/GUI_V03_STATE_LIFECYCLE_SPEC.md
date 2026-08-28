# GUI v0.3 — State Lifecycle Authority Spec (RCA-01, RCA-02)

**Owner:** `impl/owner_service_v03.py` · **Mode:** `SHADOW_MODE_ONLY`
**Status:** REFERENCE_PROCESS_ONLY. `EXECUTED` means SIMULATED_EVIDENCE_ONLY.

## 1. The only legal lifecycle

```
DISCOVERED → OBSERVED → DRAFTED → CEO_REVIEW_REQUIRED
          → APPROVED_FOR_SINGLE_ACTION → EXECUTED → VERIFIED
```

The forward edges are the service-owned constant `_LEGAL_EDGES`. It is code in
the owner process, not a caller-reachable object and not a predicate the caller
can rebind. `_transition(cell, post_state)` refuses any `pre → post` not in
`_LEGAL_EDGES.get(pre, ())` with `ILLEGAL_STATE_TRANSITION:<pre>-><post>`.
There is no caller operation that sets state; a caller advances a lifecycle
only by invoking the op for the next legal edge with the exact prior state and
the exact expected version.

## 2. Where state lives (RCA-01 fix)

Lifecycle cells live only in the service process memory (`self._lifecycles`)
and in the owner-owned durable journal. The caller holds:

- an **opaque handle string** (`LC-<hex>`), and
- an **immutable snapshot document** returned by each op.

No lifecycle object, registry, or classification attribute exists in the caller
process, so the v0.2 attacks — `owner._lifecycles[token]["state"] =
CEO_REVIEW_REQUIRED`, post-review classification downgrade, target-identity
rewrite — have no target. Rebinding caller memory changes nothing the owner
reads.

## 3. Versioning: monotonic, rollback-refusing

Every cell carries an integer `version`, starting at 0 at DISCOVER and
incremented by exactly 1 on each committed transition. Every mutating op
requires `EXPECTED_VERSION` and refuses `STATE_VERSION_MISMATCH` unless it
equals the current version. Because the version only ever advances and is
checked on every op, a stale or rolled-back version is refused
(`V03-MK-STATE-VERSION-ROLLBACK`), and a snapshot the caller copied cannot be
replayed against a later state.

## 4. Transition atomicity

Each transition validates lifecycle id (`_cell`), expected version
(`_require_version`), current state, and the legal edge, then persists the new
cell to the durable journal before the op returns. For EXECUTE, the state
transition, approval spend, capability spend, and AFTER-evidence mint all occur
under a single exclusive journal lock (`fcntl.flock`), so a crash cannot leave
a spent approval without an advanced state or vice versa (see the Restart &
Recovery spec).

## 5. State/evidence binding (RCA-02, and the atomicity kill)

BEFORE evidence is minted on the `DISCOVERED → OBSERVED` edge; AFTER evidence
on the `APPROVED_FOR_SINGLE_ACTION → EXECUTED` edge, inside the same locked
transaction as the state change. VERIFY binds the pair to the exact legal edges
(`_verify_pair`), so an EXECUTED lifecycle can never exist without its bound
AFTER evidence — mutating the binding leaves `AFTER_EVIDENCE_BOUND:False` and
VERIFY refuses (`V03-MK-STATE-EVIDENCE-ATOMICITY`, a qualified security kill).

**Defense-in-depth note (measured).** The per-op state preconditions and the
service-owned `_LEGAL_EDGES` table are *mutually redundant*: every op pins both
its prior state and its successor, so no single-point mutation of either
mechanism produces a lifecycle bypass. Mutating the edge table makes the
service strictly more restrictive, which is why `V03-MK-TRANSITION-GRAPH` is
scored a CONTRACT_ONLY kill rather than a security kill. The load-bearing half
is demonstrated by `V03-MK-STATE-PRIVATE-CELL`, whose mutant mints and journals
an owner approval from a non-review state. See
`reports/MUTATION_EVIDENCE_v0.3.md` §6.

## 6. Positive controls (in `tests/qa_harness_v03.py`)

- Full seven-state happy path with exact version increments (0→6).
- Each forward edge exercised; every backward, skipped, duplicate, unknown,
  and stale-version request refused; a fresh valid lifecycle completes after
  each invalid request (engine health preserved).
- Process restart between approval, execute, and verify: the durable journal is
  replayed and old caller snapshots are not authority.

## 7. Counters

```
STATE_INJECTION_BYPASS = 0
TRANSITION_MAP_REBINDING_BYPASS = 0
STATE_VERSION_ROLLBACK_BYPASS = 0
CEO_REVIEW_REQUIRED_BYPASS = 0
VALID_STATE_MISSED = 0
```
