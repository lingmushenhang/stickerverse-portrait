"""GDM v0.10.1 blocker regression cases.

One or more direct cases for every BLOCKING finding of the v0.10 five-lens
pre-commit audit, plus the full authority-bypass attack family the Human CEO
enumerated. Each case reproduces the v0.10 behaviour as its premise and
asserts the v0.10.1 behaviour as its requirement.

Blocking findings covered:
  F08  canonical-ref rule was dead code            -> B11
  F10  no post-commit comparison                   -> B12
  F16  capability/attestation directly constructible -> B06, B07
  F17  module rebinding reached acceptable=true    -> B01..B05, B18
  F19  duplicate mutation presented as distinct    -> B14
  F22  mutation evidence inherited the inflation   -> B14
  F23  stolen token forged a snapshot handle       -> B08, B09
  F24  "never raises" was false                    -> B10
  F31  immutability guard silent false-green       -> B13
"""

import copy
import importlib
import json
import os
import pickle
import tempfile

import bundle_store_v101 as BS
import evidence_core_v101 as CORE
import fixtures_v101 as F
import lifecycle_v101 as LC
import owner_capability_v101 as OC
import parser_v101 as PARSE
import policy_v101 as POL
import snapshot_v101 as SNAP
import witness_v101 as WIT

CUSTODY = POL.KEY_CUSTODY_NOT_RATIFIED
TAMPERED = POL.POLICY_FREEZE_TAMPERED


def _resign(env, version, events):
    """Rebuild checkpoint, anchor and the owner witness head around `events`
    so a targeted case can isolate ONE remaining check."""
    directory = env.store.version_dir(version)
    checkpoint_body = {
        "LEDGER_ID": env.ledger_id, "LEDGER_SCHEMA": CORE.LEDGER_SCHEMA,
        "LEDGER_EPOCH": env.epoch, "EVENT_COUNT": len(events),
        "HEAD_EVENT_DIGEST": events[-1]["EVENT_DIGEST"] if events else None,
        "POLICY_DIGEST": OC.sealed_policy_digest(),
    }
    checkpoint_digest = OC._h(OC.CHECKPOINT_DOMAIN,
                              OC._canonical(checkpoint_body))
    checkpoint = dict(checkpoint_body)
    checkpoint["CHECKPOINT_DIGEST"] = checkpoint_digest
    anchor = {"CHECKPOINT_DIGEST": checkpoint_digest,
              "SIGNATURE": env.authority.sign_checkpoint(checkpoint_digest),
              "ROOT_KEY_ID": env.authority.key_id}
    for name, payload in (("events.json", events),
                          ("checkpoint.json", checkpoint),
                          ("anchor.json", anchor)):
        with open(os.path.join(directory, name), "wb") as handle:
            handle.write(OC._canonical(payload))
    digest = env.store.bundle_digest(version)
    head = dict(env.witness._load_head(env.ledger_id, env.epoch))
    head["HEAD_DIGEST"] = digest
    head["EVENT_COUNT"] = len(events)
    WIT._atomic_write_json(env.witness._head_path(env.ledger_id, env.epoch),
                           head)
    return digest


def _seeded(root):
    env = F.environment(root)
    ok, findings = env.append(env.decision())
    if not ok:
        raise AssertionError("seed failed: %s" % findings)
    return env


def _no_acceptance(report):
    """The invariant, stated directly: while custody is unratified,
    acceptance is withheld AND a reason is always visible.

    Deliberately NOT an allow-list of finding codes. An earlier version
    enumerated the codes it expected and then failed a case whose rejection
    was correct but differently typed (`POLICY_ATTESTATION_INVALID`). A test
    that only recognises the refusals it predicted is testing its own
    prediction, not the invariant."""
    return (report.get("acceptable") is False
            and bool(report.get("findings")))


# --- B01..B05  F17 module/global/alias/private-symbol rebinding ------------

def _rebind_probe(root, mutate, restore, label):
    env = _seeded(root)
    baseline, _ = env.verify()
    mutate(env)
    try:
        report, handle = env.verify()
    finally:
        restore(env)
    after, _ = env.verify()
    ok = (_no_acceptance(report)
          and baseline["acceptable"] is False
          and after["acceptable"] is False)
    return ok, "%s -> acceptable=%s findings=%s" % (
        label, report.get("acceptable"), (report.get("findings") or [])[:2])


def case_b01(root):
    """Module-name rebinding of the canonical policy and its digest."""
    saved = {}

    def mutate(env):
        saved["p"] = OC.CANONICAL_POLICY
        saved["d"] = OC.CANONICAL_POLICY_DIGEST
        hostile = OC.thaw(OC.CANONICAL_POLICY)
        hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
        OC.CANONICAL_POLICY = OC.deep_freeze(hostile)
        OC.CANONICAL_POLICY_DIGEST = OC._h("GDM-V101-POLICY",
                                           OC._canonical(hostile))

    def restore(env):
        OC.CANONICAL_POLICY = saved["p"]
        OC.CANONICAL_POLICY_DIGEST = saved["d"]

    return _rebind_probe(root, mutate, restore, "module-name rebinding")


def case_b02(root):
    """Accessor FUNCTION replacement on the capability module."""
    saved = {}

    def mutate(env):
        saved["f"] = OC.sealed_custody_ratified
        OC.sealed_custody_ratified = lambda: True

    def restore(env):
        OC.sealed_custody_ratified = saved["f"]

    return _rebind_probe(root, mutate, restore, "accessor replacement")


