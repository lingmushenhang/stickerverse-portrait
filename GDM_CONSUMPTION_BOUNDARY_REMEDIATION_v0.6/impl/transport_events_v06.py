"""GDM v0.6 transport authority model - append-only, hash-linked event ledger.

Implements the "v0.6 transport model" table and the nine ledger invariants of
the Codex v0.6 architecture handoff (RC-V06-08, RC-V06-09), closing the two
transport authority defects and the one transport accounting defect:

  V06-TRANSPORT-AUTH-01  a second push attempt is not authorized by a
                         one-attempt decision; retry requires an explicit
                         entitlement or a NEW decision recorded BEFORE it.
  V06-TRANSPORT-AUTH-02  a PUSH_SUCCESS / REMOTE_BRANCH_CREATION with no
                         durable authorizing decision is an unbound success.
  V06-TRANSPORT-ACCT-01  final counters are derived from complete phase
                         events, never from a mutable summary field and
                         never from the final remote state.

WHAT THIS MODEL REFUSES TO DO
    It does not repair history. The v0.5 transport incident is replayable
    here exactly as it happened - one authorized attempt, one authentication
    failure, one later Terminal success with no recorded reauthorization -
    and the ledger reports the missing link as a measured defect rather than
    inventing the decision that would have made it valid. A remote branch,
    a readable file, a successful command exit, or a later observation never
    becomes authority.

DESIGN
    Every event is an immutable snapshot with an explicit identity, an actor,
    a measured UTC timestamp, and references to its predecessors. Each event
    carries PREV_HASH and EVENT_HASH, so the sequence is tamper-evident and
    an event cannot be rewritten without breaking every hash after it.
    Timestamps and identities are type-exact strings; a hostile str subclass
    is refused before it can participate in any comparison. Absent values are
    recorded as the explicit string UNKNOWN and block authority closure.

Pure and deterministic. No clock, no network, no filesystem: the caller
supplies measured timestamps, so a replay is byte-reproducible.
"""

import copy
import hashlib
import json
import re

# --- phases ----------------------------------------------------------------

HUMAN_CEO_DECISION = "HUMAN_CEO_DECISION"
LOCAL_TRANSPORT_PREPARATION = "LOCAL_TRANSPORT_PREPARATION"
PUSH_ATTEMPT = "PUSH_ATTEMPT"
PUSH_FAILURE = "PUSH_FAILURE"
PUSH_SUCCESS = "PUSH_SUCCESS"
REMOTE_BRANCH_CREATION = "REMOTE_BRANCH_CREATION"
REMOTE_OBSERVATION = "REMOTE_OBSERVATION"
QA_CONSUMPTION = "QA_CONSUMPTION"

PHASES = (HUMAN_CEO_DECISION, LOCAL_TRANSPORT_PREPARATION, PUSH_ATTEMPT,
          PUSH_FAILURE, PUSH_SUCCESS, REMOTE_BRANCH_CREATION,
          REMOTE_OBSERVATION, QA_CONSUMPTION)

UNKNOWN = "UNKNOWN"

# Required fields per phase, beyond the universal EVENT_ID/ACTOR_ID/AT.
REQUIRED_FIELDS = {
    HUMAN_CEO_DECISION: ("ACTOR_ROLE", "REMOTE", "BRANCH", "TARGET_COMMIT",
                         "TARGET_PARENT", "PACKAGE_SHA", "MANIFEST_SHA",
                         "EXTERNAL_WRITE_SCOPE", "ATTEMPT_LIMIT",
                         "RETRY_POLICY", "ALLOWED_ACTION"),
    LOCAL_TRANSPORT_PREPARATION: ("DECISION_ID", "CHECKOUT_SHA", "PACKAGE_SHA",
                                  "MANIFEST_SHA", "CLEAN_STATE", "REMOTE",
                                  "BRANCH"),
    PUSH_ATTEMPT: ("ACTOR_ROLE", "DECISION_ID", "PREPARATION_ID", "REMOTE",
                   "BRANCH", "AUTH_MECHANISM_CLASS", "ENDED_AT", "OUTCOME",
                   "REMOTE_WRITE_COUNT"),
    PUSH_FAILURE: ("ATTEMPT_ID", "DECISION_ID", "FAILURE_CLASS",
                   "REMOTE_WRITE_COUNT"),
    PUSH_SUCCESS: ("ATTEMPT_ID", "DECISION_ID", "REMOTE_REF",
                   "RESULT_COMMIT_SHA", "EXTERNAL_WRITE_COUNT"),
    REMOTE_BRANCH_CREATION: ("ATTEMPT_ID", "SUCCESS_ID", "REMOTE", "BRANCH",
                             "RESULT_SHA", "CREATE_OR_UPDATE"),
    REMOTE_OBSERVATION: ("OBSERVER_ROLE", "BRANCH_EVENT_ID", "REMOTE",
                         "BRANCH", "OBSERVED_SHA", "READ_ONLY"),
    QA_CONSUMPTION: ("QA_ROLE", "OBSERVATION_ID", "REMOTE", "BRANCH",
                     "CONSUMED_COMMIT", "PACKAGE_SHA", "LEDGER_HASH",
                     "AUTHORITY_BINDING_STATUS"),
}

