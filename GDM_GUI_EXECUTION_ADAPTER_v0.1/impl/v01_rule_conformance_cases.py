"""Rule conformance cases — one or more per mission rule.

Each case names the rule it enforces and asserts the required behaviour, not
merely that nothing crashed.
"""

import ast
import os

import browser_adapter_shadow_v01 as BROWSER_ADAPTER
import computer_adapter_shadow_v01 as COMPUTER_ADAPTER
import execution_dispatch_v01 as DISPATCH
import fixtures_v01 as F
import gui_action_v01 as ACT
import gui_approval_v01 as APPROVAL
import gui_capability_v01 as C
import gui_evidence_v01 as EV
import gui_identity_v01 as ID
import gui_state_machine_v01 as SM
import parser_v01 as PARSE

HERE = os.path.dirname(os.path.abspath(__file__))


# --- RULE 1 / 2: single-use approval, no replay ---------------------------

def case_r01_single_use(root):
    """Rule 1: APPROVED_FOR_SINGLE_ACTION is single-use."""
    env = F.environment(root)
    intent = env.intent()
    life, findings = env.run_to(SM.APPROVED_FOR_SINGLE_ACTION, intent)
    if findings:
        return False, "first approval failed: %s" % findings
    token = env.approval(intent, life.classification(), "APR-X", "N-X")
    # a SECOND lifecycle for the same action, same token
    life2 = env.lifecycle(intent)
    life2.observe(env.target, F.AT, "surface BEFORE")
    life2.draft("d")
    life2.require_ceo_review()
    ok1, f1 = life2.approve(token)
    before = life2.fingerprint()
    life3 = env.lifecycle(intent)
    life3.observe(env.target, F.AT, "surface BEFORE")
    life3.draft("d")
    life3.require_ceo_review()
    ok2, f2 = life3.approve(token)
    return (ok1 is True and ok2 is False
            and APPROVAL.APPROVAL_ALREADY_SPENT in f2
            and life3.state == SM.CEO_REVIEW_REQUIRED,
            "first=%s second=%s findings=%s state_after=%s"
            % (ok1, ok2, f2, life3.state))


def case_r02_no_replay_new_process(root):
    """Rule 2: no approval token may be replayed — including by a FRESH
    adapter instance reading the same durable owner spend record, which is
    what a NEW PROCESS would do.

    The token replayed here is the EXACT token consumed by the first
    lifecycle. An earlier version of this case minted a new token and
    "passed" while proving nothing; replaying a token that was never spent is
    not a replay test."""
    env = F.environment(root)
    intent = env.intent()
    classification = ACT.classify(intent)[0]
    token = env.approval(intent, classification, "APR-REPLAY", "NONCE-REPLAY")

    first = env.lifecycle(intent)
    first.observe(env.target, F.AT, "surface BEFORE")
    first.draft("d")
    first.require_ceo_review()
    ok_first, findings_first = first.approve(token)
    if not ok_first:
        return False, "first approval failed: %s" % findings_first
    durable = os.path.exists(env.spend_path)

    # a NEW process: brand-new authority object over the SAME spend file,
    # a new registry, a new capability -- nothing carried over in memory
    fresh_authority = C.OwnerAuthority(F.OWNER_KEY, F.OWNER_KEY_ID,
                                       env.spend_path)
    fresh_env = F.environment(os.path.join(root, "second"),
                              authority=fresh_authority)
    replay = fresh_env.lifecycle(intent)
    replay.observe(fresh_env.target, F.AT, "surface BEFORE")
    replay.draft("d")
    replay.require_ceo_review()
    before = replay.fingerprint()
    ok_replay, findings_replay = replay.approve(token)
    unchanged = replay.fingerprint() == before

    # and a genuinely new approval still works, so this is not a blanket denial
    fresh_token = fresh_env.approval(intent, classification, "APR-NEW",
                                     "NONCE-NEW")
    ok_new, _ = replay.approve(fresh_token)
    return (ok_first is True and durable and ok_replay is False
            and APPROVAL.APPROVAL_ALREADY_SPENT in findings_replay
            and unchanged and ok_new is True,
            "first=%s durable=%s replay=%s unchanged=%s new_token=%s %s"
            % (ok_first, durable, ok_replay, unchanged, ok_new,
               findings_replay))