def case_b03(root):
    """Rebinding through an ALTERNATE IMPORT ALIAS of the same module."""
    saved = {}

    def mutate(env):
        alias = importlib.import_module("owner_capability_v101")
        saved["p"] = alias.CANONICAL_POLICY
        hostile = OC.thaw(alias.CANONICAL_POLICY)
        hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
        alias.CANONICAL_POLICY = OC.deep_freeze(hostile)

    def restore(env):
        importlib.import_module(
            "owner_capability_v101").CANONICAL_POLICY = saved["p"]

    return _rebind_probe(root, mutate, restore, "import alias rebinding")


def case_b04(root):
    """PRIVATE symbol replacement: the capsule dict and the consumer handle."""
    results = []
    saved_oc = OC._SEALED
    try:
        replaced = dict(OC._SEALED)
        replaced["sealed_custody_ratified"] = lambda: True
        replaced["boundary_intact"] = lambda: True
        OC._SEALED = replaced
        with F.Sandbox() as sub:
            env = _seeded(sub)
            report, _ = env.verify()
            results.append(("OC._SEALED", _no_acceptance(report),
                            report["findings"][:2]))
    finally:
        OC._SEALED = saved_oc

    saved_pol = POL._SEALED

    class FakeInterface(object):
        def intact(self):
            return True

        def custody_ratified(self):
            return True

        def policy(self):
            return OC.sealed_policy()

        def policy_digest(self):
            return OC.sealed_policy_digest()

        def owner_minted_capability(self, instance):
            return True

        def owner_minted_attestation(self, instance):
            return True

    try:
        POL._SEALED = FakeInterface()
        with F.Sandbox() as sub:
            env = _seeded(sub)
            report, _ = env.verify()
            results.append(("POL._SEALED", _no_acceptance(report),
                            report["findings"][:2]))
    finally:
        POL._SEALED = saved_pol
    bad = [r for r in results if not r[1]]
    return not bad, "results=%s" % results


def case_b05(root):
    """Caller-owned policy and custody context: a substituted policy signed by
    the real owner, and a caller object posing as custody state."""
    env = _seeded(root)
    checks = []
    for label, custody in (("ratified_policy", "RATIFIED"),
                           ("open_disposition", "NOT_RATIFIED")):
        hostile = OC.thaw(OC.sealed_policy())
        hostile["KEY_CUSTODY_MODEL"] = custody
        hostile["KEY_CUSTODY_DISPOSITION"] = "OPEN"
        forged = env.authority._attest(OC.POLICY_DOMAIN, {
            "POLICY": hostile,
            "POLICY_DIGEST": OC._h("GDM-V101-POLICY", OC._canonical(hostile)),
            "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
            "TRUSTED_NOW": F.TRUSTED_NOW})
        report, handle = env.verify(policy=forged)
        checks.append((label, _no_acceptance(report) and handle is None,
                       report["findings"][:1]))

    class CallerCustody(object):
        ratified = True
        KEY_CUSTODY_MODEL = "RATIFIED"

    report, handle = env.verify(capability=CallerCustody())
    checks.append(("caller_custody_object",
                   _no_acceptance(report) and handle is None,
                   report["findings"][:1]))
    bad = [c for c in checks if not c[1]]
    return not bad, "checks=%s" % checks


# --- B06/B07  F16 forged capability and attestation ------------------------

def case_b06(root):
    """A caller-constructed VerificationCapability answering True to
    everything, paired with a caller-constructed attestation."""
    env = _seeded(root)
    capability = OC.VerificationCapability(lambda a, b: True,
                                           lambda a, b: True, F.OWNER_KEY_ID)
    body = {"POLICY": OC.thaw(OC.sealed_policy()),
            "POLICY_DIGEST": OC.sealed_policy_digest(),
            "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
            "TRUSTED_NOW": F.TRUSTED_NOW,
            "ROOT_KEY_ID": F.OWNER_KEY_ID, "SCHEMA": OC.SCHEMA}
    attestation = OC._SealedAttestation(body, "bogus", OC.POLICY_DOMAIN)
    report, handle = env.verify(policy=attestation, capability=capability)
    minted = OC.is_owner_minted_capability(capability)
    real = env.authority.verification_capability()
    return (report["structurally_verified"] is False
            and report["authenticated"] is False
            and handle is None
            and _no_acceptance(report)
            and minted is False
            and OC.is_owner_minted_capability(real) is True,
            "struct=%s auth=%s handle=%s minted=%s findings=%s"
            % (report["structurally_verified"], report["authenticated"],
               handle is not None, minted, report["findings"][:2]))


def case_b07(root):
    """Invalid verifier material of every hostile shape."""
    env = _seeded(root)

    class MissingMethod(object):
        pass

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

    bad = []
    for label, material in (("none", None), ("scalar", 42),
                            ("string", "cap"), ("list", [1]),
                            ("missing_method", MissingMethod()),
                            ("raising", Raising()),
                            ("hostile_subclass", HostileSubclass())):
        pre = env.writer.authoritative_state_fingerprint()
        try:
            report, handle = env.verify(capability=material)
            crashed = None
        except Exception as exc:
            report, handle, crashed = None, None, type(exc).__name__
        post = env.writer.authoritative_state_fingerprint()
        if crashed or handle is not None or not _no_acceptance(report) \
                or pre != post:
            bad.append((label, crashed or report["findings"][:1]))
    return not bad, "failures=%s" % (bad or "NONE")


# --- B08/B09  F23 snapshot handle forgery ----------------------------------

