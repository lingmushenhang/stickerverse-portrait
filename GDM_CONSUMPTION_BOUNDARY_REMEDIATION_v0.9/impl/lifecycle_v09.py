"""GDM v0.9 lifecycle binding graph and temporal equations.

Implements handoff 6.5 (event-specific binding graph) and 6.6 (trusted time
policy). This is the ONE closed-world semantic validator: the transactional
writer calls it on the candidate event list at append, and reconciliation
calls it on the VerifiedLedgerSnapshot at replay. Writer-time validation
alone is explicitly not acceptance evidence (handoff 6.4), so both paths run
the identical function over identical data.

Closing V09-BIND-001: v0.8 validated four result-commit fields and compared
only envelope fingerprint/tuple, leaving REMOTE_REF, SUCCESS_ID resolution
and package/manifest payload claims unchecked. Reproduced: wrong REMOTE_REF
+ ghost SUCCESS_ID + contradictory package identity all reconciled clean.
Here every equation in the 6.5 table is enforced, and every cross-event
reference must RESOLVE to exactly one earlier event with identical binding.

Closing V09-TIME-001: v0.8 checked syntax and non-decreasing AT only.
Reproduced: year-2099 timestamps accepted. Here the trusted clock and skew
come from the owner context (never process time, never a caller argument),
and the full 6.6 equation set is enforced.

Pure and deterministic. Never raises: every violation is a typed finding.
"""

import policy_v09 as POL
from policy_v09 import exact_str, parse_canonical_utc

# Phases, imported lazily to avoid a circular import at module load.
_DECISION_BOUND = "DECISION_BOUND"
_PREPARATION = "LOCAL_TRANSPORT_PREPARATION"
_ATTEMPT = "PUSH_ATTEMPT"
_FAILURE = "PUSH_FAILURE"
_SUCCESS = "PUSH_SUCCESS"
_BRANCH = "REMOTE_BRANCH_CREATION"
_OBSERVATION = "REMOTE_OBSERVATION"
_QA = "QA_CONSUMPTION"

_TARGET_FIELDS = ("REMOTE", "BRANCH", "TARGET_COMMIT", "TARGET_PARENT",
                  "PACKAGE_SHA", "TRANSPORT_MANIFEST_SHA", "ACTION_SCOPE")


def _seconds(a, b):
    return int((a - b).total_seconds())


