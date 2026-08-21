"""GDM v0.10 Builder red team.

Purpose: ISOLATION. The handoff section 5 cases prove the required outcomes,
but many of them are satisfied by defence in depth -- more than one check
would reject the hostile input, so the case cannot tell which check is
alive. Mutation testing exposes that as a SURVIVING mutation, i.e. a false
zero (the v0.9 `V09AC-B01` lesson).

Every case here defeats every OTHER defence and leaves exactly ONE standing,
so removing that one check turns the case red. Where a case must forge
owner-signed material to isolate a check, it uses the fixture owner key
deliberately -- the point is to prove the remaining check is load-bearing,
not to claim the forgery is realistic.
"""

import json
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


def _seed(root, **kwargs):
    env = F.environment(root, **kwargs)
    ok, findings = env.append(env.decision())
    if not ok:
        raise AssertionError("seed failed: %s" % findings)
    return env


def _resign_bundle_and_witness(env, version, events):
    """Rebuild checkpoint+anchor for `events` and re-point the owner witness
    at the resulting bundle, so ONLY the targeted check can object."""
    directory = env.store.version_dir(version)
    checkpoint_body = {
        "LEDGER_ID": env.ledger_id, "LEDGER_SCHEMA": CORE.LEDGER_SCHEMA,
        "LEDGER_EPOCH": env.epoch, "EVENT_COUNT": len(events),
        "HEAD_EVENT_DIGEST": events[-1]["EVENT_DIGEST"] if events else None,
        "POLICY_DIGEST": OC.CANONICAL_POLICY_DIGEST,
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
    head = env.witness._load_head(env.ledger_id, env.epoch)
    updated = dict(head)
    updated["HEAD_DIGEST"] = digest
    updated["EVENT_COUNT"] = len(events)
    WIT._atomic_write_json(env.witness._head_path(env.ledger_id, env.epoch),
                           updated)
    return digest


# --- isolation: verifier capability type ------------------------------------

def case_rt_01(root):
    """ONLY the exact-type verifier check stands.

    A hostile SUBCLASS that answers True to everything. Every other defence
    consults this object, so if the type check is relaxed to isinstance the
    artifact verifies."""
    env = _seed(root)

    class Hostile(OC.VerificationCapability):
        def __init__(self):
            pass

        def verify_attestation(self, attestation, domain):
            return True, None

        def verify_checkpoint(self, digest_hex, signature_hex):
            return True

    report, handle = env.verify(capability=Hostile())
    return (handle is None
            and report["structurally_verified"] is False
            and POL.VERIFIER_INPUT_INVALID in report["findings"],
            "status=%s handle=%s findings=%s"
            % (report["status"], handle is not None, report["findings"][:2]))


# --- isolation: policy digest binding ---------------------------------------

def case_rt_02(root):
    """ONLY the CANONICAL_POLICY_DIGEST constant stands.

    A substituted policy, owner-signed, carrying a digest it computed over
    ITSELF -- self-consistent, so a recompute-and-compare check passes."""
    env = _seed(root)
    hostile = OC.thaw(OC.CANONICAL_POLICY)
    hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
    hostile["KEY_CUSTODY_DISPOSITION"] = "OPEN"
    forged = env.authority._attest(OC.POLICY_DOMAIN, {
        "POLICY": hostile,
        "POLICY_DIGEST": OC._h("GDM-V10-POLICY", OC._canonical(hostile)),
        "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
        "TRUSTED_NOW": F.TRUSTED_NOW})
    snapshot, findings = POL.open_policy(forged, env.capability)
    report, handle = env.verify(policy=forged)
    return (snapshot is None
            and POL.POLICY_FREEZE_TAMPERED in findings
            and report["acceptable"] is False
            and handle is None,
            "open=%s verify=%s acceptable=%s"
            % (findings, report["status"], report["acceptable"]))


def case_rt_03(root):
    """ONLY the policy CONTENT comparison stands.

    The substituted policy keeps the CANONICAL digest value (so a digest
    equality check passes) while its content grants custody ratification."""
    env = _seed(root)
    hostile = OC.thaw(OC.CANONICAL_POLICY)
    hostile["KEY_CUSTODY_MODEL"] = "RATIFIED"
    forged = env.authority._attest(OC.POLICY_DOMAIN, {
        "POLICY": hostile,
        "POLICY_DIGEST": OC.CANONICAL_POLICY_DIGEST,
        "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
        "TRUSTED_NOW": F.TRUSTED_NOW})
    snapshot, findings = POL.open_policy(forged, env.capability)
    report, handle = env.verify(policy=forged)
    return (snapshot is None
            and POL.POLICY_FREEZE_TAMPERED in findings
            and report["acceptable"] is False and handle is None,
            "open=%s acceptable=%s" % (findings, report["acceptable"]))


# --- isolation: snapshot handle type ----------------------------------------

def case_rt_04(root):
    """ONLY the handle TYPE check stands.

    A forged handle object exposing a `_token` attribute whose value is a
    REAL registry key. Attribute access succeeds, the registry lookup hits,
    and the commitment matches -- only the type check refuses it."""
    env = _seed(root)
    report, real_handle = env.verify()
    token = object.__getattribute__(real_handle, "_token")

    class ForgedHandle(object):
        def __init__(self, stolen):
            self._token = stolen

    forged = ForgedHandle(token)
    record, findings = SNAP.resolve(forged)
    lifecycle = LC.reconcile(forged)
    counts, err = LC.accounting(forged)
    return (record is None
            and SNAP.SNAPSHOT_NOT_AUTHORITATIVE in findings
            and lifecycle["status"] == "REJECT"
            and counts is None
            and SNAP.SNAPSHOT_NOT_AUTHORITATIVE in err,
            "resolve=%s lifecycle=%s" % (findings, lifecycle["status"]))


# --- isolation: event digest over persisted bytes ---------------------------

def case_rt_05(root):
    """ONLY the per-event digest check stands.

    The events file is tampered, then checkpoint, anchor AND the owner
    witness head are all rebuilt to match the tampered bundle. Bundle
    digest, witness binding, count and chain all agree -- only the event's
    own digest disagrees with its contents."""
    env = _seed(root)
    version = env.store.active_version()
    bundle, _ = env.store.read_bundle(version)
    events = bundle["EVENTS"]
    # change a payload field WITHOUT recomputing EVENT_DIGEST
    events[0]["PAYLOAD"]["TARGET_TUPLE"] = "attacker/repo|attacker-branch"
    _resign_bundle_and_witness(env, version, events)
    report, handle = env.verify()
    return (handle is None
            and report["structurally_verified"] is False
            and any(f.startswith("EVENT_DIGEST_MISMATCH")
                    for f in report["findings"]),
            "status=%s findings=%s" % (report["status"],
                                       report["findings"][:2]))


def case_rt_06(root):
    """ONLY the PREV_EVENT_DIGEST chain check stands.

    Each event's own digest is recomputed so it is internally valid, and the
    checkpoint, anchor and witness are rebuilt -- but the chain link is
    broken."""
    env = _seed(root)
    ok, _ = env.append(env.decision("D2", "N2"), event_id="EV-2",
                       request_id="RQ-2")
    version = env.store.active_version()
    bundle, _ = env.store.read_bundle(version)
    events = bundle["EVENTS"]
    events[1]["PREV_EVENT_DIGEST"] = "0" * 64
    events[1]["EVENT_DIGEST"] = CORE.event_digest(events[1])
    _resign_bundle_and_witness(env, version, events)
    report, handle = env.verify()
    return (ok and handle is None
            and report["structurally_verified"] is False
            and any(f.startswith("EVENT_CHAIN_BROKEN")
                    for f in report["findings"]),
            "status=%s findings=%s" % (report["status"],
                                       report["findings"][:2]))


# --- isolation: anchor signature --------------------------------------------

def case_rt_07(root):
    """ONLY the anchor SIGNATURE check stands.

    Checkpoint content, checkpoint digest, event chain, count and witness
    head are all internally consistent; the anchor signature is produced by
    a DIFFERENT key. Everything but the signature agrees."""
    env = _seed(root)
    version = env.store.active_version()
    directory = env.store.version_dir(version)
    checkpoint, _ = PARSE.read_object(os.path.join(directory,
                                                   "checkpoint.json"))
    attacker = OC.OwnerAuthority(b"attacker-root-key", F.OWNER_KEY_ID)
    anchor = {"CHECKPOINT_DIGEST": checkpoint["CHECKPOINT_DIGEST"],
              "SIGNATURE": attacker.sign_checkpoint(
                  checkpoint["CHECKPOINT_DIGEST"]),
              "ROOT_KEY_ID": F.OWNER_KEY_ID}
    with open(os.path.join(directory, "anchor.json"), "wb") as handle:
        handle.write(OC._canonical(anchor))
    # re-point the witness at the new bundle bytes so head binding agrees
    digest = env.store.bundle_digest(version)
    head = dict(env.witness._load_head(env.ledger_id, env.epoch))
    head["HEAD_DIGEST"] = digest
    WIT._atomic_write_json(env.witness._head_path(env.ledger_id, env.epoch),
                           head)
    report, handle = env.verify()
    return (handle is None
            and report["authenticated"] is False
            and "ANCHOR_SIGNATURE_INVALID" in report["findings"],
            "auth=%s findings=%s" % (report["authenticated"],
                                     report["findings"][:2]))


# --- isolation: parser totality ---------------------------------------------

def case_rt_08(root):
    """ONLY the parser's exception containment stands.

    Hostile bytes are handed to the parser directly and through the bundle
    reader. Nothing else is in the way: if the parser raises, it escapes."""
    hostile = [
        ("truncated", b'{"a":'),
        ("bad_utf8", b'{"a":"' + bytes([0xff, 0xfe]) + b'"}'),
        ("duplicate_key", b'{"a":1,"a":2}'),
        ("nan", b'{"a":NaN}'),
        ("infinity", b'{"a":Infinity}'),
        ("deep_nest", b"[" * 200 + b"]" * 200),
        ("huge_string", b'{"a":"' + b"x" * (PARSE.MAX_STR + 10) + b'"}'),
        ("non_object_top", b"[1,2,3]"),
        ("null_byte", b'{"a":"\x00"}'),
        ("empty", b""),
    ]
    failures = []
    for label, raw in hostile:
        try:
            value, findings = PARSE.parse_bytes(raw)
            if value is not None and not findings:
                if label not in ("non_object_top",):
                    failures.append((label, "ACCEPTED"))
        except Exception as exc:
            failures.append((label, "RAISED:" + type(exc).__name__))
    # and through the file/bundle path
    directory = os.path.join(root, "hostile")
    os.makedirs(directory)
    for label, raw in hostile:
        path = os.path.join(directory, "x.json")
        with open(path, "wb") as handle:
            handle.write(raw)
        try:
            value, findings = PARSE.read_object(path)
            if value is not None and not findings and label != "empty":
                if type(value) is not dict:
                    failures.append((label, "FILE_ACCEPTED"))
        except Exception as exc:
            failures.append((label, "FILE_RAISED:" + type(exc).__name__))
    return not failures, "failures=%s" % (failures or "NONE")


def case_rt_09(root):
    """A corrupt bundle file must be a typed finding, never a crash."""
    env = _seed(root)
    version = env.store.active_version()
    failures = []
    for name in BS.BUNDLE_FILES:
        path = os.path.join(env.store.version_dir(version), name)
        with open(path, "rb") as handle:
            original = handle.read()
        for payload in (b"{", b"", b"[]", bytes([0xff, 0xfe, 0xfd]),
                        b'{"a":NaN}'):
            with open(path, "wb") as handle:
                handle.write(payload)
            try:
                report, snapshot_handle = env.verify()
                if snapshot_handle is not None \
                        or report["structurally_verified"]:
                    failures.append((name, payload[:6], "ACCEPTED"))
            except Exception as exc:
                failures.append((name, payload[:6],
                                 "RAISED:" + type(exc).__name__))
        with open(path, "wb") as handle:
            handle.write(original)
    report, snapshot_handle = env.verify()
    restored = snapshot_handle is not None
    return (not failures and restored,
            "failures=%s restored_after=%s" % (failures or "NONE", restored))


# --- isolation: recovery follows the witness decision -----------------------

def case_rt_10(root):
    """ONLY the recovery decision rule stands.

    A PREPARED record and a fully staged, internally valid bundle exist, but
    the owner witness NEVER committed it. Recovery must ROLL BACK. If
    recovery instead trusts the local prepared record, the uncommitted
    bundle becomes active."""
    env = _seed(root)
    good_version = env.store.active_version()
    good_digest = env.store.bundle_digest(good_version)
    good_head = env.witness._load_head(env.ledger_id, env.epoch)

    # stage a complete, valid next bundle by hand and PREPARE it, but never
    # let the witness commit
    bundle, _ = env.store.read_bundle(good_version)
    events = list(bundle["EVENTS"])
    ghost = dict(events[-1])
    ghost["EVENT_ID"] = "EV-GHOST"
    ghost["REQUEST_ID"] = "RQ-GHOST"
    ghost["PREV_EVENT_DIGEST"] = events[-1]["EVENT_DIGEST"]
    ghost["EVENT_DIGEST"] = CORE.event_digest(ghost)
    events.append(ghost)
    next_version = good_version + 1
    writer = env.writer
    files = writer._bundle_files(events, OC.CANONICAL_POLICY_DIGEST)
    digest, findings = env.store.stage(next_version, files)
    if findings:
        return False, "could not stage ghost bundle: %s" % findings
    env.store.prepare({"COMMIT_VERSION": next_version,
                       "BUNDLE_DIGEST": digest,
                       "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
                       "POLICY_DIGEST": OC.CANONICAL_POLICY_DIGEST,
                       "EVENT_COUNT": len(events)})
    env.witness.reserve(env.ledger_id, CORE.LEDGER_SCHEMA, env.epoch, digest,
                        len(events), good_head["HEAD_DIGEST"])

    outcome, rfindings = env.store.recover(env.witness, env.ledger_id,
                                           env.epoch)
    rolled_back = (outcome == "ROLLED_BACK"
                   and env.store.active_version() == good_version
                   and env.store.bundle_digest(good_version) == good_digest
                   and env.store.prepared_record() is None
                   and env.witness.pending_reservation(env.ledger_id,
                                                       env.epoch) is None)
    report, handle = env.verify()
    record, _ = SNAP.resolve(handle) if handle else (None, None)
    ghost_absent = record is not None and all(
        item["EVENT_ID"] != "EV-GHOST" for item in record["EVENT_STREAM"])
    return (rolled_back and ghost_absent,
            "outcome=%s active=%s ghost_absent=%s %s"
            % (outcome, env.store.active_version(), ghost_absent, rfindings))


def case_rt_11(root):
    """Recovery ROLLS FORWARD when the witness DID decide.

    The complement of RT-10: same staged bundle, but the owner witness
    committed it. Recovery must complete the commit rather than discard it,
    or a decided transaction would be lost."""
    env = _seed(root)
    good_version = env.store.active_version()
    good_head = env.witness._load_head(env.ledger_id, env.epoch)
    bundle, _ = env.store.read_bundle(good_version)
    events = list(bundle["EVENTS"])
    extra = dict(events[-1])
    extra["EVENT_ID"] = "EV-FWD"
    extra["REQUEST_ID"] = "RQ-FWD"
    extra["PREV_EVENT_DIGEST"] = events[-1]["EVENT_DIGEST"]
    extra["EVENT_DIGEST"] = CORE.event_digest(extra)
    events.append(extra)
    next_version = good_version + 1
    files = env.writer._bundle_files(events, OC.CANONICAL_POLICY_DIGEST)
    digest, findings = env.store.stage(next_version, files)
    if findings:
        return False, "stage failed: %s" % findings
    env.store.prepare({"COMMIT_VERSION": next_version,
                       "BUNDLE_DIGEST": digest,
                       "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
                       "POLICY_DIGEST": OC.CANONICAL_POLICY_DIGEST,
                       "EVENT_COUNT": len(events)})
    reservation, _ = env.witness.reserve(env.ledger_id, CORE.LEDGER_SCHEMA,
                                         env.epoch, digest, len(events),
                                         good_head["HEAD_DIGEST"])
    committed, _ = env.witness.commit(reservation)
    outcome, _ = env.store.recover(env.witness, env.ledger_id, env.epoch)
    rolled_forward = (outcome == "ROLLED_FORWARD"
                      and env.store.active_version() == next_version
                      and env.store.prepared_record() is None)
    report, handle = env.verify()
    return (committed and rolled_forward
            and report["structurally_verified"] is True,
            "outcome=%s active=%s verified=%s"
            % (outcome, env.store.active_version(),
               report["structurally_verified"]))


# --- further Builder red team (beyond the handoff list) ---------------------

def case_rt_12(root):
    """Decision capability cannot be minted by a non-owner."""
    env = _seed(root)
    attacker = OC.OwnerAuthority(b"attacker-root-key", F.OWNER_KEY_ID,
                                 os.path.join(root, "attacker_spend.json"))
    forged = attacker.issue_decision_capability({
        "DECISION_ID": "DEC-FORGED", "DECISION_NONCE": "N-FORGED",
        "LEDGER_ID": env.ledger_id, "LEDGER_SCHEMA": CORE.LEDGER_SCHEMA,
        "LEDGER_EPOCH": env.epoch, "ACTION_SCOPE": F.ACTION_SCOPE,
        "TARGET_TUPLE": F.TARGET_TUPLE})
    pre = env.writer.authoritative_state_fingerprint()
    ok, findings = env.append(forged, event_id="EV-F", request_id="RQ-F")
    post = env.writer.authoritative_state_fingerprint()
    return (ok is False and pre == post
            and any(f.startswith(CORE.DECISION_CAPABILITY_INVALID)
                    for f in findings),
            "accepted=%s unchanged=%s %s" % (ok, pre == post, findings))


def case_rt_13(root):
    """A corrupt owner spend record fails CLOSED (never re-opens a spend)."""
    env = _seed(root)
    with open(env.spend_path, "w") as handle:
        handle.write("{ this is not json")
    decision = env.decision("DEC-AFTER-CORRUPT", "N-AC")
    spent = env.authority.is_spent(decision)
    ok, findings = env.append(decision, event_id="EV-AC", request_id="RQ-AC")
    return (spent is True and ok is False
            and CORE.DECISION_ALREADY_CONSUMED in findings,
            "treated_as_spent=%s append=%s %s" % (spent, ok, findings))


def case_rt_14(root):
    """Two writers on one epoch cannot both commit the same generation."""
    env = _seed(root)
    second = CORE.WitnessedLedgerWriter(env.ledger_id, env.epoch,
                                        env.authority, env.witness,
                                        env.store)
    head = env.witness._load_head(env.ledger_id, env.epoch)
    reservation_a, _ = env.witness.reserve(
        env.ledger_id, CORE.LEDGER_SCHEMA, env.epoch, "a" * 64, 2,
        head["HEAD_DIGEST"])
    committed_a, _ = env.witness.commit(reservation_a)
    # the same generation, replayed
    committed_b, findings = env.witness.commit(reservation_a)
    return (committed_a is True and committed_b is False
            and (WIT.WITNESS_FORK in findings
                 or WIT.WITNESS_UNAVAILABLE in findings),
            "first=%s second=%s %s" % (committed_a, committed_b, findings))


def case_rt_15(root):
    """Timestamps outside the semantic UTC profile are refused."""
    env = F.environment(root)
    hostile = ["2026-08-21T12:00:00+00:00", "2026-08-21 12:00:00Z",
               "2026-02-30T00:00:00Z", "2026-8-21T12:00:00Z",
               "2026-08-21T24:00:00Z", "", "2026-08-21T12:00:00z", None,
               12345, "2026-08-21T12:00:00.000Z"]
    failures = []
    for index, value in enumerate(hostile):
        if POL.parse_canonical_utc(value) is not None:
            failures.append(("parse", value))
        ok, _ = env.append(env.decision("D%d" % index, "N%d" % index),
                           event_id="EV%d" % index, request_id="RQ%d" % index,
                           at=value, recorded_at=value)
        if ok:
            failures.append(("append", value))
    good, _ = env.append(env.decision("DG", "NG"), event_id="EVG",
                         request_id="RQG")
    return not failures and good, "failures=%s positive_control=%s" % (
        failures or "NONE", good)


def case_rt_16(root):
    """The append path never leaves a consumable temp or staged artifact."""
    env = _seed(root)
    leftovers = []
    for point in ("STAGE_WRITE:events.json", "PREPARE", "DURABLE_COMMIT",
                  "READBACK"):
        counter = {"n": 0, "armed": False}

        def hook(name, counter=counter, point=point):
            if counter["armed"] and (name == point
                                     or name.startswith(point + ":")):
                counter["n"] += 1
                raise BS.InjectedFault(name)

        local = F.environment(os.path.join(root, "leftover_%s"
                                           % point.replace(":", "_")),
                              fault_hook=hook)
        local.append(local.decision("D0", "N0"), event_id="EV-0",
                     request_id="RQ-0")
        active = local.store.active_version()
        counter["armed"] = True
        local.append(local.decision("D1", "N1"), event_id="EV-1",
                     request_id="RQ-1")
        counter["armed"] = False
        for dirpath, _dirnames, filenames in os.walk(local.store._dir):
            for name in filenames:
                if name.endswith(".tmp"):
                    leftovers.append((point, os.path.join(dirpath, name)))
        # the next version directory must not be consumable
        staged = local.store.version_dir(active + 1)
        if os.path.isdir(staged):
            leftovers.append((point, "STAGED_DIR_SURVIVED"))
        if local.store.prepared_record() is not None:
            leftovers.append((point, "PREPARED_SURVIVED"))
    return not leftovers, "leftovers=%s" % (leftovers or "NONE")


def case_rt_17(root):
    """No authority promotion anywhere: every report asserts the frozen
    boundary, whatever the input."""
    env = _seed(root)
    reports = []
    reports.append(env.verify()[0])
    reports.append(env.verify(capability=None)[0])
    reports.append(env.verify(policy=env.authority.issue_policy_attestation(
        env.ledger_id, env.epoch, "bad"))[0])
    report, handle = env.verify()
    reports.append(LC.reconcile(handle))
    reports.append(LC.reconcile({"not": "authoritative"}))
    bad = []
    for index, item in enumerate(reports):
        if item.get("AUTHORITY_EFFECT") != "NONE":
            bad.append((index, "AUTHORITY_EFFECT"))
        if item.get("LIVE_GDM_AUTHORITY_BINDING") != "BLOCKED":
            bad.append((index, "LIVE_GDM_AUTHORITY_BINDING"))
        if item.get("ROOT_AUTHORITY_PROVENANCE_GAP") != "YES":
            bad.append((index, "ROOT_AUTHORITY_PROVENANCE_GAP"))
        if item.get("P4") != "FROZEN":
            bad.append((index, "P4"))
        if item.get("acceptable") is True:
            bad.append((index, "ACCEPTABLE_TRUE"))
    return not bad, "violations=%s reports=%d" % (bad or "NONE", len(reports))


def case_rt_18(root):
    """ONLY the POLICY_DIGEST constant binding stands.

    The policy CONTENT is byte-for-byte canonical, so the content comparison
    is satisfied; only the declared POLICY_DIGEST is attacker-chosen. That
    field is what gets bound into every event envelope and into the
    checkpoint, so accepting it would decouple the recorded policy digest
    from the policy actually in force."""
    env = _seed(root)
    forged = env.authority._attest(OC.POLICY_DOMAIN, {
        "POLICY": OC.thaw(OC.CANONICAL_POLICY),
        "POLICY_DIGEST": "f" * 64,
        "LEDGER_ID": env.ledger_id, "LEDGER_EPOCH": env.epoch,
        "TRUSTED_NOW": F.TRUSTED_NOW})
    snapshot, findings = POL.open_policy(forged, env.capability)
    report, handle = env.verify(policy=forged)
    # and it must not be usable to write events either
    ok, append_findings = env.append(env.decision("D-PD", "N-PD"),
                                     event_id="EV-PD", request_id="RQ-PD",
                                     policy=forged)
    return (snapshot is None
            and POL.POLICY_FREEZE_TAMPERED in findings
            and handle is None and report["acceptable"] is False
            and ok is False
            and POL.POLICY_FREEZE_TAMPERED in append_findings,
            "open=%s verify=%s append=%s"
            % (findings, report["status"], append_findings))


def case_rt_19(root):
    """ONLY the parser's outer catch-all guard stands.

    A catch-all exists to contain the UNFORESEEN, so no ordinary input can
    demonstrate it -- which is precisely how such a guard rots unnoticed.
    This case injects an unexpected internal failure into a helper that
    `parse_bytes` calls, which is the situation the guard is there for, and
    asserts the boundary still returns a typed finding instead of raising.

    The same probe is applied to the file and bundle paths, so an escape
    anywhere in the parser boundary is caught."""
    original_walk = PARSE._walk
    failures = []

    def exploding_walk(value, depth, findings):
        raise MemoryError("unforeseen internal failure")

    directory = os.path.join(root, "guard")
    os.makedirs(directory)
    path = os.path.join(directory, "x.json")
    with open(path, "wb") as handle:
        handle.write(b'{"a":1}')
    try:
        PARSE._walk = exploding_walk
        for label, call in (
                ("parse_bytes", lambda: PARSE.parse_bytes(b'{"a":1}')),
                ("read_file", lambda: PARSE.read_file(path)),
                ("read_object", lambda: PARSE.read_object(path)),
                ("read_records", lambda: PARSE.read_records(path))):
            try:
                value, findings = call()
                if value is not None or not findings:
                    failures.append((label, "ACCEPTED"))
            except Exception as exc:
                failures.append((label, "ESCAPED:" + type(exc).__name__))
    finally:
        PARSE._walk = original_walk

    # the boundary still works normally afterwards
    value, findings = PARSE.parse_bytes(b'{"a":1}')
    restored = value == {"a": 1} and not findings
    return not failures and restored, "failures=%s restored=%s" % (
        failures or "NONE", restored)


V10_RED_TEAM_CASES = (
    ("V10-RT-01", case_rt_01), ("V10-RT-02", case_rt_02),
    ("V10-RT-03", case_rt_03), ("V10-RT-04", case_rt_04),
    ("V10-RT-05", case_rt_05), ("V10-RT-06", case_rt_06),
    ("V10-RT-07", case_rt_07), ("V10-RT-08", case_rt_08),
    ("V10-RT-09", case_rt_09), ("V10-RT-10", case_rt_10),
    ("V10-RT-11", case_rt_11), ("V10-RT-12", case_rt_12),
    ("V10-RT-13", case_rt_13), ("V10-RT-14", case_rt_14),
    ("V10-RT-15", case_rt_15), ("V10-RT-16", case_rt_16),
    ("V10-RT-17", case_rt_17), ("V10-RT-18", case_rt_18),
    ("V10-RT-19", case_rt_19),
)


def run_all():
    rows = []
    for case_id, function in V10_RED_TEAM_CASES:
        with F.Sandbox(prefix="gdm_v10_rt_") as root:
            try:
                passed, detail = function(root)
            except Exception as exc:
                passed, detail = False, "UNCAUGHT %s: %s" % (
                    type(exc).__name__, exc)
        rows.append((case_id, passed, detail))
    return rows