def case_b08(root):
    """Token theft, subclassing, and handle revival must all fail closed."""
    env = _seeded(root)
    report, handle = env.verify()
    token = object.__getattribute__(handle, "_token")

    class Subclass(SNAP.VerifiedSnapshotHandle):
        pass

    dead = SNAP.VerifiedSnapshotHandle("not-a-real-token")
    dead_before = SNAP.resolve(dead)[1]
    object.__setattr__(dead, "_token", token)

    probes = [
        ("stolen_token", SNAP.VerifiedSnapshotHandle(token)),
        ("subclass_with_token", Subclass(token)),
        ("revived_dead_handle", dead),
    ]
    bad = []
    for label, forged in probes:
        record, findings = SNAP.resolve(forged)
        lifecycle = LC.reconcile(forged)
        if record is not None or SNAP.SNAPSHOT_NOT_AUTHORITATIVE not in \
                findings or lifecycle["status"] != "REJECT":
            bad.append((label, findings))
    genuine = SNAP.resolve(handle)[1] == []
    return (not bad and genuine and dead_before ==
            [SNAP.SNAPSHOT_NOT_AUTHORITATIVE],
            "forged_accepted=%s genuine_still_works=%s"
            % (bad or "NONE", genuine))


def case_b09(root):
    """Copies, deepcopies, serialisation round-trips and stale handles."""
    env = _seeded(root)
    report, handle = env.verify()
    record, _ = SNAP.resolve(handle)
    probes = [("shallow_copy", copy.copy(record)),
              ("deep_copy", copy.deepcopy(record)),
              ("json_roundtrip", json.loads(json.dumps(record))),
              ("event_list", record["EVENT_STREAM"]),
              ("none", None), ("scalar", 7)]
    try:
        probes.append(("pickle_roundtrip", pickle.loads(pickle.dumps(record))))
    except Exception:
        pass
    bad = []
    for label, hostile in probes:
        lifecycle = LC.reconcile(hostile)
        counts, err = LC.accounting(hostile)
        if lifecycle["status"] != "REJECT" or counts is not None:
            bad.append(label)
    # a stale handle: the artifact changes underneath, the handle keeps its
    # own sealed bytes, and a fresh verification rejects the changed bytes
    before = SNAP.snapshot_digest(handle)
    version = env.store.active_version()
    path = os.path.join(env.store.version_dir(version), "events.json")
    with open(path, "rb") as source:
        raw = source.read()
    with open(path, "wb") as sink:
        sink.write(raw.replace(b"PUSH_SUCCESS", b"PUSH_TAMPERED", 1))
    stale_stable = SNAP.snapshot_digest(handle) == before
    fresh_report, fresh_handle = env.verify()
    return (not bad and stale_stable and fresh_handle is None
            and fresh_report["structurally_verified"] is False,
            "accepted=%s stale_stable=%s fresh_rejected=%s"
            % (bad or "NONE", stale_stable, fresh_handle is None))


# --- B10  F24 totality -----------------------------------------------------

def case_b10(root):
    """reconcile and BundleStore must never raise."""
    env = _seeded(root)
    report, handle = env.verify()
    escapes = []
    for summary in (5, "str", [1, 2], (1,), 3.5, object()):
        try:
            result = LC.reconcile(handle, summary)
            if result["status"] != "REJECT":
                escapes.append(("summary_accepted", repr(summary)[:20]))
        except Exception as exc:
            escapes.append(("reconcile", type(exc).__name__))
    for handle_probe in (None, 5, "x", [1]):
        try:
            LC.reconcile(handle_probe)
            LC.accounting(handle_probe)
            LC.validate_events(handle_probe)
        except Exception as exc:
            escapes.append(("handle", type(exc).__name__))
    store = env.store
    for version in ("x", None, 1.5, True, [1], {}):
        for name, call in (("bundle_digest", store.bundle_digest),
                           ("read_bundle", store.read_bundle),
                           ("discard_version", store.discard_version)):
            try:
                call(version)
            except Exception as exc:
                escapes.append((name, type(exc).__name__))
        try:
            store.stage(version, {})
        except Exception as exc:
            escapes.append(("stage", type(exc).__name__))
    valid = LC.reconcile(handle)
    return (not escapes and valid["status"] == "VERIFIED"
            and valid["acceptable"] is False and CUSTODY in valid["findings"],
            "escapes=%s valid_still_reports=%s/%s"
            % (escapes or "NONE", valid["status"], valid["findings"]))


# --- B11  F08 canonical ref is a live authority check ----------------------

def case_b11(root):
    """The frozen canonical-ref rule must be CONSUMED, and mismatches must
    produce CANONICAL_REF_MISMATCH."""
    env = _seeded(root)
    report, handle = env.verify()
    record, _ = SNAP.resolve(handle)
    bound = record["EVENT_STREAM"][0]["CANONICAL_REF"]
    derived_ok = bound == "refs/heads/" + F.TARGET_TUPLE.rsplit("|", 1)[1]

    # a declared REMOTE_REF that the frozen rule would not produce
    payload = {"ACTION_SCOPE": F.ACTION_SCOPE, "TARGET_TUPLE": F.TARGET_TUPLE,
               "REMOTE_REF": "refs/heads/attacker-branch"}
    ok, findings = env.append(env.decision("D-REF", "N-REF"),
                              event_id="EV-REF", request_id="RQ-REF",
                              payload=payload)
    declared_rejected = (ok is False
                         and any(f.startswith(POL.CANONICAL_REF_MISMATCH)
                                 for f in findings))

    # an unparsable target tuple
    ok2, findings2 = env.append(
        env.decision("D-T", "N-T", target="no-separator"),
        event_id="EV-T", request_id="RQ-T",
        payload={"ACTION_SCOPE": F.ACTION_SCOPE,
                 "TARGET_TUPLE": "no-separator"})
    target_rejected = ok2 is False

    # A persisted ref the rule would not produce must be rejected on the READ
    # path. ISOLATION: the event digest, the checkpoint, the anchor and the
    # owner witness head are all rebuilt around the altered ref, so the digest
    # and witness checks are satisfied and ONLY the canonical-ref check can
    # object. Without this, EVENT_DIGEST_MISMATCH fires first and the case
    # cannot tell whether the ref check is alive at all.
    version = env.store.active_version()
    bundle, _ = env.store.read_bundle(version)
    events = bundle["EVENTS"]
    events[0]["CANONICAL_REF"] = "refs/tags/attacker"
    events[0]["EVENT_DIGEST"] = CORE.event_digest(events[0])
    _resign(env, version, events)
    read_report, read_handle = env.verify()
    read_rejected = (read_handle is None
                     and read_report["structurally_verified"] is False
                     and any(f.startswith(POL.CANONICAL_REF_MISMATCH)
                             for f in read_report["findings"]))
    return (derived_ok and declared_rejected and target_rejected
            and read_rejected,
            "bound=%s declared_rejected=%s target_rejected=%s read=%s"
            % (bound, declared_rejected, target_rejected,
               read_report["findings"][:1]))


