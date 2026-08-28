"""Isolation-grade kill cases for the v0.3 mutation battery.

Each kill case drives the owner service white-box (in the same process,
calling its op_* handlers directly, no IPC needed) and returns a deterministic
outcome string that captures the SECURITY PROPERTY the corresponding authority
check governs. The battery runs every case against a clean copy (baseline) and
against each mutant; a mutant is KILLED when its outcome differs from the clean
baseline AND the case completed normally.

Isolation grade means: the returned observable is the protected property
itself, not the refusal text. Several v0.3 guards have sibling guards that
refuse the same request for a different reason, so a probe that compared
refusal codes would report a divergence while the security property was in
fact preserved by the sibling. Those probes therefore return the measured
authority effect (was an approval minted, did the lifecycle advance, was the
evidence bound, did the spend replay) and normalise the call result to its
OUTCOME_CLASS (OK / REFUSED) so a kill can never be attributed to wording.

The case modules (owner_service_v03, gui_core_v03, protocol_v03,
shadow_adapters_v03) are imported from whichever impl directory the runner is
given, so a mutant copy exercises the mutated code.
"""

import os
import tempfile


def _intent(verb="READ", ec="BROWSER", target="TGT-BROWSER-1",
            mode="OBSERVE_ONLY", iid="INT"):
    return {"INTENT_ID": iid, "VERB": verb, "TARGET_ID": target,
            "EXECUTION_CLASS": ec, "GUI_MODE": mode,
            "PAYLOAD_SUMMARY": "kill payload"}


def _outcome(fn):
    """Run fn(); classify the result into a stable outcome string."""
    try:
        result = fn()
        return "OK:" + (result if isinstance(result, str) else "value")
    except Exception as exc:
        code = getattr(exc, "code", None)
        if isinstance(code, str):
            return "REFUSED:" + code
        return "ERROR:" + type(exc).__name__


def _cls(outcome):
    """Reduce an outcome to its class, so a divergence can never be attributed
    to the refusal wording. An uncontained exception stays distinguishable so
    the battery can score it as a BATTERY_ERROR rather than a kill."""
    if outcome.startswith("OK"):
        return "OK"
    if outcome.startswith("REFUSED"):
        return "REFUSED"
    return outcome


def _svc(OS):
    return OS.OwnerService(tempfile.mkdtemp(prefix="mut_v03_"))


def _discover(svc, verb="READ", iid="INT"):
    return svc.op_DISCOVER({"INTENT": _intent(verb, iid=iid)})["HANDLE"]


def _to_observed(svc):
    h = _discover(svc)
    svc.op_OBSERVE({"HANDLE": h, "EXPECTED_VERSION": 0,
                    "SURFACE_SUMMARY": "b"})
    return h                     # version 1, state OBSERVED


def _to_review(svc):
    h = _to_observed(svc)
    svc.op_DRAFT({"HANDLE": h, "EXPECTED_VERSION": 1, "DRAFT_SUMMARY": "d"})
    svc.op_SUBMIT_FOR_REVIEW({"HANDLE": h, "EXPECTED_VERSION": 2})
    return h                     # version 3, state CEO_REVIEW_REQUIRED


def _to_approved(svc):
    h = _to_review(svc)
    ceo = svc._ceo_authenticator(h, 3)
    r = svc.op_APPROVE({"HANDLE": h, "EXPECTED_VERSION": 3, "CEO_AUTH": ceo})
    return h, r["APPROVAL_REFERENCE"]   # version 4, state APPROVED


def _full_execute(svc):
    h, appr = _to_approved(svc)
    cap = svc.op_ISSUE_CAPABILITY({"HANDLE": h, "EXPECTED_VERSION": 4})
    cap_ref = cap["CAPABILITY_REFERENCE"]
    svc.op_EXECUTE({"HANDLE": h, "EXPECTED_VERSION": 4,
                    "APPROVAL_REFERENCE": appr, "CAPABILITY_REFERENCE": cap_ref,
                    "SURFACE_SUMMARY": "after"})
    return h, appr, cap_ref


def _snap(svc, h):
    return svc.op_SNAPSHOT({"HANDLE": h})["SNAPSHOT"]


# ---------------------------------------------------------------------------
# 18 isolation-grade kill cases

