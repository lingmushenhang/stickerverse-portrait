# GDM_V06_TRANSPORT_AUTHORITY_MODEL

PREPARED_AT: 2026-08-20T09:51:40Z
IMPLEMENTS: RC-V06-08, RC-V06-09; closes V06-TRANSPORT-AUTH-01,
  V06-TRANSPORT-AUTH-02, V06-TRANSPORT-ACCT-01
IMPLEMENTATION: `impl/transport_events_v06.py`, `impl/transport_history_v06.py`

LIVE_GDM_AUTHORITY_BINDING: BLOCKED
ROOT_AUTHORITY_PROVENANCE_GAP: YES
P4: FROZEN

---

## 1. The defect this model exists to prevent

The v0.5 transport chain was:

    RECORDED ONE-ATTEMPT HUMAN CEO DECISION
      -> FAILED CLOUD CODE ATTEMPT
      -> LATER HUMAN TERMINAL SUCCESS
      -> REMOTE BRANCH CREATION

The first arrow was within policy. The second attempt was not: the decision
recorded `REMOTE_PUSH_LIMIT = 1`, `SECOND_PUSH = NO`, and a stop-without-retry
rule. So the successful external write has **no durable link to any
authorizing decision**. The arithmetic was recoverable from a later disclosed
aggregate; the authority relation was not, and no arithmetic can supply it.

v0.6 makes that relation a first-class, measurable object.

## 2. The eight phases

Each event is append-only, has a unique identity, a measured UTC timestamp, an
actor, and references to its predecessors.

| Phase | Identity and time | Required facts | Authority effect |
|---|---|---|---|
| HUMAN_CEO_DECISION | decision_id, actor_id, actor_role, created_at | remote, branch, target commit/parent, package and manifest hashes, scope, allowed action, attempt limit, retry policy | **The only event that authorizes.** It does not prove execution or remote success |
| LOCAL_TRANSPORT_PREPARATION | preparation_id, actor_id, prepared_at, decision_id | checkout SHA, package SHA, manifest SHA, clean state, intended remote/branch | Preparation is not authorization and does not consume the decision |
| PUSH_ATTEMPT | attempt_id, actor_id, actor_role, started_at, ended_at, decision_id, preparation_id | remote, branch, auth mechanism class, outcome, remote write count | Every attempt is recorded, **including failure**. A failure is never silently converted into a retry allowance |
| PUSH_FAILURE | failure event, attempt_id, decision_id | failure class, remote write count | A terminal fact. It is preserved forever |
| PUSH_SUCCESS | success_id, actor_id, succeeded_at, attempt_id, decision_id | remote ref, resulting commit SHA, exact write count | Valid **only** when linked to the authorized attempt and decision |
| REMOTE_BRANCH_CREATION | branch_event_id, remote_system_id, observed_or_created_at, attempt_id, success_id | remote, branch, prior ref, resulting SHA, create-vs-update | A remote effect. Not a CEO decision, not GDM authority |
| REMOTE_OBSERVATION | observation_id, observer_id, observer_role, observed_at, branch_event_id | read-only ref/commit observation, source, exact SHA | Confirms remote state only. **Never** retroactively authorizes a write |
| QA_CONSUMPTION | qa_consumption_id, qa_actor_id, qa_role, consumed_at, observation_id | exact remote/branch/commit, package hash, ledger hash, binding status | Measurement only. Cannot promote authority or open P4 |

## 3. Retry and failed-attempt rule

A failed PUSH_ATTEMPT is a terminal fact with its own attempt_id and outcome.
It does not consume or mutate the authority meaning of any later decision.
A subsequent attempt requires **either**:

- an explicit retry entitlement in the original decision naming the permitted
  retry policy and count (`RETRY_POLICY = RETRY_ENTITLED`), **or**
- a new HUMAN_CEO_DECISION with a new decision_id **recorded before** the new
  attempt.

The ledger checks the recorded order, not the claimed order: a decision whose
event position is after the attempt it supposedly authorizes is reported as
`DECISION_RECORDED_AFTER_ATTEMPT`.

The v0.5 evidence contains no durable later reauthorization. v0.6 does not
synthesize one and does not use the remote branch to infer one.

## 4. The nine ledger invariants and how each is enforced

| # | Invariant | Enforcement |
|---|---|---|
| 1 | Append-only and hash-linked; no historical event overwritten | every event carries PREV_HASH and EVENT_HASH; `hash_chain_intact()` recomputes the whole chain. There is no update or delete operation. Returned events are deep copies (ADV-LED-02/03/04) |
| 2 | Every PUSH_ATTEMPT has exactly one terminal outcome | `ATTEMPT_TERMINAL_OUTCOME_COUNT` finding; ADV-LED-10/11 |
| 3 | Every PUSH_SUCCESS references exactly one attempt and one decision | `SUCCESS_NOT_LINKED_TO_ATTEMPT`, `SUCCESS_WITHOUT_AUTHORIZING_DECISION`, `SUCCESS_DECISION_MISMATCH`; ADV-LED-07 |
| 4 | Every REMOTE_BRANCH_CREATION references its success, or explicitly records an independently measured remote operation | `BRANCH_NOT_LINKED_TO_SUCCESS`; the sentinel `INDEPENDENTLY_MEASURED` is the only escape and is explicit; ADV-LED-08 |
| 5 | External write count derived from event identities, not a summary boolean | `accounting()` recounts from event sets on every call; no cached total exists to go stale |
| 6 | Every event has explicit actor identity and measured timestamp; absent values are UNKNOWN and block authority closure | non-exact actor/timestamp normalizes to `UNKNOWN`; `TRANSPORT_PHASE_EVENT_OMISSION_COUNT`; ADV-LED-12 |
| 7 | Remote observation is read-only and cannot repair a missing decision link | `OBSERVATION_NOT_READ_ONLY`, `OBSERVATION_WITHOUT_BRANCH_EVENT`; an observation contributes 0 to external writes; ADV-LED-09 |
| 8 | QA_CONSUMPTION requires exact binding but keeps LIVE_GDM_AUTHORITY_BINDING = BLOCKED | `QA_CONSUMPTION_CLAIMS_BINDING`; ADV-LED-13 |
| 9 | Transport repository presence never becomes canonical GDM authority | enforced in the engine, not the ledger: the sealed repository normalizer and transport-repository classifier reject it (V05-FRESH-13, ADV-SCOPE-02) |

## 5. What a green ledger does NOT mean

A complete, reconciled, hash-intact ledger proves that the recorded transport
events are internally consistent and properly authorized. It proves nothing
about GDM authority. Repository presence, branch existence, process liveness,
readable transport files, a successful command exit, and a successful remote
observation are all evidence to inspect. None of them binds live authority,
closes the provenance gap, or opens P4.