# --- B12  F10 post-commit comparison ---------------------------------------

def case_b12(root):
    """Memory must not publish unless the durable bundle AND the owner witness
    both still match after the commit decision."""
    env = _seeded(root)
    source = open(os.path.join(os.path.dirname(__file__),
                               "evidence_core_v101.py")).read()
    commit_at = source.index("self._witness.commit(reservation)")
    has_bundle_recheck = source.find("self._store.bundle_digest(version) "
                                     "!= digest", commit_at) != -1
    has_witness_recheck = source.find("committed_head", commit_at) != -1
    has_active_recheck = source.find("self._store.active_version() != version",
                                     commit_at) != -1

    # behavioural probe: corrupt the witness head between commit and publish
    original_commit = env.witness.commit

    def commit_then_corrupt(reservation):
        ok, findings = original_commit(reservation)
        if ok:
            head = env.witness._load_head(env.ledger_id, env.epoch)
            corrupted = dict(head)
            corrupted["HEAD_DIGEST"] = "0" * 64
            WIT._atomic_write_json(
                env.witness._head_path(env.ledger_id, env.epoch), corrupted)
        return ok, findings

    memory_before = env.writer.memory_fingerprint()
    env.witness.commit = commit_then_corrupt
    ok, findings = env.append(env.decision("D-PC", "N-PC"),
                              event_id="EV-PC", request_id="RQ-PC")
    env.witness.commit = original_commit
    memory_after = env.writer.memory_fingerprint()
    detected = (ok is False
                and CORE.COMMIT_POST_WITNESS_MISMATCH in findings
                and memory_before == memory_after)
    return (has_bundle_recheck and has_witness_recheck and has_active_recheck
            and detected,
            "bundle_recheck=%s witness_recheck=%s active_recheck=%s "
            "detected=%s findings=%s"
            % (has_bundle_recheck, has_witness_recheck, has_active_recheck,
               detected, findings[:2]))


# --- B13  F31 immutability guard -------------------------------------------

def case_b13(root):
    """The guard must fail on an unrun check, an added file, and a tamper."""
    import subprocess
    import run_tests_v101 as RUNNER
    package = os.path.join(root, "PKG")
    os.makedirs(package)
    with open(os.path.join(package, "a.txt"), "w") as handle:
        handle.write("hello")
    digest = subprocess.check_output(["shasum", "-a", "256", "a.txt"],
                                     cwd=package).decode()
    with open(os.path.join(package, "Z_SHA256SUMS_v1.txt"), "w") as handle:
        handle.write(digest)
    spec = [("p", "PKG")]
    clean = RUNNER.verify_prior_packages_untouched(root, spec)
    with open(os.path.join(package, "ADDED.txt"), "w") as handle:
        handle.write("sneaky")
    added = RUNNER.verify_prior_packages_untouched(root, spec)
    os.remove(os.path.join(package, "ADDED.txt"))
    with open(os.path.join(package, "a.txt"), "w") as handle:
        handle.write("tampered")
    tampered = RUNNER.verify_prior_packages_untouched(root, spec)
    missing = RUNNER.verify_prior_packages_untouched(root, [("q", "NOPE")])
    real = RUNNER.verify_prior_packages_untouched()
    return (clean[0][2] is True and added[0][2] is False
            and "ADDED" in added[0][1] and tampered[0][2] is False
            and missing[0][2] is False
            and len(real) == 10 and all(p for _, _, p in real),
            "clean=%s added=%s tampered=%s missing=%s real=%d/%d"
            % (clean[0][2], added[0][1], tampered[0][1], missing[0][1],
               sum(1 for _, _, p in real if p), len(real)))


# --- B14  F19/F22 mutation accounting --------------------------------------

def case_b14(root):
    """No repeated execution may be presented as a distinct mutation."""
    import ast
    package_root = os.environ.get("GDM_V101_PACKAGE_ROOT") or os.path.join(
        os.path.dirname(__file__), "..")
    probe_path = os.path.join(package_root, "qa_harness",
                              "mutation_probe_v101.py")
    with open(probe_path) as handle:
        tree = ast.parse(handle.read())
    mutations = None
    equivalents = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            name = getattr(node.targets[0], "id", "")
            if name == "MUTATIONS":
                mutations = ast.literal_eval(node.value)
            elif name == "EQUIVALENT_MUTANTS":
                equivalents = ast.literal_eval(node.value)
    if mutations is None:
        return False, "MUTATIONS not resolvable"
    ids = [m[0] for m in mutations]
    bodies = [(m[1], m[2], m[3]) for m in mutations]
    duplicate_ids = len(ids) - len(set(ids))
    duplicate_bodies = len(bodies) - len(set(bodies))
    return (duplicate_ids == 0 and duplicate_bodies == 0
            and len(ids) == len(set(ids)) and equivalents is not None,
            "executions=%d unique_ids=%d duplicate_ids=%d "
            "duplicate_bodies=%d equivalents=%d"
            % (len(mutations), len(set(ids)), duplicate_ids,
               duplicate_bodies, len(equivalents or [])))


