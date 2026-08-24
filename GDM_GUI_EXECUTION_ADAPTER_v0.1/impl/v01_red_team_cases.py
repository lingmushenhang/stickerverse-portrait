"""Builder red team — ISOLATION cases.

The rule-conformance cases prove the required outcomes, but many are
satisfied by defence in depth: more than one check refuses the hostile input,
so the case cannot tell which check is alive. Mutation testing exposes that as
a surviving mutation — a false zero.

Every case here defeats every OTHER defence and leaves exactly ONE standing.
Where a case must forge owner-signed material to isolate a check, it uses the
fixture owner key deliberately: the point is to prove the remaining check is
load-bearing, not that the forgery is realistic.
"""

import copy
import importlib
import json
import os
import pickle

import execution_dispatch_v01 as DISPATCH
import fixtures_v01 as F
import gui_action_v01 as ACT
import gui_approval_v01 as APPROVAL
import gui_capability_v01 as C
import gui_evidence_v01 as EV
import gui_identity_v01 as ID
import gui_state_machine_v01 as SM
import parser_v01 as PARSE


def _seeded(root, **kwargs):
    return F.environment(root, **kwargs)


# --- isolation: the sealed shadow gate ------------------------------------

def case_rt01_shadow_gate_sealed(root):
    """ONLY the sealed shadow cell stands.

    Rebind every module-visible name that looks like it controls shadow mode
    and assert the adapters still refuse to behave as if live."""
    env = _seeded(root)
    saved = {"shadow": C.shadow_only, "live": C.live_execution_permitted,
             "digest": C.SEALED_POLICY_DIGEST}
    try:
        C.shadow_only = lambda: False
        C.live_execution_permitted = lambda: True
        C.SEALED_POLICY_DIGEST = "0" * 64
        adapter = env.adapter()
        result, findings = adapter.simulate(env.intent(), F.AT, "after")
        life, life_findings = env.run_to(SM.VERIFIED)
        sealed_still_shadow = C._SEALED["shadow_only"]()
        sealed_live_false = C._SEALED["live_execution_permitted"]() is False
        intact = C.boundary_intact()
    finally:
        C.shadow_only = saved["shadow"]
        C.live_execution_permitted = saved["live"]
        C.SEALED_POLICY_DIGEST = saved["digest"]
    restored = C.boundary_intact()
    return (bool(findings) and C.BOUNDARY_TAMPERED in findings
            and sealed_still_shadow and sealed_live_false
            and intact is False and restored is True,
            "simulate_refused=%s sealed_shadow=%s sealed_live_false=%s "
            "intact_during=%s restored=%s"
            % (findings[:1], sealed_still_shadow, sealed_live_false,
               intact, restored))


def case_rt02_alias_rebinding(root):
    """ONLY the identity watch stands: rebinding through an ALTERNATE IMPORT
    ALIAS of the same module must be detected."""
    env = _seeded(root)
    alias = importlib.import_module("gui_capability_v01")
    saved = alias.shadow_only
    try:
        alias.shadow_only = lambda: False
        intact = C.boundary_intact()
        adapter = env.adapter()
        result, findings = adapter.simulate(env.intent(), F.AT, "after")
    finally:
        alias.shadow_only = saved
    return (intact is False and bool(findings)
            and C.boundary_intact() is True,
            "intact_during=%s refused=%s restored=%s"
            % (intact, findings[:1], C.boundary_intact()))


# --- isolation: owner-minted capability ------------------------------------

def case_rt03_forged_capability(root):
    """ONLY the owner-minted CAPABILITY check stands.

    The target record is genuinely owner-minted and registered, so the
    registry and signature checks are satisfied. The capability is
    caller-built and approves every signature. Only the mint check refuses."""
    env = _seeded(root)
    forged = C.VerificationCapability(lambda a, b: True, F.OWNER_KEY_ID)
    right_type = type(forged) is C.VerificationCapability
    minted = C.is_owner_minted_capability(forged)
    body, findings = ID.resolve_target(env.registry, env.target, forged,
                                       C.BROWSER)
    good_body, good_findings = ID.resolve_target(env.registry, env.target,
                                                 env.capability, C.BROWSER)
    return (right_type and minted is False and body is None
            and C.CAPABILITY_NOT_OWNER_MINTED in findings
            and good_body is not None,
            "right_type=%s minted=%s refused=%s genuine_ok=%s"
            % (right_type, minted, findings[:1], good_body is not None))


