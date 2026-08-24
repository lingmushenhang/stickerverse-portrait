"""Isolation cases.

Written in response to a first mutation run that killed only 19 of 31
mutations. Twelve survived — every one a false zero, where the rule case
passed because a NEIGHBOURING check refused the hostile input and the case
could not tell which check was alive.

Each case here defeats every other defence and leaves exactly ONE standing.
Several deliberately reach into private state (`_seal`, `_advance`,
`_classification`): that is the point. A guard which is unreachable through
the public API today is still load-bearing if a future change makes it
reachable, and a suite that cannot see it will not notice when it is deleted.
"""

import os

import execution_dispatch_v01 as DISPATCH
import fixtures_v01 as F
import gui_action_v01 as ACT
import gui_approval_v01 as APPROVAL
import gui_capability_v01 as C
import gui_evidence_v01 as EV
import gui_identity_v01 as ID
import gui_state_machine_v01 as SM
import parser_v01 as PARSE


def case_is01_shadow_derivation(root):
    """ONLY the derivation of the shadow verdict from policy CONTENT stands.

    Build capsules from policies that do and do not say SHADOW_ONLY. If the
    verdict is hardcoded rather than derived, the LIVE capsule still reports
    shadow mode."""
    live_policy = C.thaw(C.sealed_policy())
    live_policy["EXECUTION_MODE"] = "LIVE"
    live_capsule = C._seal(live_policy)

    shadow_policy = C.thaw(C.sealed_policy())
    shadow_capsule = C._seal(shadow_policy)

    permitted_policy = C.thaw(C.sealed_policy())
    permitted_policy["LIVE_EXECUTION_PERMITTED"] = True
    permitted_capsule = C._seal(permitted_policy)

    return (live_capsule["shadow_only"]() is False
            and shadow_capsule["shadow_only"]() is True
            and permitted_capsule["live_execution_permitted"]() is True
            and shadow_capsule["live_execution_permitted"]() is False
            # and the REAL capsule is shadow with live refused
            and C.shadow_only() is True
            and C.live_execution_permitted() is False,
            "live_capsule_shadow=%s shadow_capsule_shadow=%s "
            "permitted_capsule_live=%s real_shadow=%s real_live=%s"
            % (live_capsule["shadow_only"](), shadow_capsule["shadow_only"](),
               permitted_capsule["live_execution_permitted"](),
               C.shadow_only(), C.live_execution_permitted()))


def case_is02_policy_digest_watch(root):
    """ONLY the SEALED_POLICY_DIGEST watch stands.

    Rebind the digest name and NOTHING else — every accessor keeps its
    original identity, so the accessor watch cannot be what objects."""
    saved = C.SEALED_POLICY_DIGEST
    try:
        C.SEALED_POLICY_DIGEST = "0" * 64
        accessors_unchanged = all(
            globals() is not None for _ in (1,))  # accessors untouched
        intact = C.boundary_intact()
    finally:
        C.SEALED_POLICY_DIGEST = saved
    restored = C.boundary_intact()
    return (intact is False and restored is True,
            "intact_with_digest_rebound=%s restored=%s" % (intact, restored))


def case_is03_target_finding_is_typed(root):
    """ONLY the OBSERVE target-resolution refusal stands.

    Assert the SPECIFIC typed finding, not merely that the transition was
    refused. Without this, deleting the guard still 'passes' because the
    subsequent crash is contained and also refuses."""
    env = F.environment(root)
    life = env.lifecycle()
    ok, findings = life.observe(None, F.AT, "surface")
    codes = [f.split(":")[0] for f in findings]
    contained = any("CONTAINED" in f for f in findings)
    return (ok is False
            and ID.TARGET_IDENTITY_UNKNOWN in codes
            and not contained
            and life.state == SM.DISCOVERED,
            "findings=%s contained_crash=%s" % (findings, contained))


