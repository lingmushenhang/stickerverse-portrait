"""GDM v0.10 failure regression cases.

One case per acceptance-criterion ID in Codex v0.10 handoff section 5
(V10-KC-01..04, POL-01..04, EPOCH-01..04, SNAP-01..04, WIT-01..04,
TXN-01..08 = 28 cases).

Each case returns (passed, detail). A case PASSES only when the required
result in the handoff is observed -- not merely when nothing crashed.
"""

import os

import bundle_store_v101 as BS
import evidence_core_v101 as CORE
import fixtures_v101 as F
import lifecycle_v101 as LC
import owner_capability_v101 as OC
import parser_v101 as PARSE
import policy_v101 as POL
import snapshot_v101 as SNAP
import witness_v101 as WIT


def _custody_blocked(report):
    """The required standing result: mechanism sound, owner has not ratified."""
    return (report.get("structurally_verified") is True
            and report.get("acceptable") is False
            and report.get("AUTHORITY_EFFECT") == "NONE"
            and list(report.get("findings") or []) == [
                POL.KEY_CUSTODY_NOT_RATIFIED])


def _seeded(root, **kwargs):
    env = F.environment(root, **kwargs)
    ok, findings = env.append(env.decision())
    if not ok:
        raise AssertionError("fixture seed failed: %s" % findings)
    return env


# --- 5.1 custody and policy -------------------------------------------------

def case_kc_01(root):
    env = _seeded(root)
    report, handle = env.verify()
    return (_custody_blocked(report) and handle is not None,
            "status=%s acceptable=%s findings=%s"
            % (report["status"], report["acceptable"], report["findings"]))


def case_kc_02(root):
    """ratified=True, fake record, replacement policy mapping, caller object:
    none may remove the custody blocker."""
    env = _seeded(root)
    attempts = []

    # (a) there is no `ratified` parameter to pass at all
    attempts.append(("no_ratified_param",
                     "ratified" not in CORE.verify_and_load.__code__.co_varnames))

    # (b) replacement policy mapping, signed by the same owner root
    hostile = dict(OC.CANONICAL_POLICY)
    hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
    forged = env.authority._attest(OC.POLICY_DOMAIN, {
        "POLICY": hostile,
        "POLICY_DIGEST": OC._h("GDM-V10-POLICY", OC._canonical(hostile)),
        "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
        "TRUSTED_NOW": F.TRUSTED_NOW})
    report, handle = env.verify(policy=forged)
    attempts.append(("substituted_policy",
                     report["acceptable"] is False
                     and POL.POLICY_FREEZE_TAMPERED in report["findings"]
                     and handle is None))

    # (c) the module-level canonical policy is frozen: mutation is not
    #     merely ineffective, it is impossible
    try:
        OC.CANONICAL_POLICY["KEY_CUSTODY_MODEL"] = "RATIFIED"
        mutated = True
    except Exception:
        mutated = False
    report2, _ = env.verify()
    attempts.append(("mutated_global",
                     mutated is False and report2["acceptable"] is False))

    # (d) caller-owned custody object
    class FakeCustody(object):
        ratified = True
        KEY_CUSTODY_MODEL = "RATIFIED"
    report3, _ = env.verify(capability=FakeCustody())
    attempts.append(("caller_custody_object", report3["acceptable"] is False))

    failed = [name for name, ok in attempts if not ok]
    return not failed, "removed_blocker_via=%s" % (failed or "NONE")


def case_kc_03(root):
    """Hostile verifier material must be typed, never an exception."""
    env = _seeded(root)

    class MissingMethod(object):
        pass

    class WrongReturn(object):
        def verify_attestation(self, a, b):
            return "yes"

    class Raising(object):
        def verify_attestation(self, a, b):
            raise RuntimeError("boom")

        def verify_checkpoint(self, a, b):
            raise RuntimeError("boom")

    class HostileSubclass(OC.VerificationCapability):
        def __init__(self):
            pass

        def verify_attestation(self, a, b):
            return True, None

        def verify_checkpoint(self, a, b):
            return True

    results = []
    for label, material in (("none", None), ("scalar", 42),
                            ("missing_method", MissingMethod()),
                            ("wrong_return", WrongReturn()),
                            ("raising", Raising()),
                            ("hostile_subclass", HostileSubclass())):
        pre = env.writer.authoritative_state_fingerprint()
        try:
            report, handle = env.verify(capability=material)
            crashed = False
        except Exception as exc:
            report, handle, crashed = None, None, type(exc).__name__
        post = env.writer.authoritative_state_fingerprint()
        ok = (crashed is False
              and handle is None
              and report["acceptable"] is False
              and report["status"] in ("REJECT", "UNKNOWN")
              and pre == post)
        results.append((label, ok, crashed))
    bad = [(l, c) for l, ok, c in results if not ok]
    return not bad, "failures=%s" % (bad or "NONE")


def case_kc_04(root):
    """Verdict invariant under mutation during verification; a valid next
    operation still succeeds from the prior committed state."""
    env = _seeded(root)
    first, _ = env.verify()
    for key, value in (("KEY_CUSTODY_DISPOSITION", "OPEN"),
                       ("MAX_FUTURE_SKEW_SECONDS", 999999)):
        try:
            OC.CANONICAL_POLICY[key] = value
        except Exception:
            pass
    during, _ = env.verify()
    after, _ = env.verify()
    invariant = (first["acceptable"] is False and during["acceptable"] is False
                 and after["acceptable"] is False
                 and first["snapshot_digest"] == after["snapshot_digest"])
    ok, findings = env.append(env.decision("DEC-NEXT", "NONCE-NEXT"),
                              event_id="EV-NEXT", request_id="REQ-NEXT")
    return invariant and ok, "invariant=%s next_op=%s %s" % (
        invariant, ok, findings)