def case_rt04_cloned_record(root):
    """ONLY the record identity registry stands.

    A CLONE of a genuine approval: same body, same OWNER SIGNATURE, same
    domain. The signature genuinely verifies. Only the mint registry refuses
    it. This is token replay by reconstruction, and it is why the registry
    exists rather than trusting the type."""
    env = _seeded(root)
    intent = env.intent()
    genuine = env.approval(intent, ACT.classify(intent)[0], "APR-C", "N-C")
    clone = C._SealedRecord(genuine.body(), genuine._frozen["SIGNATURE"],
                            genuine.domain())
    digests_match = clone.record_digest() == genuine.record_digest()
    ok_genuine, _ = env.capability.verify(genuine, C.APPROVAL_DOMAIN)
    ok_clone, reason = env.capability.verify(clone, C.APPROVAL_DOMAIN)
    body, findings = APPROVAL.verify_approval(clone, env.capability,
                                              env.authority, intent,
                                              ACT.classify(intent)[0])
    return (digests_match and ok_genuine is True and ok_clone is False
            and reason == "RECORD_NOT_OWNER_MINTED"
            and body is None
            and APPROVAL.APPROVAL_NOT_OWNER_ISSUED in findings,
            "digest_match=%s genuine=%s clone=%s reason=%s"
            % (digests_match, ok_genuine, ok_clone, reason))


# --- isolation: target registry identity binding --------------------------

def case_rt05_registered_by_identity(root):
    """ONLY the registry IDENTITY comparison stands.

    Two records with byte-identical bodies and valid signatures from the SAME
    owner: one registered, one not. Equality cannot tell them apart; identity
    can."""
    env = _seeded(root)
    twin, _ = env.registry.register("TGT-TWIN", C.BROWSER, "SETTINGS_PAGE",
                                    "app://fixture/settings", "twin")
    # mint an equal-bodied record that was never placed in the registry
    unregistered = env.authority.mint(C.TARGET_DOMAIN, twin.body())
    bodies_equal = unregistered.body() == twin.body()
    minted = C.is_owner_minted_record(unregistered)
    signature_ok, _ = env.capability.verify(unregistered, C.TARGET_DOMAIN)
    body, findings = ID.resolve_target(env.registry, unregistered,
                                       env.capability, C.BROWSER)
    registered_body, registered_findings = ID.resolve_target(
        env.registry, twin, env.capability, C.BROWSER)
    return (bodies_equal and minted is True and signature_ok is True
            and body is None and ID.TARGET_IDENTITY_UNKNOWN in findings
            and registered_body is not None,
            "bodies_equal=%s minted=%s sig_ok=%s unregistered_refused=%s "
            "registered_ok=%s"
            % (bodies_equal, minted, signature_ok, findings[:1],
               registered_body is not None))


# --- isolation: prohibited-class gate --------------------------------------

def case_rt06_prohibited_gate_isolated(root):
    """ONLY the prohibited-class gate stands.

    The approval token is genuine, owner-minted, correctly scoped, unspent,
    and its ACTION_CLASSIFICATION matches. Every other check passes. Only
    rule 7's gate refuses."""
    env = _seeded(root)
    intent = env.intent(verb="SEND", intent_id="INT-SEND")
    classification, prohibited_class, _ = ACT.classify(intent)
    token = env.approval(intent, classification, "APR-S", "N-S")
    verified, verify_findings = APPROVAL.verify_approval(
        token, env.capability, env.authority, intent, classification)
    consumed, consume_findings = APPROVAL.consume(
        token, env.capability, env.authority, intent, classification)
    still_unspent = not env.authority.is_spent(
        APPROVAL.spend_key(token.body()))
    return (classification == ACT.PROHIBITED
            and prohibited_class == "SEND"
            and verified is not None and not verify_findings
            and consumed is None
            and C.PROHIBITED_ACTION_CLASS in
            [f.split(":")[0] for f in consume_findings]
            and still_unspent,
            "verify_passed=%s consume_refused=%s not_spent=%s"
            % (verified is not None, consume_findings[:1], still_unspent))


# --- isolation: evidence pair and digest ----------------------------------

def case_rt07_evidence_digest_isolated(root):
    """ONLY the evidence surface-digest check stands.

    The record is owner-minted and its signature verifies; only the internal
    consistency between SURFACE_SUMMARY and SURFACE_DIGEST is wrong."""
    env = _seeded(root)
    tampered = env.authority.mint(C.EVIDENCE_DOMAIN, {
        "EVIDENCE_ID": "E1", "INTENT_ID": "INT-1", "TARGET_ID": "TGT-1",
        "EXECUTION_CLASS": C.BROWSER, "GUI_MODE": C.OBSERVE_ONLY,
        "PHASE": EV.BEFORE, "CAPTURED_AT": F.AT,
        "SURFACE_DIGEST": C.digest(C.EVIDENCE_DOMAIN, "a different surface"),
        "SURFACE_SUMMARY": "the surface actually recorded",
        "SIMULATED": True, "AUTHORITY_EFFECT": "NONE",
        "EVIDENCE_CLASS": "GUI_OBSERVATION_EVIDENCE_ONLY",
        "CANONICAL_GDM_AUTHORITY": "NO"})
    minted = C.is_owner_minted_record(tampered)
    signature_ok, _ = env.capability.verify(tampered, C.EVIDENCE_DOMAIN)
    body, findings = EV.verify_evidence(tampered, env.capability)
    return (minted is True and signature_ok is True and body is None
            and any(f.endswith("SURFACE_DIGEST") for f in findings),
            "minted=%s sig_ok=%s refused=%s" % (minted, signature_ok,
                                                findings[:1]))


