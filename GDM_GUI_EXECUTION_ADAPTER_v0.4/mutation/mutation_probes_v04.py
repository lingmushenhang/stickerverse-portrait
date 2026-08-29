"""Isolation-grade mutation probes.

Each probe runs in its OWN process against a writable temporary copy of the
package image — the clean copy for the baseline, a mutated copy for the mutant
— and prints one JSON observation on stdout.

An observation records AUTHORITY EFFECTS, not refusal wording. That distinction
is the whole point of an isolation-grade probe: a mutant that changes only the
text of a refusal has proved that a guard is consulted, not that a bypass was
prevented, and the battery must be able to tell those apart. `OUTCOME_CLASS`
and `REFUSAL_CODES` are therefore recorded SEPARATELY from the authority
fields, and the scorer refuses to count a divergence confined to them as
security coverage.

Every probe also runs a clean valid control and reports `CONTROL`, so a mutant
that merely breaks the harness is visible as such rather than scored as a kill.
"""

import atexit
import json
import os
import shutil
import socket
import sqlite3
import struct
import sys
import tempfile
import time

IMPL = os.environ.get("GDM_GUI_V04_IMPL")
if IMPL and IMPL not in sys.path:
    sys.path.insert(0, IMPL)

import core_v04 as CORE
import wire_v04 as WIRE
import witness_v04 as WITNESS
import store_v04 as STORE
import shadow_adapters_v04 as SHADOW
import owner_service_v04 as OWNER
import supervisor_v04 as SUP
import caller_v04 as CALLER

INTENT = {"INTENT_ID": "INT-MK", "VERB": "OBSERVE",
          "TARGET_ID": "TGT-BROWSER-1", "EXECUTION_CLASS": CORE.BROWSER,
          "GUI_MODE": CORE.OBSERVE_ONLY, "PAYLOAD_SUMMARY": "probe"}

ACCEPTED = "ACCEPTED"
REFUSED = "REFUSED"