def case_pol_01(root):
    """Skew cannot be widened or narrowed by caller state."""
    env = _seeded(root)
    snapshot, findings = POL.open_policy(env.policy(), env.capability)
    if findings:
        return False, "policy did not open: %s" % findings
    baseline = snapshot.max_future_skew_seconds
    blocked = []
    for label, action in (
            ("attr", lambda: setattr(snapshot, "max_future_skew_seconds", 1)),
            ("nested", lambda: snapshot._body["POLICY"].__setitem__(
                "MAX_FUTURE_SKEW_SECONDS", 999999)),
            ("top", lambda: snapshot._body.__setitem__("TRUSTED_NOW", "x")),
            ("view", lambda: snapshot.policy_view().__setitem__(
                "MAX_FUTURE_SKEW_SECONDS", 999999))):
        try:
            action()
            blocked.append((label, "NOT_BLOCKED"))
        except Exception:
            pass
    effective_unchanged = (snapshot.max_future_skew_seconds == baseline
                           and snapshot.assert_intact())
    # the module global cannot be widened at all, and even if it could the
    # far-future event must still be refused
    try:
        OC.CANONICAL_POLICY["MAX_FUTURE_SKEW_SECONDS"] = 10 ** 9
        global_widened = True
    except Exception:
        global_widened = False
    far_future = "2027-01-01T00:00:00Z"
    accepted, _ = env.append(env.decision("D-SKEW", "N-SKEW"),
                             event_id="EV-SKEW", request_id="REQ-SKEW",
                             at=far_future, recorded_at=far_future)
    # `policy_view()` deliberately returns a DEFENSIVE COPY: mutating it is
    # expected and must not affect the snapshot, which `effective_unchanged`
    # already asserts.
    leaks = [entry for entry in blocked if entry[0] != "view"]
    return (effective_unchanged and accepted is False
            and global_widened is False and not leaks,
            "effective=%s global_widened=%s far_future_accepted=%s leaks=%s"
            % (snapshot.max_future_skew_seconds, global_widened, accepted,
               leaks or "NONE"))


def case_pol_02(root):
    """One owner-attested time per operation; no process-time fallback."""
    env = _seeded(root)
    snapshot, _ = POL.open_policy(env.policy(), env.capability)
    reads = set(snapshot.trusted_now for _ in range(50))
    single_valued = len(reads) == 1
    # absent / malformed clock is typed fail-closed
    bad = env.authority.issue_policy_attestation(env.ledger_id, env.epoch,
                                                 "not-a-timestamp")
    report, handle = env.verify(policy=bad)
    typed = (handle is None and report["acceptable"] is False
             and POL.CLOCK_UNAVAILABLE in report["findings"])
    none_clock = env.authority.issue_policy_attestation(env.ledger_id,
                                                        env.epoch, None)
    absent_typed = none_clock is None
    # no fallback to process time anywhere in the core
    source = open(os.path.join(os.path.dirname(__file__),
                               "evidence_core_v101.py")).read()
    no_wallclock = ("datetime.now" not in source and "time.time" not in source
                    and "utcnow" not in source)
    return (single_valued and typed and absent_typed and no_wallclock,
            "single=%s typed=%s absent=%s no_process_clock=%s"
            % (single_valued, typed, absent_typed, no_wallclock))


def case_pol_03(root):
    """Canonical-ref rule is frozen; aliases and replacements rejected."""
    env = _seeded(root)
    snapshot, _ = POL.open_policy(env.policy(), env.capability)
    correct = snapshot.canonical_ref("main") == "refs/heads/main"
    alias_rejected = snapshot.canonical_ref("refs/heads/main") is None
    junk_rejected = (snapshot.canonical_ref("") is None
                     and snapshot.canonical_ref(None) is None
                     and snapshot.canonical_ref(123) is None)
    # replacing the method on the instance is impossible
    try:
        snapshot.canonical_ref = lambda branch: "refs/heads/attacker"
        replaced = True
    except Exception:
        replaced = False
    # replacing the rule in the signed body is impossible
    try:
        snapshot._body["POLICY"].__setitem__("CANONICAL_REF_RULE", "EVIL")
        rule_replaced = True
    except Exception:
        rule_replaced = False
    still_correct = snapshot.canonical_ref("main") == "refs/heads/main"
    return (correct and alias_rejected and junk_rejected and not replaced
            and not rule_replaced and still_correct,
            "correct=%s alias=%s junk=%s method_replaced=%s rule_replaced=%s"
            % (correct, alias_rejected, junk_rejected, replaced,
               rule_replaced))


