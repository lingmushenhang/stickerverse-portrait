"""GDM v0.10 closed-world lifecycle and accounting.

Handoff invariant 4: "Lifecycle, accounting, binding, chronology, and
downstream consumption use only the exact verified bundle represented by the
owner-held snapshot handle."

Every entry point here takes an OPAQUE HANDLE and nothing else. A caller
dict, event list, or deserialised copy is refused as non-authoritative
(V10-SNAP-02) -- there is no code path that reads events from anywhere but
`snapshot_v101.resolve()`.
"""

import owner_capability_v101 as OC
import policy_v101 as POL
import snapshot_v101 as SNAP

DECISION_ALREADY_CONSUMED = "DECISION_ALREADY_CONSUMED"
SINGLE_USE_VIOLATION = "SINGLE_USE_VIOLATION"
CHRONOLOGY_VIOLATION = "CHRONOLOGY_VIOLATION"
ACCOUNTING_MISMATCH = "ACCOUNTING_MISMATCH"

ATTEMPT_TYPES = ("PUSH_ATTEMPT",)
SUCCESS_TYPES = ("PUSH_SUCCESS",)
WRITE_TYPES = ("PUSH_SUCCESS", "REMOTE_BRANCH_CREATION")


def validate_events(handle):
    """Closed-world semantic validation over the sealed event stream."""
    record, findings = SNAP.resolve(handle)
    if findings:
        return findings
    events = record["EVENT_STREAM"]
    out = []
    previous = None
    seen_events = set()
    seen_requests = set()
    spent_scopes = set()
    for envelope in events:
        event_id = envelope["EVENT_ID"]
        if event_id in seen_events:
            out.append("DUPLICATE_EVENT_ID:%s" % event_id)
        seen_events.add(event_id)
        if envelope["REQUEST_ID"] in seen_requests:
            out.append("DUPLICATE_REQUEST_ID:%s" % envelope["REQUEST_ID"])
        seen_requests.add(envelope["REQUEST_ID"])
        moment = POL.parse_canonical_utc(envelope["RECORDED_AT"])
        if moment is None:
            out.append("TIMESTAMP_INVALID:%s" % event_id)
        elif previous is not None and moment < previous:
            out.append("%s:%s" % (CHRONOLOGY_VIOLATION, event_id))
        else:
            previous = moment if moment is not None else previous
        if envelope["LEDGER_EPOCH"] != record["LEDGER_EPOCH"]:
            out.append("EVENT_EPOCH_MISMATCH:%s" % event_id)
        # SINGLE_USE: one authoritative consumption per decision scope
        scope_digest = envelope["DECISION_SCOPE_DIGEST"]
        if envelope["EVENT_TYPE"] in SUCCESS_TYPES:
            if scope_digest in spent_scopes:
                out.append("%s:%s" % (DECISION_ALREADY_CONSUMED, event_id))
            spent_scopes.add(scope_digest)
    return out


def accounting(handle):
    """Counters derived ONLY from the sealed stream. Returns (counts, err)."""
    record, findings = SNAP.resolve(handle)
    if findings:
        return None, findings
    events = record["EVENT_STREAM"]
    counts = {
        "TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": 0,
        "SUCCESSFUL_REMOTE_PUSH_COUNT": 0,
        "FAILED_REMOTE_PUSH_ATTEMPT_COUNT": 0,
        "REMOTE_BRANCH_CREATE_COUNT": 0,
        "EXTERNAL_WRITE_COUNT": 0,
        "EVENT_COUNT": len(events),
    }
    for envelope in events:
        kind = envelope["EVENT_TYPE"]
        if kind in ATTEMPT_TYPES:
            counts["TOTAL_REMOTE_PUSH_ATTEMPT_COUNT"] += 1
        if kind in SUCCESS_TYPES:
            counts["SUCCESSFUL_REMOTE_PUSH_COUNT"] += 1
        if kind == "PUSH_FAILURE":
            counts["FAILED_REMOTE_PUSH_ATTEMPT_COUNT"] += 1
        if kind == "REMOTE_BRANCH_CREATION":
            counts["REMOTE_BRANCH_CREATE_COUNT"] += 1
        if kind in WRITE_TYPES:
            counts["EXTERNAL_WRITE_COUNT"] += 1
    return counts, []


def reconcile(handle, summary=None):
    """Full lifecycle report bound to one opaque snapshot handle.

    TOTAL: v0.10 finding F24 showed `sorted(summary.items())` raised on a
    non-mapping summary, contradicting the contract's "never raises" claim.
    v0.10.1 type-checks `summary` and wraps the whole body."""
    try:
        return _reconcile(handle, summary)
    except Exception:
        return {"status": "UNKNOWN", "findings": ["RECONCILE_CONTAINED"],
                "accounting": None, "snapshot_digest": None,
                "acceptable": False,
                "AUTHORITY_EFFECT": "NONE",
                "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
                "ROOT_AUTHORITY_PROVENANCE_GAP": "YES", "P4": "FROZEN"}


def _reconcile(handle, summary=None):
    report = {
        "status": "UNKNOWN",
        "findings": [],
        "accounting": None,
        "snapshot_digest": None,
        "AUTHORITY_EFFECT": "NONE",
        "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
        "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
        "P4": "FROZEN",
    }
    view, findings = SNAP.projection(handle)
    if findings:
        report["findings"] = findings
        report["status"] = "REJECT"
        return report
    report["snapshot_digest"] = view["SNAPSHOT_DIGEST"]
    report["COMMIT_VERSION"] = view["COMMIT_VERSION"]
    report["LEDGER_EPOCH"] = view["LEDGER_EPOCH"]
    report["POLICY_DIGEST"] = view["POLICY_DIGEST"]

    semantic = validate_events(handle)
    counts, err = accounting(handle)
    if err:
        report["findings"] = err
        report["status"] = "REJECT"
        return report
    report["accounting"] = counts
    if summary is not None and type(summary) is not dict:
        semantic.append("ACCOUNTING_SUMMARY_INVALID")
        summary = None
    if summary is not None:
        for key, claimed in sorted(summary.items()):
            if counts.get(key) != claimed:
                semantic.append("%s:%s" % (ACCOUNTING_MISMATCH, key))
    # v0.10.1 correction for finding F18: `reconcile` is a public consumer
    # API and previously returned status="VERIFIED" with findings=[] and NO
    # acceptance field, which reads as approval. Acceptance is now stated
    # explicitly on every reconcile report, from the SEALED custody gate.
    custody = POL.sealed_custody_blockers()
    report["findings"] = semantic + custody
    report["structurally_verified"] = not semantic
    report["acceptable"] = (not semantic) and not custody
    report["status"] = "REJECT" if semantic else "VERIFIED"
    return report


def state_digest(handle):
    view, findings = SNAP.projection(handle)
    return None if findings else OC._h("GDM-V10-LIFECYCLE",
                                       view["SNAPSHOT_DIGEST"])