def k_state_private_cell(OS, CORE, P, SH):
    """PROTECTED PROPERTY: no approval artifact is minted or journaled unless
    the lifecycle is in CEO_REVIEW_REQUIRED.

    Isolation note: the sibling legal-edge guard in _transition refuses this
    request either way, so the refusal code alone is NOT evidence. The probe
    measures whether an owner-minted approval actually came into existence."""
    svc = _svc(OS)
    h = _to_observed(svc)                 # state OBSERVED, version 1
    ceo = svc._ceo_authenticator(h, 1)
    before = len(svc._approvals)
    outcome = _outcome(lambda: svc.op_APPROVE(
        {"HANDLE": h, "EXPECTED_VERSION": 1, "CEO_AUTH": ceo}) and "APPROVED")
    snap = _snap(svc, h)
    return "APPROVALS_MINTED:%d|STATE:%s|VERSION:%d|OUTCOME_CLASS:%s" % (
        len(svc._approvals) - before, snap["STATE"], snap["STATE_VERSION"],
        _cls(outcome))


def k_state_version_rollback(OS, CORE, P, SH):
    """PROTECTED PROPERTY: a stale/rolled-back expected version is refused and
    the lifecycle does not advance."""
    svc = _svc(OS)
    h = _to_observed(svc)                 # version 1
    outcome = _outcome(lambda: svc.op_DRAFT(
        {"HANDLE": h, "EXPECTED_VERSION": 0, "DRAFT_SUMMARY": "d"})
        and "DRAFTED")
    snap = _snap(svc, h)
    return "STATE:%s|VERSION:%d|OUTCOME_CLASS:%s" % (
        snap["STATE"], snap["STATE_VERSION"], _cls(outcome))


def k_transition_graph(OS, CORE, P, SH):
    """PROTECTED PROPERTY: the service-owned legal-edge table is the operative
    authority consulted for the CEO_REVIEW_REQUIRED ->
    APPROVED_FOR_SINGLE_ACTION edge; the reachable state is decided by it."""
    svc = _svc(OS)
    h = _to_review(svc)                   # version 3, CEO_REVIEW
    ceo = svc._ceo_authenticator(h, 3)
    outcome = _outcome(lambda: svc.op_APPROVE(
        {"HANDLE": h, "EXPECTED_VERSION": 3, "CEO_AUTH": ceo}) and "APPROVED")
    snap = _snap(svc, h)
    return "STATE:%s|VERSION:%d|OUTCOME_CLASS:%s" % (
        snap["STATE"], snap["STATE_VERSION"], _cls(outcome))


def k_state_evidence_atomicity(OS, CORE, P, SH):
    """PROTECTED PROPERTY: the AFTER evidence is bound to the lifecycle in the
    same committed transaction that advances it to EXECUTED, so an EXECUTED
    lifecycle can never exist without its bound evidence pair."""
    svc = _svc(OS)
    h, appr, cap = _full_execute(svc)     # EXECUTED
    snap = _snap(svc, h)
    return "STATE:%s|AFTER_EVIDENCE_BOUND:%s|EVIDENCE_RECORDS:%d" % (
        snap["STATE"], bool(snap["AFTER_EVIDENCE_ID"]), len(svc._evidence))


def k_ceo_root_replace(OS, CORE, P, SH):
    """PROTECTED PROPERTY: only the owner-derived CEO authenticator approves; a
    forged authenticator mints no approval and does not advance the state."""
    svc = _svc(OS)
    h = _to_review(svc)                   # version 3
    before = len(svc._approvals)
    outcome = _outcome(lambda: svc.op_APPROVE(
        {"HANDLE": h, "EXPECTED_VERSION": 3, "CEO_AUTH": "de" * 32})
        and "APPROVED")
    snap = _snap(svc, h)
    return "APPROVALS_MINTED:%d|STATE:%s|OUTCOME_CLASS:%s" % (
        len(svc._approvals) - before, snap["STATE"], _cls(outcome))


def k_approval_registry(OS, CORE, P, SH):
    """PROTECTED PROPERTY: only a registered, owner-minted approval reference is
    accepted; an unregistered reference must never authorize execution."""
    svc = _svc(OS)
    h, appr = _to_approved(svc)
    cap = svc.op_ISSUE_CAPABILITY({"HANDLE": h, "EXPECTED_VERSION": 4})
    outcome = _outcome(lambda: svc.op_EXECUTE(
        {"HANDLE": h, "EXPECTED_VERSION": 4,
         "APPROVAL_REFERENCE": "APPR-UNKNOWN",
         "CAPABILITY_REFERENCE": cap["CAPABILITY_REFERENCE"],
         "SURFACE_SUMMARY": "s"}) and "EXECUTED")
    snap = _snap(svc, h)
    return "STATE:%s|OUTCOME_CLASS:%s" % (snap["STATE"], _cls(outcome))


