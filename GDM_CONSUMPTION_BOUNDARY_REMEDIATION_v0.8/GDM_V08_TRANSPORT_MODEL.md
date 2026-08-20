# GDM_V08_TRANSPORT_MODEL

REQUIRED_HANDOFF_OUTPUT: transport model + failure-closed writer/verifier
IMPLEMENTS: handoff 4 (domains), 7.2 (lifecycle binding), 10 (audit)
IMPLEMENTATION: impl/transport_v08.py, impl/ledger_v08.py, impl/consumption_boundary_v08.py

LIVE_GDM_AUTHORITY_BINDING = BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP = YES
P4 = FROZEN
TRANSPORT_EVIDENCE != GDM_AUTHORITY

---

## 1. Three non-interchangeable domains (handoff 4)

| Domain | Owner | May | May never |
|---|---|---|---|
| AUTHORITY | owner-held GDM state, Human CEO decisions | authorize an action | be written by transport evidence |
| EVIDENCE | the authenticated event ledger + audit commitment store | record what was authorized/attempted/persisted/failed/observed/consumed | mint, extend, replay or promote authority |
| INDEPENDENT QA | read-only verifier with its own fixtures | measure the evidence, report PASS/FAIL/UNKNOWN | rewrite the ledger or close the provenance gap |

`transport_v08.reconcile()` returns the constants `AUTHORITY_EFFECT = "NONE"`
and `LIVE_GDM_AUTHORITY_BINDING = "BLOCKED"` for EVERY input, including a fully
valid authenticated ledger (regression V08AC-11).

## 2. Lifecycle (handoff 7.2)

```
DECISION_BOUND
  ≤ LOCAL_TRANSPORT_PREPARATION
    ≤ PUSH_ATTEMPT
      ≤ PUSH_FAILURE | PUSH_SUCCESS
        ≤ REMOTE_BRANCH_CREATION
          ≤ REMOTE_OBSERVATION
            ≤ QA_CONSUMPTION
```

Every phase carries the complete binding envelope and validates conjunctively:

```
event.DECISION_ID          == snapshot.DECISION_ID
event.DECISION_FINGERPRINT == snapshot.DECISION_FINGERPRINT
event.TARGET_TUPLE         == snapshot.TARGET_TUPLE
RESULT field               == TARGET_COMMIT   (success/branch/observation/QA)
```

The ledger enforces result==target at APPEND (a wrong or omitted result field
cannot be recorded); the protocol enforces the cross-event relations
(fingerprint/tuple match, terminality, one-success-one-branch, retry, chrono).

## 3. Attempts and retry (handoff 8.1)

An attempt has one terminal outcome. A retry after a recorded failure requires
`RETRY_ENTITLED` on the decision or a new decision recorded before it;
otherwise `REAUTHORIZATION_MISSING`. ATTEMPT_LIMIT is a bounded int; exceeding
it is `ATTEMPT_BEYOND_DECISION_LIMIT`. Counts derive only from events; a
disagreeing summary is `SUMMARY_LEDGER_MISMATCH`, never a silent repair.

## 4. Audit evidence (handoff 10) — carried and re-verified

The owner-held audit commitment store (from v0.7 C-05, carried into
consumption_boundary_v08) commits every authoritative decision with a readback
acknowledgement; the caller sink is a courtesy copy. clear/mutate/reorder/
copy/pickle/stale attacks leave the committed record byte-identical
(regression V08AC-10). An authoritative ALLOW requires trusted request +
complete binding + owner audit append + durable ack + readback equality;
otherwise NO_DECISION or typed reject.

## 5. What a green ledger does NOT mean

A verified authenticated ledger proves the transport events are internally
consistent, completely bound, and anchored under the owner key. It proves
nothing about GDM authority. Repository presence, a branch, a readable file,
a successful observation, and a valid checkpoint are all evidence to inspect.
None binds live authority, closes the provenance gap, or opens P4.
