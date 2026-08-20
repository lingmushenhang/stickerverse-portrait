# GDM_V06_TRANSPORT_EVENT_AND_ACCOUNTING_SPEC

PREPARED_AT: 2026-08-20T09:52:09Z
IMPLEMENTS: Codex Gate 5 (explicit measured accounting) and RC-V06-09
IMPLEMENTATION: `impl/transport_events_v06.py` (`accounting()`, `reconciles()`)

---

## 1. Accounting is derived, never declared

Every counter is recomputed from event identities on each call. No summary
field, no boolean, and no observation of the final remote state contributes.
A stale total cannot survive a later append because no total is stored.

| Counter | Derivation |
|---|---|
| TOTAL_REMOTE_PUSH_ATTEMPT_COUNT | count of distinct PUSH_ATTEMPT event ids |
| SUCCESSFUL_REMOTE_PUSH_COUNT | count of distinct attempt ids referenced by a PUSH_SUCCESS **that names a real attempt** |
| FAILED_REMOTE_PUSH_ATTEMPT_COUNT | count of distinct attempt ids referenced by a PUSH_FAILURE that names a real attempt |
| REMOTE_BRANCH_CREATE_COUNT | count of REMOTE_BRANCH_CREATION events |
| EXTERNAL_WRITE_COUNT | successful pushes + branch events NOT linked to any success |

Two consequences worth stating explicitly:

- **No double counting.** Two PUSH_SUCCESS events naming the same attempt
  yield one successful push, because the derivation is over a set of attempt
  ids. The duplicate is separately reported as an outcome-count violation
  (ADV-LED-10).
- **No phantom counting.** A PUSH_SUCCESS naming an attempt that does not
  exist contributes zero, and is reported as unlinked (ADV-LED-07). Success
  cannot be manufactured without an attempt.

`reconciles()` asserts the arithmetic the ledger must satisfy:

    SUCCESSFUL_REMOTE_PUSH_COUNT + FAILED_REMOTE_PUSH_ATTEMPT_COUNT
      == TOTAL_REMOTE_PUSH_ATTEMPT_COUNT

## 2. Branch creation is a dimension, not a second write

A branch created **by** an authorized push is a dimension of that single push
operation, not a second external write. Only a branch created outside any
push (a separate API call) is its own external write. This is the same
normalization the write-accounting contract has used since v0.4, now derived
from events instead of asserted in a tuple.

## 3. The required historical representation

The Codex handoff requires that this aggregate be representable **without
contradiction**:

    TOTAL_REMOTE_PUSH_ATTEMPT_COUNT = 2
    SUCCESSFUL_REMOTE_PUSH_COUNT    = 1
    FAILED_REMOTE_PUSH_ATTEMPT_COUNT= 1
    REMOTE_BRANCH_CREATE_COUNT      = 1
    EXTERNAL_WRITE_COUNT            = 1

`impl/transport_history_v06.py` reproduces exactly that from the real v0.5
events, with `LEDGER_RECONCILES = True` and `HASH_CHAIN_INTACT = True`.

## 4. The defects the same replay preserves

Reconciled arithmetic is not a clean bill of health. The identical replay
reports, and must keep reporting:

    TRANSPORT_REAUTHORIZATION_MISSING_COUNT      = 1
    TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT = 1
    TRANSPORT_PHASE_EVENT_OMISSION_COUNT         = 4
    TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT        = 0

    RETRY_WITHOUT_REAUTHORIZATION:ATT-V05-002
    ATTEMPT_BEYOND_DECISION_LIMIT:ATT-V05-002
    PHASE_EVENT_OMISSION:ATT-V05-001:AT,ENDED_AT
    PHASE_EVENT_OMISSION:FAIL-V05-001:AT
    PHASE_EVENT_OMISSION:ATT-V05-002:AT,ENDED_AT
    PHASE_EVENT_OMISSION:SUC-V05-001:AT

These are not v0.6 defects. They are the **measured v0.5 history**, preserved
as historical evidence. The four omissions are the push-attempt timestamps
that genuinely are not present in the v0.5 evidence package; they are recorded
as `UNKNOWN` rather than reconstructed. The two authority findings are
V06-TRANSPORT-AUTH-01 and V06-TRANSPORT-AUTH-02 stated as measurements.

**A zero in these counters would mean the instrument had been silenced, not
that the history had become valid.**

## 5. Stage markers are never relabelled

`NOT_MEASURED_PRE_TRANSPORT` remains a historical stage marker on the v0.5
records. v0.6 does not overwrite it, does not convert it to a final zero, and
does not backfill it. The v0.5 package is untouched; this specification reads
it and supersedes it going forward.

## 6. Relationship to `write_accounting_v06.validate_metrics`

The tuple validator is retained unchanged for callers that submit a declared
aggregate, and it still emits `REMOTE_PUSH_UNDERCOUNT`,
`PUSH_ATTEMPT_UNDERCOUNT` and `COUNTER_SCOPE_AMBIGUITY`. The difference in
v0.6 is that a declared tuple is no longer the primary evidence: it is
cross-checked against the event ledger, and where the two disagree the events
are authoritative because they carry identity and time.