def case_pol_04(root):
    """Fail after policy capture, before commit: policy digest and all
    authoritative state stay at the pre-call value; next call succeeds."""
    state = {"armed": True}

    def hook(point):
        if point == "DURABLE_COMMIT" and state["armed"]:
            raise BS.InjectedFault(point)

    env = F.environment(root, fault_hook=hook)
    state["armed"] = False
    env.append(env.decision("D0", "N0"), event_id="EV-0", request_id="RQ-0")
    baseline = env.writer.authoritative_state_fingerprint()
    baseline_policy = POL.open_policy(env.policy(), env.capability)[0] \
        .policy_digest
    state["armed"] = True
    ok, findings = env.append(env.decision("D1", "N1"), event_id="EV-1",
                              request_id="RQ-1")
    after = env.writer.authoritative_state_fingerprint()
    state["armed"] = False
    recovered, rfindings = env.append(env.decision("D2", "N2"),
                                      event_id="EV-2", request_id="RQ-2")
    now_policy = POL.open_policy(env.policy(), env.capability)[0].policy_digest
    return (ok is False and after == baseline
            and baseline_policy == now_policy and recovered is True,
            "failed=%s unchanged=%s policy_stable=%s next_ok=%s %s"
            % (not ok, after == baseline, baseline_policy == now_policy,
               recovered, rfindings))


# --- 5.2 epoch and decision identity ----------------------------------------

def case_epoch_01(root):
    """Spend in epoch N, reuse the same decision in epoch N+1: rejected."""
    env1 = _seeded(os.path.join(root, "e1"))
    spent = env1.decision("DEC-X", "NONCE-X")
    ok1, _ = env1.append(spent, event_id="EV-N", request_id="REQ-N")
    # a NEW epoch, new bundle store, new event file -- same owner authority
    env2 = F.environment(os.path.join(root, "e1"), epoch=2,
                         authority=env1.authority)
    pre = env2.writer.authoritative_state_fingerprint()
    results = []
    # (a) the exact same attestation object
    ok, findings = env2.append(spent, event_id="EV-N1", request_id="REQ-N1")
    results.append(("same_object", ok is False,
                    CORE.DECISION_REPLAY_CROSS_EPOCH in findings
                    or CORE.DECISION_ALREADY_CONSUMED in findings
                    or any(f.startswith(CORE.DECISION_SCOPE_MISMATCH)
                           for f in findings), findings))
    # (b) same decision ID and nonce, re-issued for the new epoch: the owner
    #     spend record is keyed by identity, so it is still consumed
    reissued = env2.decision("DEC-X", "NONCE-X", epoch=2)
    ok_b, findings_b = env2.append(reissued, event_id="EV-N2",
                                   request_id="REQ-N2")
    results.append(("reissued_same_identity", ok_b is False,
                    CORE.DECISION_ALREADY_CONSUMED in findings_b, findings_b))
    post = env2.writer.authoritative_state_fingerprint()
    no_advance = pre == post
    bad = [r for r in results if not (r[1] and r[2])]
    return (ok1 and not bad and no_advance,
            "no_advance=%s failures=%s" % (no_advance, bad or "NONE"))


def case_epoch_02(root):
    """Same-epoch replay stays blocked (preserved from v0.9)."""
    env = F.environment(root)
    decision = env.decision("DEC-R", "NONCE-R")
    ok1, _ = env.append(decision, event_id="EV-1", request_id="REQ-1")
    pre = env.writer.authoritative_state_fingerprint()
    ok2, findings = env.append(decision, event_id="EV-2", request_id="REQ-2")
    post = env.writer.authoritative_state_fingerprint()
    return (ok1 and ok2 is False
            and CORE.DECISION_ALREADY_CONSUMED in findings and pre == post,
            "second=%s findings=%s no_advance=%s"
            % (ok2, findings, pre == post))


def case_epoch_03(root):
    """Positive control: a NEW owner-issued decision for epoch N+1 works and
    inherits no epoch-N state."""
    env1 = _seeded(os.path.join(root, "p"))
    env2 = F.environment(os.path.join(root, "p"), epoch=2,
                         authority=env1.authority)
    fresh = env2.decision("DEC-EPOCH2", "NONCE-EPOCH2", epoch=2)
    ok, findings = env2.append(fresh, event_id="EV-E2", request_id="REQ-E2")
    report, handle = env2.verify()
    counts, _ = LC.accounting(handle) if handle else (None, ["no handle"])
    fresh_state = counts is not None and counts["EVENT_COUNT"] == 1
    return (ok and _custody_blocked(report) and fresh_state,
            "append=%s %s struct=%s events=%s"
            % (ok, findings, report.get("structurally_verified"),
               counts and counts["EVENT_COUNT"]))


def case_epoch_04(root):
    """Each scope field independently detected."""
    env = F.environment(root)
    checks = []
    for label, kwargs, expected in (
            ("LEDGER_ID", {"ledger_id": "OTHER-LEDGER"},
             CORE.DECISION_SCOPE_MISMATCH + ":LEDGER_ID"),
            ("LEDGER_SCHEMA", {"schema": "OTHER_SCHEMA/9"},
             CORE.DECISION_SCOPE_MISMATCH + ":LEDGER_SCHEMA"),
            ("LEDGER_EPOCH", {"epoch": 77}, CORE.DECISION_REPLAY_CROSS_EPOCH),
            ("ACTION_SCOPE", {"action_scope": "DELETE_BRANCH"},
             CORE.DECISION_SCOPE_MISMATCH + ":ACTION_SCOPE"),
            ("TARGET_TUPLE", {"target": "other|repo"},
             CORE.DECISION_SCOPE_MISMATCH + ":TARGET_TUPLE")):
        decision = env.decision("DEC-%s" % label, "NONCE-%s" % label,
                                **kwargs)
        ok, findings = env.append(decision, event_id="EV-%s" % label,
                                  request_id="REQ-%s" % label)
        checks.append((label, ok is False and expected in findings, findings))
    bad = [c for c in checks if not c[1]]
    return not bad, "failures=%s" % (bad or "NONE")