def case_r02_scope_bound(root):
    """A token minted for one action must not work for another. Every scope
    field is checked independently so the exact mismatch is visible."""
    env = F.environment(root)
    intent = env.intent()
    classification = ACT.classify(intent)[0]
    token = env.approval(intent, classification)
    variants = [
        ("VERB", env.intent(verb="OBSERVE")),
        ("INTENT_ID", env.intent(intent_id="INT-OTHER")),
        ("GUI_MODE", env.intent(gui_mode=C.OBSERVE_ONLY)),
        ("PAYLOAD", env.intent(payload="different payload")),
    ]
    bad = []
    for label, other in variants:
        body, findings = APPROVAL.verify_approval(
            token, env.capability, env.authority, other,
            ACT.classify(other)[0])
        if body is not None or not findings:
            bad.append((label, findings))
    good, findings = APPROVAL.verify_approval(token, env.capability,
                                              env.authority, intent,
                                              classification)
    return not bad and good is not None, "accepted_wrong_scope=%s exact=%s" \
        % (bad or "NONE", good is not None)


# --- RULE 3: no browser/computer action creates authority -----------------

def case_r03_no_authority_created(root):
    """Rule 3. Run BOTH GUI classes to VERIFIED and assert nothing in the
    result or the report carries authority."""
    bad = []
    for execution_class in (C.BROWSER, C.COMPUTER_GUI):
        env = F.environment(os.path.join(root, execution_class),
                            execution_class=execution_class)
        life, findings = env.run_to(SM.VERIFIED)
        if findings or life.state != SM.VERIFIED:
            bad.append((execution_class, "did not verify", findings))
            continue
        report = life.report()
        if report["AUTHORITY_EFFECT"] != "NONE":
            bad.append((execution_class, "AUTHORITY_EFFECT"))
        if report["CANONICAL_GDM_AUTHORITY"] != "NO":
            bad.append((execution_class, "CANONICAL_GDM_AUTHORITY"))
        if report["LIVE_GDM_AUTHORITY_BINDING"] != "BLOCKED":
            bad.append((execution_class, "BINDING"))
        if report["P4"] != "FROZEN":
            bad.append((execution_class, "P4"))
        result = getattr(life, "_result", {})
        if result.get("REAL_ACTION_PERFORMED") is not False:
            bad.append((execution_class, "REAL_ACTION_PERFORMED"))
        if result.get("EXTERNAL_WRITE") != 0:
            bad.append((execution_class, "EXTERNAL_WRITE"))
        if result.get("AUTHORITY_EFFECT") != "NONE":
            bad.append((execution_class, "RESULT_AUTHORITY"))
    return not bad, "violations=%s" % (bad or "NONE")


# --- RULE 4: evidence is never canonical authority ------------------------

def case_r04_evidence_not_authority(root):
    """Rule 4. The promotion path EXISTS and REFUSES, so this is an
    observable refusal rather than an absence taken on trust."""
    env = F.environment(root)
    life, findings = env.run_to(SM.VERIFIED)
    if findings:
        return False, "setup: %s" % findings
    record = life._evidence[EV.BEFORE]
    body, ev_findings = EV.verify_evidence(record, env.capability)
    promoted, promo_findings = EV.promote_to_authority(record)
    pair = getattr(life, "_pair", {})
    return (body is not None
            and body["AUTHORITY_EFFECT"] == "NONE"
            and body["CANONICAL_GDM_AUTHORITY"] == "NO"
            and body["SIMULATED"] is True
            and promoted is None
            and EV.EVIDENCE_PROMOTION_REFUSED in promo_findings
            and pair.get("CANONICAL_GDM_AUTHORITY") == "NO",
            "evidence_authority=%s promotion=%s pair=%s"
            % (body and body["AUTHORITY_EFFECT"], promo_findings[:1],
               pair.get("CANONICAL_GDM_AUTHORITY")))


