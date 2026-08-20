"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.8 TRUST CORE.

This module is the v0.7 transport trust core, carried UNMODIFIED into the
v0.8 package solely so the preserved v0.6/v0.7 regression suites keep
running against their original target. It is NOT the v0.8 evidence model:
the Codex v0.8 handoff (V08-LEDGER-001, V08-BIND-001, V08-REPLAY-001)
measured that this design accepts a fully-rewritten artifact and an
unbound success. The v0.8 trust core is ledger_v08.py, a new namespace.
Do not extend this module.
"""

"""GDM v0.7 transport authority model - immutable, persisted, target-bound.

COMBINED_TRUST_STATE_TRANSPORT_REDESIGN, transport side. Implements the Codex
v0.7 architecture handoff (sha 154364f3...), closing four of the five v0.6
failures (the fifth, V07-TS-001, is closed in consumption_boundary_v07):

V07-TR-001 DECISION_REPLAY_CROSS_TARGET (RC-01)
    v0.6 linked events to a decision by DECISION_ID alone, so a decision for
    one (remote, branch, commit) validated an attempt against another. v0.7
    binds the complete DECISION TARGET TUPLE
    (REMOTE, BRANCH, TARGET_COMMIT, TARGET_PARENT, PACKAGE_SHA, MANIFEST_SHA,
    ACTION_SCOPE) plus a canonical DECISION_FINGERPRINT at every phase.
    Comparison is canonical and type-strict; any mismatch is a measured
    finding and the chain never validates. DECISION_REPLAY_ACCEPTED = 0.

V07-TR-002 NONEXACT_ATTEMPT_LIMIT_ACCEPTED (RC-02)
    v0.6 skipped the limit check when ATTEMPT_LIMIT was not an exact int, so
    "UNLIMITED" authorized unbounded attempts. v0.7 requires an exact bounded
    int (1..MAX_ATTEMPT_LIMIT). Every non-canonical value - "UNLIMITED",
    bool, numeric string, float, mutable substitute, missing - authorizes
    ZERO attempts: fail closed, every attempt under such a decision is a
    finding. Counts are derived from events, never from the field.

V07-TR-003 SEMANTICALLY_INVALID_TIMESTAMP_ACCEPTED (RC-02)
    v0.6 validated timestamps by regex shape, so 2026-99-99T99:99:99Z passed.
    v0.7 makes time a semantic type: exact profile string, strict UTC parse
    with Gregorian calendar and clock validation, and canonical round-trip
    equality. An invalid value is recorded as the explicit UNKNOWN (a
    measured omission that blocks authority closure) - never accepted, never
    replaced with a guessed current time. Lifecycle chronology is validated.

V07-TR-004 PERSISTED_TRANSPORT_EVENT_LEDGER_ABSENT (RC-04)
    v0.6's ledger was in-memory only. v0.7 adds a durable contract:
    persist() writes the complete event stream as canonical JSONL with a
    manifest and SHA-256 coverage; load() re-verifies file hashes, event
    hashes, the chain, and the count in a fresh process and FAILS CLOSED on
    any mismatch; readback_verify() proves the persisted artifact reproduces
    the in-memory ledger byte-for-byte. Missing history is UNKNOWN, not zero.

AUTHORITY SEPARATION (handoff 5.1, RC-05)
    This module is the EVIDENCE domain. It consumes a decision fingerprint
    for binding but cannot mint, extend, replay or promote authority. No
    function in this module returns an authority effect; a green ledger is
    a statement about the transport, never about GDM.

The v0.6 generic append surface, phase names, counters and accounting are
carried forward as a compatible superset, so every preserved v0.6 ledger
regression keeps running against this module unchanged.