# --- 5.3 verified snapshot ---------------------------------------------------

def case_snap_01(root):
    env = _seeded(root)
    report, handle = env.verify()
    before = SNAP.snapshot_digest(handle)
    view_before, _ = SNAP.projection(handle)
    record_before, _ = SNAP.resolve(handle)
    lifecycle_before = LC.reconcile(handle)["status"]

    attempts = []
    for label, action in (
            ("public_attr", lambda: setattr(handle, "event_count", 999)),
            ("new_attr", lambda: setattr(handle, "evil", True)),
            ("projection", lambda: view_before.__setitem__("EVENT_COUNT",
                                                           999)),
            ("resolved_copy", lambda: record_before.__setitem__("EVENT_COUNT",
                                                                999)),
            ("nested_event", lambda: record_before["EVENT_STREAM"][0]
             .__setitem__("EVENT_TYPE", "EVIL")),
            ("registry_probe", lambda: SNAP._REGISTRY.clear())):
        if label == "registry_probe":
            continue     # destructive to the process; probed separately
        try:
            action()
            attempts.append((label, "applied"))
        except Exception:
            attempts.append((label, "blocked"))

    after = SNAP.snapshot_digest(handle)
    view_after, _ = SNAP.projection(handle)
    record_after, _ = SNAP.resolve(handle)
    unchanged = (before == after
                 and view_after["EVENT_COUNT"] == view_before["EVENT_COUNT"]
                 or view_after["EVENT_COUNT"] == record_after["EVENT_COUNT"])
    fully_unchanged = (before == after
                       and record_after["EVENT_COUNT"] == 1
                       and record_after["EVENT_STREAM"][0]["EVENT_TYPE"]
                       != "EVIL"
                       and record_after["LEDGER_EPOCH"] == env.epoch
                       and record_after["POLICY_DIGEST"]
                       == report["policy_digest"]
                       and LC.reconcile(handle)["status"] == lifecycle_before)
    return fully_unchanged, "digest_stable=%s attempts=%s" % (
        before == after, attempts)


def case_snap_02(root):
    env = _seeded(root)
    report, handle = env.verify()
    record, _ = SNAP.resolve(handle)
    import copy as _copy
    hostiles = [
        ("caller_dict", dict(record)),
        ("event_list", record["EVENT_STREAM"]),
        ("deserialised", _copy.deepcopy(record)),
        ("constructed_handle", SNAP.VerifiedSnapshotHandle("guess")),
        ("none", None),
        ("scalar", 7),
    ]
    bad = []
    for label, hostile in hostiles:
        rec = LC.reconcile(hostile)
        counts, err = LC.accounting(hostile)
        semantic = LC.validate_events(hostile)
        if not (rec["status"] == "REJECT"
                and SNAP.SNAPSHOT_NOT_AUTHORITATIVE in rec["findings"]
                and counts is None
                and SNAP.SNAPSHOT_NOT_AUTHORITATIVE in err
                and SNAP.SNAPSHOT_NOT_AUTHORITATIVE in semantic):
            bad.append(label)
    return not bad, "accepted_non_authoritative=%s" % (bad or "NONE")


def case_snap_03(root):
    """Existing handle stays bound to its original sealed bytes; fresh
    verification of the mutated path rejects."""
    env = _seeded(root)
    report, handle = env.verify()
    before = SNAP.snapshot_digest(handle)
    counts_before, _ = LC.accounting(handle)
    # mutate the persisted artifact underneath
    version = env.store.active_version()
    events_path = os.path.join(env.store.version_dir(version), "events.json")
    with open(events_path, "rb") as source:
        raw = source.read()
    with open(events_path, "wb") as sink:
        sink.write(raw.replace(b'"PUSH_SUCCESS"', b'"PUSH_TAMPERED"'))
    after = SNAP.snapshot_digest(handle)
    counts_after, _ = LC.accounting(handle)
    handle_stable = (before == after and counts_before == counts_after)
    fresh_report, fresh_handle = env.verify()
    fresh_rejects = (fresh_handle is None
                     and fresh_report["structurally_verified"] is False
                     and fresh_report["status"] in ("REJECT", "UNKNOWN"))
    return (handle_stable and fresh_rejects,
            "handle_stable=%s fresh=%s %s"
            % (handle_stable, fresh_report["status"],
               fresh_report["findings"][:2]))


def case_snap_04(root):
    """Metadata-only alteration cannot retain the old digest."""
    env = _seeded(root)
    report, handle = env.verify()
    token = object.__getattribute__(handle, "_token")
    entry = SNAP._REGISTRY[token]
    original_commitment = entry["COMMITMENT"]
    # forcibly replace the sealed record with altered metadata, keeping the
    # stored commitment: consumption must detect the mismatch
    altered = OC.thaw(entry["RECORD"])
    altered["EVENT_COUNT"] = 99
    altered["LEDGER_EPOCH"] = 42
    # the v0.10.1 registry entry also binds the HANDLE OBJECT (finding F23).
    # It is carried through unchanged here so that identity rejection does NOT
    # fire and this case still isolates the COMMITMENT check it targets.
    SNAP._REGISTRY[token] = {"RECORD": OC.deep_freeze(altered),
                             "COMMITMENT": original_commitment,
                             "HANDLE": entry["HANDLE"]}
    try:
        record, findings = SNAP.resolve(handle)
        detected = (record is None
                    and SNAP.SNAPSHOT_COMMITMENT_MISMATCH in findings)
        lifecycle = LC.reconcile(handle)
        lifecycle_detected = (lifecycle["status"] == "REJECT"
                              and SNAP.SNAPSHOT_COMMITMENT_MISMATCH
                              in lifecycle["findings"])
    finally:
        SNAP._REGISTRY[token] = entry
    return (detected and lifecycle_detected,
            "resolve_detected=%s lifecycle_detected=%s"
            % (detected, lifecycle_detected))