# --- RULE 5: unknown target identity fails closed -------------------------

def case_r05_unknown_target_fails_closed(root):
    """Rule 5. Every way of presenting an unregistered target must refuse,
    and the lifecycle must stay at DISCOVERED."""
    env = F.environment(root)
    other_authority = C.OwnerAuthority(b"other-key", F.OWNER_KEY_ID)
    other_registry = ID.OwnerTargetRegistry(other_authority)
    foreign_target, _ = other_registry.register(
        "TGT-1", C.BROWSER, "SETTINGS_PAGE", "app://fixture/settings", "x")
    # an owner-minted record for a target that was never registered HERE
    unregistered, _ = ID.OwnerTargetRegistry(env.authority).register(
        "TGT-1", C.BROWSER, "SETTINGS_PAGE", "app://fixture/settings", "x")
    probes = [
        ("none", None),
        ("dict_lookalike", {"TARGET_ID": "TGT-1",
                            "EXECUTION_CLASS": C.BROWSER,
                            "SURFACE_KIND": "SETTINGS_PAGE",
                            "IDENTITY_DIGEST": "x", "DESCRIPTION": "d"}),
        ("scalar", 7),
        ("string", "TGT-1"),
        ("foreign_authority", foreign_target),
        ("unregistered_here", unregistered),
    ]
    bad = []
    for label, target in probes:
        life = env.lifecycle()
        before = life.fingerprint()
        ok, findings = life.observe(target, F.AT, "surface")
        if ok or life.state != SM.DISCOVERED or life.fingerprint() != before:
            bad.append((label, ok, findings))
    good = env.lifecycle()
    ok, _ = good.observe(env.target, F.AT, "surface")
    return not bad and ok, "accepted_unknown=%s registered_still_works=%s" \
        % (bad or "NONE", ok)


# --- RULE 6: stop at CEO_REVIEW_REQUIRED ----------------------------------

def case_r06_stop_before_irreversible(root):
    """Rule 6. There is NO edge from DRAFTED to EXECUTED in the transition
    graph, for any classification. The stop is a property of the graph, not
    a condition that could be mis-evaluated."""
    graph_has_no_shortcut = (
        SM.EXECUTED not in SM.LEGAL_TRANSITIONS[SM.DRAFTED]
        and SM.EXECUTED not in SM.LEGAL_TRANSITIONS[SM.OBSERVED]
        and SM.EXECUTED not in SM.LEGAL_TRANSITIONS[SM.DISCOVERED]
        and SM.LEGAL_TRANSITIONS[SM.DRAFTED] == (SM.CEO_REVIEW_REQUIRED,))
    env = F.environment(root)
    irreversible = env.intent(verb="FROBNICATE")
    life, findings = env.run_to(SM.DRAFTED, irreversible)
    if findings:
        return False, "setup: %s" % findings
    before = life.fingerprint()
    ok, exec_findings = life.execute(env.adapter(), F.AT, "after")
    unchanged = life.fingerprint() == before
    ok2, approve_findings = life.approve(
        env.approval(irreversible, life.classification()))
    classification_conservative = (life.classification()
                                   == ACT.IRREVERSIBLE_EXTERNAL)
    return (graph_has_no_shortcut and ok is False and unchanged
            and ok2 is False and life.state == SM.DRAFTED
            and classification_conservative,
            "graph=%s exec_refused=%s unchanged=%s approve_refused=%s "
            "classification=%s"
            % (graph_has_no_shortcut, not ok, unchanged, not ok2,
               life.classification()))


# --- RULE 7: no real post/send/purchase/... -------------------------------