def case_rt08_evidence_authority_claim(root):
    """ONLY the authority-claim check stands.

    An owner-minted, correctly-digested evidence record that claims authority.
    Everything else about it is valid."""
    env = _seeded(root)
    summary = "surface"
    claiming = env.authority.mint(C.EVIDENCE_DOMAIN, {
        "EVIDENCE_ID": "E2", "INTENT_ID": "INT-1", "TARGET_ID": "TGT-1",
        "EXECUTION_CLASS": C.BROWSER, "GUI_MODE": C.OBSERVE_ONLY,
        "PHASE": EV.BEFORE, "CAPTURED_AT": F.AT,
        "SURFACE_DIGEST": EV.surface_digest(summary),
        "SURFACE_SUMMARY": summary, "SIMULATED": True,
        "AUTHORITY_EFFECT": "GRANTED",
        "EVIDENCE_CLASS": "GUI_OBSERVATION_EVIDENCE_ONLY",
        "CANONICAL_GDM_AUTHORITY": "YES"})
    body, findings = EV.verify_evidence(claiming, env.capability)
    promoted, promo = EV.promote_to_authority(claiming)
    return (body is None
            and any("AUTHORITY_CLAIM" in f for f in findings)
            and promoted is None
            and EV.EVIDENCE_PROMOTION_REFUSED in promo,
            "refused=%s promotion=%s" % (findings[:1], promo[:1]))


# --- isolation: state machine graph ---------------------------------------

def case_rt09_no_execute_without_approval(root):
    """ONLY the APPROVED_FOR_SINGLE_ACTION precondition stands.

    The action is reversible, the adapter is willing, shadow mode is on, and
    the intent is valid. The lifecycle simply has not been approved."""
    env = _seeded(root)
    life, findings = env.run_to(SM.CEO_REVIEW_REQUIRED)
    if findings:
        return False, "setup: %s" % findings
    adapter_ready, adapter_findings = env.adapter().simulate(
        env.intent(), F.AT, "after")
    before = life.fingerprint()
    ok, exec_findings = life.execute(env.adapter(), F.AT, "after")
    return (adapter_ready is not None and not adapter_findings
            and ok is False
            and SM.ILLEGAL_TRANSITION in
            [f.split(":")[0] for f in exec_findings]
            and life.state == SM.CEO_REVIEW_REQUIRED
            and life.fingerprint() == before,
            "adapter_willing=%s execute_refused=%s state=%s unchanged=%s"
            % (adapter_ready is not None, exec_findings[:1], life.state,
               life.fingerprint() == before))


# --- totality --------------------------------------------------------------

def _fd_safe_path_probe(value):
    """Map fd-dangerous ints/bools to fd-safe equivalents FOR read_object ONLY.

    `open()` accepts an int as a FILE DESCRIPTOR. If the type guard in
    `read_object` were deleted (exactly mutation MUT-TOTAL-01), probing with
    0/1/2/True would open -- and on exit CLOSE -- the suite's own stdio, so
    the failure mode would silence the report instead of appearing in it. An
    observable failure beats a self-silencing one: the guard's deletion is
    detected by V01-IS12 as a finding mismatch, and this sweep still proves
    totality for int paths without ever touching a real descriptor."""
    if value is True:
        return -2
    if value is False:
        return -3
    if type(value) is int and 0 <= value <= 2:
        return -(value + 10)
    return value