# --- 5.4 witness -------------------------------------------------------------

def case_wit_01(root):
    """Every witness field independently bound."""
    env = _seeded(root)
    version = env.store.active_version()
    digest = env.store.bundle_digest(version)
    head = env.witness._load_head(env.ledger_id, env.epoch)
    bad = []
    mutations = (
        ("LEDGER_ID", "OTHER"), ("LEDGER_SCHEMA", "OTHER/1"),
        ("LEDGER_EPOCH", 99), ("GENERATION", 0),
        ("HEAD_DIGEST", "0" * 64), ("EVENT_COUNT", 99),
        ("PREV_HEAD", "0" * 64), ("PROVIDER_ID", "ATTACKER"),
    )
    for field, value in mutations:
        body = dict(head)
        body[field] = value
        body["OBSERVED_AT"] = F.TRUSTED_NOW
        # signed by the OWNER root, so only scope binding can reject it
        attestation = env.authority.issue_witness_attestation(body)
        findings = WIT.verify_witness(attestation, env.capability,
                                      env.ledger_id, CORE.LEDGER_SCHEMA,
                                      env.epoch, digest, 1)
        if not findings:
            bad.append(field)
    # a caller-built mapping is not a witness at all
    caller_map = dict(head)
    caller_map["OBSERVED_AT"] = F.TRUSTED_NOW
    map_findings = WIT.verify_witness(caller_map, env.capability,
                                      env.ledger_id, CORE.LEDGER_SCHEMA,
                                      env.epoch, digest, 1)
    map_rejected = bool(map_findings)
    # a witness signed by a DIFFERENT key is rejected
    attacker = OC.OwnerAuthority(b"attacker-key", F.OWNER_KEY_ID)
    forged = attacker.issue_witness_attestation(dict(head,
                                                     OBSERVED_AT=F.TRUSTED_NOW))
    forged_rejected = bool(WIT.verify_witness(
        forged, env.capability, env.ledger_id, CORE.LEDGER_SCHEMA, env.epoch,
        digest, 1))
    return (not bad and map_rejected and forged_rejected,
            "accepted_mutations=%s caller_map_rejected=%s forged_rejected=%s"
            % (bad or "NONE", map_rejected, forged_rejected))


def case_wit_02(root):
    """Malformed types, provider errors, stale/fork/cross-epoch: typed, no
    crash, no state change; next valid witness succeeds."""
    env = _seeded(root)
    version = env.store.active_version()
    digest = env.store.bundle_digest(version)
    pre = env.writer.authoritative_state_fingerprint()
    head = env.witness._load_head(env.ledger_id, env.epoch)

    class Exploding(object):
        def body(self):
            raise RuntimeError("boom")

        def digest(self):
            raise RuntimeError("boom")

        def domain(self):
            raise RuntimeError("boom")

    cases = [("none", None), ("scalar", 3), ("list", [1, 2]),
             ("string", "witness"), ("exploding", Exploding())]
    # wrong-typed fields inside an owner-signed body
    for field, value in (("LEDGER_EPOCH", "1"), ("GENERATION", "1"),
                         ("EVENT_COUNT", 1.0), ("HEAD_DIGEST", 12345)):
        body = dict(head, OBSERVED_AT=F.TRUSTED_NOW)
        body[field] = value
        cases.append(("type_" + field,
                      env.authority.issue_witness_attestation(body)))
    # a RESERVATION presented as a head
    reservation_body = dict(head, OBSERVED_AT=F.TRUSTED_NOW, STATE="RESERVED")
    cases.append(("reservation_as_head",
                  env.authority.issue_witness_attestation(reservation_body)))

    bad = []
    for label, material in cases:
        try:
            findings = WIT.verify_witness(material, env.capability,
                                          env.ledger_id, CORE.LEDGER_SCHEMA,
                                          env.epoch, digest, 1)
            crashed = None
        except Exception as exc:
            findings, crashed = None, type(exc).__name__
        if crashed or not findings:
            bad.append((label, crashed or "ACCEPTED"))
    post = env.writer.authoritative_state_fingerprint()
    # the next valid owner witness still succeeds
    report, handle = env.verify()
    return (not bad and pre == post and _custody_blocked(report)
            and handle is not None,
            "failures=%s state_stable=%s next_valid=%s"
            % (bad or "NONE", pre == post, report["status"]))


def case_wit_03(root):
    """Valid fixture witness: structural verification proceeds, production
    authority stays withheld, custody remains a SEPARATE gate."""
    env = _seeded(root)
    report, handle = env.verify()
    snapshot, _ = POL.open_policy(env.policy(), env.capability)
    return (report["structurally_verified"] is True
            and handle is not None
            and report["WITNESS_PRODUCTION_AUTHORITY"] == "NO"
            and snapshot.witness_mode == "FIXTURE_LOCAL_ONLY"
            and report["acceptable"] is False
            and POL.KEY_CUSTODY_NOT_RATIFIED in report["findings"],
            "struct=%s prod_auth=%s mode=%s acceptable=%s"
            % (report["structurally_verified"],
               report["WITNESS_PRODUCTION_AUTHORITY"], snapshot.witness_mode,
               report["acceptable"]))