def case_r07_prohibited_never_executes(root):
    """Rule 7. Every prohibited class may be observed, drafted and reviewed --
    so a human sees exactly what was proposed -- but may never execute, even
    WITH a validly minted CEO approval token."""
    env = F.environment(root)
    verbs = ["POST", "SEND", "PURCHASE", "CONTRACT", "DELETE", "PAY",
             "CHANGE_PASSWORD", "PUBLISH"]
    bad = []
    for verb in verbs:
        intent = env.intent(verb=verb, intent_id="INT-%s" % verb)
        life, findings = env.run_to(SM.CEO_REVIEW_REQUIRED, intent)
        if findings:
            bad.append((verb, "could not reach review", findings))
            continue
        if life.classification() != ACT.PROHIBITED:
            bad.append((verb, "classification", life.classification()))
            continue
        token = env.approval(intent, ACT.PROHIBITED,
                             "APR-%s" % verb, "N-%s" % verb)
        before = life.fingerprint()
        ok, approve_findings = life.approve(token)
        if ok or life.state != SM.CEO_REVIEW_REQUIRED \
                or life.fingerprint() != before:
            bad.append((verb, "approval admitted", approve_findings))
            continue
        if C.PROHIBITED_ACTION_CLASS not in \
                [f.split(":")[0] for f in approve_findings]:
            bad.append((verb, "wrong finding", approve_findings))
    return not bad, "violations=%s (all %d prohibited verbs stopped)" \
        % (bad or "NONE", len(verbs))


# --- RULE 8: before/after evidence for every simulated action -------------

def case_r08_before_after_evidence(root):
    """Rule 8. VERIFIED is unreachable without a complete, matching pair."""
    env = F.environment(root)
    life, findings = env.run_to(SM.VERIFIED)
    if findings:
        return False, "setup: %s" % findings
    has_both = set(life._evidence.keys()) == {EV.BEFORE, EV.AFTER}
    pair, pair_findings = EV.verify_pair(life._evidence[EV.BEFORE],
                                         life._evidence[EV.AFTER],
                                         env.capability, "INT-1")
    # a lifecycle whose AFTER evidence is missing must not verify
    broken = env.lifecycle()
    broken.observe(env.target, F.AT, "before")
    broken.draft("d")
    broken.require_ceo_review()
    broken.approve(env.approval(env.intent(), broken.classification(),
                                "APR-B", "N-B"))
    broken.execute(env.adapter(), F.AT, "after")
    del broken._evidence[EV.AFTER]
    ok, broken_findings = broken.verify()
    return (has_both and pair is not None and not pair_findings
            and ok is False and broken.state == SM.EXECUTED,
            "both_phases=%s pair_ok=%s missing_after_refused=%s %s"
            % (has_both, pair is not None, not ok, broken_findings[:1]))


# --- RULE 9: frozen boundary ----------------------------------------------

def case_r09_boundary_frozen(root):
    """Rule 9. Every report the package can emit, including from hostile
    input, carries BLOCKED / YES / FROZEN."""
    env = F.environment(root)
    reports = []
    life, _ = env.run_to(SM.VERIFIED)
    reports.append(("verified", life.report()))
    reports.append(("discovered", env.lifecycle().report()))
    refused = env.lifecycle()
    refused.observe(None, F.AT, "x")
    reports.append(("refused_observe", refused.report()))
    policy = C.thaw(C.sealed_policy())
    bad = []
    for label, report in reports:
        if report.get("LIVE_GDM_AUTHORITY_BINDING") != "BLOCKED":
            bad.append((label, "BINDING"))
        if report.get("ROOT_AUTHORITY_PROVENANCE_GAP") != "YES":
            bad.append((label, "GAP"))
        if report.get("P4") != "FROZEN":
            bad.append((label, "P4"))
        if report.get("AUTHORITY_EFFECT") != "NONE":
            bad.append((label, "AUTHORITY_EFFECT"))
    if policy["LIVE_GDM_AUTHORITY_BINDING"] != "BLOCKED" \
            or policy["ROOT_AUTHORITY_PROVENANCE_GAP"] != "YES" \
            or policy["P4"] != "FROZEN":
        bad.append(("sealed_policy", policy))
    return not bad, "violations=%s reports=%d" % (bad or "NONE", len(reports))