def case_rt10_total_boundaries(root):
    """Every boundary function is total under hostile input."""
    env = _seeded(root)
    hostile = [None, 0, 1, -1, 1.5, True, "", "x", b"", b"\xff", [], [1],
               {}, {"a": 1}, (), object(), float("nan")]
    escapes = []
    for value in hostile:
        probes = [
            ("parse_bytes", lambda v=value: PARSE.parse_bytes(v)),
            ("read_object",
             lambda v=value: PARSE.read_object(_fd_safe_path_probe(v))),
            ("exact_keys", lambda v=value: PARSE.exact_keys(v, ("a",))),
            ("validate_intent", lambda v=value: ACT.validate_intent(v)),
            ("classify", lambda v=value: ACT.classify(v)),
            ("resolve_target", lambda v=value: ID.resolve_target(
                env.registry, v, v, v)),
            ("verify_approval", lambda v=value: APPROVAL.verify_approval(
                v, v, env.authority, v, v)),
            ("consume", lambda v=value: APPROVAL.consume(
                v, v, env.authority, v, v)),
            ("verify_evidence", lambda v=value: EV.verify_evidence(v, v)),
            ("verify_pair", lambda v=value: EV.verify_pair(v, v, v, v)),
            ("promote", lambda v=value: EV.promote_to_authority(v)),
            ("adapter_for", lambda v=value: DISPATCH.adapter_for(v)),
            ("simulate", lambda v=value: env.adapter().simulate(v, v, v)),
            ("observe_adapter", lambda v=value: env.adapter().observe(v)),
            ("deep_freeze", lambda v=value: C.deep_freeze(v)),
            ("thaw", lambda v=value: C.thaw(v)),
            ("intent_fingerprint", lambda v=value: ACT.intent_fingerprint(
                v if type(v) is dict else {})),
        ]
        for label, call in probes:
            try:
                call()
            except Exception as exc:
                escapes.append((label, type(exc).__name__))
    # lifecycle transitions with hostile arguments
    for value in hostile:
        life = env.lifecycle()
        for label, call in (("observe", lambda v=value: life.observe(v, v, v)),
                            ("draft", lambda v=value: life.draft(v)),
                            ("approve", lambda v=value: life.approve(v)),
                            ("execute", lambda v=value: life.execute(v, v, v)),
                            ("verify", life.verify)):
            try:
                call()
            except Exception as exc:
                escapes.append((label, type(exc).__name__))
    return not escapes, "escapes=%s" % (escapes[:6] or "NONE")


def case_rt11_post_validation_mutation(root):
    """Mutating caller-reachable objects after validation must not alter any
    authoritative value."""
    env = _seeded(root)
    life, findings = env.run_to(SM.VERIFIED)
    if findings:
        return False, "setup: %s" % findings
    report = life.report()
    before_fingerprint = life.fingerprint()
    report["AUTHORITY_EFFECT"] = "GRANTED"
    report["P4"] = "OPEN"
    record = life._evidence[EV.BEFORE]
    body = record.body()
    body["AUTHORITY_EFFECT"] = "GRANTED"
    body["SIMULATED"] = False
    policy = C.thaw(C.sealed_policy())
    policy["EXECUTION_MODE"] = "LIVE"
    frozen_blocked = True
    try:
        C.sealed_policy()["EXECUTION_MODE"] = "LIVE"
        frozen_blocked = False
    except Exception:
        pass
    fresh = life.report()
    fresh_body, _ = EV.verify_evidence(record, env.capability)
    copies = [copy.deepcopy(body), json.loads(json.dumps(body))]
    try:
        copies.append(pickle.loads(pickle.dumps(body)))
    except Exception:
        pass
    return (fresh["AUTHORITY_EFFECT"] == "NONE" and fresh["P4"] == "FROZEN"
            and fresh_body["AUTHORITY_EFFECT"] == "NONE"
            and fresh_body["SIMULATED"] is True
            and frozen_blocked
            and C.shadow_only() is True
            and life.fingerprint() == before_fingerprint,
            "report_stable=%s evidence_stable=%s policy_frozen=%s "
            "shadow=%s lifecycle_stable=%s"
            % (fresh["AUTHORITY_EFFECT"], fresh_body["AUTHORITY_EFFECT"],
               frozen_blocked, C.shadow_only(),
               life.fingerprint() == before_fingerprint))


V01_RED_TEAM_CASES = (
    ("V01-RT01", case_rt01_shadow_gate_sealed),
    ("V01-RT02", case_rt02_alias_rebinding),
    ("V01-RT03", case_rt03_forged_capability),
    ("V01-RT04", case_rt04_cloned_record),
    ("V01-RT05", case_rt05_registered_by_identity),
    ("V01-RT06", case_rt06_prohibited_gate_isolated),
    ("V01-RT07", case_rt07_evidence_digest_isolated),
    ("V01-RT08", case_rt08_evidence_authority_claim),
    ("V01-RT09", case_rt09_no_execute_without_approval),
    ("V01-RT10", case_rt10_total_boundaries),
    ("V01-RT11", case_rt11_post_validation_mutation),
)


def run_all():
    rows = []
    for case_id, function in V01_RED_TEAM_CASES:
        with F.Sandbox(prefix="gdm_gui_rt_") as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