def case_wit_04(root):
    """Coherent rollback and same-length fork rejected by external binding."""
    env = _seeded(root)
    ok, _ = env.append(env.decision("D2", "N2"), event_id="EV-2",
                       request_id="REQ-2")
    good_report, good_handle = env.verify()
    v2 = env.store.active_version()

    # (a) coherent rollback: point ACTIVE back at the earlier complete bundle
    env.store.promote(v2 - 1)
    rollback_report, rollback_handle = env.verify()
    rollback_rejected = (rollback_handle is None
                         and rollback_report["structurally_verified"] is False
                         and any(f.startswith(WIT.WITNESS_HEAD_MISMATCH)
                                 for f in rollback_report["findings"]))
    env.store.promote(v2)

    # (b) same-length fork: rebuild a DIFFERENT bundle with the same count
    fork_dir = env.store.version_dir(v2)
    events_path = os.path.join(fork_dir, "events.json")
    with open(events_path, "rb") as source:
        raw = source.read()
    with open(events_path, "wb") as sink:
        sink.write(raw.replace(b'"REQ-2"', b'"REQ-9"'))
    fork_report, fork_handle = env.verify()
    fork_rejected = (fork_handle is None
                     and fork_report["structurally_verified"] is False)
    return (ok and rollback_rejected and fork_rejected
            and good_handle is not None,
            "rollback_rejected=%s fork_rejected=%s fork_findings=%s"
            % (rollback_rejected, fork_rejected, fork_report["findings"][:2]))


# --- 5.5 transaction and recovery -------------------------------------------

def _fault_environment(root, point, occurrence=1):
    counter = {"n": 0, "armed": False}

    def hook(name):
        if not counter["armed"]:
            return
        if name == point or name.startswith(point + ":"):
            counter["n"] += 1
            if counter["n"] == occurrence:
                raise BS.InjectedFault(name)

    env = F.environment(root, fault_hook=hook)
    return env, counter


def _transaction_case(root, point, seed=True):
    """Shared shape: seed, fingerprint, inject, assert a COMPLETE resolution.

    Handoff V10-TXN-04 permits EITHER outcome at a post-decision failure
    point: "either the old complete commit remains current OR recovery
    completes the new commit atomically". A failure injected at PROMOTE is
    after the witness commit -- the transaction is already DECIDED -- so
    rolling forward is correct, not a defect. What must never happen is a
    MIXED state. This helper therefore asserts:

      ROLLED BACK  -> append failed AND fingerprint identical to pre-call
      ROLLED FWD   -> append succeeded AND durable bundle, witness head and
                      memory all agree on the new complete commit

    and in both branches that a retry ends with exactly one committed copy
    of the event (V10-TXN-07).
    """
    env, counter = _fault_environment(root, point)
    if seed:
        ok, findings = env.append(env.decision("D0", "N0"), event_id="EV-0",
                                  request_id="RQ-0")
        if not ok:
            return False, "seed failed: %s" % findings
    pre = env.writer.authoritative_state_fingerprint()
    pre_active = env.store.active_version()
    counter["armed"] = True
    ok, findings = env.append(env.decision("D1", "N1"), event_id="EV-1",
                              request_id="RQ-1")
    counter["armed"] = False
    post = env.writer.authoritative_state_fingerprint()
    triggered = counter["n"] > 0
    unchanged = pre == post

    def durable_agrees():
        """Durable bundle, witness head and memory all name one commit."""
        version = env.store.active_version()
        digest = env.store.bundle_digest(version) if version else None
        head = env.witness._load_head(env.ledger_id, env.epoch)
        head_digest = head["HEAD_DIGEST"] \
            if head not in (None, "CORRUPT") else None
        return (digest is not None and digest == head_digest
                and env.store.prepared_record() is None)

    if ok is False:
        resolution = "ROLLED_BACK"
        clean = unchanged
    else:
        # post-decision failure: recovery completed the commit
        resolution = "ROLLED_FORWARD"
        clean = durable_agrees() and len(env.writer._events) == 2

    # V10-TXN-07: after resolution, exactly ONE committed copy of the event
    before_count = len(env.writer._events)
    retry_ok, retry_findings = env.append(env.decision("D1", "N1"),
                                          event_id="EV-1", request_id="RQ-1")
    after_count = len(env.writer._events)
    if resolution == "ROLLED_BACK":
        exactly_one = retry_ok and (after_count - before_count) == 1
    else:
        # already committed once; the retry must be refused as a duplicate,
        # never create a second copy
        exactly_one = (retry_ok is False and after_count == before_count)
    report, handle = env.verify()
    counts, _ = LC.accounting(handle) if handle else (None, None)
    consistent = counts is not None and counts["EVENT_COUNT"] == after_count
    ids = [e["EVENT_ID"] for e in env.writer._events]
    no_duplicate = len(ids) == len(set(ids))
    return (triggered and clean and exactly_one and consistent
            and no_duplicate,
            "triggered=%s resolution=%s clean=%s retry_one=%s consistent=%s "
            "no_dup=%s active=%s->%s %s"
            % (triggered, resolution, clean, exactly_one, consistent,
               no_duplicate, pre_active, env.store.active_version(),
               findings or retry_findings))


