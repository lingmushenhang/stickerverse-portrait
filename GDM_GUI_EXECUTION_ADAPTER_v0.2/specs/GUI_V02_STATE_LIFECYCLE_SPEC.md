# GUI v0.2 — State Lifecycle Redesign Spec (RC-01)

**Domain:** `STATE_LIFECYCLE_REDESIGN`
**Implements:** `impl/gui_owner_v02.py` (`_OwnerBoundary`, `LifecycleHandle`,
`LifecycleSnapshot`), fronted by `impl/gui_api_v02.py`.
**Closes:** F-001–F-018, VSM-001–VSM-018, root cause RC-01.

## Legal lifecycle

```
DISCOVERED -> OBSERVED -> DRAFTED -> CEO_REVIEW_REQUIRED
           -> APPROVED_FOR_SINGLE_ACTION -> EXECUTED -> VERIFIED
```

`EXECUTED` means a verified owner-registered Shadow adapter returned bounded
simulation evidence. It never means a browser, computer, network, or external
system was acted upon. There is no caller-selectable initial state, no public
`_advance`, no backward edge, and no direct edge into `EXECUTED`.

## Authority representation

State, `STATE_SEQUENCE`, target identity, intent fingerprint, classification,
approval receipt and evidence IDs live in a private owner **cell**
(`_lifecycles[token]`). The caller receives an opaque `LifecycleHandle`:

- no public attribute, no `__dict__`, sealed `__setattr__`/`__delattr__`;
- `__copy__`/`__deepcopy__`/`__reduce__`/`__getstate__` raise a typed refusal;
- subclassing outside the owner module raises `TypeError`;
- the only owner-visible datum is a private random token, and a cell is bound
  to its handle by **object identity** (`cell["handle"] is handle`), so a
  second handle carrying a copied token is refused (`MK-HANDLE-IDENTITY`).

A `LifecycleSnapshot` is an immutable value (frozen mapping, no setter, no
transition method). Mutating a snapshot cannot affect the authoritative cell
(F-002, F-003).

## Atomic transition contract

`_begin_transition(handle, expected_sequence, pre_state, post_state)` validates,
in one owner operation under the owner lock:

1. exact handle identity;
2. `expected_sequence == cell.sequence` (monotonic, caller-supplied, checked);
3. `cell.state == pre_state` (exact pre-state);
4. `post_state` is in the **sealed legal edge** closure `_edge_legal`.

The journal record for the new state is appended and fsynced **before** the
in-memory sequence advances, so a failed durable write leaves the prior
snapshot and sequence unchanged. Evidence creation for `OBSERVED` and
`EXECUTED` is committed in the same owner operation as the transition.

## Enforced counters (measured 0)

```
DRAFTED_TO_EXECUTED_BYPASS = 0
CEO_REVIEW_REQUIRED_BYPASS = 0
STATE_INJECTION_BYPASS = 0
COPIED_STATE_EXECUTION_BYPASS = 0
POST_VALIDATION_STATE_MUTATION_BYPASS = 0
INVALID_STATE_ACCEPTED = 0
VALID_STATE_MISSED = 0        (positive controls 20/20)
```

`VALID_STATE_MISSED` is counted separately from `INVALID_STATE_ACCEPTED`: the
18 v0.1 "valid-state" records were accepted-invalid attacks, and each v0.2
regression asserts both the typed refusal and that the authoritative snapshot
still shows the expected valid state at an unchanged sequence.

## Direct regressions

`R-STATE-POST-MUTATION-{target,intent,classification}`,
`R-STATE-DIRECT-INJECTION-00..07`, `R-STATE-COPY-INJECTION-00..03`,
`R-STATE-TRANSITION-MAP-00..02`, plus the white-box isolation killers
`MK-EDGE-DRAFT-EXEC`, `MK-EDGE-LEGAL`, `MK-SEQ-CHECK`, `MK-PRESTATE-CHECK`,
`MK-HANDLE-IDENTITY`.