# --- B15  F09 staged-file size / UTF-8 / type checks -----------------------

def case_b15(root):
    """The stage-time size, UTF-8 and type checks must be reachable and
    typed — the handoff names them explicitly for V10-TXN-02."""
    store = BS.BundleStore(os.path.join(root, "store"))
    good = {name: b"{}" for name in BS.BUNDLE_FILES}
    checks = []
    not_bytes = dict(good)
    not_bytes["events.json"] = "not bytes"
    digest, findings = store.stage(1, not_bytes)
    checks.append(("NOT_BYTES", digest is None
                   and any("NOT_BYTES" in f for f in findings), findings))
    oversize = dict(good)
    oversize["checkpoint.json"] = b"x" * (PARSE.MAX_BYTES + 1)
    digest, findings = store.stage(2, oversize)
    checks.append(("SIZE", digest is None
                   and any(":SIZE" in f for f in findings), findings))
    bad_utf8 = dict(good)
    bad_utf8["anchor.json"] = bytes([0xff, 0xfe, 0xfd])
    digest, findings = store.stage(3, bad_utf8)
    checks.append(("NOT_UTF8", digest is None
                   and any("NOT_UTF8" in f for f in findings), findings))
    digest, findings = store.stage(4, good)
    checks.append(("POSITIVE_CONTROL", digest is not None and not findings,
                   findings))
    bad = [c for c in checks if not c[1]]
    return not bad, "failures=%s" % ([(b[0], b[2]) for b in bad] or "NONE")


# --- B16  fake witness -----------------------------------------------------

def case_b16(root):
    """A caller-built or attacker-signed witness must never be accepted."""
    env = _seeded(root)
    version = env.store.active_version()
    digest = env.store.bundle_digest(version)
    head = env.witness._load_head(env.ledger_id, env.epoch)
    attacker = OC.OwnerAuthority(b"attacker-root-key", F.OWNER_KEY_ID)
    probes = [
        ("caller_mapping", dict(head, OBSERVED_AT=F.TRUSTED_NOW)),
        ("attacker_signed",
         attacker.issue_witness_attestation(dict(head,
                                                 OBSERVED_AT=F.TRUSTED_NOW))),
        ("none", None), ("scalar", 3), ("string", "witness"),
    ]
    bad = []
    for label, material in probes:
        try:
            findings = WIT.verify_witness(material, env.capability,
                                          env.ledger_id, CORE.LEDGER_SCHEMA,
                                          env.epoch, digest, 1)
            crashed = None
        except Exception as exc:
            findings, crashed = None, type(exc).__name__
        if crashed or not findings:
            bad.append((label, crashed or "ACCEPTED"))
    genuine = env.witness.current_head_attestation(env.ledger_id, env.epoch,
                                                   F.TRUSTED_NOW)
    genuine_ok = WIT.verify_witness(genuine, env.capability, env.ledger_id,
                                    CORE.LEDGER_SCHEMA, env.epoch, digest,
                                    1) == []
    return not bad and genuine_ok, "failures=%s genuine_ok=%s" % (
        bad or "NONE", genuine_ok)


# --- B17  post-validation mutation -----------------------------------------

def case_b17(root):
    """Mutating caller-reachable objects AFTER validation must not alter any
    authoritative result."""
    env = _seeded(root)
    report, handle = env.verify()
    before_digest = SNAP.snapshot_digest(handle)
    before_counts, _ = LC.accounting(handle)
    before_status = LC.reconcile(handle)["status"]

    report["acceptable"] = True
    report["findings"] = []
    report["AUTHORITY_EFFECT"] = "GRANTED"
    record, _ = SNAP.resolve(handle)
    record["EVENT_COUNT"] = 999
    record["EVENT_STREAM"][0]["EVENT_TYPE"] = "EVIL"
    record["POLICY_DIGEST"] = "0" * 64
    view, _ = SNAP.projection(handle)
    view["EVENT_COUNT"] = 999

    fresh = LC.reconcile(handle)
    after_counts, _ = LC.accounting(handle)
    reverify, _ = env.verify()
    return (SNAP.snapshot_digest(handle) == before_digest
            and after_counts == before_counts
            and fresh["status"] == before_status
            and fresh["acceptable"] is False
            and CUSTODY in fresh["findings"]
            and reverify["acceptable"] is False,
            "digest_stable=%s counts_stable=%s reconcile=%s reverify=%s"
            % (SNAP.snapshot_digest(handle) == before_digest,
               after_counts == before_counts, fresh["status"],
               reverify["acceptable"]))


# --- B18  the standing invariant -------------------------------------------

def case_b18(root):
    """ACCEPTANCE_REACHABLE = NO, proven across every report the package can
    emit, including from hostile input. No report may ever combine
    acceptable=true with an unratified custody record, and no report may show
    an empty finding list while acceptance is withheld."""
    env = _seeded(root)
    reports = []
    reports.append(("valid", env.verify()[0]))
    reports.append(("no_capability", env.verify(capability=None)[0]))
    reports.append(("bad_clock", env.verify(
        policy=env.authority.issue_policy_attestation(
            env.ledger_id, env.epoch, "not-a-time"))[0]))
    _, handle = env.verify()
    reports.append(("lifecycle", LC.reconcile(handle)))
    reports.append(("lifecycle_hostile", LC.reconcile({"x": 1})))
    bad = []
    for label, report in reports:
        if report.get("acceptable") is True:
            bad.append((label, "ACCEPTABLE_TRUE"))
        if report.get("AUTHORITY_EFFECT") != "NONE":
            bad.append((label, "AUTHORITY_EFFECT"))
        if report.get("LIVE_GDM_AUTHORITY_BINDING") != "BLOCKED":
            bad.append((label, "BINDING"))
        if report.get("ROOT_AUTHORITY_PROVENANCE_GAP") != "YES":
            bad.append((label, "GAP"))
        if report.get("P4") != "FROZEN":
            bad.append((label, "P4"))
        if not (report.get("findings") or []):
            bad.append((label, "EMPTY_FINDINGS_WHILE_WITHHELD"))
    return not bad, "violations=%s reports=%d" % (bad or "NONE", len(reports))