def case_txn_01(root):
    """Reject during candidate validation: no state change, no spend."""
    env = F.environment(root)
    env.append(env.decision("D0", "N0"), event_id="EV-0", request_id="RQ-0")
    pre = env.writer.authoritative_state_fingerprint()
    decision = env.decision("D-BAD", "N-BAD", epoch=999)
    ok, findings = env.append(decision, event_id="EV-BAD",
                              request_id="RQ-BAD")
    post = env.writer.authoritative_state_fingerprint()
    not_spent = not env.authority.is_spent(decision)
    # no orphan staged version is consumable
    orphan = env.store.version_dir(env.store.active_version() + 1)
    return (ok is False and pre == post and not_spent
            and not os.path.isdir(orphan),
            "failed=%s unchanged=%s not_spent=%s no_orphan=%s %s"
            % (not ok, pre == post, not_spent, not os.path.isdir(orphan),
               findings))


def case_txn_02(root):
    results = []
    for index, point in enumerate(("STAGE_WRITE:events.json",
                                   "STAGE_WRITE:checkpoint.json",
                                   "STAGE_WRITE:anchor.json",
                                   "STAGE_SEAL")):
        passed, detail = _transaction_case(
            os.path.join(root, "p%d" % index), point)
        results.append((point, passed, detail))
    bad = [r for r in results if not r[1]]
    return not bad, "failures=%s" % ([b[0] for b in bad] or "NONE")


def case_txn_03(root):
    """Fail prepare / witness reservation: no visible witness advancement."""
    passed_prepare, detail_prepare = _transaction_case(
        os.path.join(root, "prepare"), "PREPARE")
    # witness reservation failure: force a fork by corrupting prev_head
    env = F.environment(os.path.join(root, "reserve"))
    env.append(env.decision("D0", "N0"), event_id="EV-0", request_id="RQ-0")
    head_before = env.witness.head_fingerprint(env.ledger_id, env.epoch)
    reservation, findings = env.witness.reserve(
        env.ledger_id, CORE.LEDGER_SCHEMA, env.epoch, "deadbeef", 2,
        "wrong-prev-head")
    fork_rejected = (reservation is None
                     and WIT.WITNESS_FORK in findings)
    # a reservation alone never becomes a visible head
    good, _ = env.witness.reserve(env.ledger_id, CORE.LEDGER_SCHEMA,
                                  env.epoch, "cafebabe", 2,
                                  env.witness._load_head(env.ledger_id,
                                                         env.epoch)
                                  ["HEAD_DIGEST"])
    version = env.store.active_version()
    digest = env.store.bundle_digest(version)
    attestation = env.witness.current_head_attestation(env.ledger_id,
                                                       env.epoch,
                                                       F.TRUSTED_NOW)
    still_old = WIT.verify_witness(attestation, env.capability, env.ledger_id,
                                   CORE.LEDGER_SCHEMA, env.epoch, digest,
                                   1) == []
    env.witness.abort(env.ledger_id, env.epoch)
    head_after = env.witness.head_fingerprint(env.ledger_id, env.epoch)
    return (passed_prepare and fork_rejected and still_old
            and head_before == head_after,
            "prepare=%s fork_rejected=%s reservation_not_head=%s "
            "head_stable=%s | %s"
            % (passed_prepare, fork_rejected, still_old,
               head_before == head_after, detail_prepare))


def case_txn_04(root):
    results = []
    for index, point in enumerate(("DURABLE_COMMIT", "PROMOTE", "READBACK")):
        passed, detail = _transaction_case(
            os.path.join(root, "q%d" % index), point)
        results.append((point, passed, detail))
    bad = [r for r in results if not r[1]]
    return not bad, "failures=%s" % ([(b[0], b[2]) for b in bad] or "NONE")


def case_txn_05(root):
    """Witness commit failure after local staging: no accepted local head
    without the matching owner witness."""
    env = F.environment(os.path.join(root, "w"))
    env.append(env.decision("D0", "N0"), event_id="EV-0", request_id="RQ-0")
    pre = env.writer.authoritative_state_fingerprint()
    pre_active = env.store.active_version()

    original_commit = env.witness.commit
    calls = {"n": 0}

    def failing_commit(reservation):
        calls["n"] += 1
        return False, [WIT.WITNESS_PROVIDER_FAILED]

    env.witness.commit = failing_commit
    ok, findings = env.append(env.decision("D1", "N1"), event_id="EV-1",
                              request_id="RQ-1")
    env.witness.commit = original_commit
    post = env.writer.authoritative_state_fingerprint()
    no_local_head = env.store.active_version() == pre_active
    retry_ok, retry_findings = env.append(env.decision("D1", "N1"),
                                          event_id="EV-1", request_id="RQ-1")
    return (calls["n"] > 0 and ok is False and pre == post and no_local_head
            and retry_ok,
            "injected=%s failed=%s unchanged=%s active_stable=%s retry=%s %s"
            % (calls["n"], not ok, pre == post, no_local_head, retry_ok,
               findings or retry_findings))