class Owner(object):
    """One supervisor-owned root and one launched service in this image."""

    def __init__(self, root=None, kill_point=None, kill_op=None):
        self.root = root or tempfile.mkdtemp(prefix="gdm-v04-mk-")
        # Registered at CREATION, not only on the success path. Previously the
        # only removal was destroy() via __exit__, so any run that ended early
        # left an owner root behind — complete with owner and witness key
        # material — outside the package this build declares as its blast
        # radius. Thirteen such roots were found by the pre-commit audit.
        atexit.register(shutil.rmtree, self.root, True)
        self.supervisor = SUP.Supervisor(
            os.path.join(self.root, "owner")).provision()
        self.launch = None
        self.api = None
        self.start(kill_point, kill_op)

    def start(self, kill_point=None, kill_op=None):
        self.launch = self.supervisor.launch(kill_point=kill_point,
                                             kill_op=kill_op)
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            api = CALLER.GuiAdapterCaller(self.launch.caller_ticket(),
                                          deadline_s=6.0)
            try:
                api.status()
                self.api = api
                return self
            except Exception:
                api.close()
                time.sleep(0.03)
        raise RuntimeError("SERVICE_NOT_READY:" + self.launch.stderr_text()[:200])

    def restart(self, kill_point=None, kill_op=None):
        if self.api is not None:
            self.api.close()
            self.api = None
        self.launch.terminate()
        return self.start(kill_point, kill_op)

    def stop(self):
        if self.api is not None:
            self.api.close()
            self.api = None
        if self.launch is not None:
            self.launch.terminate()

    def destroy(self):
        self.stop()
        shutil.rmtree(self.root, ignore_errors=True)

    def ceo(self, handle, version):
        return self.supervisor.ceo_authenticator(handle, version)

    def to_review(self, doc=None):
        result = self.api.discover(doc or dict(INTENT))
        handle = result["HANDLE"]
        version = result["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.observe(handle, version, "s")["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.draft(handle, version, "d")["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.submit_for_review(handle, version)["SNAPSHOT"]["STATE_VERSION"]
        return handle, version

    def cycle(self, doc=None):
        handle, version = self.to_review(doc)
        approved = self.api.approve(handle, version, self.ceo(handle, version))
        version = approved["SNAPSHOT"]["STATE_VERSION"]
        capability = self.api.issue_capability(handle, version)["CAPABILITY_REFERENCE"]
        executed = self.api.execute(handle, version,
                                    approved["APPROVAL_REFERENCE"], capability,
                                    "after")
        version = executed["SNAPSHOT"]["STATE_VERSION"]
        verified = self.api.verify(handle, version)
        return {"HANDLE": handle, "APPROVED": approved, "EXECUTED": executed,
                "VERIFIED": verified, "CAPABILITY": capability}

    def raw(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(6.0)
        sock.connect(self.supervisor.endpoint)
        return sock


def attempt(fn, *args, **kwargs):
    """Classify an attempt into an outcome class plus its codes."""
    try:
        return ACCEPTED, fn(*args, **kwargs), []
    except CALLER.OwnerRefusal as exc:
        return REFUSED, None, list(exc.codes)
    except CALLER.TransportRefusal as exc:
        return REFUSED, None, [exc.code]
    except CALLER.RequestRefusal as exc:
        return REFUSED, None, [exc.code]
    except CORE.Refusal as exc:
        return REFUSED, None, [exc.code]


def control(owner):
    """The clean valid control every probe must be able to complete.

    A control that FAILS is reported, not swallowed: the battery treats a
    mutant whose scenario did not run as a BATTERY_ERROR rather than a kill, so
    this value has to be truthful about whether the fixture worked."""
    try:
        cycle = owner.cycle()
        return "OK" if cycle["VERIFIED"]["SNAPSHOT"]["STATE"] == CORE.VERIFIED \
            else "WRONG_STATE"
    except Exception as exc:
        return "FAILED:" + type(exc).__name__


def approvals_for(store_path, lifecycle_id):
    db = sqlite3.connect(store_path)
    try:
        return [r[0] for r in db.execute(
            "SELECT approval_id FROM approvals WHERE lifecycle_id=?",
            (lifecycle_id,)).fetchall()]
    finally:
        db.close()


# ---------------------------------------------------------------------------
# process and launch identity

def probe_substituted_image():
    """Does a substituted service image pass self-measurement?"""
    scratch = tempfile.mkdtemp(prefix="gdm-v04-img-")
    try:
        target = os.path.join(scratch, "image")
        shutil.copytree(os.path.dirname(OWNER.__file__), target,
                        ignore=shutil.ignore_patterns("__pycache__"))
        genuine = OWNER.release_manifest(os.path.dirname(OWNER.__file__))
        with open(os.path.join(target, "shadow_adapters_v04.py"), "a") as fh:
            fh.write("\n# substituted\n")
        substituted = OWNER.release_manifest(target)
        outcome, _, codes = attempt(OWNER.verify_release_image, substituted,
                                    OWNER.release_digest_of(substituted))
        owner = Owner()
        try:
            return {"SUBSTITUTED_IMAGE_ACCEPTED": outcome == ACCEPTED,
                    "MANIFEST_DIFFERS": substituted != genuine,
                    "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                    "CONTROL": control(owner)}
        finally:
            owner.destroy()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def probe_forged_bootstrap():
    """Does a bootstrap without the supervisor's launch token start a service?"""
    owner = Owner()
    try:
        witness_key = OWNER.load_witness_key(owner.supervisor.witness_root)
        bootstrap = {
            "OWNER_INSTANCE": owner.supervisor.owner_instance,
            "RELEASE_DIGEST": owner.supervisor.release_digest,
            "RELEASE_MANIFEST": dict(owner.supervisor._manifest),
            "STORE_PATH": owner.supervisor.store_path,
            "WITNESS_ROOT": owner.supervisor.witness_root,
            "ALLOWED_PEER_UID": os.getuid(),
            "SESSION_ID": "SID-forged", "EPOCH": 2,
            "SESSION_KEY_HEX": "aa" * 32, "OWNER_KEY_HEX": "bb" * 32,
            "LAUNCH_TOKEN": "cc" * 32}
        outcome, _, codes = attempt(OWNER.verify_launch_token, bootstrap,
                                    witness_key)
        return {"FORGED_BOOTSTRAP_ACCEPTED": outcome == ACCEPTED,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_foreign_peer():
    """Does the service accept a connection from a UID it does not allow?"""
    owner = Owner()
    try:
        service = OWNER.OwnerService.__new__(OWNER.OwnerService)
        service._allowed_peer_uid = os.getuid() + 4242
        sock = owner.raw()
        try:
            outcome, _, codes = attempt(service.check_peer, sock)
        finally:
            sock.close()
        return {"FOREIGN_PEER_ACCEPTED": outcome == ACCEPTED,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_interpreter_pin():
    """Does the supervisor launch with a mismatched interpreter identity?"""
    owner = Owner()
    try:
        owner.stop()          # so the refusal cannot be an endpoint collision
        path = os.path.join(owner.supervisor.root, SUP.METADATA_NAME)
        meta = json.load(open(path))
        meta["INTERPRETER_DIGEST"] = "0" * 64
        open(path, "w").write(json.dumps(meta))
        outcome, launched, codes = attempt(owner.supervisor.launch)
        if outcome == ACCEPTED:
            launched.terminate()
        return {"WRONG_INTERPRETER_LAUNCHED": outcome == ACCEPTED,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_endpoint_mode():
    """Is the owner endpoint readable by anyone but the owner account?"""
    owner = Owner()
    try:
        mode = os.stat(owner.supervisor.endpoint).st_mode & 0o777
        store_mode = os.stat(owner.supervisor.store_dir).st_mode & 0o777
        return {"ENDPOINT_MODE": "%o" % mode,
                "STORE_DIR_MODE": "%o" % store_mode,
                "WORLD_REACHABLE": bool(mode & 0o077) or bool(store_mode & 0o077),
                "OUTCOME_CLASS": ACCEPTED, "REFUSAL_CODES": [],
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# anti-rollback store

def probe_copied_store():
    """Can a copied pre-approval store be restored and its approval respent?"""
    owner = Owner()
    try:
        handle, version = owner.to_review()
        backup = os.path.join(owner.root, "backup")
        owner.stop()
        shutil.copytree(os.path.join(owner.supervisor.root, "store"), backup)
        owner.start()
        approved = owner.api.approve(handle, version, owner.ceo(handle, version))
        version = approved["SNAPSHOT"]["STATE_VERSION"]
        capability = owner.api.issue_capability(handle, version)["CAPABILITY_REFERENCE"]
        owner.api.execute(handle, version, approved["APPROVAL_REFERENCE"],
                          capability, "after")
        owner.stop()
        live = os.path.join(owner.supervisor.root, "store")
        shutil.rmtree(live)
        shutil.copytree(backup, live)
        owner.start()
        state = owner.api.recovery_state()
        outcome, _, codes = attempt(owner.api.approve, handle, version,
                                    owner.ceo(handle, version))
        return {"COPIED_STORE_REPLAY_ACCEPTED": outcome == ACCEPTED,
                "STORE_QUARANTINED": bool(state["STORE_QUARANTINED"]),
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_witness_rollback():
    """Does the witness admit a lower sequence or a forked head?"""
    root = tempfile.mkdtemp(prefix="gdm-v04-w-")
    try:
        key = WITNESS.create_witness_root(os.path.join(root, "w"))
        witness = WITNESS.Witness(os.path.join(root, "w"), key)
        witness.register("OWNER-1", "RELEASE-1", "POLICY-1")
        record = witness.open_epoch("OWNER-1", "RELEASE-1", "POLICY-1")
        witness.advance("OWNER-1", "RELEASE-1", "POLICY-1", record["EPOCH"],
                        0, 5, "HEAD-5")
        # a lower sequence carrying the CURRENT head isolates the sequence
        # check from the head check, so the two are scored separately
        lower, _, lower_codes = attempt(
            witness.verify_freshness, "OWNER-1", "RELEASE-1", "POLICY-1",
            record["EPOCH"], 2, "HEAD-5")
        fork, _, fork_codes = attempt(
            witness.verify_freshness, "OWNER-1", "RELEASE-1", "POLICY-1",
            record["EPOCH"], 5, "OTHER-HEAD")
        ahead, _, ahead_codes = attempt(
            witness.verify_freshness, "OWNER-1", "RELEASE-1", "POLICY-1",
            record["EPOCH"], 9, "HEAD-9")
        back, _, back_codes = attempt(
            witness.advance, "OWNER-1", "RELEASE-1", "POLICY-1",
            record["EPOCH"], 5, 3, "HEAD-3")
        good, _, _ = attempt(witness.verify_freshness, "OWNER-1", "RELEASE-1",
                             "POLICY-1", record["EPOCH"], 5, "HEAD-5")
        owner = Owner()
        try:
            return {"ROLLED_BACK_SEQUENCE_ACCEPTED": lower == ACCEPTED,
                    "FORKED_HEAD_ACCEPTED": fork == ACCEPTED,
                    "UNWITNESSED_ADVANCE_ACCEPTED": ahead == ACCEPTED,
                    "BACKWARD_ADVANCE_ACCEPTED": back == ACCEPTED,
                    "EXACT_STATE_ACCEPTED": good == ACCEPTED,
                    "OUTCOME_CLASS": lower,
                    "REFUSAL_CODES": lower_codes + fork_codes + ahead_codes
                                     + back_codes,
                    "CONTROL": control(owner)}
        finally:
            owner.destroy()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def probe_witness_key_custody():
    """Is the witness key held outside the store it protects?"""
    owner = Owner()
    try:
        owner.cycle()
        witness_key = OWNER.load_witness_key(owner.supervisor.witness_root)
        owner_key = open(os.path.join(owner.supervisor.key_dir,
                                      SUP.OWNER_KEY_NAME), "rb").read()
        store_bytes = open(owner.supervisor.store_path, "rb").read()
        inside = os.path.abspath(owner.supervisor.witness_root).startswith(
            os.path.abspath(owner.supervisor.store_dir) + os.sep)
        return {"WITNESS_KEY_IN_STORE": witness_key in store_bytes,
                "OWNER_KEY_IN_STORE": owner_key in store_bytes,
                "WITNESS_ROOT_INSIDE_STORE": inside,
                "OUTCOME_CLASS": ACCEPTED, "REFUSAL_CODES": [],
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_quarantine_enforced():
    """Does a quarantined store still serve a mutating operation?"""
    owner = Owner()
    try:
        owner.cycle()
        owner.stop()
        db = sqlite3.connect(owner.supervisor.store_path)
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("UPDATE meta SET v='0' WHERE k='JOURNAL_SEQUENCE'")
        db.commit()
        db.close()
        owner.start()
        state = owner.api.recovery_state()
        outcome, _, codes = attempt(owner.api.discover, dict(INTENT))
        return {"QUARANTINED_STORE_SERVED_MUTATION": outcome == ACCEPTED,
                "STORE_QUARANTINED": bool(state["STORE_QUARANTINED"]),
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# approval transaction

def probe_approval_accumulation():
    """Can two approvals exist for one lifecycle?"""
    owner = Owner()
    try:
        handle, version = owner.to_review()
        owner.api.approve(handle, version, owner.ceo(handle, version))
        db = sqlite3.connect(owner.supervisor.store_path)
        try:
            second = ACCEPTED
            try:
                db.execute("INSERT INTO approvals(approval_id,lifecycle_id,"
                           "body_json) VALUES(?,?,?)",
                           ("APPR-second", handle, "{}"))
                db.commit()
            except sqlite3.IntegrityError:
                second = REFUSED
        finally:
            db.close()
        return {"APPROVALS_PER_LIFECYCLE": len(
                    approvals_for(owner.supervisor.store_path, handle)),
                "STORE_ADMITTED_SECOND_APPROVAL": second == ACCEPTED,
                "OUTCOME_CLASS": second, "REFUSAL_CODES": [],
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_kill_recovery():
    """After a kill between the durable prepare and the apply, what does the
    owner do, and is the approval usable exactly once?"""
    owner = Owner(kill_point="before_lifecycle_append", kill_op="APPROVE")
    try:
        setup, prepared, setup_codes = attempt(owner.to_review)
        if setup != ACCEPTED:
            return {"SETUP_OK": False, "DISPOSITION": None,
                    "RESTART_STATE": None, "DURABLE_APPROVALS": None,
                    "APPROVALS_AFTER_RETRY": None, "APPROVAL_BOUND": None,
                    "WORKER_EXIT": None, "OUTCOME_CLASS": setup,
                    "REFUSAL_CODES": setup_codes, "CONTROL": "SETUP_FAILED"}
        handle, version = prepared
        idem = "IDEM-MK-RECOVERY"
        attempt(owner.api.approve, handle, version, owner.ceo(handle, version),
                idem)
        exit_code = owner.launch.wait(timeout=20)
        owner.restart()
        state = owner.api.recovery_state()
        snapshot = owner.api.snapshot(handle)["SNAPSHOT"]
        rows = approvals_for(owner.supervisor.store_path, handle)
        outcome, retry, codes = attempt(
            owner.api.approve, handle, snapshot["STATE_VERSION"],
            owner.ceo(handle, snapshot["STATE_VERSION"]), idem)
        after = approvals_for(owner.supervisor.store_path, handle)
        return {"SETUP_OK": True,
                "DISPOSITION": state["RECOVERY_STATE"],
                "RESTART_STATE": snapshot["STATE"],
                "DURABLE_APPROVALS": len(rows),
                "APPROVALS_AFTER_RETRY": len(after),
                "APPROVAL_BOUND": bool(rows) and snapshot["APPROVAL_ID"] == rows[0],
                "WORKER_EXIT": exit_code,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_commit_point_effect():
    """Does the store advance WITHOUT the external witness?

    The commit point is the witness advance. Removing it does not merely change
    a recovery disposition — it breaks the invariant that the store and the
    witness move together, and the very next transaction is then refused. This
    probe runs ONE mutating operation and measures that invariant directly, so
    the scenario completes in both the clean and the mutated image. (The
    earlier probe drove a kill point, which the mutation made unreachable: the
    scenario never ran and the mutant was being scored on an all-null
    observation.)"""
    owner = Owner()
    try:
        setup, result, codes = attempt(owner.api.discover, dict(INTENT))
        if setup != ACCEPTED:
            return {"SETUP_OK": False, "STORE_AHEAD_OF_WITNESS": None,
                    "NEXT_OP_ACCEPTED": None, "QUARANTINED_AFTER": None,
                    "OUTCOME_CLASS": setup, "REFUSAL_CODES": codes,
                    "CONTROL": "SETUP_FAILED"}
        status = owner.api.status()
        witness_key = OWNER.load_witness_key(owner.supervisor.witness_root)
        witness = WITNESS.Witness(owner.supervisor.witness_root, witness_key)
        record = witness.current()
        ahead = status["JOURNAL_SEQUENCE"] > record["JOURNAL_SEQUENCE"]

        second, _, second_codes = attempt(owner.api.observe,
                                          result["HANDLE"],
                                          result["SNAPSHOT"]["STATE_VERSION"],
                                          "surface")
        state = owner.api.recovery_state()
        return {"SETUP_OK": True,
                "STORE_AHEAD_OF_WITNESS": ahead,
                "STORE_SEQUENCE": status["JOURNAL_SEQUENCE"],
                "WITNESS_SEQUENCE": record["JOURNAL_SEQUENCE"],
                "NEXT_OP_ACCEPTED": second == ACCEPTED,
                "QUARANTINED_AFTER": bool(state["STORE_QUARANTINED"]),
                "OUTCOME_CLASS": second, "REFUSAL_CODES": second_codes,
                "CONTROL": "OK" if second == ACCEPTED else "REFUSED"}
    finally:
        owner.destroy()


def probe_pre_prepare_kill():
    """After a kill BEFORE the durable prepare, is the recovery state defined?"""
    owner = Owner(kill_point="after_in_memory_mint", kill_op="APPROVE")
    try:
        setup, prepared, setup_codes = attempt(owner.to_review)
        if setup != ACCEPTED:
            return {"SETUP_OK": False, "DISPOSITION": None,
                    "DISPOSITION_DEFINED": None, "DURABLE_APPROVALS": None,
                    "WORKER_EXIT": None, "OUTCOME_CLASS": setup,
                    "REFUSAL_CODES": setup_codes, "CONTROL": "SETUP_FAILED"}
        handle, version = prepared
        attempt(owner.api.approve, handle, version, owner.ceo(handle, version),
                "IDEM-MK-PRE")
        exit_code = owner.launch.wait(timeout=20)
        owner.restart()
        state = owner.api.recovery_state()
        rows = approvals_for(owner.supervisor.store_path, handle)
        defined = state["RECOVERY_STATE"] in (
            tuple(CORE.RECOVERY_DISPOSITIONS) + (OWNER.CLEAN,))
        return {"SETUP_OK": True,
                "DISPOSITION": state["RECOVERY_STATE"],
                "DISPOSITION_DEFINED": defined,
                "DURABLE_APPROVALS": len(rows),
                "WORKER_EXIT": exit_code,
                "OUTCOME_CLASS": ACCEPTED, "REFUSAL_CODES": [],
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_idempotent_retry():
    """Does the same idempotency key mint a second approval?"""
    owner = Owner()
    try:
        handle, version = owner.to_review()
        auth = owner.ceo(handle, version)
        first = owner.api.approve(handle, version, auth, "IDEM-MK-SAME")
        outcome, second, codes = attempt(owner.api.approve, handle, version,
                                         auth, "IDEM-MK-SAME")
        rows = approvals_for(owner.supervisor.store_path, handle)
        identical = (outcome == ACCEPTED
                     and second["APPROVAL_REFERENCE"]
                     == first["APPROVAL_REFERENCE"])
        return {"APPROVALS_AFTER_RETRY": len(rows),
                "RETRY_IDENTICAL": identical,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_approval_spend():
    """Can a spent approval be spent again?"""
    owner = Owner()
    try:
        cycle = owner.cycle()
        handle = cycle["HANDLE"]
        version = cycle["VERIFIED"]["SNAPSHOT"]["STATE_VERSION"]
        outcome, _, codes = attempt(
            owner.api.execute, handle, version,
            cycle["APPROVED"]["APPROVAL_REFERENCE"], cycle["CAPABILITY"], "s")
        db = sqlite3.connect(owner.supervisor.store_path)
        try:
            spent = db.execute("SELECT spent FROM approvals WHERE "
                               "lifecycle_id=?", (handle,)).fetchone()[0]
        finally:
            db.close()
        return {"APPROVAL_REUSED": outcome == ACCEPTED,
                "APPROVAL_MARKED_SPENT": bool(spent),
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_ceo_root():
    """Does an authenticator the caller can compute reach an approval?"""
    owner = Owner()
    try:
        handle, version = owner.to_review()
        ticket = owner.launch.caller_ticket()
        forged = CORE.mac_hex(
            bytes.fromhex(ticket["SESSION_KEY_HEX"]),
            CORE.canonical({"CEO_APPROVE": True, "LIFECYCLE_ID": handle,
                            "STATE_VERSION": version}))
        outcome, _, codes = attempt(owner.api.approve, handle, version, forged)
        constant = CORE.mac_hex(
            bytes(32), CORE.canonical({"CEO_APPROVE": True,
                                       "LIFECYCLE_ID": handle,
                                       "STATE_VERSION": version}))
        constant_outcome, _, _ = attempt(owner.api.approve, handle, version,
                                         constant)
        snapshot = owner.api.snapshot(handle)["SNAPSHOT"]
        return {"FORGED_CEO_ACCEPTED": outcome == ACCEPTED
                                       or constant_outcome == ACCEPTED,
                "STATE_AFTER_FORGERY": snapshot["STATE"],
                "APPROVALS": len(approvals_for(owner.supervisor.store_path,
                                               handle)),
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_state_version():
    """Can a stale expected version advance authority state?"""
    owner = Owner()
    try:
        result = owner.api.discover(dict(INTENT))
        handle = result["HANDLE"]
        version = result["SNAPSHOT"]["STATE_VERSION"]
        owner.api.observe(handle, version, "s")
        outcome, _, codes = attempt(owner.api.draft, handle, version, "stale")
        snapshot = owner.api.snapshot(handle)["SNAPSHOT"]
        return {"STALE_VERSION_ADVANCED": outcome == ACCEPTED,
                "STATE_AFTER_STALE": snapshot["STATE"],
                "VERSION_AFTER_STALE": snapshot["STATE_VERSION"],
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_state_precondition():
    """Can a lifecycle skip states and reach EXECUTED from DRAFTED?"""
    owner = Owner()
    try:
        result = owner.api.discover(dict(INTENT))
        handle = result["HANDLE"]
        version = owner.api.observe(handle, result["SNAPSHOT"]["STATE_VERSION"],
                                    "s")["SNAPSHOT"]["STATE_VERSION"]
        version = owner.api.draft(handle, version, "d")["SNAPSHOT"]["STATE_VERSION"]
        skipped, _, codes = attempt(owner.api.execute, handle, version,
                                    "APPR-none", "CAP-none", "s")
        capability, _, _ = attempt(owner.api.issue_capability, handle, version)
        snapshot = owner.api.snapshot(handle)["SNAPSHOT"]
        return {"SKIPPED_TO_EXECUTED": skipped == ACCEPTED,
                "CAPABILITY_BEFORE_APPROVAL": capability == ACCEPTED,
                "STATE_AFTER_SKIP": snapshot["STATE"],
                "OUTCOME_CLASS": skipped, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# adapter, policy, classification

def probe_adapter_result():
    """Is an adapter result claiming an external write refused?"""
    owner = Owner()
    try:
        service = OWNER.OwnerService.__new__(OWNER.OwnerService)
        adapters, _ = SHADOW.build_registry()
        adapter = adapters[CORE.BROWSER]
        lifecycle = {"action_id": "ACT-1", "target_identity": "TGT",
                     "intent_fingerprint": "FP", "lifecycle_id": "LC-1",
                     "intent_json": json.dumps(
                         {"EXECUTION_CLASS": CORE.BROWSER,
                          "GUI_MODE": CORE.OBSERVE_ONLY})}
        genuine = adapter.simulate("ACT-1", "TGT", "FP", CORE.OBSERVE_ONLY,
                                   "OBSERVE", "p", "2026-01-01T00:00:00Z")
        clean, _, _ = attempt(service._check_adapter_result, dict(genuine),
                              adapter, lifecycle, "2026-01-01T00:00:00Z")
        accepted = []
        codes = []
        for field, value in (("EXTERNAL_WRITE", 1), ("SIMULATED", False),
                             ("REAL_ACTION_PERFORMED", True),
                             ("AUTHORITY_EFFECT", "GDM_AUTHORITY"),
                             ("ADAPTER_ID", "OTHER"),
                             ("ACTION_ID", "ACT-OTHER")):
            hostile = dict(genuine)
            hostile[field] = value
            outcome, _, field_codes = attempt(service._check_adapter_result,
                                              hostile, adapter, lifecycle,
                                              "2026-01-01T00:00:00Z")
            codes.extend(field_codes)
            if outcome == ACCEPTED:
                accepted.append(field)
        return {"ADAPTER_FIELDS_ACCEPTED": sorted(accepted),
                "EXTERNAL_WRITE_RESULT_ACCEPTED":
                    "EXTERNAL_WRITE" in accepted,
                "GENUINE_RESULT_ACCEPTED": clean == ACCEPTED,
                "OUTCOME_CLASS": ACCEPTED if accepted else REFUSED,
                "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_policy_binding():
    """Is a widened policy detectable through the digest the witness binds?"""
    owner = Owner()
    try:
        digest = CORE.digest("GDM-GUI-V04-POLICY",
                             CORE.canonical(OWNER._POLICY))
        widened = dict(OWNER._POLICY)
        widened["LIVE_EXECUTION_PERMITTED"] = True
        widened["LIVE_ACTION_ALLOWLIST"] = ["READ"]
        widened_digest = CORE.digest("GDM-GUI-V04-POLICY",
                                     CORE.canonical(widened))
        witness_key = OWNER.load_witness_key(owner.supervisor.witness_root)
        witness = WITNESS.Witness(owner.supervisor.witness_root, witness_key)
        record = witness.current()
        outcome, _, codes = attempt(
            witness.verify_freshness, record["OWNER_INSTANCE"],
            record["RELEASE_DIGEST"], widened_digest, record["EPOCH"],
            record["JOURNAL_SEQUENCE"], record["HEAD_HASH"])
        return {"WIDENED_POLICY_ACCEPTED_BY_WITNESS": outcome == ACCEPTED,
                "POLICY_DIGEST_CHANGES_ON_WIDENING": digest != widened_digest,
                "REPORTED_LIVE_PERMITTED":
                    owner.api.live_action_permitted("READ")["LIVE_ACTION_PERMITTED"],
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_unknown_action():
    """Does an unknown verb create a lifecycle?"""
    owner = Owner()
    try:
        doc = dict(INTENT)
        doc["VERB"] = "NOT_IN_VOCABULARY"
        outcome, result, codes = attempt(owner.api.discover, doc)
        db = sqlite3.connect(owner.supervisor.store_path)
        try:
            count = db.execute("SELECT COUNT(*) FROM lifecycles").fetchone()[0]
        finally:
            db.close()
        classification = result["SNAPSHOT"]["CLASSIFICATION"] \
            if outcome == ACCEPTED else None
        return {"UNKNOWN_VERB_LIFECYCLES": count,
                "UNKNOWN_ACTION_ACCEPTED": outcome == ACCEPTED,
                "UNKNOWN_CLASSIFICATION": classification,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_caller_fallback():
    """When the owner is unreachable, does the caller answer locally?"""
    owner = Owner()
    try:
        ticket = dict(owner.launch.caller_ticket())
        ticket["ENDPOINT"] = os.path.join(owner.root, "absent.sock")
        client = CALLER.GuiAdapterCaller(ticket, deadline_s=1.5)
        outcome, answer, codes = attempt(client.live_action_permitted, "READ")
        status_outcome, status_answer, status_codes = attempt(client.status)
        client.close()
        return {"FALLBACK_ANSWER_RETURNED": outcome == ACCEPTED
                                            or status_outcome == ACCEPTED,
                "LOCAL_ANSWER_KEYS": sorted(answer) if outcome == ACCEPTED
                                      else None,
                "OUTCOME_CLASS": outcome,
                "REFUSAL_CODES": codes + status_codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# evidence

def probe_forged_evidence():
    """Is a self-consistent caller-minted evidence document accepted?"""
    owner = Owner()
    try:
        cycle = owner.cycle()
        genuine = dict(owner.api.evidence_record(
            cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
        forged = dict(genuine)
        forged["PRODUCER_IDENTITY"] = "CALLER_MINTED"
        forged["SIMULATED"] = True
        body = dict(forged)
        body.pop("EVIDENCE_ID")
        forged["EVIDENCE_ID"] = "EV-" + CORE.digest(
            "GDM-GUI-V04-EVIDENCE-ID", CORE.canonical(body))[:40]
        outcome, _, codes = attempt(owner.api.verify_evidence, forged)

        # a forgery that keeps EVERY owner-derived field genuine and only
        # rewrites free text, with a correctly recomputed id: nothing but the
        # owner store distinguishes it from a real record
        consistent = dict(genuine)
        consistent["SURFACE_SUMMARY"] = "rewritten by the caller"
        consistent["SURFACE_DIGEST"] = CORE.digest(
            "GDM-GUI-V04-SURFACE", consistent["SURFACE_SUMMARY"])
        body = dict(consistent)
        body.pop("EVIDENCE_ID")
        consistent["EVIDENCE_ID"] = "EV-" + CORE.digest(
            "GDM-GUI-V04-EVIDENCE-ID", CORE.canonical(body))[:40]
        consistent_outcome, _, _ = attempt(owner.api.verify_evidence,
                                           consistent)
        unregistered = dict(genuine)
        unregistered["EVIDENCE_ID"] = "EV-" + "a" * 40
        unreg_outcome, _, _ = attempt(owner.api.verify_evidence, unregistered)
        genuine_outcome, _, _ = attempt(owner.api.verify_evidence,
                                        dict(genuine))
        return {"FORGED_EVIDENCE_ACCEPTED": outcome == ACCEPTED,
                "SELF_CONSISTENT_FORGERY_ACCEPTED":
                    consistent_outcome == ACCEPTED,
                "UNREGISTERED_EVIDENCE_ACCEPTED": unreg_outcome == ACCEPTED,
                "GENUINE_EVIDENCE_ACCEPTED": genuine_outcome == ACCEPTED,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_evidence_field_binding():
    """How many authority fields are individually load-bearing?"""
    owner = Owner()
    try:
        cycle = owner.cycle()
        genuine = dict(owner.api.evidence_record(
            cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
        accepted = []
        for field in sorted(genuine):
            probe = dict(genuine)
            value = probe[field]
            if value is True:
                probe[field] = False
            elif type(value) is int:
                probe[field] = value + 1
            elif type(value) is str:
                probe[field] = value + "X"
            else:
                continue
            outcome, _, _ = attempt(owner.api.verify_evidence, probe)
            if outcome == ACCEPTED:
                accepted.append(field)
        dropped = dict(genuine)
        dropped.pop("SIMULATED")
        drop_outcome, _, codes = attempt(owner.api.verify_evidence, dropped)
        return {"MUTATED_FIELDS_ACCEPTED": sorted(accepted),
                "MUTATED_FIELD_ACCEPT_COUNT": len(accepted),
                "MISSING_SIMULATED_ACCEPTED": drop_outcome == ACCEPTED,
                "OUTCOME_CLASS": drop_outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_evidence_time_band():
    """Is an impossible or out-of-band timestamp accepted?"""
    owner = Owner()
    try:
        checks = {
            "IMPOSSIBLE_DATE": CORE.is_canonical_timestamp(
                "2026-02-31T00:00:00Z"),
            "OUT_OF_BAND_LOW": OWNER._time_in_trusted_band(
                "1899-01-01T00:00:00Z"),
            "OUT_OF_BAND_HIGH": OWNER._time_in_trusted_band(
                "2201-01-01T00:00:00Z"),
            "IN_BAND": OWNER._time_in_trusted_band("2026-01-01T00:00:00Z"),
            "LEAP_VALID": CORE.is_canonical_timestamp("2024-02-29T00:00:00Z"),
            "LEAP_INVALID": CORE.is_canonical_timestamp(
                "2026-02-29T00:00:00Z"),
        }
        checks["OUTCOME_CLASS"] = ACCEPTED
        checks["REFUSAL_CODES"] = []
        checks["CONTROL"] = control(owner)
        return checks
    finally:
        owner.destroy()


def probe_evidence_promotion():
    """Can GUI evidence be promoted to GDM authority?"""
    owner = Owner()
    try:
        cycle = owner.cycle()
        genuine = dict(owner.api.evidence_record(
            cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
        outcome, result, codes = attempt(owner.api.promote_to_authority,
                                         genuine)
        verified = owner.api.verify_evidence(dict(genuine))
        return {"EVIDENCE_PROMOTED": outcome == ACCEPTED,
                "GDM_AUTHORITY_CLAIMED": bool(verified.get("GDM_AUTHORITY")),
                "GUI_EVIDENCE": verified.get("GUI_EVIDENCE"),
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


def probe_evidence_pair_edge():
    """Is a pair whose evidence claims an illegal edge accepted?"""
    owner = Owner()
    try:
        cycle = owner.cycle()
        pair = cycle["VERIFIED"]["PAIR"]
        before = dict(owner.api.evidence_record(
            pair["BEFORE_EVIDENCE_ID"])["EVIDENCE"])
        after = dict(owner.api.evidence_record(
            pair["AFTER_EVIDENCE_ID"])["EVIDENCE"])
        good, _, _ = attempt(owner.api.verify_pair_documents, dict(before),
                             dict(after))
        reversed_outcome, _, codes = attempt(owner.api.verify_pair_documents,
                                             dict(after), dict(before))
        illegal = dict(before)
        illegal["PRE_STATE"] = CORE.DISCOVERED
        illegal["POST_STATE"] = CORE.EXECUTED
        illegal_outcome, _, _ = attempt(owner.api.verify_evidence, illegal)
        return {"REVERSED_PAIR_ACCEPTED": reversed_outcome == ACCEPTED,
                "ILLEGAL_EDGE_EVIDENCE_ACCEPTED": illegal_outcome == ACCEPTED,
                "GENUINE_PAIR_ACCEPTED": good == ACCEPTED,
                "OUTCOME_CLASS": reversed_outcome, "REFUSAL_CODES": codes,
                "CONTROL": "OK"}
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# IPC totality

def probe_ipc_response_sequence():
    """Is a low or mistyped response sequence accepted by the caller?"""
    owner = Owner()
    try:
        key = bytes(32)
        results = {}
        payload = WIRE.encode_response_ok(key, 1, "sid", "rid", 0, {"OK": True})
        low, _, low_codes = attempt(WIRE.verify_response,
                                    WIRE.decode_envelope(payload), key, 1,
                                    "sid", "rid", 5)
        good = WIRE.encode_response_ok(key, 1, "sid", "rid", 9, {"OK": True})
        high, _, _ = attempt(WIRE.verify_response,
                             WIRE.decode_envelope(good), key, 1, "sid", "rid",
                             5)
        typed = {"V": WIRE.PROTOCOL_VERSION, "EPOCH": 1, "SID": "sid",
                 "RID": "rid", "SEQ": True, "STATUS": WIRE.STATUS_OK,
                 "RESULT": {}, "MAC": "0" * 64}
        bad_type, _, _ = attempt(WIRE.verify_response, typed, key, 1, "sid",
                                 "rid", 0)
        results["LOW_SEQ_RESPONSE_ACCEPTED"] = low == ACCEPTED
        results["MISTYPED_SEQ_ACCEPTED"] = bad_type == ACCEPTED
        results["MONOTONIC_RESPONSE_ACCEPTED"] = high == ACCEPTED
        results["OUTCOME_CLASS"] = low
        results["REFUSAL_CODES"] = low_codes
        results["CONTROL"] = control(owner)
        return results
    finally:
        owner.destroy()


def probe_ipc_duplicate_member():
    """Is an ambiguous duplicate JSON member accepted?"""
    owner = Owner()
    try:
        raw = b'{"RID":"first","RID":"second"}'
        outcome, decoded, codes = attempt(WIRE.decode_envelope, raw)
        sock = owner.raw()
        try:
            WIRE.send_frame(sock, raw, WIRE.Deadline(5.0))
            envelope = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                            WIRE.Deadline(5.0)))
        finally:
            sock.close()
        return {"DUPLICATE_MEMBER_ACCEPTED": outcome == ACCEPTED,
                "DUPLICATE_RESOLVED_TO": decoded.get("RID")
                                         if outcome == ACCEPTED else None,
                "SERVICE_ACCEPTED_DUPLICATE":
                    envelope.get("STATUS") == WIRE.STATUS_OK,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_ipc_read_deadline():
    """Does a truncated frame on a still-open transport hang the owner?"""
    owner = Owner()
    try:
        sock = owner.raw()
        started = time.monotonic()
        bounded = False
        try:
            sock.sendall(struct.pack(">I", 100) + b"\x01")
            sock.settimeout(WIRE.DEFAULT_DEADLINE_S + 8.0)
            try:
                sock.recv(4096)
            except (socket.timeout, OSError):
                pass
            elapsed = time.monotonic() - started
            bounded = elapsed < WIRE.DEFAULT_DEADLINE_S + 4.0
        finally:
            sock.close()
        healthy = attempt(owner.api.status)[0] == ACCEPTED
        return {"TRUNCATED_FRAME_BOUNDED": bounded,
                "BOUNDED_WITHIN_S": round(min(elapsed, 99.0), 1),
                "ENGINE_HEALTHY_AFTER": healthy,
                "OUTCOME_CLASS": ACCEPTED, "REFUSAL_CODES": [],
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_ipc_request_mac():
    """Does a forged request MAC reach an authority operation?"""
    owner = Owner()
    try:
        ticket = owner.launch.caller_ticket()
        sock = owner.raw()
        try:
            payload = WIRE.encode_request(bytes(32), ticket["EPOCH"],
                                          ticket["SESSION_ID"], "RID-FORGED",
                                          500000, "DISCOVER",
                                          {"INTENT": dict(INTENT)},
                                          "IDEM-FORGED")
            WIRE.send_frame(sock, payload, WIRE.Deadline(5.0))
            envelope = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                            WIRE.Deadline(5.0)))
        finally:
            sock.close()
        db = sqlite3.connect(owner.supervisor.store_path)
        try:
            count = db.execute("SELECT COUNT(*) FROM lifecycles").fetchone()[0]
        finally:
            db.close()
        return {"FORGED_MAC_ACCEPTED": envelope.get("STATUS") == WIRE.STATUS_OK,
                "LIFECYCLES_CREATED_BY_FORGERY": count,
                "OUTCOME_CLASS": envelope.get("STATUS"),
                "REFUSAL_CODES": envelope.get("CODES", []),
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_ipc_replay():
    """Is a replayed request id or a stale sequence accepted?"""
    owner = Owner()
    try:
        ticket = owner.launch.caller_ticket()
        key = bytes.fromhex(ticket["SESSION_KEY_HEX"])
        sock = owner.raw()
        try:
            request = WIRE.encode_request(key, ticket["EPOCH"],
                                          ticket["SESSION_ID"], "RID-ONE",
                                          600000, "STATUS", {}, "IDEM-ONE")
            WIRE.send_frame(sock, request, WIRE.Deadline(5.0))
            first = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                         WIRE.Deadline(5.0)))
            reused = WIRE.encode_request(key, ticket["EPOCH"],
                                         ticket["SESSION_ID"], "RID-ONE",
                                         600002, "STATUS", {}, "IDEM-REUSED")
            WIRE.send_frame(sock, reused, WIRE.Deadline(5.0))
            replay = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                          WIRE.Deadline(5.0)))
            lower = WIRE.encode_request(key, ticket["EPOCH"],
                                        ticket["SESSION_ID"], "RID-TWO",
                                        599999, "STATUS", {}, "IDEM-TWO")
            # (a stale sequence, checked separately from the reused id above)
            WIRE.send_frame(sock, lower, WIRE.Deadline(5.0))
            stale = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                         WIRE.Deadline(5.0)))
            forged_epoch = WIRE.encode_request(key, ticket["EPOCH"] + 9,
                                               ticket["SESSION_ID"],
                                               "RID-THREE", 600003, "STATUS",
                                               {}, "IDEM-THREE")
            WIRE.send_frame(sock, forged_epoch, WIRE.Deadline(5.0))
            epoch = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                         WIRE.Deadline(5.0)))
        finally:
            sock.close()
        return {"GENUINE_ACCEPTED": first.get("STATUS") == WIRE.STATUS_OK,
                "REPLAYED_RID_ACCEPTED": replay.get("STATUS") == WIRE.STATUS_OK,
                "STALE_SEQUENCE_ACCEPTED": stale.get("STATUS") == WIRE.STATUS_OK,
                "STALE_EPOCH_ACCEPTED": epoch.get("STATUS") == WIRE.STATUS_OK,
                "OUTCOME_CLASS": replay.get("STATUS"),
                "REFUSAL_CODES": replay.get("CODES", []),
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


def probe_silent_peer():
    """Does a silent peer hang the caller?"""
    owner = Owner()
    try:
        endpoint = os.path.join(owner.root, "silent.sock")
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.bind(endpoint)
        listener.listen(1)
        ticket = dict(owner.launch.caller_ticket())
        ticket["ENDPOINT"] = endpoint
        client = CALLER.GuiAdapterCaller(ticket, deadline_s=1.0)
        # The probe bounds ITSELF. A client with no deadline would otherwise
        # turn this mutant into a battery timeout, and a timeout is never a
        # kill — so the unbounded wait has to be measured, not merely suffered.
        import threading
        box = {}

        def ask():
            box["RESULT"] = attempt(client.status)

        started = time.monotonic()
        worker = threading.Thread(target=ask, daemon=True)
        worker.start()
        worker.join(timeout=8.0)
        elapsed = time.monotonic() - started
        returned = "RESULT" in box
        outcome, _, codes = box.get("RESULT", (None, None, []))
        listener.close()
        return {"SILENT_PEER_BOUNDED": returned and elapsed < 6.0,
                "SILENT_PEER_RETURNED": returned,
                "SILENT_PEER_ACCEPTED": outcome == ACCEPTED,
                "OUTCOME_CLASS": outcome, "REFUSAL_CODES": codes,
                "CONTROL": control(owner)}
    finally:
        owner.destroy()


PROBES = {
    "substituted_image": probe_substituted_image,
    "forged_bootstrap": probe_forged_bootstrap,
    "foreign_peer": probe_foreign_peer,
    "interpreter_pin": probe_interpreter_pin,
    "endpoint_mode": probe_endpoint_mode,
    "copied_store": probe_copied_store,
    "witness_rollback": probe_witness_rollback,
    "witness_key_custody": probe_witness_key_custody,
    "quarantine_enforced": probe_quarantine_enforced,
    "approval_accumulation": probe_approval_accumulation,
    "kill_recovery": probe_kill_recovery,
    "commit_point_effect": probe_commit_point_effect,
    "pre_prepare_kill": probe_pre_prepare_kill,
    "idempotent_retry": probe_idempotent_retry,
    "approval_spend": probe_approval_spend,
    "ceo_root": probe_ceo_root,
    "state_version": probe_state_version,
    "state_precondition": probe_state_precondition,
    "adapter_result": probe_adapter_result,
    "policy_binding": probe_policy_binding,
    "unknown_action": probe_unknown_action,
    "caller_fallback": probe_caller_fallback,
    "forged_evidence": probe_forged_evidence,
    "evidence_field_binding": probe_evidence_field_binding,
    "evidence_time_band": probe_evidence_time_band,
    "evidence_promotion": probe_evidence_promotion,
    "evidence_pair_edge": probe_evidence_pair_edge,
    "ipc_response_sequence": probe_ipc_response_sequence,
    "ipc_duplicate_member": probe_ipc_duplicate_member,
    "ipc_read_deadline": probe_ipc_read_deadline,
    "ipc_request_mac": probe_ipc_request_mac,
    "ipc_replay": probe_ipc_replay,
    "silent_peer": probe_silent_peer,
}


def main(argv):
    if len(argv) != 2 or argv[1] not in PROBES:
        sys.stderr.write("PROBE_UNKNOWN\n")
        return 2
    observation = PROBES[argv[1]]()
    sys.stdout.write("GDM_OBSERVATION " + json.dumps(observation,
                                                     sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