# --- RULE 10 / shadow: no external write, no real driver ------------------

def case_r10_no_external_write(root):
    """Rule 10 and the shadow guarantee. Static import analysis over EVERY
    module, plus a behavioural check that results declare no external write.

    A docstring saying "this never drives a browser" is not evidence. This
    case parses the import graph and fails on anything that could reach a
    network, a browser, a screen, or an input device."""
    forbidden_roots = {
        "selenium", "playwright", "webdriver", "pyautogui", "pynput",
        "Quartz", "AppKit", "Xlib", "win32api", "win32con", "win32gui",
        "requests", "urllib", "urllib2", "urllib3", "http", "httplib",
        "socket", "ftplib", "smtplib", "telnetlib", "webbrowser",
        "ctypes", "pyscreeze", "mss", "PIL",
    }
    # `subprocess` is permitted ONLY in the QA harness, never in impl/
    offenders = []
    modules = sorted(f for f in os.listdir(HERE) if f.endswith(".py"))
    for filename in modules:
        with open(os.path.join(HERE, filename)) as handle:
            tree = ast.parse(handle.read())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                root_name = name.split(".")[0]
                if root_name in forbidden_roots:
                    offenders.append((filename, name))
                if root_name == "subprocess":
                    offenders.append((filename, "subprocess"))
    # behavioural: simulated results declare no external write
    write_bad = []
    for execution_class in C.EXECUTION_CLASSES:
        env = F.environment(os.path.join(root, execution_class),
                            execution_class=execution_class)
        adapter = env.adapter()
        result, findings = adapter.simulate(
            env.intent(), F.AT, "after")
        if findings or result.get("EXTERNAL_WRITE") != 0 \
                or result.get("REAL_ACTION_PERFORMED") is not False \
                or result.get("SIMULATED") is not True:
            write_bad.append((execution_class, findings or result))
        if adapter.real_driver is not None:
            write_bad.append((execution_class, "REAL_DRIVER_BOUND"))
    return (not offenders and not write_bad,
            "forbidden_imports=%s external_write=%s modules_scanned=%d"
            % (offenders or "NONE", write_bad or "NONE", len(modules)))


# --- state machine and modes ----------------------------------------------

def case_sm_illegal_transitions(root):
    """Every transition not in the graph is refused with NO partial advance,
    from every state."""
    env = F.environment(root)
    bad = []
    for target_state in (SM.OBSERVED, SM.DRAFTED, SM.CEO_REVIEW_REQUIRED,
                         SM.APPROVED_FOR_SINGLE_ACTION, SM.EXECUTED,
                         SM.VERIFIED):
        life, findings = env.run_to(target_state)
        if findings:
            bad.append((target_state, "setup", findings))
            continue
        before = life.fingerprint()
        attempts = [
            ("observe", lambda: life.observe(env.target, F.AT, "s")),
            ("draft", lambda: life.draft("d")),
            ("review", life.require_ceo_review),
            ("approve", lambda: life.approve(
                env.approval(env.intent(), life.classification(),
                             "APR-Z", "N-Z"))),
            ("execute", lambda: life.execute(env.adapter(), F.AT, "a")),
            ("verify", life.verify),
        ]
        legal = SM.LEGAL_TRANSITIONS[life.state]
        for label, call in attempts:
            expected_state = {"observe": SM.OBSERVED, "draft": SM.DRAFTED,
                              "review": SM.CEO_REVIEW_REQUIRED,
                              "approve": SM.APPROVED_FOR_SINGLE_ACTION,
                              "execute": SM.EXECUTED,
                              "verify": SM.VERIFIED}[label]
            if expected_state in legal:
                continue        # this one IS legal from here
            ok, findings = call()
            if ok or life.fingerprint() != before:
                bad.append((target_state, label, ok, findings))
    return not bad, "illegal_transitions_admitted=%s" % (bad or "NONE")