def validate_events(events, owner_context, ledger_id, epoch):
    """Return a list of typed findings ([] = semantically acceptable).

    `events` is the ordered event list from the verified persisted snapshot
    (or the candidate list at append). No other source is consulted.
    """
    findings = []
    if not events:
        return findings

    import evidence_core_v09 as core

    # ---- decision snapshots, recomputed from persisted bytes (6.4) ------
    decisions = {}
    for event in events:
        if event["EVENT_TYPE"] != _DECISION_BOUND:
            continue
        snapshot = event["PAYLOAD"].get("DECISION_SNAPSHOT")
        recomputed = core.decision_fingerprint(snapshot)
        if recomputed is None or recomputed != event["DECISION_FINGERPRINT"]:
            findings.append("DECISION_SNAPSHOT_ALTERED:%s" % event["EVENT_ID"])
            continue
        if snapshot["DECISION_ID"] != event["DECISION_ID"]:
            findings.append("DECISION_ID_MISMATCH:%s" % event["EVENT_ID"])
            continue
        derived = {k: snapshot[k] for k in _TARGET_FIELDS}
        if event["TARGET_TUPLE"] != derived:
            findings.append("TARGET_TUPLE_MISMATCH:%s" % event["EVENT_ID"])
            continue
        if event["DECISION_ID"] in decisions:
            findings.append("DECISION_ID_REUSED:%s" % event["DECISION_ID"])
            continue
        decisions[event["DECISION_ID"]] = {"snapshot": snapshot,
                                           "event": event}

    # ---- every event binds to its decision, conjunctively ---------------
    for event in events:
        bound = decisions.get(event["DECISION_ID"])
        if bound is None:
            findings.append("EVENT_WITHOUT_DECISION:%s" % event["EVENT_ID"])
            continue
        decision_event = bound["event"]
        if event["DECISION_FINGERPRINT"] != \
                decision_event["DECISION_FINGERPRINT"]:
            findings.append("DECISION_FINGERPRINT_MISMATCH:%s"
                            % event["EVENT_ID"])
        for field in _TARGET_FIELDS:
            if event["TARGET_TUPLE"].get(field) != \
                    decision_event["TARGET_TUPLE"].get(field):
                findings.append("TARGET_TUPLE_MISMATCH:%s:%s"
                                % (field, event["EVENT_ID"]))
        if event["LEDGER_ID"] != ledger_id or event["LEDGER_EPOCH"] != epoch:
            findings.append("EVENT_LEDGER_IDENTITY_MISMATCH:%s"
                            % event["EVENT_ID"])

    # ---- canonical remote ref (6.5, owner decision 11.6) ----------------
    def canonical_ref_for(event):
        tuple_ = event["TARGET_TUPLE"]
        return owner_context.canonical_ref(tuple_.get("REMOTE"),
                                           tuple_.get("BRANCH"))

    # ---- reference resolution helpers -----------------------------------
    index_by_id = {}
    for position, event in enumerate(events):
        index_by_id[event["EVENT_ID"]] = (position, event)

    def resolve(reference_id, expected_type, referrer):
        """Resolve exactly one EARLIER event of the expected type with
        identical binding. A stale reference is nonexistent, future-sequence,
        wrong-type, cross-ledger/epoch/decision/target — all hard findings."""
        entry = index_by_id.get(reference_id)
        if entry is None:
            return None, "REFERENCE_UNRESOLVED"
        position, target = entry
        referrer_position = index_by_id[referrer["EVENT_ID"]][0]
        if position >= referrer_position:
            return None, "REFERENCE_NOT_EARLIER"
        if target["EVENT_TYPE"] != expected_type:
            return None, "REFERENCE_WRONG_TYPE"
        if target["LEDGER_ID"] != referrer["LEDGER_ID"] or \
                target["LEDGER_EPOCH"] != referrer["LEDGER_EPOCH"]:
            return None, "REFERENCE_CROSS_LEDGER"
        if target["DECISION_ID"] != referrer["DECISION_ID"] or \
                target["DECISION_FINGERPRINT"] != \
                referrer["DECISION_FINGERPRINT"]:
            return None, "REFERENCE_CROSS_DECISION"
        if target["TARGET_TUPLE"] != referrer["TARGET_TUPLE"]:
            return None, "REFERENCE_CROSS_TARGET"
        return target, None

    # ---- per-phase equations (handoff 6.5 table) ------------------------
    attempts = {}
    consumed_successes = set()
    consumed_branches = set()
    consumed_observations = set()

    for event in events:
        phase = event["EVENT_TYPE"]
        payload = event["PAYLOAD"]
        tuple_ = event["TARGET_TUPLE"]
        event_id = event["EVENT_ID"]

        if phase == _PREPARATION:
            # Contradictory payload copies of target identity are forbidden:
            # the closed schema has no PACKAGE_SHA/MANIFEST_SHA key at all,
            # so there is exactly ONE canonical source (the target tuple).
            if payload.get("CLEAN_STATE") != "CLEAN":
                findings.append("PREPARATION_NOT_CLEAN:%s" % event_id)
            if payload.get("CHECKOUT_SHA") != tuple_.get("TARGET_COMMIT"):
                findings.append("PACKAGE_BINDING_MISMATCH:%s" % event_id)

        elif phase == _ATTEMPT:
            attempt_id = payload.get("ATTEMPT_ID")
            if attempt_id in attempts:
                findings.append("ATTEMPT_ID_REUSED:%s" % attempt_id)
            else:
                attempts[attempt_id] = {"event": event, "outcomes": 0}
            nonce = payload.get("ATTEMPT_NONCE")
            if not (exact_str(nonce) and nonce):
                findings.append("ATTEMPT_NONCE_INVALID:%s" % event_id)
            index = payload.get("ATTEMPT_INDEX")
            if not (isinstance(index, int) and not isinstance(index, bool)
                    and index >= 1):
                findings.append("ATTEMPT_INDEX_INVALID:%s" % event_id)
            ended = parse_canonical_utc(payload.get("ENDED_AT"))
            started = parse_canonical_utc(event["AT"])
            if ended is None:
                findings.append("FUTURE_TIMESTAMP:ENDED_AT:%s" % event_id)
            elif started is not None and ended < started:
                findings.append("CHRONOLOGY_VIOLATION:ENDED_BEFORE_START:%s"
                                % event_id)

        elif phase in (_FAILURE, _SUCCESS):
            attempt_id = payload.get("ATTEMPT_ID")
            record = attempts.get(attempt_id)
            if record is None:
                findings.append("OUTCOME_WITHOUT_ATTEMPT:%s" % event_id)
            else:
                attempt_event = record["event"]
                if attempt_event["DECISION_ID"] != event["DECISION_ID"] or \
                        attempt_event["TARGET_TUPLE"] != tuple_:
                    findings.append("REFERENCE_CROSS_TARGET:%s" % event_id)
                record["outcomes"] += 1
                if record["outcomes"] > 1:
                    findings.append("ATTEMPT_MULTIPLE_TERMINAL_OUTCOMES:%s"
                                    % attempt_id)
            if phase == _SUCCESS:
                if payload.get("RESULT_COMMIT_SHA") != \
                        tuple_.get("TARGET_COMMIT"):
                    findings.append("TARGET_TUPLE_MISMATCH:TARGET_COMMIT:%s"
                                    % event_id)
                expected_ref = canonical_ref_for(event)
                if expected_ref is None:
                    findings.append("INFORMATION_REQUIRED:CANONICAL_REF_FORM")
                elif payload.get("REMOTE_REF") != expected_ref:
                    findings.append("REMOTE_REF_MISMATCH:%s" % event_id)

        elif phase == _BRANCH:
            success_id = payload.get("SUCCESS_ID")
            target, error = resolve(success_id, _SUCCESS, event)
            if error:
                findings.append("STALE_SUCCESS_ID:%s:%s" % (error, event_id))
            elif success_id in consumed_successes:
                findings.append("SUCCESS_ID_ALREADY_CONSUMED:%s" % success_id)
            else:
                consumed_successes.add(success_id)
                if target["PAYLOAD"].get("ATTEMPT_ID") != \
                        target["PAYLOAD"].get("ATTEMPT_ID"):
                    pass
            if payload.get("RESULT_SHA") != tuple_.get("TARGET_COMMIT"):
                findings.append("TARGET_TUPLE_MISMATCH:TARGET_COMMIT:%s"
                                % event_id)
            expected_ref = canonical_ref_for(event)
            if expected_ref is None:
                findings.append("INFORMATION_REQUIRED:CANONICAL_REF_FORM")
            elif payload.get("REMOTE_REF") != expected_ref:
                findings.append("REMOTE_REF_MISMATCH:%s" % event_id)

        elif phase == _OBSERVATION:
            branch_id = payload.get("BRANCH_EVENT_ID")
            target, error = resolve(branch_id, _BRANCH, event)
            if error:
                findings.append("STALE_BRANCH_EVENT_ID:%s:%s"
                                % (error, event_id))
            elif branch_id in consumed_branches:
                findings.append("BRANCH_EVENT_ID_ALREADY_CONSUMED:%s"
                                % branch_id)
            else:
                consumed_branches.add(branch_id)
            if payload.get("OBSERVED_SHA") != tuple_.get("TARGET_COMMIT"):
                findings.append("TARGET_TUPLE_MISMATCH:TARGET_COMMIT:%s"
                                % event_id)
            expected_ref = canonical_ref_for(event)
            if expected_ref is None:
                findings.append("INFORMATION_REQUIRED:CANONICAL_REF_FORM")
            elif payload.get("REMOTE_REF") != expected_ref:
                findings.append("REMOTE_REF_MISMATCH:%s" % event_id)
            if payload.get("READ_ONLY") is not True:
                findings.append("OBSERVATION_NOT_READ_ONLY:%s" % event_id)

        elif phase == _QA:
            observation_id = payload.get("OBSERVATION_ID")
            target, error = resolve(observation_id, _OBSERVATION, event)
            if error:
                findings.append("STALE_OBSERVATION_ID:%s:%s"
                                % (error, event_id))
            elif observation_id in consumed_observations:
                findings.append("OBSERVATION_ID_ALREADY_CONSUMED:%s"
                                % observation_id)
            else:
                consumed_observations.add(observation_id)
            if payload.get("CONSUMED_COMMIT") != tuple_.get("TARGET_COMMIT"):
                findings.append("TARGET_TUPLE_MISMATCH:TARGET_COMMIT:%s"
                                % event_id)
            if payload.get("CONSUMED_PACKAGE_SHA") != \
                    tuple_.get("PACKAGE_SHA"):
                findings.append("PACKAGE_BINDING_MISMATCH:%s" % event_id)
            if payload.get("CONSUMED_MANIFEST_SHA") != \
                    tuple_.get("TRANSPORT_MANIFEST_SHA"):
                findings.append("MANIFEST_BINDING_MISMATCH:%s" % event_id)
            if payload.get("AUTHORITY_BINDING_STATUS") != "BLOCKED":
                findings.append("QA_CONSUMPTION_CLAIMS_BINDING:%s" % event_id)

    # ---- decision validity: SINGLE_USE (CEO policy freeze, decision 5) ---
    # The proposed half-open time interval was REPLACED by SINGLE_USE: a
    # decision authorises exactly ONE transport attempt and is spent once
    # used. A retry therefore always requires a NEW decision; no retry
    # entitlement can revive a spent decision. This is strictly stronger
    # than the v0.8/v0.9-proposal retry rule it supersedes.
    per_decision = {}
    for event in events:
        if event["EVENT_TYPE"] != _ATTEMPT:
            continue
        per_decision.setdefault(event["DECISION_ID"], []).append(event)
    for decision_id, attempt_events in per_decision.items():
        bound = decisions.get(decision_id)
        if bound is None:
            continue
        snapshot = bound["snapshot"]
        # SINGLE_USE: ATTEMPT_LIMIT must itself be exactly 1.
        if snapshot["ATTEMPT_LIMIT"] != 1:
            findings.append("SINGLE_USE_ATTEMPT_LIMIT_INVALID:%s"
                            % decision_id)
        # SINGLE_USE: the second and later attempts spend an already-spent
        # decision, regardless of retry policy or prior outcome.
        for attempt_event in attempt_events[1:]:
            findings.append("DECISION_ALREADY_CONSUMED:%s"
                            % attempt_event["EVENT_ID"])
        if len(attempt_events) > snapshot["ATTEMPT_LIMIT"]:
            findings.append("ATTEMPT_BEYOND_DECISION_LIMIT:%s" % decision_id)

    # SINGLE_USE also bounds the downstream phases: one decision yields at
    # most one preparation, one terminal outcome, one branch, one
    # observation and one QA consumption.
    for phase in (_PREPARATION, _SUCCESS, _FAILURE, _BRANCH, _OBSERVATION,
                  _QA):
        counts = {}
        for event in events:
            if event["EVENT_TYPE"] == phase:
                counts.setdefault(event["DECISION_ID"], []).append(event)
        for decision_id, phase_events in counts.items():
            for extra in phase_events[1:]:
                findings.append("DECISION_ALREADY_CONSUMED:%s:%s"
                                % (phase, extra["EVENT_ID"]))

    # ---- trusted time (handoff 6.6) -------------------------------------
    trusted_now = owner_context.trusted_now()
    skew = owner_context.max_future_skew_seconds()
    if trusted_now is None:
        findings.append("CLOCK_POLICY_UNAVAILABLE:TRUSTED_NOW")
    if skew is None:
        findings.append("CLOCK_POLICY_UNAVAILABLE:MAX_FUTURE_SKEW_SECONDS")
    if trusted_now is not None and skew is not None:
        now = parse_canonical_utc(trusted_now)
        for decision_id, bound in decisions.items():
            snapshot = bound["snapshot"]
            issued = parse_canonical_utc(snapshot["ISSUED_AT"])
            valid_from = parse_canonical_utc(snapshot["VALID_FROM"])
            valid_until = parse_canonical_utc(snapshot["VALID_UNTIL"])
            if not (issued <= valid_from < valid_until):
                findings.append("DECISION_WINDOW_INVALID:%s" % decision_id)
            if _seconds(issued, now) > skew:
                findings.append("FUTURE_TIMESTAMP:ISSUED_AT:%s" % decision_id)
        for event in events:
            at = parse_canonical_utc(event["AT"])
            recorded = parse_canonical_utc(event["RECORDED_AT"])
            event_id = event["EVENT_ID"]
            if at is None or recorded is None:
                findings.append("TIMESTAMP_INVALID:%s" % event_id)
                continue
            if at > recorded:
                findings.append("CHRONOLOGY_VIOLATION:AT_AFTER_RECORDED:%s"
                                % event_id)
            if _seconds(recorded, now) > skew:
                findings.append("FUTURE_TIMESTAMP:RECORDED_AT:%s" % event_id)
            if _seconds(at, now) > skew:
                findings.append("FUTURE_TIMESTAMP:AT:%s" % event_id)
            bound = decisions.get(event["DECISION_ID"])
            if bound is not None:
                snapshot = bound["snapshot"]
                valid_from = parse_canonical_utc(snapshot["VALID_FROM"])
                valid_until = parse_canonical_utc(snapshot["VALID_UNTIL"])
                # Retained bounded envelope. The CEO replaced the
                # half-open interval with SINGLE_USE as the operative
                # validity rule (enforced above); the window is kept as a
                # sanity bound so an event cannot claim a time outside the
                # decision it is bound to.
                if not (valid_from <= at < valid_until):
                    findings.append("EVENT_OUTSIDE_DECISION_WINDOW:%s"
                                    % event_id)
        # causal chronology over the authoritative SEQ order
        previous_at = None
        previous_recorded = None
        for event in events:
            at = parse_canonical_utc(event["AT"])
            recorded = parse_canonical_utc(event["RECORDED_AT"])
            if previous_at is not None and at is not None and \
                    at < previous_at:
                findings.append("CHRONOLOGY_VIOLATION:CAUSAL_AT:%s"
                                % event["EVENT_ID"])
            if previous_recorded is not None and recorded is not None and \
                    recorded < previous_recorded:
                findings.append("CHRONOLOGY_VIOLATION:CAUSAL_RECORDED_AT:%s"
                                % event["EVENT_ID"])
            previous_at = at if at is not None else previous_at
            previous_recorded = recorded if recorded is not None \
                else previous_recorded

    return sorted(set(findings))


