"""GDM GUI Execution Adapter v0.1 — Builder test runner.

SECTION 1  RULE CONFORMANCE  one or more cases per mission rule (1..10),
                             plus the state machine and mode/class matrix.
SECTION 2  BUILDER RED TEAM  isolation cases: each defeats every other
                             defence so exactly one check remains standing.
SECTION 3  CRASH PROBE       an INDEPENDENT totality measurement. It is not
                             derived from failing rows: in the v0.10 audit a
                             derived counter was structurally 0 in any
                             passing run and four documents cited it as
                             evidence.
SECTION 4  SHADOW ASSERTIONS the structural guarantees, re-measured.

This is BUILDER EVIDENCE ONLY.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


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


def crash_probe():
    """Feed hostile input directly to every boundary function and count
    ESCAPING exceptions. Returns (escapes, probes_run)."""
    sys.path.insert(0, HERE)
    import execution_dispatch_v01 as DISPATCH
    import gui_action_v01 as ACT
    import gui_approval_v01 as APPROVAL
    import gui_capability_v01 as C
    import gui_evidence_v01 as EV
    import gui_identity_v01 as ID
    import gui_state_machine_v01 as SM
    import parser_v01 as PARSE

    hostile = [None, 0, 1, 2, -1, 1.5, True, False, "", "x", b"", b"\xff",
               [], [1], {}, {"a": 1}, (), object(), float("nan"),
               float("inf")]
    escapes = []
    probes = 0
    authority = C.OwnerAuthority(b"probe-key", "PROBE")
    capability = authority.verification_capability()
    registry = ID.OwnerTargetRegistry(authority)

    for value in hostile:
        calls = [
            ("parse_bytes", lambda v=value: PARSE.parse_bytes(v)),
            ("read_object", lambda v=value: PARSE.read_object(
                _fd_safe_path_probe(v))),
            ("exact_keys", lambda v=value: PARSE.exact_keys(v, ("a",))),
            ("exact_types", lambda v=value: PARSE.exact_types(v, {"a": str})),
            ("validate_intent", lambda v=value: ACT.validate_intent(v)),
            ("classify", lambda v=value: ACT.classify(v)),
            ("requires_review", lambda v=value: ACT.requires_ceo_review(v)),
            ("live_forbidden", lambda v=value: ACT.live_execution_forbidden(v)),
            ("resolve_target", lambda v=value: ID.resolve_target(
                registry, v, v, v)),
            ("registry_lookup", lambda v=value: registry.lookup(v)),
            ("verify_approval", lambda v=value: APPROVAL.verify_approval(
                v, v, authority, v, v)),
            ("consume", lambda v=value: APPROVAL.consume(
                v, v, authority, v, v)),
            ("spend_key", lambda v=value: APPROVAL.spend_key(
                v if type(v) is dict else {})),
            ("verify_evidence", lambda v=value: EV.verify_evidence(v, v)),
            ("verify_pair", lambda v=value: EV.verify_pair(v, v, v, v)),
            ("promote", lambda v=value: EV.promote_to_authority(v)),
            ("capture", lambda v=value: EV.capture(
                authority, "i", "t", "BROWSER", "OBSERVE_ONLY", v, "at", v)),
            ("adapter_for", lambda v=value: DISPATCH.adapter_for(v)),
            ("deep_freeze", lambda v=value: C.deep_freeze(v)),
            ("thaw", lambda v=value: C.thaw(v)),
            ("digest", lambda v=value: C.digest("D", v)),
            ("capability_verify", lambda v=value: capability.verify(v, v)),
            ("is_minted_cap", lambda v=value: C.is_owner_minted_capability(v)),
            ("is_minted_rec", lambda v=value: C.is_owner_minted_record(v)),
            ("is_spent", lambda v=value: authority.is_spent(
                v if type(v) is str else "k")),
        ]
        for label, call in calls:
            probes += 1
            try:
                call()
            except Exception as exc:
                escapes.append((label, type(exc).__name__))
        # adapters
        for execution_class in ("BROWSER", "COMPUTER_GUI", "API"):
            adapter, _ = DISPATCH.adapter_for(execution_class)
            for label, call in (("simulate",
                                 lambda v=value, a=adapter: a.simulate(v, v, v)),
                                ("observe",
                                 lambda v=value, a=adapter: a.observe(v))):
                probes += 1
                try:
                    call()
                except Exception as exc:
                    escapes.append((label, type(exc).__name__))
        # lifecycle transitions
        life = SM.ActionLifecycle(value, registry, capability, authority)
        for label, call in (("sm_observe", lambda v=value: life.observe(v, v, v)),
                            ("sm_draft", lambda v=value: life.draft(v)),
                            ("sm_review", life.require_ceo_review),
                            ("sm_approve", lambda v=value: life.approve(v)),
                            ("sm_execute", lambda v=value: life.execute(v, v, v)),
                            ("sm_verify", life.verify),
                            ("sm_report", life.report),
                            ("sm_fingerprint", life.fingerprint)):
            probes += 1
            try:
                call()
            except Exception as exc:
                escapes.append((label, type(exc).__name__))
    return escapes, probes


def real_action_census():
    """Measure REAL_GUI_ACTION_COUNT and EXTERNAL_WRITE_COUNT directly.

    Not derived from a flag and not asserted in prose: every execution class
    is driven through a full simulated action, and the census counts any
    result that claims a real action or a non-zero external write. It also
    re-checks that no adapter holds a driver and that none advertises an
    implemented live capability."""
    sys.path.insert(0, HERE)
    import execution_dispatch_v01 as DISPATCH
    import fixtures_v01 as F
    import gui_capability_v01 as C
    import gui_state_machine_v01 as SM

    real_actions = 0
    external_writes = 0
    drivers_bound = 0
    live_capabilities = 0
    simulated = 0
    with F.Sandbox(prefix="gdm_gui_census_") as root:
        for execution_class in C.EXECUTION_CLASSES:
            env = F.environment(os.path.join(root, execution_class),
                                execution_class=execution_class)
            adapter = env.adapter()
            if adapter.real_driver is not None:
                drivers_bound += 1
            if adapter.capabilities().get("LIVE_CAPABILITIES_IMPLEMENTED"):
                live_capabilities += 1
            life, findings = env.run_to(SM.VERIFIED)
            result = getattr(life, "_result", {}) or {}
            if result.get("REAL_ACTION_PERFORMED") is not False:
                real_actions += 1
            if result.get("EXTERNAL_WRITE") != 0:
                external_writes += 1
            if result.get("SIMULATED") is True:
                simulated += 1
    return {"REAL_GUI_ACTION_COUNT": real_actions,
            "EXTERNAL_WRITE_COUNT": external_writes,
            "REAL_DRIVERS_BOUND": drivers_bound,
            "LIVE_CAPABILITIES_ADVERTISED": live_capabilities,
            "SIMULATED_ACTIONS_RECORDED": simulated}


def shadow_assertions():
    """Re-measure the structural shadow guarantees."""
    sys.path.insert(0, HERE)
    import execution_dispatch_v01 as DISPATCH
    import gui_capability_v01 as C

    rows = []
    rows.append(("EXECUTION_MODE", C.thaw(C.sealed_policy())["EXECUTION_MODE"],
                 C.thaw(C.sealed_policy())["EXECUTION_MODE"] == "SHADOW_ONLY"))
    rows.append(("SHADOW_ONLY_SEALED", C.shadow_only(),
                 C.shadow_only() is True))
    rows.append(("LIVE_EXECUTION_PERMITTED", C.live_execution_permitted(),
                 C.live_execution_permitted() is False))
    rows.append(("BOUNDARY_INTACT", C.boundary_intact(),
                 C.boundary_intact() is True))
    bound = []
    implemented = []
    for execution_class in C.EXECUTION_CLASSES:
        adapter, _ = DISPATCH.adapter_for(execution_class)
        if adapter.real_driver is not None:
            bound.append(execution_class)
        caps = adapter.capabilities()
        if caps.get("LIVE_CAPABILITIES_IMPLEMENTED"):
            implemented.append(execution_class)
    rows.append(("REAL_DRIVER_BOUND", len(bound), len(bound) == 0))
    rows.append(("LIVE_CAPABILITIES_IMPLEMENTED", len(implemented),
                 len(implemented) == 0))
    rows.append(("SUPPORTED_EXECUTION_CLASSES",
                 len(DISPATCH.supported_classes()),
                 len(DISPATCH.supported_classes()) == 5))
    rows.append(("GUI_MODES", len(C.GUI_MODES), len(C.GUI_MODES) == 4))
    rows.append(("PROHIBITED_CLASSES", len(C.prohibited_classes()),
                 len(C.prohibited_classes()) == 8))
    # Gate 3 (shadow closure): denylist-only live execution is prohibited;
    # live requires an explicit allowlist entry; the v0.1 allowlist is EMPTY.
    import gui_action_v01 as ACT
    policy = C.thaw(C.sealed_policy())
    rows.append(("LIVE_ACTION_POLICY", policy.get("LIVE_ACTION_POLICY"),
                 policy.get("LIVE_ACTION_POLICY")
                 == "EXPLICIT_ALLOWLIST_REQUIRED"))
    rows.append(("DENYLIST_ONLY_LIVE_EXECUTION",
                 policy.get("DENYLIST_ONLY_LIVE_EXECUTION"),
                 policy.get("DENYLIST_ONLY_LIVE_EXECUTION") == "PROHIBITED"))
    rows.append(("LIVE_ACTION_ALLOWLIST_SIZE", len(C.live_action_allowlist()),
                 len(C.live_action_allowlist()) == 0))
    gate_sweep = ["OBSERVE", "READ", "SCREENSHOT", "INSPECT", "LIST",
                  "DRAFT_TEXT", "DRAFT_SELECTION", "DRAFT_FORM_FIELD",
                  "UNKNOWN_VERB_XYZ", ""] + sorted(ACT.PROHIBITED_VERB_CLASS)
    permitted_count = sum(1 for verb in gate_sweep
                          if ACT.live_action_permitted(verb))
    rows.append(("LIVE_ACTION_PERMITTED_VERBS", permitted_count,
                 permitted_count == 0))
    return rows


def main():
    sys.path.insert(0, HERE)
    import v01_isolation_cases as ISOLATION
    import v01_red_team_cases as REDTEAM
    import v01_rule_conformance_cases as RULES
    import gui_state_machine_v01 as SM

    print("=" * 78)
    print("GDM GUI EXECUTION ADAPTER v0.1 - BUILDER TEST RUN (SHADOW_MODE_ONLY)")
    print("=" * 78)
    print("")

    print("SECTION 1 - RULE CONFORMANCE (mission rules 1..10)")
    print("-" * 78)
    rule_rows = RULES.run_all()
    for case_id, passed, detail in rule_rows:
        print("  %-11s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:98]))
    rule_pass = sum(1 for _, passed, _ in rule_rows if passed)
    print("  RULE_CONFORMANCE            : %d/%d" % (rule_pass,
                                                     len(rule_rows)))
    print("")

    print("SECTION 2 - BUILDER RED TEAM (isolation cases)")
    print("-" * 78)
    red_rows = REDTEAM.run_all()
    for case_id, passed, detail in red_rows:
        print("  %-11s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:98]))
    red_pass = sum(1 for _, passed, _ in red_rows if passed)
    print("  BUILDER_RED_TEAM            : %d/%d" % (red_pass, len(red_rows)))
    print("")

    print("SECTION 2B - ISOLATION CASES (one live check each)")
    print("-" * 78)
    iso_rows = ISOLATION.run_all()
    for case_id, passed, detail in iso_rows:
        print("  %-11s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:98]))
    iso_pass = sum(1 for _, passed, _ in iso_rows if passed)
    print("  ISOLATION_CASES             : %d/%d" % (iso_pass, len(iso_rows)))
    print("")

    all_rows = rule_rows + red_rows + iso_rows

    print("SECTION 3 - INDEPENDENT CRASH PROBE")
    print("-" * 78)
    escapes, probes = crash_probe()
    uncaught_rows = sum(1 for _, passed, detail in all_rows
                        if not passed and "UNCAUGHT" in detail)
    crash_count = len(escapes) + uncaught_rows
    print("  BOUNDARY_PROBES_RUN         : %d" % probes)
    print("  ESCAPED_EXCEPTIONS          : %d" % len(escapes))
    print("  CASE_LEVEL_UNCAUGHT         : %d" % uncaught_rows)
    print("  UNHANDLED_INPUT_CRASH       : %d" % crash_count)
    for label, kind in escapes[:8]:
        print("      ESCAPED %s -> %s" % (label, kind))
    print("")

    print("SECTION 4 - SHADOW AND BOUNDARY ASSERTIONS")
    print("-" * 78)
    shadow_rows = shadow_assertions()
    for label, value, ok in shadow_rows:
        print("  %-32s : %-14s %s" % (label, value, "OK" if ok else "VIOLATED"))
    shadow_ok = all(ok for _, _, ok in shadow_rows)
    print("  STATE_MACHINE_STATES        : %d" % len(SM.STATES))
    print("  DRAFTED_CAN_REACH_EXECUTED  : %s"
          % (SM.EXECUTED in SM.LEGAL_TRANSITIONS[SM.DRAFTED]))
    graph_ok = SM.EXECUTED not in SM.LEGAL_TRANSITIONS[SM.DRAFTED]
    print("  EXPLICIT_ALLOWLIST_REQUIRED : YES")
    print("  LIVE_ACTION_ALLOWLIST       : EMPTY")
    print("  LIVE_GUI_ACTION             : IMPOSSIBLE")
    print("  LIVE_GDM_AUTHORITY_BINDING  : BLOCKED")
    print("  ROOT_AUTHORITY_PROVENANCE_GAP: YES")
    print("  P4                          : FROZEN")
    print("")

    census = real_action_census()
    print("SECTION 5 - REAL ACTION CENSUS (measured, not asserted)")
    print("-" * 78)
    for key in ("REAL_GUI_ACTION_COUNT", "EXTERNAL_WRITE_COUNT",
                "REAL_DRIVERS_BOUND", "LIVE_CAPABILITIES_ADVERTISED",
                "SIMULATED_ACTIONS_RECORDED"):
        print("  %-32s : %s" % (key, census[key]))
    census_ok = (census["REAL_GUI_ACTION_COUNT"] == 0
                 and census["EXTERNAL_WRITE_COUNT"] == 0
                 and census["REAL_DRIVERS_BOUND"] == 0
                 and census["LIVE_CAPABILITIES_ADVERTISED"] == 0
                 and census["SIMULATED_ACTIONS_RECORDED"] == 5)
    print("  %-32s : %s" % ("CENSUS", "OK" if census_ok else "VIOLATED"))
    print("")

    everything = (rule_pass == len(rule_rows) and red_pass == len(red_rows)
                  and iso_pass == len(iso_rows)
                  and crash_count == 0 and shadow_ok and graph_ok
                  and census_ok)

    print("=" * 78)
    print("SUMMARY")
    print("=" * 78)
    print("")
    print("RULE_CONFORMANCE            : %d/%d" % (rule_pass, len(rule_rows)))
    print("BUILDER_RED_TEAM            : %d/%d" % (red_pass, len(red_rows)))
    print("ISOLATION_CASES             : %d/%d" % (iso_pass, len(iso_rows)))
    print("FAIL / SKIP / ERROR         : %d / 0 / 0"
          % (len(all_rows) - rule_pass - red_pass - iso_pass))
    print("UNHANDLED_INPUT_CRASH       : %d" % crash_count)
    print("SHADOW_ASSERTIONS           : %s" % ("HELD" if shadow_ok
                                                else "VIOLATED"))
    print("STATE_GRAPH_STOPS_AT_REVIEW : %s" % ("YES" if graph_ok else "NO"))
    print("EXECUTION_MODE              : SHADOW_ONLY")
    print("REAL_GUI_ACTION_COUNT       : %d"
          % census["REAL_GUI_ACTION_COUNT"])
    print("EXTERNAL_WRITE_COUNT        : %d"
          % census["EXTERNAL_WRITE_COUNT"])
    print("")
    print("BUILDER_RESULT: %s" % ("PASS" if everything else "FAIL"))
    print("")
    print("This is BUILDER EVIDENCE ONLY. A green Builder suite is not")
    print("Independent QA, not authority promotion, not provenance closure,")
    print("and not authorization to bind live GDM authority or open P4.")
    print("GUI evidence is EVIDENCE ONLY and is never canonical GDM authority.")
    print("INDEPENDENT_QA_REQUIRED")
    return 0 if everything else 1


if __name__ == "__main__":
    raise SystemExit(main())