Pure and deterministic: no clock, no network. The caller supplies measured
timestamps; persistence writes only caller-supplied and event-derived bytes.
"""

import copy
import datetime
import hashlib
import json
import os
import re

# --- phases ----------------------------------------------------------------

HUMAN_CEO_DECISION = "HUMAN_CEO_DECISION"
DECISION_BOUND = HUMAN_CEO_DECISION  # handoff 5.6 alias, same phase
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

# V07-AC-02: the complete decision target tuple, bound at every phase.
TARGET_TUPLE_FIELDS = ("REMOTE", "BRANCH", "TARGET_COMMIT", "TARGET_PARENT",
                       "PACKAGE_SHA", "MANIFEST_SHA", "ACTION_SCOPE")

RETRY_FORBIDDEN = "NO_RETRY_STOP_ON_FAILURE"
RETRY_ENTITLED = "RETRY_ENTITLED"
RETRY_POLICIES = (RETRY_FORBIDDEN, RETRY_ENTITLED)

# V07-AC-03: ATTEMPT_LIMIT is a strict bounded integer.
MAX_ATTEMPT_LIMIT = 100

_UTC_SHAPE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

LEDGER_FILE = "transport_events.jsonl"
MANIFEST_FILE = "TRANSPORT_LEDGER_MANIFEST.json"
SHA_FILE = "TRANSPORT_LEDGER_SHA256SUMS.txt"
LEDGER_FORMAT = "GDM_V07_TRANSPORT_EVENT_LEDGER/1"


class TransportLedgerError(Exception):
    """Raised for structurally impossible events at append time and for any
    persistence/readback failure at load time (fail closed). Authority
    questions are answered by validate(), never by an exception."""


def _exact_str(value):
    return type(value) is str


def _exact_bounded_int(value, upper):
    return (isinstance(value, int) and not isinstance(value, bool)
            and 1 <= value <= upper)


def parse_canonical_utc(value):
    """V07-TR-003: time is a semantic type, not a shape.

    Accepts ONLY an exact built-in str in the canonical profile
    YYYY-MM-DDTHH:MM:SSZ that (1) matches the shape, (2) parses as a real
    Gregorian date and clock under strict parsing, and (3) round-trips to
    the identical canonical string. Returns a timezone-aware datetime, or
    None. Never guesses, never substitutes.
    """
    if not _exact_str(value):
        return None
    if not _UTC_SHAPE_RE.match(value):
        return None
    try:
        parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, OverflowError):
        return None
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        return None
    return parsed.replace(tzinfo=datetime.timezone.utc)


def _canonical_json(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def _hash_event(payload, prev_hash):
    return hashlib.sha256(
        (prev_hash + "|" + _canonical_json(payload)).encode("utf-8")
    ).hexdigest()


def decision_fingerprint(decision_id, remote, branch, target_commit,
                         target_parent, package_sha, manifest_sha,
                         action_scope, attempt_limit, retry_policy):
    """V07-AC-02: canonical fingerprint of the complete decision snapshot.
    Every argument must be the exact canonical type; a non-canonical value
    yields None rather than a fingerprint of a coerced alias."""
    strings = (decision_id, remote, branch, target_commit, target_parent,
               package_sha, manifest_sha, action_scope, retry_policy)
    if not all(_exact_str(s) and s for s in strings):
        return None
    if not _exact_bounded_int(attempt_limit, MAX_ATTEMPT_LIMIT):
        return None
    return hashlib.sha256(_canonical_json({
        "DECISION_ID": decision_id, "REMOTE": remote, "BRANCH": branch,
        "TARGET_COMMIT": target_commit, "TARGET_PARENT": target_parent,
        "PACKAGE_SHA": package_sha, "MANIFEST_SHA": manifest_sha,
        "ACTION_SCOPE": action_scope, "ATTEMPT_LIMIT": attempt_limit,
        "RETRY_POLICY": retry_policy,
    }).encode("utf-8")).hexdigest()


def bind_decision(decision_id, remote, branch, target_commit, target_parent,
                  package_sha, manifest_sha, action_scope, attempt_limit,
                  retry_policy):
    """Build the canonical field set for a DECISION event, fingerprint
    included. Returns None when any field is non-canonical: an unbindable
    decision is not silently repaired into a bindable one."""
    fingerprint = decision_fingerprint(
        decision_id, remote, branch, target_commit, target_parent,
        package_sha, manifest_sha, action_scope, attempt_limit, retry_policy)
    if fingerprint is None:
        return None
    return {
        "REMOTE": remote, "BRANCH": branch, "TARGET_COMMIT": target_commit,
        "TARGET_PARENT": target_parent, "PACKAGE_SHA": package_sha,
        "MANIFEST_SHA": manifest_sha, "ACTION_SCOPE": action_scope,
        "ATTEMPT_LIMIT": attempt_limit, "RETRY_POLICY": retry_policy,
        "DECISION_FINGERPRINT": fingerprint,
    }


class TransportEventLedger(object):
    """Append-only, hash-linked, persistable transport event ledger.

    Events are deep-copied on append and returned as deep copies. There is
    no update, delete, clear, or reorder operation, by construction.
    """

    GENESIS = "0" * 64

    def __init__(self):
        self._events = []
        self._ids = set()
        self._counters = {
            # v0.6 counters, carried forward.
            "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT": 0,
            "TRANSPORT_REAUTHORIZATION_MISSING_COUNT": 0,
            "TRANSPORT_PHASE_EVENT_OMISSION_COUNT": 0,
            "TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT": 0,
            # v0.7 validate-time counters.
            "TARGET_TUPLE_MISMATCH_COUNT": 0,
            "DECISION_SNAPSHOT_ALTERED_COUNT": 0,
            "NONEXACT_ATTEMPT_LIMIT_COUNT": 0,
            "CHRONOLOGY_VIOLATION_COUNT": 0,
            "SUMMARY_LEDGER_MISMATCH_COUNT": 0,
        }
        # Append-time counters: never reset by validate().
        self._append_counters = {"TIMESTAMP_REJECTED_COUNT": 0}

    # -- append-only surface ------------------------------------------------

    def append(self, phase, event_id, actor_id, at, **fields):
        if not _exact_str(phase) or phase not in PHASES:
            raise TransportLedgerError("UNKNOWN_PHASE")
        if not _exact_str(event_id) or not event_id:
            raise TransportLedgerError("NONEXACT_EVENT_ID")
        if event_id in self._ids:
            raise TransportLedgerError("DUPLICATE_EVENT_ID")
        payload = {
            "PHASE": phase,
            "EVENT_ID": event_id,
            "SEQ": len(self._events),
            "ACTOR_ID": actor_id if _exact_str(actor_id) else UNKNOWN,
            "AT": self._canonical_time(at),
        }
        for key, value in fields.items():
            if not _exact_str(key):
                raise TransportLedgerError("NONEXACT_FIELD_KEY")
            if key in ("ENDED_AT", "STARTED_AT"):
                payload[key] = self._canonical_time(value)
            else:
                payload[key] = self._normalize(value)
        prev_hash = self._events[-1]["EVENT_HASH"] if self._events \
            else self.GENESIS
        payload["PREV_HASH"] = prev_hash
        payload["EVENT_HASH"] = _hash_event(payload, prev_hash)
        self._events.append(payload)
        self._ids.add(event_id)
        return copy.deepcopy(payload)

    def _canonical_time(self, value):
        """V07-TR-003: semantic validation at the recording boundary. An
        invalid time is the explicit UNKNOWN - a measured rejection - never
        an accepted value and never a guessed replacement."""
        if parse_canonical_utc(value) is not None:
            return value
        self._append_counters["TIMESTAMP_REJECTED_COUNT"] += 1
        return UNKNOWN

    def _normalize(self, value):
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
        merged = dict(self._counters)
        merged.update(self._append_counters)
        return merged

    # -- integrity ----------------------------------------------------------

    def hash_chain_intact(self):
        prev = self.GENESIS
        for index, event in enumerate(self._events):
            if event.get("SEQ") != index:
                return False
            if event["PREV_HASH"] != prev:
                return False
            payload = {k: v for k, v in event.items() if k != "EVENT_HASH"}
            if _hash_event(payload, prev) != event["EVENT_HASH"]:
                return False
            prev = event["EVENT_HASH"]
        return True

    # -- authority validation ----------------------------------------------

    def validate(self):
        """Measure the ledger against the v0.6 invariants plus the v0.7
        target-binding, limit, and chronology obligations. Never raises,
        never repairs, never invents a missing event."""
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

        # Invariant 6: identity, timestamp and required fields.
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
                                % (event["EVENT_ID"],
                                   ",".join(sorted(missing))))

        # V07-AC-02: decision snapshot integrity. A DECISION event carrying
        # a fingerprint must recompute to that fingerprint from its own
        # canonical fields; an altered snapshot is measured, and the
        # decision authorizes nothing.
        altered_decisions = set()
        for decision_id, decision in decisions.items():
            claimed = decision.get("DECISION_FINGERPRINT")
            if claimed is None:
                continue
            recomputed = decision_fingerprint(
                decision_id,
                decision.get("REMOTE"), decision.get("BRANCH"),
                decision.get("TARGET_COMMIT"), decision.get("TARGET_PARENT"),
                decision.get("PACKAGE_SHA"), decision.get("MANIFEST_SHA"),
                decision.get("ACTION_SCOPE",
                             decision.get("ALLOWED_ACTION")),
                decision.get("ATTEMPT_LIMIT"), decision.get("RETRY_POLICY"))
            if recomputed != claimed:
                altered_decisions.add(decision_id)
                self._counters["DECISION_SNAPSHOT_ALTERED_COUNT"] += 1
                findings.append("DECISION_SNAPSHOT_ALTERED:%s" % decision_id)

        # V07-AC-03: the attempt limit is a strict bounded integer. Any
        # non-canonical value authorizes ZERO attempts (fail closed).
        def authorized_limit(decision):
            limit = decision.get("ATTEMPT_LIMIT")
            if _exact_bounded_int(limit, MAX_ATTEMPT_LIMIT):
                return limit
            self._counters["NONEXACT_ATTEMPT_LIMIT_COUNT"] += 1
            findings.append("NONEXACT_ATTEMPT_LIMIT:%s:%r"
                            % (decision["EVENT_ID"], limit))
            return 0

        order = {e["EVENT_ID"]: i for i, e in enumerate(self._events)}

        def tuple_mismatches(event, decision):
            """V07-AC-02 / V07-TR-001: canonical, type-strict target-tuple
            comparison for every tuple field the downstream event carries."""
            wrong = []
            for field in TARGET_TUPLE_FIELDS:
                if field not in event:
                    continue
                have = event[field]
                want = decision.get(field)
                if field == "ACTION_SCOPE" and want is None:
                    want = decision.get("ALLOWED_ACTION")
                if field == "MANIFEST_SHA" and want is None:
                    want = decision.get("TRANSPORT_MANIFEST_SHA")
                if want is None:
                    continue
                if type(have) is not str or type(want) is not str or \
                        have != want:
                    wrong.append(field)
            return wrong

        limits = {}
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
            if decision_id in altered_decisions:
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("ATTEMPT_UNDER_ALTERED_DECISION:%s"
                                % attempt["EVENT_ID"])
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

            wrong = tuple_mismatches(attempt, decision)
            claimed_fp = attempt.get("DECISION_FINGERPRINT")
            if claimed_fp is not None and \
                    claimed_fp != decision.get("DECISION_FINGERPRINT"):
                wrong.append("DECISION_FINGERPRINT")
            if wrong:
                self._counters["TARGET_TUPLE_MISMATCH_COUNT"] += 1
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("TARGET_TUPLE_MISMATCH:%s:%s"
                                % (attempt["EVENT_ID"],
                                   ",".join(sorted(wrong))))

            if decision_id not in limits:
                limits[decision_id] = authorized_limit(decision)
            used = seen_attempts_for_decision.setdefault(decision_id, [])
            used.append(attempt)
            if len(used) > limits[decision_id]:
                self._counters[
                    "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                findings.append("ATTEMPT_BEYOND_DECISION_LIMIT:%s"
                                % attempt["EVENT_ID"])
            policy = decision.get("RETRY_POLICY")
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
            decision = decisions.get(success.get("DECISION_ID"))
            if decision is None:
                self._counters["TRANSPORT_REAUTHORIZATION_MISSING_COUNT"] += 1
                findings.append("SUCCESS_WITHOUT_AUTHORIZING_DECISION:%s"
                                % success["EVENT_ID"])
            else:
                if linked and linked[0].get("DECISION_ID") != \
                        success.get("DECISION_ID"):
                    self._counters[
                        "TRANSPORT_DECISION_ATTEMPT_BINDING_GAP_COUNT"] += 1
                    findings.append("SUCCESS_DECISION_MISMATCH:%s"
                                    % success["EVENT_ID"])
                wrong = tuple_mismatches(success, decision)
                if wrong:
                    self._counters["TARGET_TUPLE_MISMATCH_COUNT"] += 1
                    findings.append("TARGET_TUPLE_MISMATCH:%s:%s"
                                    % (success["EVENT_ID"],
                                       ",".join(sorted(wrong))))

        for branch in branches:
            success_id = branch.get("SUCCESS_ID", UNKNOWN)
            if success_id == "INDEPENDENTLY_MEASURED":
                continue
            linked = [s for s in successes if s["EVENT_ID"] == success_id]
            if len(linked) != 1:
                self._counters["TRANSPORT_PUSH_OUTCOME_UNLINKED_COUNT"] += 1
                findings.append("BRANCH_NOT_LINKED_TO_SUCCESS:%s"
                                % branch["EVENT_ID"])
            else:
                decision = decisions.get(linked[0].get("DECISION_ID"))
                if decision is not None:
                    wrong = tuple_mismatches(branch, decision)
                    if wrong:
                        self._counters["TARGET_TUPLE_MISMATCH_COUNT"] += 1
                        findings.append("TARGET_TUPLE_MISMATCH:%s:%s"
                                        % (branch["EVENT_ID"],
                                           ",".join(sorted(wrong))))

        for observation in observations:
            if observation.get("READ_ONLY") is not True:
                findings.append("OBSERVATION_NOT_READ_ONLY:%s"
                                % observation["EVENT_ID"])
            if observation.get("BRANCH_EVENT_ID") not in \
                    {b["EVENT_ID"] for b in branches}:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("OBSERVATION_WITHOUT_BRANCH_EVENT:%s"
                                % observation["EVENT_ID"])

        for consumption in consumptions:
            if consumption.get("AUTHORITY_BINDING_STATUS") != "BLOCKED":
                findings.append("QA_CONSUMPTION_CLAIMS_BINDING:%s"
                                % consumption["EVENT_ID"])
            if consumption.get("OBSERVATION_ID") not in \
                    {o["EVENT_ID"] for o in observations}:
                self._counters["TRANSPORT_PHASE_EVENT_OMISSION_COUNT"] += 1
                findings.append("QA_CONSUMPTION_WITHOUT_OBSERVATION:%s"
                                % consumption["EVENT_ID"])

        # V07-AC-04: lifecycle chronology over semantically known times.
        def when(event):
            return parse_canonical_utc(event.get("AT"))

        for attempt in attempts:
            decision = decisions.get(attempt.get("DECISION_ID"))
            t_attempt = when(attempt)
            if decision is not None:
                t_decision = when(decision)
                if t_decision and t_attempt and t_attempt < t_decision:
                    self._counters["CHRONOLOGY_VIOLATION_COUNT"] += 1
                    findings.append("CHRONOLOGY_VIOLATION:%s:before_decision"
                                    % attempt["EVENT_ID"])
            ended = parse_canonical_utc(attempt.get("ENDED_AT"))
            if t_attempt and ended and ended < t_attempt:
                self._counters["CHRONOLOGY_VIOLATION_COUNT"] += 1
                findings.append("CHRONOLOGY_VIOLATION:%s:ends_before_start"
                                % attempt["EVENT_ID"])
        for outcome in failures + successes:
            attempt = next((a for a in attempts
                            if a["EVENT_ID"] == outcome.get("ATTEMPT_ID")),
                           None)
            if attempt is not None:
                t_outcome, t_attempt = when(outcome), when(attempt)
                if t_outcome and t_attempt and t_outcome < t_attempt:
                    self._counters["CHRONOLOGY_VIOLATION_COUNT"] += 1
                    findings.append("CHRONOLOGY_VIOLATION:%s:before_attempt"
                                    % outcome["EVENT_ID"])

        return {
            "findings": findings,
            "counters": self.read_counters(),
            "authority_chain_complete": not findings,
            "ledger_hash": self.ledger_hash(),
        }

    # -- accounting derived ONLY from events --------------------------------

    def accounting(self):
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
        acct = self.accounting()
        return (acct["SUCCESSFUL_REMOTE_PUSH_COUNT"]
                + acct["FAILED_REMOTE_PUSH_ATTEMPT_COUNT"]
                == acct["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"])

    def summary_reconciles(self, summary):
        """V07-AC-03: a caller-supplied summary is cross-checked against the
        event-derived truth. Disagreement is a measured failure; the count is
        never repaired to match the summary."""
        derived = self.accounting()
        mismatches = []
        if not isinstance(summary, dict):
            self._counters["SUMMARY_LEDGER_MISMATCH_COUNT"] += 1
            return ["SUMMARY_MALFORMED"]
        for name, truth in derived.items():
            if name in summary and summary[name] != truth:
                mismatches.append("SUMMARY_LEDGER_MISMATCH:%s:%r!=%d"
                                  % (name, summary[name], truth))
        if mismatches:
            self._counters["SUMMARY_LEDGER_MISMATCH_COUNT"] += len(mismatches)
        return mismatches

    # -- durable contract (V07-TR-004 / V07-AC-06) --------------------------

    def persist(self, directory, manifest_created_at):
        """Write the complete event stream durably: canonical JSONL, a
        manifest, and SHA-256 coverage of every ledger file. The timestamp is
        caller-measured; this module never reads a clock."""
        created = manifest_created_at \
            if parse_canonical_utc(manifest_created_at) else UNKNOWN
        os.makedirs(directory, exist_ok=True)
        jsonl_path = os.path.join(directory, LEDGER_FILE)
        with open(jsonl_path, "w") as handle:
            for event in self._events:
                handle.write(_canonical_json(event) + "\n")
        manifest = {
            "LEDGER_FORMAT": LEDGER_FORMAT,
            "EVENT_COUNT": len(self._events),
            "GENESIS": self.GENESIS,
            "LEDGER_HASH": self.ledger_hash(),
            "CREATED_AT": created,
            "FILES": [LEDGER_FILE],
            "NON_AUTHORITY_STATEMENT":
                "Transport evidence only; never GDM authority.",
        }
        manifest_path = os.path.join(directory, MANIFEST_FILE)
        with open(manifest_path, "w") as handle:
            handle.write(json.dumps(manifest, indent=2, sort_keys=True))
            handle.write("\n")
        with open(os.path.join(directory, SHA_FILE), "w") as handle:
            for name in (LEDGER_FILE, MANIFEST_FILE):
                digest = hashlib.sha256(
                    open(os.path.join(directory, name), "rb").read()
                ).hexdigest()
                handle.write("%s  %s\n" % (digest, name))
        return manifest

    @classmethod
    def load(cls, directory):
        """Reload a persisted ledger, fail-closed. Verifies file hashes
        against the SHA file, the manifest count and hash, each event's
        sequence, PREV_HASH linkage and EVENT_HASH recomputation. Any
        mismatch raises TransportLedgerError: corruption never becomes a
        zero count or a green reconciliation."""
        sha_path = os.path.join(directory, SHA_FILE)
        manifest_path = os.path.join(directory, MANIFEST_FILE)
        jsonl_path = os.path.join(directory, LEDGER_FILE)
        for path in (sha_path, manifest_path, jsonl_path):
            if not os.path.isfile(path):
                raise TransportLedgerError("LEDGER_FILE_MISSING:%s"
                                           % os.path.basename(path))
        for line in open(sha_path).read().splitlines():
            if not line.strip():
                continue
            digest, name = line[:64], line[66:]
            actual = hashlib.sha256(
                open(os.path.join(directory, name), "rb").read()).hexdigest()
            if actual != digest:
                raise TransportLedgerError("LEDGER_FILE_TAMPERED:%s" % name)
        manifest = json.loads(open(manifest_path).read())
        if manifest.get("LEDGER_FORMAT") != LEDGER_FORMAT:
            raise TransportLedgerError("LEDGER_FORMAT_MISMATCH")
        lines = [ln for ln in open(jsonl_path).read().splitlines()
                 if ln.strip()]
        if len(lines) != manifest.get("EVENT_COUNT"):
            raise TransportLedgerError("EVENT_COUNT_MISMATCH")
        ledger = cls()
        prev = cls.GENESIS
        for index, line in enumerate(lines):
            event = json.loads(line)
            if event.get("SEQ") != index:
                raise TransportLedgerError("SEQUENCE_MISMATCH:%d" % index)
            if event.get("PREV_HASH") != prev:
                raise TransportLedgerError("HASH_CHAIN_BROKEN:%d" % index)
            payload = {k: v for k, v in event.items() if k != "EVENT_HASH"}
            if _hash_event(payload, prev) != event.get("EVENT_HASH"):
                raise TransportLedgerError("EVENT_HASH_MISMATCH:%d" % index)
            if event.get("EVENT_ID") in ledger._ids:
                raise TransportLedgerError("DUPLICATE_EVENT_ID_ON_DISK")
            ledger._events.append(event)
            ledger._ids.add(event.get("EVENT_ID"))
            prev = event.get("EVENT_HASH")
        if prev != manifest.get("LEDGER_HASH"):
            raise TransportLedgerError("LEDGER_HASH_MISMATCH")
        return ledger

    def readback_verify(self, directory):
        """Prove the persisted artifact reproduces THIS ledger: count,
        order, event hashes and final hash. Returns (ok, mismatches)."""
        try:
            reloaded = TransportEventLedger.load(directory)
        except TransportLedgerError as error:
            return False, ["READBACK_FAILED:%s" % error]
        mismatches = []
        if len(reloaded._events) != len(self._events):
            mismatches.append("EVENT_COUNT")
        else:
            for mine, theirs in zip(self._events, reloaded._events):
                if mine != theirs:
                    mismatches.append("EVENT_BYTES:%s" % mine["EVENT_ID"])
        if reloaded.ledger_hash() != self.ledger_hash():
            mismatches.append("LEDGER_HASH")
        return (not mismatches), mismatches