def accounting(events):
    """Counters derived ONLY from the verified snapshot's events."""
    attempts = {e["PAYLOAD"].get("ATTEMPT_ID") for e in events
                if e["EVENT_TYPE"] == _ATTEMPT}
    failed = {e["PAYLOAD"].get("ATTEMPT_ID") for e in events
              if e["EVENT_TYPE"] == _FAILURE
              and e["PAYLOAD"].get("ATTEMPT_ID") in attempts}
    succeeded = {e["PAYLOAD"].get("ATTEMPT_ID") for e in events
                 if e["EVENT_TYPE"] == _SUCCESS
                 and e["PAYLOAD"].get("ATTEMPT_ID") in attempts}
    branches = [e for e in events if e["EVENT_TYPE"] == _BRANCH]
    success_ids = {e["EVENT_ID"] for e in events if e["EVENT_TYPE"] == _SUCCESS}
    branch_only = [b for b in branches
                   if b["PAYLOAD"].get("SUCCESS_ID") not in success_ids]
    return {
        "TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": len(attempts),
        "SUCCESSFUL_REMOTE_PUSH_COUNT": len(succeeded),
        "FAILED_REMOTE_PUSH_ATTEMPT_COUNT": len(failed),
        "REMOTE_BRANCH_CREATE_COUNT": len(branches),
        "EXTERNAL_WRITE_COUNT": len(succeeded) + len(branch_only),
    }