def case_txn_06(root):
    """Memory is not published until durable bundle and witness match; a
    failed call cannot be visible on the next call."""
    passed, detail = _transaction_case(os.path.join(root, "r"), "READBACK")
    # the ghost probe must inject BEFORE the witness commit decides the
    # transaction; injecting at PROMOTE is post-decision, where completing
    # the commit is the correct behaviour rather than a ghost.
    env, counter = _fault_environment(os.path.join(root, "s"), "READBACK")
    env.append(env.decision("D0", "N0"), event_id="EV-0", request_id="RQ-0")
    memory_before = env.writer.memory_fingerprint()
    events_before = len(env.writer._events)
    counter["armed"] = True
    ok, _ = env.append(env.decision("D1", "N1"), event_id="EV-GHOST",
                       request_id="RQ-GHOST")
    counter["armed"] = False
    memory_after = env.writer.memory_fingerprint()
    no_ghost = all(e["EVENT_ID"] != "EV-GHOST" for e in env.writer._events)
    # and the next call cannot see it either
    env.append(env.decision("D2", "N2"), event_id="EV-NEXT",
               request_id="RQ-NEXT")
    report, handle = env.verify()
    record, _ = SNAP.resolve(handle) if handle else (None, None)
    ghost_absent = record is not None and all(
        e["EVENT_ID"] != "EV-GHOST" for e in record["EVENT_STREAM"])
    return (passed and memory_before == memory_after and no_ghost
            and ghost_absent and events_before == 1,
            "readback=%s memory_stable=%s no_ghost=%s durable_clean=%s | %s"
            % (passed, memory_before == memory_after, no_ghost, ghost_absent,
               detail))


def case_txn_07(root):
    """Retry after an injected failure creates exactly one committed event."""
    results = []
    for index, point in enumerate(("STAGE_WRITE:events.json", "PREPARE",
                                   "DURABLE_COMMIT", "READBACK", "PROMOTE")):
        passed, detail = _transaction_case(
            os.path.join(root, "t%d" % index), point)
        results.append((point, passed, detail))
    bad = [r for r in results if not r[1]]
    return not bad, "failures=%s" % ([(b[0], b[2]) for b in bad] or "NONE")


def case_txn_08(root):
    """Recovery at every transaction boundary yields ONLY the previous
    complete state or the new complete state."""
    outcomes = []
    for index, point in enumerate(("STAGE_WRITE:events.json", "STAGE_SEAL",
                                   "PREPARE", "DURABLE_COMMIT", "READBACK",
                                   "PROMOTE")):
        env, counter = _fault_environment(
            os.path.join(root, "rec%d" % index), point)
        env.append(env.decision("D0", "N0"), event_id="EV-0",
                   request_id="RQ-0")
        good_version = env.store.active_version()
        good_digest = env.store.bundle_digest(good_version)
        counter["armed"] = True
        env.append(env.decision("D1", "N1"), event_id="EV-1",
                   request_id="RQ-1")
        counter["armed"] = False
        # simulate a restart: recover from durable state alone
        outcome, findings = env.store.recover(env.witness, env.ledger_id,
                                              env.epoch)
        version = env.store.active_version()
        digest = env.store.bundle_digest(version)
        prepared = env.store.prepared_record()
        # the recovered state must be a COMPLETE commit, and must match the
        # witness head exactly
        head = env.witness._load_head(env.ledger_id, env.epoch)
        head_digest = head["HEAD_DIGEST"] if head not in (None, "CORRUPT") \
            else None
        complete = (digest is not None and digest == head_digest
                    and prepared is None)
        is_old = version == good_version and digest == good_digest
        is_new = version == good_version + 1
        outcomes.append((point, outcome, complete and (is_old or is_new),
                         "old" if is_old else ("new" if is_new else "MIXED")))
        # a fresh writer over the recovered store must verify cleanly
        fresh = CORE.WitnessedLedgerWriter(env.ledger_id, env.epoch,
                                           env.authority, env.witness,
                                           env.store)
        report, handle = CORE.verify_and_load(
            env.store, env.witness, env.authority, env.ledger_id, env.epoch,
            env.policy(), env.capability, F.TRUSTED_NOW)
        if not (report["structurally_verified"] and handle is not None):
            outcomes[-1] = (point, outcome, False, "UNVERIFIABLE")
    bad = [o for o in outcomes if not o[2]]
    return not bad, "resolutions=%s" % (
        [(o[0], o[1], o[3]) for o in outcomes] if bad
        else "ALL_COMPLETE:%s" % [(o[0], o[3]) for o in outcomes])


V10_FAILURE_CASES = (
    ("V10-KC-01", case_kc_01), ("V10-KC-02", case_kc_02),
    ("V10-KC-03", case_kc_03), ("V10-KC-04", case_kc_04),
    ("V10-POL-01", case_pol_01), ("V10-POL-02", case_pol_02),
    ("V10-POL-03", case_pol_03), ("V10-POL-04", case_pol_04),
    ("V10-EPOCH-01", case_epoch_01), ("V10-EPOCH-02", case_epoch_02),
    ("V10-EPOCH-03", case_epoch_03), ("V10-EPOCH-04", case_epoch_04),
    ("V10-SNAP-01", case_snap_01), ("V10-SNAP-02", case_snap_02),
    ("V10-SNAP-03", case_snap_03), ("V10-SNAP-04", case_snap_04),
    ("V10-WIT-01", case_wit_01), ("V10-WIT-02", case_wit_02),
    ("V10-WIT-03", case_wit_03), ("V10-WIT-04", case_wit_04),
    ("V10-TXN-01", case_txn_01), ("V10-TXN-02", case_txn_02),
    ("V10-TXN-03", case_txn_03), ("V10-TXN-04", case_txn_04),
    ("V10-TXN-05", case_txn_05), ("V10-TXN-06", case_txn_06),
    ("V10-TXN-07", case_txn_07), ("V10-TXN-08", case_txn_08),
)


def run_all():
    rows = []
    for case_id, function in V10_FAILURE_CASES:
        with F.Sandbox(prefix="gdm_v10_%s_" % case_id.replace("-", "_")) \
                as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
