"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.9 EVIDENCE TRUST CORE.

Carried UNMODIFIED into the v0.9 package so the preserved v0.6/v0.7/v0.8
regression suites keep running against their original target. This is NOT
the v0.9 evidence model: Codex v0.9 measured that this design accepts a
coherent ledger rollback, a persisted/memory mismatch, unbound successes,
future timestamps, and lets malformed JSON escape as an exception. The v0.9
trust core is evidence_core_v09.py + lifecycle_v09.py, a new namespace.
v0.8 records are historical evidence only and are never migrated.
Do not extend this module.
"""

"""GDM v0.8 transport lifecycle over the authenticated ledger.

A thin, owner-held orchestration layer on ledger_v08: it builds a complete
lifecycle (decision -> preparation -> attempt -> outcome -> branch ->
observation -> QA consumption) where EVERY event carries the mandatory
binding envelope and the authenticated checkpoint advances on each append.

The joint protocol reconcile() is the single evidence entry point. Its
authority surface is degenerate by construction (handoff 4): AUTHORITY_EFFECT
is the constant NONE and LIVE_GDM_AUTHORITY_BINDING the constant BLOCKED for
every input, including a fully valid authenticated ledger. Transport evidence
is never GDM authority.

Pure and deterministic given its inputs.
"""

import copy
import datetime

import ledger_v08 as L

AUTHORITY_EFFECT = "NONE"
LIVE_GDM_AUTHORITY_BINDING = "BLOCKED"


def _p(ts):
    return L.parse_canonical_utc(ts)


def reconcile(ledger, directory, ledger_id, epoch, root_key, root_key_id,
              expected_last_seq=None, summary=None):
    """Fail-closed joint reconciliation of authenticated transport evidence.

    Runs the authenticated verifier (the trust root), then the lifecycle,
    binding, chronology and accounting checks over the in-memory events.
    Returns a report; `acceptable` is True only when the authenticated root
    verifies AND no lifecycle finding is produced. Nothing here is an
    authority decision.
    """
    report = {
        "AUTHORITY_EFFECT": AUTHORITY_EFFECT,
        "LIVE_GDM_AUTHORITY_BINDING": LIVE_GDM_AUTHORITY_BINDING,
        "findings": [],
        "accounting": {},
        "authenticated": False,
        "acceptable": False,
    }
    root = L.verify(directory, ledger_id, epoch, root_key, root_key_id,
                    0, expected_last_seq)
    report["authenticated"] = root["acceptable"]
    report["findings"].extend("ROOT:%s" % f for f in root["findings"])

    events = ledger.events()
    findings = _lifecycle_findings(events)
    report["findings"].extend(findings)
    report["accounting"] = _accounting(events)

    if summary is not None:
        report["findings"].extend(_summary_mismatches(events, summary))

    report["acceptable"] = root["acceptable"] and not findings and \
        not (summary is not None and _summary_mismatches(events, summary))
    return report


def _lifecycle_findings(events):
    """Binding completeness, target equality, chronology, attempt terminality
    and retry rules over the in-memory events. Every event is fully bound by
    construction of the ledger, so these are the cross-event relations."""
    findings = []
    by_type = {}
    decisions = {}
    for event in events:
        by_type.setdefault(event["EVENT_TYPE"], []).append(event)
        if event["EVENT_TYPE"] == L.DECISION_BOUND:
            decisions[event["DECISION_ID"]] = event

    # every event's decision fingerprint and tuple must match its decision
    for event in events:
        decision = decisions.get(event["DECISION_ID"])
        if decision is None:
            findings.append("EVENT_WITHOUT_DECISION:%s" % event["EVENT_ID"])
            continue
        if event["DECISION_FINGERPRINT"] != decision["DECISION_FINGERPRINT"]:
            findings.append("DECISION_FINGERPRINT_MISMATCH:%s"
                            % event["EVENT_ID"])
        if event["TARGET_TUPLE"] != decision["TARGET_TUPLE"]:
            findings.append("TARGET_TUPLE_MISMATCH:%s" % event["EVENT_ID"])

    # attempt terminality (handoff 8.1)
    attempts = {e["PAYLOAD"].get("ATTEMPT_ID"): e
                for e in by_type.get(L.PUSH_ATTEMPT, [])}
    for attempt_id, attempt in attempts.items():
        outcomes = [e for e in by_type.get(L.PUSH_FAILURE, [])
                    + by_type.get(L.PUSH_SUCCESS, [])
                    if e["PAYLOAD"].get("ATTEMPT_ID") == attempt_id]
        if len(outcomes) != 1:
            findings.append("ATTEMPT_TERMINAL_OUTCOME_COUNT:%s:%d"
                            % (attempt_id, len(outcomes)))

    # retry rule (handoff 8.1): a second attempt after a recorded failure
    # requires a RETRY_ENTITLED decision or a NEW decision recorded before it.
    ordered_attempts = [e for e in events if e["EVENT_TYPE"] == L.PUSH_ATTEMPT]
    failures_by_attempt = {e["PAYLOAD"].get("ATTEMPT_ID")
                           for e in by_type.get(L.PUSH_FAILURE, [])}
    seen_for_decision = {}
    for attempt in ordered_attempts:
        decision = decisions.get(attempt["DECISION_ID"])
        used = seen_for_decision.setdefault(attempt["DECISION_ID"], [])
        prior_failed = any(a["PAYLOAD"].get("ATTEMPT_ID")
                           in failures_by_attempt for a in used)
        used.append(attempt)
        policy = decision["PAYLOAD"].get("RETRY_POLICY") if decision else None
        if policy is None and decision is not None:
            policy = decision.get("RETRY_POLICY")
        if prior_failed and policy != L.RETRY_ENTITLED:
            findings.append("REAUTHORIZATION_MISSING:%s" % attempt["EVENT_ID"])
        # attempt-limit: derived from the decision snapshot's bounded int
        limit = None
        if decision is not None:
            limit = decision["PAYLOAD"].get("ATTEMPT_LIMIT")
        if L.exact_bounded_int(limit, L.MAX_ATTEMPT_LIMIT) and \
                len(used) > limit:
            findings.append("ATTEMPT_BEYOND_DECISION_LIMIT:%s"
                            % attempt["EVENT_ID"])

    # one success -> one branch (handoff 8.1)
    successes = by_type.get(L.PUSH_SUCCESS, [])
    branches = by_type.get(L.REMOTE_BRANCH_CREATION, [])
    for success in successes:
        linked = [b for b in branches
                  if b["PAYLOAD"].get("SUCCESS_ID") == success["EVENT_ID"]]
        if len(linked) > 1:
            findings.append("SUCCESS_REUSED_FOR_BRANCH:%s"
                            % success["EVENT_ID"])

    # chronology (handoff 9.2): SEQ order is authoritative; timestamps must be
    # non-decreasing across the causal lifecycle.
    prev_time = None
    for event in events:
        t = _p(event["AT"])
        if t is None:
            findings.append("CHRONOLOGY_UNKNOWN_TIME:%s" % event["EVENT_ID"])
            continue
        if prev_time is not None and t < prev_time:
            findings.append("CHRONOLOGY_VIOLATION:%s" % event["EVENT_ID"])
        prev_time = t

    return findings


def _accounting(events):
    attempts = {e["PAYLOAD"].get("ATTEMPT_ID")
                for e in events if e["EVENT_TYPE"] == L.PUSH_ATTEMPT}
    failed = {e["PAYLOAD"].get("ATTEMPT_ID")
              for e in events if e["EVENT_TYPE"] == L.PUSH_FAILURE
              and e["PAYLOAD"].get("ATTEMPT_ID") in attempts}
    succeeded = {e["PAYLOAD"].get("ATTEMPT_ID")
                 for e in events if e["EVENT_TYPE"] == L.PUSH_SUCCESS
                 and e["PAYLOAD"].get("ATTEMPT_ID") in attempts}
    branches = [e for e in events
                if e["EVENT_TYPE"] == L.REMOTE_BRANCH_CREATION]
    success_ids = {e["EVENT_ID"] for e in events
                   if e["EVENT_TYPE"] == L.PUSH_SUCCESS}
    branch_only = [b for b in branches
                   if b["PAYLOAD"].get("SUCCESS_ID") not in success_ids]
    return {
        "TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": len(attempts),
        "SUCCESSFUL_REMOTE_PUSH_COUNT": len(succeeded),
        "FAILED_REMOTE_PUSH_ATTEMPT_COUNT": len(failed),
        "REMOTE_BRANCH_CREATE_COUNT": len(branches),
        "EXTERNAL_WRITE_COUNT": len(succeeded) + len(branch_only),
    }


def _summary_mismatches(events, summary):
    if type(summary) is not dict:
        return ["SUMMARY_MALFORMED"]
    truth = _accounting(events)
    return ["SUMMARY_LEDGER_MISMATCH:%s" % name
            for name, value in truth.items()
            if name in summary and summary[name] != value]