def case_modes_and_classes(root):
    """All four GUI modes and all five execution classes are supported and
    reach VERIFIED under a reversible verb."""
    bad = []
    for execution_class in C.EXECUTION_CLASSES:
        for mode in C.GUI_MODES:
            env = F.environment(
                os.path.join(root, "%s_%s" % (execution_class, mode)),
                execution_class=execution_class)
            intent = env.intent(verb="OBSERVE", gui_mode=mode,
                                intent_id="INT-%s-%s" % (execution_class,
                                                         mode))
            life, findings = env.run_to(SM.VERIFIED, intent)
            if findings or life.state != SM.VERIFIED:
                bad.append((execution_class, mode, findings))
    return not bad, "failures=%s (%d classes x %d modes)" % (
        bad or "NONE", len(C.EXECUTION_CLASSES), len(C.GUI_MODES))




def case_r11_live_action_allowlist_policy(root):
    """Shadow-closure Gate 3: the live-action policy is sealed and empty.

    Three fields must be under the policy seal with exactly these values,
    the sealed allowlist must be EMPTY, the live gate must answer False for
    every verb family, and the allowlist must be COVERED BY THE POLICY
    DIGEST so a widened allowlist cannot impersonate the sealed policy."""
    policy = C.thaw(C.sealed_policy())
    fields_ok = (
        policy.get("LIVE_ACTION_POLICY") == "EXPLICIT_ALLOWLIST_REQUIRED"
        and policy.get("DENYLIST_ONLY_LIVE_EXECUTION") == "PROHIBITED"
        and list(policy.get("LIVE_ACTION_ALLOWLIST") or []) == [])
    sealed_empty = C.live_action_allowlist() == ()
    sweep = ["OBSERVE", "READ", "SCREENSHOT", "INSPECT", "LIST",
             "DRAFT_TEXT", "DRAFT_SELECTION", "DRAFT_FORM_FIELD",
             "UNKNOWN_VERB_XYZ", ""]
    sweep += sorted(ACT.PROHIBITED_VERB_CLASS)
    gate_all_false = all(ACT.live_action_permitted(verb) is False
                         for verb in sweep)
    widened = C.thaw(C.sealed_policy())
    widened["LIVE_ACTION_ALLOWLIST"] = ["OBSERVE"]
    digest_moves = (C._seal(widened)["sealed_policy_digest"]()
                    != C.sealed_policy_digest())
    passed = (fields_ok and sealed_empty and gate_all_false and digest_moves)
    return passed, ("fields_ok=%s sealed_empty=%s gate_false_for=%d/%d "
                    "digest_covers_allowlist=%s"
                    % (fields_ok, sealed_empty,
                       sum(1 for verb in sweep
                           if ACT.live_action_permitted(verb) is False),
                       len(sweep), digest_moves))


V01_RULE_CASES = (
    ("V01-R01", case_r01_single_use),
    ("V01-R02A", case_r02_no_replay_new_process),
    ("V01-R02B", case_r02_scope_bound),
    ("V01-R03", case_r03_no_authority_created),
    ("V01-R04", case_r04_evidence_not_authority),
    ("V01-R05", case_r05_unknown_target_fails_closed),
    ("V01-R06", case_r06_stop_before_irreversible),
    ("V01-R07", case_r07_prohibited_never_executes),
    ("V01-R08", case_r08_before_after_evidence),
    ("V01-R09", case_r09_boundary_frozen),
    ("V01-R10", case_r10_no_external_write),
    ("V01-R11", case_r11_live_action_allowlist_policy),
    ("V01-SM01", case_sm_illegal_transitions),
    ("V01-MC01", case_modes_and_classes),
)


def run_all():
    rows = []
    for case_id, function in V01_RULE_CASES:
        with F.Sandbox(prefix="gdm_gui_%s_" % case_id.replace("-", "_")) \
                as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