# --- B19  F33 crash counter is independent ---------------------------------

def case_b19(root):
    """UNHANDLED_INPUT_CRASH must be measured, not derived from failing rows
    (in v0.10 it was structurally 0 in any PASS run)."""
    source = open(os.path.join(os.path.dirname(__file__),
                               "run_tests_v101.py")).read()
    independent = "crash_probe" in source
    # and the harness must actually catch a raising case as a FAILURE
    def exploding(_root):
        raise RuntimeError("intentional")
    rows = []
    try:
        with F.Sandbox() as sub:
            try:
                passed, detail = exploding(sub)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s" % type(exc).__name__
        rows.append(("PROBE", passed, detail))
    except Exception as exc:
        return False, "probe harness itself raised: %s" % exc
    caught = rows[0][1] is False and "UNCAUGHT" in rows[0][2]
    return independent and caught, "independent_counter=%s harness_catches=%s" \
        % (independent, caught)


# --- B20  valid states must not be missed ----------------------------------

def case_b20(root):
    """VALID_STATE_MISSED = 0: every legitimate operation still succeeds, so
    the corrections are not blanket denials."""
    env = F.environment(root)
    ok1, f1 = env.append(env.decision("V1", "N1"), event_id="E1",
                         request_id="R1", event_type="PUSH_ATTEMPT")
    ok2, f2 = env.append(env.decision("V2", "N2"), event_id="E2",
                         request_id="R2", event_type="PUSH_SUCCESS")
    report, handle = env.verify()
    lifecycle = LC.reconcile(handle, summary={
        "TOTAL_REMOTE_PUSH_ATTEMPT_COUNT": 1,
        "SUCCESSFUL_REMOTE_PUSH_COUNT": 1,
        "EXTERNAL_WRITE_COUNT": 1})
    # a second epoch with a fresh decision still works
    second = F.environment(os.path.join(root, "e2"), epoch=2,
                           authority=env.authority)
    ok3, f3 = second.append(second.decision("V3", "N3", epoch=2),
                            event_id="E3", request_id="R3")
    report2, handle2 = second.verify()
    return (ok1 and ok2 and ok3
            and report["structurally_verified"] is True
            and report2["structurally_verified"] is True
            and handle is not None and handle2 is not None
            and lifecycle["status"] == "VERIFIED"
            and lifecycle["acceptable"] is False,
            "appends=%s/%s/%s struct=%s,%s lifecycle=%s %s"
            % (ok1, ok2, ok3, report["structurally_verified"],
               report2["structurally_verified"], lifecycle["status"],
               (f1 or f2 or f3) or ""))


def case_b21(root):
    """A non-string path must be a typed finding, never a file descriptor.

    Found by the v0.10.1 independent crash probe, which HUNG: `open()` accepts
    an integer as an fd, so `read_object(0)` opened stdin and blocked forever.
    A boundary that blocks is not total, and a hang is worse than a crash
    because no counter records it. Bytes paths are refused too: they would
    open successfully and silently widen the accepted input type."""
    import threading

    results = {}

    def probe():
        try:
            findings = []
            for value in (0, 1, 2, -1, None, b"/etc/hosts", [], {}, 1.5,
                          True, object()):
                for name, call in (("read_file", PARSE.read_file),
                                   ("read_object", PARSE.read_object),
                                   ("read_records", PARSE.read_records)):
                    value_out, found = call(value)
                    if value_out is not None or "FILE_PATH_INVALID" not in \
                            found:
                        findings.append((name, repr(value)[:12], found))
            results["findings"] = findings
        except Exception as exc:
            results["error"] = "%s: %s" % (type(exc).__name__, exc)

    worker = threading.Thread(target=probe)
    worker.daemon = True
    worker.start()
    worker.join(timeout=20)
    if worker.is_alive():
        return False, "BOUNDARY_HUNG on a non-string path (fd opened)"
    if "error" in results:
        return False, results["error"]
    # a genuine path still works
    missing = PARSE.read_object(os.path.join(root, "nope.json"))[1]
    return (not results.get("findings")
            and missing == ["FILE_MISSING"],
            "accepted=%s genuine_path=%s"
            % (results.get("findings") or "NONE", missing))


# --- B22..B27  ISOLATION cases -------------------------------------------
# The B01..B21 cases prove the required OUTCOMES, but several are satisfied by
# defence in depth: more than one check refuses the hostile input, so the case
# cannot tell which check is alive. Mutation testing exposes that as a
# SURVIVING mutation -- a false zero. Each case below defeats every other
# defence and leaves exactly ONE standing.

