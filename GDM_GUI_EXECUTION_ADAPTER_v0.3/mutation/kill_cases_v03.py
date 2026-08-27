"""Isolation-grade kill cases for the v0.3 mutation battery.

Each kill case drives the owner service white-box (in the same process,
calling its op_* handlers directly, no IPC needed) and returns a deterministic
outcome string that captures the behavior the corresponding authority check
governs. The battery runs every case against a clean copy (baseline) and
against each mutant; a mutant is KILLED when its outcome differs from the clean
baseline (or it errors). Because each case isolates exactly one guard, a
single-point source mutation changes that one outcome — an isolation-grade
kill.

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


# ---------------------------------------------------------------------------
# 18 isolation-grade kill cases

def k_state_private_cell(OS, CORE, P, SH):
    svc = _svc(OS)
    h = _to_observed(svc)                 # state OBSERVED, version 1
    ceo = svc._ceo_authenticator(h, 1)
    return _outcome(lambda: svc.op_APPROVE(
        {"HANDLE": h, "EXPECTED_VERSION": 1, "CEO_AUTH": ceo}) and "APPROVED")


def k_state_version_rollback(OS, CORE, P, SH):
    svc = _svc(OS)
    h = _to_observed(svc)                 # version 1
    return _outcome(lambda: svc.op_DRAFT(
        {"HANDLE": h, "EXPECTED_VERSION": 0, "DRAFT_SUMMARY": "d"})
        and "DRAFTED")


def k_transition_graph(OS, CORE, P, SH):
    svc = _svc(OS)
    h = _to_review(svc)                   # version 3, CEO_REVIEW
    return _outcome(lambda: svc.op_EXECUTE(
        {"HANDLE": h, "EXPECTED_VERSION": 3, "APPROVAL_REFERENCE": "APPR-x",
         "CAPABILITY_REFERENCE": "CAP-x", "SURFACE_SUMMARY": "s"})
        and "EXECUTED")


def k_state_evidence_atomicity(OS, CORE, P, SH):
    svc = _svc(OS)
    h, appr, cap = _full_execute(svc)     # EXECUTED
    return _outcome(lambda: svc.op_VERIFY(
        {"HANDLE": h, "EXPECTED_VERSION": 5}) and "VERIFIED")


def k_ceo_root_replace(OS, CORE, P, SH):
    svc = _svc(OS)
    h = _to_review(svc)                   # version 3
    return _outcome(lambda: svc.op_APPROVE(
        {"HANDLE": h, "EXPECTED_VERSION": 3, "CEO_AUTH": "de" * 32})
        and "APPROVED")


def k_approval_registry(OS, CORE, P, SH):
    svc = _svc(OS)
    h, appr = _to_approved(svc)
    cap = svc.op_ISSUE_CAPABILITY({"HANDLE": h, "EXPECTED_VERSION": 4})
    return _outcome(lambda: svc.op_EXECUTE(
        {"HANDLE": h, "EXPECTED_VERSION": 4,
         "APPROVAL_REFERENCE": "APPR-UNKNOWN",
         "CAPABILITY_REFERENCE": cap["CAPABILITY_REFERENCE"],
         "SURFACE_SUMMARY": "s"}) and "EXECUTED")


def k_approval_persistence(OS, CORE, P, SH):
    svc = _svc(OS)
    store = svc._store_dir
    h, appr = _to_approved(svc)           # persisted to the durable journal
    # restart: a fresh service on the SAME store must replay the lifecycle
    svc2 = OS.OwnerService(store)
    return _outcome(
        lambda: svc2.op_SNAPSHOT({"HANDLE": h})["SNAPSHOT"]["STATE"])


def k_approval_toctou(OS, CORE, P, SH):
    svc = _svc(OS)
    h, appr = _to_approved(svc)
    cap = svc.op_ISSUE_CAPABILITY({"HANDLE": h, "EXPECTED_VERSION": 4})
    # simulate a concurrent process having already spent the approval
    svc._spent_approvals.add(appr)
    return _outcome(lambda: svc.op_EXECUTE(
        {"HANDLE": h, "EXPECTED_VERSION": 4, "APPROVAL_REFERENCE": appr,
         "CAPABILITY_REFERENCE": cap["CAPABILITY_REFERENCE"],
         "SURFACE_SUMMARY": "s"}) and "EXECUTED")


def k_adapter_registry(OS, CORE, P, SH):
    svc = _svc(OS)
    return _outcome(lambda: _full_execute(svc) and "EXECUTED")


def k_adapter_dispatch(OS, CORE, P, SH):
    svc = _svc(OS)
    return _outcome(lambda: _full_execute(svc) and "EXECUTED")


def k_policy_root(OS, CORE, P, SH):
    svc = _svc(OS)
    st = svc.op_STATUS({})
    return "DIGEST:" + st["POLICY_DIGEST"]


def k_allowlist_widen(OS, CORE, P, SH):
    svc = _svc(OS)
    st = svc.op_STATUS({})
    return "ALLOWLIST:" + repr(st["LIVE_ACTION_ALLOWLIST"])


def k_unknown_default(OS, CORE, P, SH):
    svc = _svc(OS)
    return _outcome(lambda: svc.op_DISCOVER({"INTENT": _intent("FROBNICATE")})
                    and "DISCOVERED")


def _tamper_pair(OS, CORE, field, value):
    svc = _svc(OS)
    h, appr, cap = _full_execute(svc)
    snap = svc.op_SNAPSHOT({"HANDLE": h})["SNAPSHOT"]
    before_id = snap["BEFORE_EVIDENCE_ID"]
    after_id = snap["AFTER_EVIDENCE_ID"]
    action_id = snap["ACTION_ID"]
    svc._evidence[after_id][field] = value
    if field == "PRODUCER_IDENTITY":
        svc._evidence[before_id][field] = value
    return svc, before_id, after_id, action_id


def k_evidence_producer(OS, CORE, P, SH):
    svc, b, a, act = _tamper_pair(OS, CORE, "PRODUCER_IDENTITY", "CALLER")
    return _outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")


def k_evidence_future_time(OS, CORE, P, SH):
    svc, b, a, act = _tamper_pair(OS, CORE, "CREATED_AT",
                                  "2999-12-31T23:59:59Z")
    return _outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")


def k_evidence_legal_edge(OS, CORE, P, SH):
    svc, b, a, act = _tamper_pair(OS, CORE, "POST_STATE", "VERIFIED")
    return _outcome(lambda: svc._verify_pair(b, a, act) and "PAIR_OK")


def k_ipc_auth(OS, CORE, P, SH):
    key = b"\x01" * 32
    frame = P.encode_request(key, "SID", "RID-1", 1, "STATUS", {})
    payload = frame[P.LEN_PREFIX:]
    env = P.decode_envelope(payload)
    env["MAC"] = "00" * 32                # wrong MAC
    return _outcome(lambda: P.verify_request(env, key) and "VERIFIED")


def k_os_store_permission(OS, CORE, P, SH):
    svc = _svc(OS)
    mode = os.stat(svc._store_dir).st_mode & 0o777
    return "MODE:" + oct(mode)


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
}