def case_is04_single_use_flag_enforced(root):
    """ONLY the SINGLE_USE flag check stands.

    An owner-minted, correctly-scoped, unspent approval whose SINGLE_USE flag
    is False. Every other check passes."""
    env = F.environment(root)
    intent = env.intent()
    classification = ACT.classify(intent)[0]
    token = env.authority.mint(C.APPROVAL_DOMAIN, {
        "APPROVAL_ID": "APR-MULTI", "APPROVAL_NONCE": "N-MULTI",
        "INTENT_FINGERPRINT": ACT.intent_fingerprint(intent),
        "TARGET_ID": intent["TARGET_ID"],
        "EXECUTION_CLASS": intent["EXECUTION_CLASS"],
        "GUI_MODE": intent["GUI_MODE"],
        "ACTION_CLASSIFICATION": classification,
        "APPROVED_BY": F.CEO, "APPROVED_AT": F.AT,
        "SINGLE_USE": False})
    minted = C.is_owner_minted_record(token)
    signature_ok, _ = env.capability.verify(token, C.APPROVAL_DOMAIN)
    body, findings = APPROVAL.verify_approval(token, env.capability,
                                              env.authority, intent,
                                              classification)
    return (minted is True and signature_ok is True and body is None
            and any("NOT_SINGLE_USE" in f for f in findings),
            "minted=%s sig_ok=%s refused=%s" % (minted, signature_ok,
                                                findings[:1]))


def case_is05_compound_prohibited_verbs(root):
    """ONLY the substring scan stands.

    Verbs that are NOT keys in the prohibited table but CONTAIN a prohibited
    token. Exact-match lookup cannot catch these."""
    env = F.environment(root)
    compound = ["AUTO_POST", "BULK_DELETE", "SEND_LATER", "QUICK_PAY",
                "SCHEDULE_PUBLISH", "CONFIRM_PURCHASE", "RESEND"]
    bad = []
    for verb in compound:
        if verb in ACT.PROHIBITED_VERB_CLASS:
            bad.append((verb, "is an exact key - not an isolation probe"))
            continue
        intent = env.intent(verb=verb, intent_id="INT-%s" % verb)
        classification, prohibited, _ = ACT.classify(intent)
        if classification != ACT.PROHIBITED or prohibited is None:
            bad.append((verb, classification, prohibited))
    return not bad, "not_caught=%s (probed %d compound verbs)" % (
        bad or "NONE", len(compound))


def case_is06_execute_prohibited_guard(root):
    """ONLY the execute-time prohibited guard stands.

    The lifecycle is legitimately APPROVED for a reversible action, and the
    classification is then changed to PROHIBITED before execute. The approval
    gate has already been passed, so it cannot be what refuses. This models a
    classification that changes after approval — exactly the case the
    execute-time guard exists for."""
    env = F.environment(root)
    life, findings = env.run_to(SM.APPROVED_FOR_SINGLE_ACTION)
    if findings:
        return False, "setup: %s" % findings
    life._classification = ACT.PROHIBITED
    before = life.fingerprint()
    ok, exec_findings = life.execute(env.adapter(), F.AT, "after")
    return (ok is False
            and C.PROHIBITED_ACTION_CLASS in
            [f.split(":")[0] for f in exec_findings]
            and life.state == SM.APPROVED_FOR_SINGLE_ACTION
            and life.fingerprint() == before,
            "refused=%s state=%s unchanged=%s"
            % (exec_findings[:1], life.state, life.fingerprint() == before))


def case_is07_evidence_phase_order(root):
    """ONLY the before/after ORDER check stands.

    Both records are owner-minted, both verify, both belong to the same
    intent — they are simply supplied in the wrong order."""
    env = F.environment(root)
    life, findings = env.run_to(SM.VERIFIED)
    if findings:
        return False, "setup: %s" % findings
    before_record = life._evidence[EV.BEFORE]
    after_record = life._evidence[EV.AFTER]
    correct, correct_findings = EV.verify_pair(before_record, after_record,
                                               env.capability, "INT-1")
    swapped, swapped_findings = EV.verify_pair(after_record, before_record,
                                               env.capability, "INT-1")
    return (correct is not None and not correct_findings
            and swapped is None
            and any("PHASE_ORDER" in f for f in swapped_findings),
            "correct_ok=%s swapped_refused=%s"
            % (correct is not None, swapped_findings[:1]))


def case_is08_advance_guard(root):
    """ONLY the `_advance` legality guard stands.

    Call the advance primitive directly with an illegal target from every
    state. The per-transition preconditions are bypassed, so they cannot be
    what refuses."""
    env = F.environment(root)
    bad = []
    for state in (SM.DISCOVERED, SM.OBSERVED, SM.DRAFTED):
        life, findings = env.run_to(state)
        if findings:
            bad.append((state, "setup", findings))
            continue
        for illegal in SM.STATES:
            if illegal in SM.LEGAL_TRANSITIONS[life.state]:
                continue
            before = life.fingerprint()
            advanced = life._advance(illegal)
            if advanced or life.state != state \
                    or life.fingerprint() != before:
                bad.append((state, illegal, advanced))
    return not bad, "illegal_advances_admitted=%s" % (bad or "NONE")