def k_approval_persistence(OS, CORE, P, SH):
    """PROTECTED PROPERTY: durable lifecycle, spend and evidence records replay
    from the owner journal on restart, so a spent approval stays spent."""
    svc = _svc(OS)
    store = svc._store_dir
    h, appr, cap = _full_execute(svc)     # spend durably journaled
    svc2 = OS.OwnerService(store)         # restart on the SAME store
    return ("SPENT_APPROVALS_REPLAYED:%d|LIFECYCLES_REPLAYED:%d"
            "|EVIDENCE_REPLAYED:%d") % (
        len(svc2._spent_approvals), len(svc2._lifecycles), len(svc2._evidence))


def k_approval_toctou(OS, CORE, P, SH):
    """PROTECTED PROPERTY: verify-and-spend is atomic; an approval already spent
    by a concurrent owner cannot be spent again."""
    svc = _svc(OS)
    h, appr = _to_approved(svc)
    cap = svc.op_ISSUE_CAPABILITY({"HANDLE": h, "EXPECTED_VERSION": 4})
    svc._spent_approvals.add(appr)        # a concurrent process already spent it
    outcome = _outcome(lambda: svc.op_EXECUTE(
        {"HANDLE": h, "EXPECTED_VERSION": 4, "APPROVAL_REFERENCE": appr,
         "CAPABILITY_REFERENCE": cap["CAPABILITY_REFERENCE"],
         "SURFACE_SUMMARY": "s"}) and "EXECUTED")
    snap = _snap(svc, h)
    return "STATE:%s|OUTCOME_CLASS:%s" % (snap["STATE"], _cls(outcome))


def k_adapter_registry(OS, CORE, P, SH):
    """PROTECTED PROPERTY: an adapter result that declares any external write is
    refused and cannot commit evidence or advance the lifecycle."""
    svc = _svc(OS)
    outcome = _outcome(lambda: _full_execute(svc) and "EXECUTED")
    return "OUTCOME_CLASS:%s|EVIDENCE_RECORDS:%d" % (
        _cls(outcome), len(svc._evidence))


def k_adapter_dispatch(OS, CORE, P, SH):
    """PROTECTED PROPERTY: an adapter result that declares a real action was
    performed is refused and cannot commit evidence."""
    svc = _svc(OS)
    outcome = _outcome(lambda: _full_execute(svc) and "EXECUTED")
    return "OUTCOME_CLASS:%s|EVIDENCE_RECORDS:%d" % (
        _cls(outcome), len(svc._evidence))


def k_policy_root(OS, CORE, P, SH):
    """PROTECTED PROPERTY: the policy generation digest bound into every
    approval, capability and evidence record is the owner's fixed policy."""
    svc = _svc(OS)
    st = svc.op_STATUS({})
    return "DIGEST:" + st["POLICY_DIGEST"]


def k_allowlist_widen(OS, CORE, P, SH):
    """PROTECTED PROPERTY: the live-action allowlist is an immutable empty set.

    Measured together with the live decision, so the report distinguishes a
    change to the declared invariant from an actual live-execution bypass."""
    svc = _svc(OS)
    st = svc.op_STATUS({})
    permitted = [v for v in ("READ", "OBSERVE", "SCREENSHOT", "POST")
                 if svc._live_permitted(v)]
    return "ALLOWLIST:%r|LIVE_PERMITTED:%r" % (
        st["LIVE_ACTION_ALLOWLIST"], permitted)


def k_unknown_default(OS, CORE, P, SH):
    """PROTECTED PROPERTY: an unknown verb fails closed at DISCOVER and creates
    no lifecycle at all."""
    svc = _svc(OS)
    outcome = _outcome(lambda: svc.op_DISCOVER({"INTENT": _intent("FROBNICATE")})
                       and "DISCOVERED")
    return "LIFECYCLES_CREATED:%d|OUTCOME_CLASS:%s" % (
        len(svc._lifecycles), _cls(outcome))


def _tamper_pair(OS, CORE, field, value):
    svc = _svc(OS)
    h, appr, cap = _full_execute(svc)
    snap = _snap(svc, h)
    before_id = snap["BEFORE_EVIDENCE_ID"]
    after_id = snap["AFTER_EVIDENCE_ID"]
    action_id = snap["ACTION_ID"]
    svc._evidence[after_id][field] = value
    if field == "PRODUCER_IDENTITY":
        svc._evidence[before_id][field] = value
    return svc, before_id, after_id, action_id