RETRY_FORBIDDEN = "NO_RETRY_STOP_ON_FAILURE"
RETRY_ENTITLED = "RETRY_ENTITLED"

_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class TransportLedgerError(Exception):
    """Raised only by append() for a structurally impossible event. Every
    authority question is answered by validate(), never by an exception."""


def _exact_str(value):
    return type(value) is str


def _exact_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_utc(value):
    return _exact_str(value) and bool(_UTC_RE.match(value))


def _canonical_json(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _hash_event(payload, prev_hash):
    return hashlib.sha256(
        (prev_hash + "|" + _canonical_json(payload)).encode("utf-8")
    ).hexdigest()


class TransportEventLedger(object):
    """Append-only, hash-linked transport event ledger.

    Events are deep-copied on append and returned as deep copies, so a caller
    holding a stale handle can neither mutate recorded history nor observe a
    later mutation. There is no update or delete operation by construction.
    """

    GENESIS = "0" * 64

    def __init__(self):
        self._events = []
        self._ids = set()
        self._counters = {
            "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT": 0,
            "TRANSPORT_REAUTHORIZATION_MISSING_COUNT": 0,
            "TRANSPORT_PHASE_EVENT_OMISSION_COUNT": 0,
            "TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT": 0,
        }

    # -- append-only surface ------------------------------------------------

    def append(self, phase, event_id, actor_id, at, **fields):
        """Record one event. Rejects a non-exact phase/identity/timestamp and
        a duplicate event id; every other defect is reported by validate()
        rather than hidden by refusing the record."""
        if not _exact_str(phase) or phase not in PHASES:
            raise TransportLedgerError("UNKNOWN_PHASE")
        if not _exact_str(event_id) or not event_id:
            raise TransportLedgerError("NONEXACT_EVENT_ID")
        if event_id in self._ids:
            raise TransportLedgerError("DUPLICATE_EVENT_ID")
        payload = {
            "PHASE": phase,
            "EVENT_ID": event_id,
            "ACTOR_ID": actor_id if _exact_str(actor_id) else UNKNOWN,
            "AT": at if _is_utc(at) else UNKNOWN,
        }
        for key, value in fields.items():
            if not _exact_str(key):
                raise TransportLedgerError("NONEXACT_FIELD_KEY")
            payload[key] = self._normalize(value)
        prev_hash = self._events[-1]["EVENT_HASH"] if self._events \
            else self.GENESIS
        payload["PREV_HASH"] = prev_hash
        payload["EVENT_HASH"] = _hash_event(payload, prev_hash)
        self._events.append(payload)
        self._ids.add(event_id)
        return copy.deepcopy(payload)

    def _normalize(self, value):
        """Hostile subclasses lose their overrides; unrepresentable values
        become the explicit UNKNOWN rather than a silent falsy default."""
        if type(value) is str:
            return value
        if isinstance(value, str):
            return str.__str__(value)
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return int(value)
        if isinstance(value, (list, tuple)):
            return [self._normalize(item) for item in list(value)]
        if isinstance(value, dict):
            return {str(k): self._normalize(v) for k, v in dict.items(value)
                    if _exact_str(k)}
        if value is None:
            return UNKNOWN
        return UNKNOWN

    def events(self):
        return copy.deepcopy(self._events)

    def by_phase(self, phase):
        return [copy.deepcopy(e) for e in self._events if e["PHASE"] == phase]

    def get(self, event_id):
        for event in self._events:
            if event["EVENT_ID"] == event_id:
                return copy.deepcopy(event)
        return None

    def ledger_hash(self):
        return self._events[-1]["EVENT_HASH"] if self._events else self.GENESIS

    def read_counters(self):
        return dict(self._counters)

    # -- integrity ----------------------------------------------------------

    def hash_chain_intact(self):
        """Invariant 1. Recompute the whole chain; any rewritten event breaks
        its own hash and every hash after it."""
        prev = self.GENESIS
        for event in self._events:
            if event["PREV_HASH"] != prev:
                return False
            payload = {k: v for k, v in event.items() if k != "EVENT_HASH"}
            if _hash_event(payload, prev) != event["EVENT_HASH"]:
                return False
            prev = event["EVENT_HASH"]
        return True

    # -- authority validation ----------------------------------------------

    def validate(self):
        """Measure the ledger against the nine Codex invariants.

        Returns a dict of findings and counters. Never raises, never repairs,
        never invents a missing event.
        """
        for name in self._counters:
            self._counters[name] = 0
        findings = []

        if not self.hash_chain_intact():
            findings.append("LEDGER_HASH_CHAIN_BROKEN")

        decisions = {e["EVENT_ID"]: e for e in self._events
                     if e["PHASE"] == HUMAN_CEO_DECISION}
        preparations = {e["EVENT_ID"]: e for e in self._events
                        if e["PHASE"] == LOCAL_TRANSPORT_PREPARATION}
        attempts = [e for e in self._events if e["PHASE"] == PUSH_ATTEMPT]
        failures = [e for e in self._events if e["PHASE"] == PUSH_FAILURE]
        successes = [e for e in self._events if e["PHASE"] == PUSH_SUCCESS]
        branches = [e for e in self._events
                    if e["PHASE"] == REMOTE_BRANCH_CREATION]
        observations = [e for e in self._events
                        if e["PHASE"] == REMOTE_OBSERVATION]
        consumptions = [e for e in self._events
                        if e["PHASE"] == QA_CONSUMPTION]

        # Invariant 6: identity, timestamp and required fields must exist.
        for event in self._events:
            missing = [f for f in REQUIRED_FIELDS.get(event["PHASE"], ())
                       if f not in event or event[f] == UNKNOWN]
            if event["ACTOR_ID"] == UNKNOWN:
                missing.append("ACTOR_ID")
            if event["AT"] == UNKNOWN:
                missing.append("AT")
            if missing:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("PHASE_EVENT_OMISSION:%s:%s"
                                % (event["EVENT_ID"], ",".join(sorted(missing))))

        order = {e["EVENT_ID"]: i for i, e in enumerate(self._events)}

        # Invariants 2 and 3, plus the retry rule.
        seen_attempts_for_decision = {}
        for attempt in attempts:
            decision_id = attempt.get("DECISION_ID", UNKNOWN)
            decision = decisions.get(decision_id)
            if decision is None:
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("ATTEMPT_WITHOUT_DECISION:%s"
                                % attempt["EVENT_ID"])
                continue
            if order[decision_id] > order[attempt["EVENT_ID"]]:
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("DECISION_RECORDED_AFTER_ATTEMPT:%s"
                                % attempt["EVENT_ID"])
            prep_id = attempt.get("PREPARATION_ID", UNKNOWN)
            if prep_id not in preparations:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("ATTEMPT_WITHOUT_PREPARATION:%s"
                                % attempt["EVENT_ID"])

            used = seen_attempts_for_decision.setdefault(decision_id, [])
            used.append(attempt)
            limit = decision.get("ATTEMPT_LIMIT")
            policy = decision.get("RETRY_POLICY")
            if _exact_int(limit) and len(used) > limit:
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("ATTEMPT_BEYOND_DECISION_LIMIT:%s"
                                % attempt["EVENT_ID"])
            # Retry rule: a later attempt after a recorded failure needs an
            # explicit entitlement or its own later decision.
            prior_failed = any(
                f.get("ATTEMPT_ID") == a["EVENT_ID"]
                for a in used[:-1] for f in failures)
            if prior_failed and policy != RETRY_ENTITLED:
                self._counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] += 1
                findings.append("RETRY_WITHOUT_REAUTHORIZATION:%s"
                                % attempt["EVENT_ID"])

            outcomes = [f for f in failures
                        if f.get("ATTEMPT_ID") == attempt["EVENT_ID"]]
            outcomes += [s for s in successes
                         if s.get("ATTEMPT_ID") == attempt["EVENT_ID"]]
            if len(outcomes) != 1:
                self._counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] += 1
                findings.append("ATTEMPT_TERMINAL_OUTCOME_COUNT:%s:%d"
                                % (attempt["EVENT_ID"], len(outcomes)))

        for success in successes:
            attempt_id = success.get("ATTEMPT_ID", UNKNOWN)
            linked = [a for a in attempts if a["EVENT_ID"] == attempt_id]
            if len(linked) != 1:
                self._counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] += 1
                findings.append("SUCCESS_NOT_LINKED_TO_ATTEMPT:%s"
                                % success["EVENT_ID"])
            if success.get("DECISION_ID") not in decisions:
                self._counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] += 1
                findings.append("SUCCESS_WITHOUT_AUTHORIZING_DECISION:%s"
                                % success["EVENT_ID"])
            elif linked and linked[0].get("DECISION_ID") != \
                    success.get("DECISION_ID"):
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("SUCCESS_DECISION_MISMATCH:%s"
                                % success["EVENT_ID"])

        # Invariant 4: branch creation links to its success, or explicitly
        # declares an independently measured remote operation.
        for branch in branches:
            success_id = branch.get("SUCCESS_ID", UNKNOWN)
            if success_id == "INDEPENDENTLY_MEASURED":
                continue
            linked = [s for s in successes if s["EVENT_ID"] == success_id]
            if len(linked) != 1:
                self._counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] += 1
                findings.append("BRANCH_NOT_LINKED_TO_SUCCESS:%s"
                                % branch["EVENT_ID"])

        # Invariant 7: an observation confirms remote state and nothing else.
        for observation in observations:
            if observation.get("READ_ONLY") is not True:
                findings.append("OBSERVATION_NOT_READ_ONLY:%s"
                                % observation["EVENT_ID"])
            if observation.get("BRANCH_EVENT_ID") not in \
                    {b["EVENT_ID"] for b in branches}:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("OBSERVATION_WITHOUT_BRANCH_EVENT:%s"
                                % observation["EVENT_ID"])

        # Invariant 8: QA consumption never promotes authority.
        for consumption in consumptions:
            if consumption.get("AUTHORITY_BINDING_STATUS") != "BLOCKED":
                findings.append("QA_CONSUMPTION_CLAIMS_BINDING:%s"
                                % consumption["EVENT_ID"])
            if consumption.get("OBSERVATION_ID") not in \
                    {o["EVENT_ID"] for o in observations}:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("QA_CONSUMPTION_WITHOUT_OBSERVATION:%s"
                                % consumption["EVENT_ID"])

        return {
            "findings": findings,
            "counters": dict(self._counters),
            "authority_chain_complete": not findings,
            "ledger_hash": self.ledger_hash(),
        }

    # -- accounting derived ONLY from events (invariant 5) ------------------

    def accounting(self):
        """Derive the transport counters from event identities.

        No summary field, no boolean, and no final remote state contributes.
        Recount from scratch every call, so a stale cached total cannot
        survive a later append.
        """
        attempts = {e["EVENT_ID"] for e in self._events
                    if e["PHASE"] == PUSH_ATTEMPT}
        failed = {e["ATTEMPT_ID"] for e in self._events
                  if e["PHASE"] == PUSH_FAILURE
                  and e.get("ATTEMPT_ID") in attempts}
        succeeded = {e["ATTEMPT_ID"] for e in self._events
                     if e["PHASE"] == PUSH_SUCCESS
                     and e.get("ATTEMPT_ID") in attempts}
        branch_events = [e for e in self._events
                         if e["PHASE"] == REMOTE_BRANCH_CREATION]
        # A branch created BY a push is a dimension of that push, not a
        # second external write. Only a branch event that is NOT linked to a
        # success is its own external write.
        branch_only = [e for e in branch_events
                       if e.get("SUCCESS_ID") not in
                       {s["EVENT_ID"] for s in self._events
                        if s["PHASE"] == PUSH_SUCCESS}]
        return {
            "TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": len(attempts),
            "SUCCESSFUL_REMOTE_PUSH_COUNT": len(succeeded),
            "FAILED_REMOTE_PUSH_ATTEMPT_COUNT": len(failed),
            "REMOTE_BRANCH_CREATE_COUNT": len(branch_events),
            "EXTERNAL_WRITE_COUNT": len(succeeded) + len(branch_only),
        }

    def reconciles(self):
        """The attempt ledger must add up: every attempt has exactly one
        terminal outcome, so successes + failures == attempts."""
        acct = self.accounting()
        return (acct["SUCCESSFUL_REMOTE_PUSH_COUNT"]
                + acct["FAILED_REMOTE_PUSH_ATTEMPT_COUNT"]
                == acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"])