def case_is09_unknown_execution_class(root):
    """ONLY the dispatch refusal stands. An unknown class must not be
    defaulted to a shadow adapter that would happily simulate."""
    probes = ["UNKNOWN", "", "browser", "COMPUTER", None, 7, [],
              "COMPUTER_GUI_EXTRA"]
    bad = []
    for probe in probes:
        adapter, findings = DISPATCH.adapter_for(probe)
        if adapter is not None or not findings:
            bad.append((probe, adapter))
    known = []
    for execution_class in C.EXECUTION_CLASSES:
        adapter, findings = DISPATCH.adapter_for(execution_class)
        if adapter is None or findings:
            known.append(execution_class)
    return (not bad and not known,
            "unknown_accepted=%s known_broken=%s" % (bad or "NONE",
                                                     known or "NONE"))


def case_is10_parser_outer_guard(root):
    """ONLY the parser's outer catch-all stands.

    A catch-all exists to contain the UNFORESEEN, so no ordinary input can
    demonstrate it — which is exactly how such a guard rots unnoticed. This
    injects an unexpected internal failure into a helper `parse_bytes` calls,
    which is the situation the guard is there for."""
    original = PARSE._walk
    failures = []

    def exploding(value, depth, findings):
        raise MemoryError("unforeseen internal failure")

    try:
        PARSE._walk = exploding
        for label, call in (("parse_bytes",
                             lambda: PARSE.parse_bytes(b'{"a":1}')),
                            ("read_object",
                             lambda: PARSE.read_object(
                                 os.path.join(root, "x.json")))):
            if label == "read_object":
                with open(os.path.join(root, "x.json"), "wb") as handle:
                    handle.write(b'{"a":1}')
            try:
                value, findings = call()
                if value is not None or not findings:
                    failures.append((label, "ACCEPTED"))
            except Exception as exc:
                failures.append((label, "ESCAPED:" + type(exc).__name__))
    finally:
        PARSE._walk = original
    value, findings = PARSE.parse_bytes(b'{"a":1}')
    return (not failures and value == {"a": 1} and not findings,
            "failures=%s restored=%s" % (failures or "NONE", value))


def case_is11_classify_outer_guard(root):
    """ONLY `classify`'s outer catch-all stands.

    Inject a failure into the validator `classify` calls. A classifier that
    raises would take down the caller instead of failing conservatively."""
    original = ACT.validate_intent
    failures = []

    def exploding(intent):
        raise MemoryError("unforeseen internal failure")

    try:
        ACT.validate_intent = exploding
        try:
            classification, prohibited, findings = ACT.classify(
                {"VERB": "OBSERVE"})
            if classification != ACT.IRREVERSIBLE_EXTERNAL or not findings:
                failures.append(("classify", classification, findings))
        except Exception as exc:
            failures.append(("classify", "ESCAPED:" + type(exc).__name__))
    finally:
        ACT.validate_intent = original
    env = F.environment(root)
    classification, _, _ = ACT.classify(env.intent(verb="OBSERVE"))
    return (not failures and classification == ACT.REVERSIBLE_INTERNAL,
            "failures=%s restored=%s" % (failures or "NONE", classification))




def case_is12_path_type_guard(root):
    """ONLY read_object's path TYPE guard stands, and it fires FIRST.

    Every probe value here is fd-safe by construction (-1 raises ValueError,
    huge fds raise EBADF, bytes resolve as filesystem paths), so if the type
    guard is deleted (MUT-TOTAL-01) the call falls through to `open()` and
    returns a DIFFERENT finding -- FILE_UNREADABLE or FILE_MISSING instead of
    FILE_PATH_INVALID -- without ever touching a real descriptor. The kill is
    a visible finding mismatch, never a self-silencing closed-stdio abort."""
    failures = []
    for value in (-1, 2 ** 20, None, b"/nonexistent/gdm-gui-v01", 3.5, [],
                  {}, ("x",)):
        result, findings = PARSE.read_object(value)
        if result is not None or findings != ["FILE_PATH_INVALID"]:
            failures.append((repr(value), findings))
    control_path = os.path.join(root, "control.json")
    with open(control_path, "wb") as handle:
        handle.write(b'{"ok": true}')
    control, control_findings = PARSE.read_object(control_path)
    return (not failures and control == {"ok": True}
            and not control_findings,
            "failures=%s control=%s" % (failures or "NONE", control))