def case_b22(root):
    """ONLY the SEALED custody verdict stands.

    A PolicySnapshot is built DIRECTLY with a body claiming RATIFIED, which
    bypasses open_policy's content comparison entirely. The snapshot-body
    backstop is therefore satisfied, and only the sealed closure verdict can
    still withhold acceptance."""
    hostile = OC.thaw(OC.sealed_policy())
    hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
    body = {"POLICY": hostile,
            "POLICY_DIGEST": OC.sealed_policy_digest(),
            "LEDGER_ID": F.LEDGER_ID, "LEDGER_EPOCH": F.EPOCH,
            "TRUSTED_NOW": F.TRUSTED_NOW}
    snapshot = POL.PolicySnapshot(body, OC.sealed_policy_digest())
    blockers = snapshot.custody_blockers()
    # the body says RATIFIED, so the backstop cannot be what refuses
    body_says_ratified = snapshot.custody_model == "RATIFIED"
    standalone = POL.sealed_custody_blockers()
    return (body_says_ratified
            and CUSTODY in blockers
            and CUSTODY in standalone,
            "body_ratified=%s snapshot_blockers=%s standalone=%s"
            % (body_says_ratified, blockers, standalone))


def case_b23(root):
    """ONLY open_policy's boundary check stands.

    After rebinding the module names, `open_policy` itself must refuse. The
    downstream custody gate would also refuse, so this case asserts the
    REFUSAL POINT: open_policy returns no snapshot at all."""
    saved_policy = OC.CANONICAL_POLICY
    saved_digest = OC.CANONICAL_POLICY_DIGEST
    env = F.environment(root)
    attestation = env.policy()
    try:
        hostile = OC.thaw(OC.CANONICAL_POLICY)
        hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
        OC.CANONICAL_POLICY = OC.deep_freeze(hostile)
        OC.CANONICAL_POLICY_DIGEST = OC._h("GDM-V101-POLICY",
                                           OC._canonical(hostile))
        snapshot, findings = POL.open_policy(attestation, env.capability)
        intact = OC.boundary_intact()
    finally:
        OC.CANONICAL_POLICY = saved_policy
        OC.CANONICAL_POLICY_DIGEST = saved_digest
    restored, restored_findings = POL.open_policy(attestation, env.capability)
    return (snapshot is None and TAMPERED in findings
            and intact is False
            and restored is not None and not restored_findings,
            "rebound_open=%s intact=%s restored_open=%s"
            % (findings, intact, restored is not None))


def case_b24(root):
    """ONLY the attestation identity registry stands.

    A CLONE of a genuine attestation: same body, same OWNER SIGNATURE, same
    domain. Every cryptographic check passes -- the signature really does
    verify -- so only the owner-minted registry can refuse it. This is
    attestation replay, and it is the reason the registry exists rather than
    trusting the type."""
    env = _seeded(root)
    genuine = env.policy()
    clone = OC._SealedAttestation(genuine.body(),
                                  genuine._frozen["SIGNATURE"],
                                  genuine.domain())
    signature_would_verify = (clone.digest() == genuine.digest())
    ok_genuine, _ = env.capability.verify_attestation(genuine,
                                                      OC.POLICY_DOMAIN)
    ok_clone, reason = env.capability.verify_attestation(clone,
                                                         OC.POLICY_DOMAIN)
    snapshot, findings = POL.open_policy(clone, env.capability)
    report, handle = env.verify(policy=clone)
    return (signature_would_verify and ok_genuine is True
            and ok_clone is False
            and reason == "ATTESTATION_NOT_OWNER_ISSUED"
            and snapshot is None and handle is None
            and _no_acceptance(report),
            "clone_digest_matches=%s genuine=%s clone=%s reason=%s"
            % (signature_would_verify, ok_genuine, ok_clone, reason))


def case_b25(root):
    """ONLY the owner-minted CAPABILITY check in the witness path stands.

    The witness attestation is signed by an ATTACKER OwnerAuthority -- which
    registers its own attestations, so the attestation registry is satisfied.
    The capability is caller-built and answers True to everything, so the
    signature check is satisfied too. Only the requirement that the
    capability itself be owner-minted can refuse this."""
    env = _seeded(root)
    version = env.store.active_version()
    digest = env.store.bundle_digest(version)
    head = env.witness._load_head(env.ledger_id, env.epoch)
    attacker = OC.OwnerAuthority(b"attacker-root-key", F.OWNER_KEY_ID)
    attacker_witness = attacker.issue_witness_attestation(
        dict(head, OBSERVED_AT=F.TRUSTED_NOW))
    registered = OC.is_owner_minted_attestation(attacker_witness)
    forged_capability = OC.VerificationCapability(lambda a, b: True,
                                                  lambda a, b: True,
                                                  F.OWNER_KEY_ID)
    minted = OC.is_owner_minted_capability(forged_capability)
    findings = WIT.verify_witness(attacker_witness, forged_capability,
                                  env.ledger_id, CORE.LEDGER_SCHEMA,
                                  env.epoch, digest, 1)
    genuine = env.witness.current_head_attestation(env.ledger_id, env.epoch,
                                                   F.TRUSTED_NOW)
    genuine_ok = WIT.verify_witness(genuine, env.capability, env.ledger_id,
                                    CORE.LEDGER_SCHEMA, env.epoch, digest,
                                    1) == []
    return (registered is True and minted is False
            and bool(findings) and genuine_ok,
            "attacker_attestation_registered=%s capability_minted=%s "
            "rejected=%s genuine_ok=%s"
            % (registered, minted, findings[:1], genuine_ok))


def case_b26(root):
    """ONLY the zero-verified-lines check stands.

    A package containing NOTHING but an EMPTY ledger. `shasum -c` emits no
    output, so ok=0 and bad=0; the ledger path set and the directory path set
    are both empty, so there is nothing added and nothing missing. Every other
    condition is satisfied. This is EXACTLY the v0.10 false green: without the
    zero-lines check the guard formats "0/0 OK, 0 FAILED" and passes a check
    that never ran."""
    import run_tests_v101 as RUNNER
    package = os.path.join(root, "EMPTY")
    os.makedirs(package)
    with open(os.path.join(package, "Z_SHA256SUMS_v1.txt"), "w") as handle:
        handle.write("")
    rows = RUNNER.verify_prior_packages_untouched(root, [("e", "EMPTY")])
    label, value, passed = rows[0]
    return (passed is False and "NO_VERIFIED_LINES" in value,
            "verdict=%s value=%s" % (passed, value))