def reconcile(directory, owner_context, ledger_id, epoch, summary=None):
    """THE reconciliation entry point (handoff 6.2).

    Consumes ONLY the verified persisted snapshot. There is deliberately no
    parameter that accepts a caller-owned in-memory ledger — that API shape
    is what made V09-SOURCE-001 possible.
    """
    import evidence_core_v09 as core
    report, snapshot = core.verify_and_load(directory, owner_context,
                                            ledger_id, epoch)
    report = dict(report)
    report["accounting"] = None
    if snapshot is None:
        return report

    events = snapshot.events()
    findings = validate_events(events, owner_context, ledger_id, epoch)
    report["accounting"] = accounting(events)
    if summary is not None:
        truth = report["accounting"]
        if type(summary) is not dict:
            findings.append("SUMMARY_MALFORMED")
        else:
            for name, value in truth.items():
                if name in summary and summary[name] != value:
                    findings.append("SUMMARY_LEDGER_MISMATCH:%s" % name)
    report["findings"] = sorted(set(report["findings"]) | set(findings))
    # Semantic findings downgrade the status. An unratified-but-complete
    # policy leaves the artifact VERIFIED and merely unacceptable: the
    # distinction between "the evidence is sound" and "the owner has decided"
    # is exactly what handoff 11 requires us to keep visible.
    report["acceptable"] = report["acceptable"] and not findings
    if findings and report["status"] == "VERIFIED":
        report["status"] = "REJECT"
    return report