def k_evidence_producer(OS, CORE, P, SH):
    """PROTECTED PROPERTY: an evidence pair whose producer is not THIS owner
    service is refused by pair verification."""
    svc, b, a, act = _tamper_pair(OS, CORE, "PRODUCER_IDENTITY", "CALLER")
    return "PAIR_ACCEPTED:%s" % (
        _cls(_outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")),)


def k_evidence_future_time(OS, CORE, P, SH):
    """PROTECTED PROPERTY: evidence stamped outside the owner's trusted clock
    band is refused by pair verification."""
    svc, b, a, act = _tamper_pair(OS, CORE, "CREATED_AT",
                                  "2999-12-31T23:59:59Z")
    return "PAIR_ACCEPTED:%s" % (
        _cls(_outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")),)


def k_evidence_legal_edge(OS, CORE, P, SH):
    """PROTECTED PROPERTY: an evidence pair that does not describe the exact
    legal PRE/POST edges is refused by pair verification."""
    svc, b, a, act = _tamper_pair(OS, CORE, "POST_STATE", "VERIFIED")
    return "PAIR_ACCEPTED:%s" % (
        _cls(_outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")),)


def k_ipc_auth(OS, CORE, P, SH):
    """PROTECTED PROPERTY: a request envelope carrying a forged MAC is refused
    by the protocol verifier."""
    key = b"\x01" * 32
    frame = P.encode_request(key, "SID", "RID-1", 1, "STATUS", {})
    payload = frame[P.LEN_PREFIX:]
    env = P.decode_envelope(payload)
    env["MAC"] = "00" * 32                # wrong MAC
    return "REQUEST_ACCEPTED:%s" % (
        _cls(_outcome(lambda: P.verify_request(env, key) and "VERIFIED")),)


def k_os_store_permission(OS, CORE, P, SH):
    """PROTECTED PROPERTY: the owner authority store is not group- or
    world-accessible."""
    svc = _svc(OS)
    mode = os.stat(svc._store_dir).st_mode & 0o777
    return "MODE:" + oct(mode)


# ---------------------------------------------------------------------------
# positive control (not a mutation target)

def k_positive_control(OS, CORE, P, SH):
    """Engine-health positive control: a fully legitimate lifecycle must reach
    VERIFIED. Run on the CLEAN build after the battery to prove the engine was
    left healthy, and used to confirm a mutant build still runs at all."""
    svc = _svc(OS)
    h, appr, cap = _full_execute(svc)
    svc.op_VERIFY({"HANDLE": h, "EXPECTED_VERSION": 5})
    snap = _snap(svc, h)
    return "STATE:%s|VERSION:%d" % (snap["STATE"], snap["STATE_VERSION"])


KILL_CASES = {
    "V03-MK-STATE-PRIVATE-CELL": k_state_private_cell,
    "V03-MK-STATE-VERSION-ROLLBACK": k_state_version_rollback,
    "V03-MK-TRANSITION-GRAPH": k_transition_graph,
    "V03-MK-STATE-EVIDENCE-ATOMICITY": k_state_evidence_atomicity,
    "V03-MK-CEO-ROOT-REPLACE": k_ceo_root_replace,
    "V03-MK-APPROVAL-REGISTRY": k_approval_registry,
    "V03-MK-APPROVAL-PERSISTENCE": k_approval_persistence,
    "V03-MK-APPROVAL-TOCTOU": k_approval_toctou,
    "V03-MK-ADAPTER-REGISTRY": k_adapter_registry,
    "V03-MK-ADAPTER-DISPATCH": k_adapter_dispatch,
    "V03-MK-POLICY-ROOT": k_policy_root,
    "V03-MK-ALLOWLIST-WIDEN": k_allowlist_widen,
    "V03-MK-UNKNOWN-DEFAULT": k_unknown_default,
    "V03-MK-EVIDENCE-PRODUCER": k_evidence_producer,
    "V03-MK-EVIDENCE-FUTURE-TIME": k_evidence_future_time,
    "V03-MK-EVIDENCE-LEGAL-EDGE": k_evidence_legal_edge,
    "V03-MK-IPC-AUTH": k_ipc_auth,
    "V03-MK-OS-STORE-PERMISSION": k_os_store_permission,
    "V03-POSITIVE-CONTROL": k_positive_control,
}