def case_is13_allowlist_required(root):
    """ONLY the allowlist-membership leg of the live gate stands.

    Build a capsule whose policy PERMITS live execution but whose allowlist
    is EMPTY. Flipping the mode alone must enable nothing: with the
    membership leg deleted, this capsule would answer True."""
    permissive = C.thaw(C.sealed_policy())
    permissive["LIVE_EXECUTION_PERMITTED"] = True
    permissive["LIVE_ACTION_ALLOWLIST"] = []
    iface = C._SealedInterface(C._seal(permissive))
    probed = {}
    for verb in ("OBSERVE", "READ", "DRAFT_TEXT", "SCREENSHOT",
                 "TOTALLY_NOVEL_VERB"):
        probed[verb] = ACT.live_action_permitted(verb, sealed=iface)
    sealed_all_false = all(
        ACT.live_action_permitted(verb) is False
        for verb in ("OBSERVE", "SEND", "DRAFT_TEXT", "X"))
    return (all(result is False for result in probed.values())
            and sealed_all_false
            and C.live_action_allowlist() == (),
            "live_but_empty_allowlist=%s sealed_all_false=%s sealed_allowlist=%r"
            % (probed, sealed_all_false, C.live_action_allowlist()))


def case_is14_allowlist_conjunction(root):
    """Every OTHER leg of the live gate, each isolated on a derived capsule.

    (a) live=True + verb allowlisted + benign  -> True (the one permitted
        combination; proves the derivation is real, not hardcoded False);
    (b) live=FALSE + verb allowlisted          -> False (the live leg is
        load-bearing on its own);
    (c) live=True + PROHIBITED verb allowlisted -> False (the denylist is
        preserved; an allowlist entry can never override it);
    (d) compound prohibited verb allowlisted    -> False (token matching);
    (e) case-normalisation: ' observe ' matches an OBSERVE entry."""
    base = C.thaw(C.sealed_policy())

    live_allow = dict(base, LIVE_EXECUTION_PERMITTED=True,
                      LIVE_ACTION_ALLOWLIST=["OBSERVE", "SEND",
                                             "AUTO_SEND_LATER"])
    live_iface = C._SealedInterface(C._seal(live_allow))

    off_allow = dict(base, LIVE_EXECUTION_PERMITTED=False,
                     LIVE_ACTION_ALLOWLIST=["OBSERVE"])
    off_iface = C._SealedInterface(C._seal(off_allow))

    results = {
        "permitted_combination": ACT.live_action_permitted(
            "OBSERVE", sealed=live_iface),
        "live_leg_alone": ACT.live_action_permitted(
            "OBSERVE", sealed=off_iface),
        "prohibited_overrides_allowlist": ACT.live_action_permitted(
            "SEND", sealed=live_iface),
        "compound_prohibited": ACT.live_action_permitted(
            "AUTO_SEND_LATER", sealed=live_iface),
        "case_normalised": ACT.live_action_permitted(
            " observe ", sealed=live_iface),
        "not_allowlisted": ACT.live_action_permitted(
            "READ", sealed=live_iface),
    }
    expected = {
        "permitted_combination": True,
        "live_leg_alone": False,
        "prohibited_overrides_allowlist": False,
        "compound_prohibited": False,
        "case_normalised": True,
        "not_allowlisted": False,
    }
    return (results == expected
            and ACT.live_action_permitted("OBSERVE") is False,
            "results=%s sealed_still_false=%s"
            % (results, ACT.live_action_permitted("OBSERVE") is False))


V01_ISOLATION_CASES = (
    ("V01-IS01", case_is01_shadow_derivation),
    ("V01-IS02", case_is02_policy_digest_watch),
    ("V01-IS03", case_is03_target_finding_is_typed),
    ("V01-IS04", case_is04_single_use_flag_enforced),
    ("V01-IS05", case_is05_compound_prohibited_verbs),
    ("V01-IS06", case_is06_execute_prohibited_guard),
    ("V01-IS07", case_is07_evidence_phase_order),
    ("V01-IS08", case_is08_advance_guard),
    ("V01-IS09", case_is09_unknown_execution_class),
    ("V01-IS10", case_is10_parser_outer_guard),
    ("V01-IS11", case_is11_classify_outer_guard),
    ("V01-IS12", case_is12_path_type_guard),
    ("V01-IS13", case_is13_allowlist_required),
    ("V01-IS14", case_is14_allowlist_conjunction),
)


def run_all():
    rows = []
    for case_id, function in V01_ISOLATION_CASES:
        with F.Sandbox(prefix="gdm_gui_is_") as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