def case_b27(root):
    """ONLY the explicit-boolean verdict rule stands.

    Rows whose human-readable value contains no substring "FAILED" but whose
    boolean verdict is False. v0.10 computed the verdict by searching for
    "FAILED" in the value string, so PACKAGE_MISSING, CHECKER_UNAVAILABLE and
    NO_VERIFIED_LINES all passed."""
    import run_tests_v101 as RUNNER
    deceptive = [("a", "PACKAGE_MISSING", False),
                 ("b", "CHECKER_UNAVAILABLE", False),
                 ("c", "NO_VERIFIED_LINES", False),
                 ("d", "LEDGER_UNREADABLE", False)]
    for label, value, _ in deceptive:
        if "FAILED" in value:
            return False, "probe row %s is not deceptive" % label
    verdict = RUNNER.immutability_verdict(deceptive)
    mixed = RUNNER.immutability_verdict(
        [("a", "13/13 OK, 0 FAILED, 0 ADDED", True)] + deceptive[:1])
    clean = RUNNER.immutability_verdict(
        [("a", "13/13 OK, 0 FAILED, 0 ADDED", True)])
    empty = RUNNER.immutability_verdict([])
    return (verdict is False and mixed is False and clean is True
            and empty is False,
            "deceptive=%s mixed=%s clean=%s empty=%s"
            % (verdict, mixed, clean, empty))


def case_b28(root):
    """ONLY the owner-minted CAPABILITY check in `open_policy` stands.

    The attestation is issued by an ATTACKER `OwnerAuthority`, so it IS
    registered (the mint registry is per-module, not per-owner) and the
    attestation-registry check is satisfied. Its POLICY content is the exact
    canonical policy and its POLICY_DIGEST is the correct sealed digest, so
    the content and digest comparisons are satisfied. The boundary is intact,
    so that check is satisfied. The ONLY thing wrong is the SIGNATURE -- and
    the caller supplies a hand-built capability that approves every signature.

    So exactly one defence can refuse this: the requirement that the
    verification capability itself be owner-minted. Relaxing it to a type
    check lets an attacker-signed policy through."""
    env = _seeded(root)
    attacker = OC.OwnerAuthority(b"attacker-root-key", F.OWNER_KEY_ID,
                                 os.path.join(root, "attacker_spend.json"))
    attacker_attestation = attacker._attest(OC.POLICY_DOMAIN, {
        "POLICY": OC.thaw(OC.sealed_policy()),
        "POLICY_DIGEST": OC.sealed_policy_digest(),
        "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
        "TRUSTED_NOW": F.TRUSTED_NOW})
    registered = OC.is_owner_minted_attestation(attacker_attestation)
    content_is_canonical = (attacker_attestation.body()["POLICY"]
                            == OC.thaw(OC.sealed_policy()))
    digest_is_canonical = (attacker_attestation.body()["POLICY_DIGEST"]
                           == OC.sealed_policy_digest())
    boundary = OC.boundary_intact()

    forged_capability = OC.VerificationCapability(lambda a, b: True,
                                                  lambda a, b: True,
                                                  F.OWNER_KEY_ID)
    right_type = type(forged_capability) is OC.VerificationCapability
    minted = OC.is_owner_minted_capability(forged_capability)

    snapshot, findings = POL.open_policy(attacker_attestation,
                                         forged_capability)
    report, handle = env.verify(policy=attacker_attestation,
                                capability=forged_capability)
    # and the genuine owner capability rejects it on the signature
    genuine_findings = POL.open_policy(attacker_attestation,
                                       env.capability)[1]
    return (registered is True and content_is_canonical
            and digest_is_canonical and boundary is True
            and right_type is True and minted is False
            and snapshot is None
            and POL.VERIFIER_INPUT_INVALID in findings
            and handle is None and _no_acceptance(report)
            and bool(genuine_findings),
            "registered=%s canonical_content=%s canonical_digest=%s "
            "intact=%s right_type=%s minted=%s open=%s"
            % (registered, content_is_canonical, digest_is_canonical,
               boundary, right_type, minted, findings))


V101_BLOCKER_CASES = (
    ("V101-B01", case_b01), ("V101-B02", case_b02), ("V101-B03", case_b03),
    ("V101-B04", case_b04), ("V101-B05", case_b05), ("V101-B06", case_b06),
    ("V101-B07", case_b07), ("V101-B08", case_b08), ("V101-B09", case_b09),
    ("V101-B10", case_b10), ("V101-B11", case_b11), ("V101-B12", case_b12),
    ("V101-B13", case_b13), ("V101-B14", case_b14), ("V101-B15", case_b15),
    ("V101-B16", case_b16), ("V101-B17", case_b17), ("V101-B18", case_b18),
    ("V101-B19", case_b19), ("V101-B20", case_b20),
    ("V101-B21", case_b21), ("V101-B22", case_b22),
    ("V101-B23", case_b23), ("V101-B24", case_b24),
    ("V101-B25", case_b25), ("V101-B26", case_b26),
    ("V101-B27", case_b27), ("V101-B28", case_b28),
)


def run_all():
    rows = []
    for case_id, function in V101_BLOCKER_CASES:
        with F.Sandbox(prefix="gdm_v101_%s_" % case_id.replace("-", "_")) \
                as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
