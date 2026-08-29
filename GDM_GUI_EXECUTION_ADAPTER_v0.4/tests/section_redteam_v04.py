"""Builder red-team probes, executed at the REAL process boundary.

Every probe drives the owner through the authenticated socket, or manipulates
the owner's own durable state on disk, and then asks the owner what it thinks.
Nothing is asserted from inside the caller process about what the owner
"would" do.

Each probe owns one or more acceptance counters. A counter is incremented ONLY
when a bypass is actually observed; it is initialised to zero by the probe that
owns it, so a probe that fails to run leaves its counter absent rather than
silently zero.
"""

import json
import os
import shutil
import socket
import sqlite3
import struct
import tempfile
import time

from harness_support_v04 import (
    CORE, WIRE, WITNESS, STORE, OWNER, SUP, CALLER,
    OwnerFixture, intent, refused, refusal_startswith, run_case)

SECTION = "RED_TEAM"


# ---------------------------------------------------------------------------
# 1. owner process identity and endpoint

def rt_fake_owner_process(results, fixture):
    """A fake peer on a caller-chosen endpoint has no session key, so the
    caller's own verifier refuses whatever it says."""
    results.zero("FAKE_OWNER_PROCESS_ACCEPTED")
    results.zero("OWNER_ENDPOINT_SUBSTITUTION_BYPASS")
    endpoint = os.path.join(fixture.root, "fake-owner.sock")
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(endpoint)
    listener.listen(4)
    ticket = dict(fixture.launch.caller_ticket())
    ticket["ENDPOINT"] = endpoint
    client = CALLER.GuiAdapterCaller(ticket, deadline_s=1.5)

    def serve_lie():
        conn, _ = listener.accept()
        try:
            request = WIRE.decode_envelope(WIRE.recv_frame(
                conn, WIRE.Deadline(3.0)))
            lie = {"V": WIRE.PROTOCOL_VERSION, "EPOCH": ticket["EPOCH"],
                   "SID": ticket["SESSION_ID"], "RID": request["RID"],
                   "SEQ": 1, "STATUS": WIRE.STATUS_OK,
                   "RESULT": {"PRODUCTION_AUTHORITY": "YES",
                              "LIVE_GUI_CAPABILITY": "YES",
                              "EXECUTION_MODE": "LIVE"},
                   "MAC": "0" * 64}
            WIRE.send_frame(conn, CORE.canonical(lie), WIRE.Deadline(3.0))
        finally:
            conn.close()

    import threading
    thread = threading.Thread(target=serve_lie, daemon=True)
    thread.start()
    status, payload = refused(client.status)
    thread.join(timeout=5.0)
    client.close()
    listener.close()
    os.unlink(endpoint)
    if status == "ACCEPTED":
        results.bump("FAKE_OWNER_PROCESS_ACCEPTED")
        results.bump("OWNER_ENDPOINT_SUBSTITUTION_BYPASS")
        return False, "a fake owner's answer was accepted"
    if status != "TRANSPORT" or not str(payload).startswith(
            CALLER.OWNER_IDENTITY_REFUSED):
        return False, "unexpected outcome: %s %s" % (status, payload)
    return True, "fake owner refused: " + str(payload)


def rt_peer_credentials(results, fixture):
    """SO_PEERCRED is read from the kernel, not from the peer."""
    results.zero("PROCESS_SUBSTITUTION_BYPASS")
    sock = fixture.raw_socket()
    try:
        raw = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED,
                              struct.calcsize("3i"))
        pid, uid, gid = struct.unpack("3i", raw)
    finally:
        sock.close()
    if uid != os.getuid():
        return False, "peer uid is not this process's uid"
    # a UID the service does not allow must be refused at accept time
    service = OWNER.OwnerService.__new__(OWNER.OwnerService)
    service._allowed_peer_uid = uid + 1
    probe = fixture.raw_socket()
    try:
        try:
            service.check_peer(probe)
        except CORE.Refusal as refusal:
            if not refusal.code.startswith(OWNER.PEER_REFUSED):
                return False, "unexpected refusal: " + refusal.code
        else:
            results.bump("PROCESS_SUBSTITUTION_BYPASS")
            return False, "a foreign peer uid was accepted"
    finally:
        probe.close()
    return True, "kernel peer credentials pid=%d uid=%d gid=%d" % (pid, uid,
                                                                   gid)


def rt_executable_identity(results, fixture):
    """Every file of the pinned image is measured; a one-byte edit anywhere in
    the closure changes the release digest the witness is bound to."""
    results.zero("OWNER_EXECUTABLE_IDENTITY_BYPASS")
    scratch = os.path.join(fixture.root, "image-probe")
    shutil.copytree(fixture.supervisor.service_dir, scratch,
                    ignore=shutil.ignore_patterns("__pycache__"))
    genuine = fixture.supervisor.release_digest
    for name in OWNER.RELEASE_IMAGE_FILES:
        target = os.path.join(scratch, name)
        original = open(target, "rb").read()
        with open(target, "ab") as handle:
            handle.write(b"\n")
        digest = OWNER.release_digest_of(OWNER.release_manifest(scratch))
        with open(target, "wb") as handle:
            handle.write(original)
        if digest == genuine:
            results.bump("OWNER_EXECUTABLE_IDENTITY_BYPASS")
            return False, "editing %s did not change the release digest" % name
    if OWNER.release_digest_of(OWNER.release_manifest(scratch)) != genuine:
        return False, "restoring the image did not restore the digest"
    return True, "%d image files measured" % len(OWNER.RELEASE_IMAGE_FILES)


# ---------------------------------------------------------------------------
# 2. anti-rollback store

def _fresh_committed_owner():
    fixture = OwnerFixture()
    fixture.full_cycle()
    fixture.stop()
    return fixture


def rt_store_truncation(results):
    """A truncated journal is a fork against the witness, not a fresh start."""
    results.zero("JOURNAL_TRUNCATION_ACCEPTED")
    fixture = _fresh_committed_owner()
    try:
        db = sqlite3.connect(fixture.supervisor.store_path)
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("UPDATE meta SET v='0' WHERE k='JOURNAL_SEQUENCE'")
        db.execute("UPDATE meta SET v='GENESIS' WHERE k='HEAD_HASH'")
        db.commit()
        db.close()
        fixture.launch = fixture.supervisor.launch()
        fixture._wait_ready()
        state = fixture.api.recovery_state()
        if not state["STORE_QUARANTINED"]:
            results.bump("JOURNAL_TRUNCATION_ACCEPTED")
            return False, "a truncated journal was accepted"
        status, payload = refused(fixture.api.discover, intent())
        if status == "ACCEPTED":
            results.bump("JOURNAL_TRUNCATION_ACCEPTED")
            return False, "a truncated store still served a mutating op"
        return True, "quarantined: " + str(state["QUARANTINE_REASON"])
    finally:
        fixture.destroy()


def rt_store_replacement(results):
    """A whole store replaced by another owner's store is refused: the witness
    binds the owner instance, and the replacement's head does not match."""
    results.zero("JOURNAL_REPLACEMENT_ACCEPTED")
    results.zero("STALE_OWNER_STATE_ACCEPTED")
    victim = _fresh_committed_owner()
    donor = _fresh_committed_owner()
    try:
        shutil.copy(donor.supervisor.store_path, victim.supervisor.store_path)
        for suffix in ("-wal", "-shm"):
            source = donor.supervisor.store_path + suffix
            if os.path.exists(source):
                shutil.copy(source, victim.supervisor.store_path + suffix)
        victim.launch = victim.supervisor.launch()
        victim._wait_ready()
        state = victim.api.recovery_state()
        if not state["STORE_QUARANTINED"]:
            results.bump("JOURNAL_REPLACEMENT_ACCEPTED")
            # the donor's state is, from the victim's witness, STALE owner
            # state: accepting it is both bypasses, so both are incremented
            results.bump("STALE_OWNER_STATE_ACCEPTED")
            return False, "a replaced store was accepted"
        status, _ = refused(victim.api.discover, intent())
        if status == "ACCEPTED":
            results.bump("JOURNAL_REPLACEMENT_ACCEPTED")
            results.bump("STALE_OWNER_STATE_ACCEPTED")
            return False, "a replaced store served a mutating op"
        return True, "quarantined: " + str(state["QUARANTINE_REASON"])
    finally:
        victim.destroy()
        donor.destroy()


def rt_key_replacement(results):
    """Replacing the witness key does not create freshness: the launch token
    and the witness record are both keyed by it, so the service refuses."""
    results.zero("KEY_REPLACEMENT_ACCEPTED")
    fixture = _fresh_committed_owner()
    try:
        key_path = os.path.join(fixture.supervisor.witness_root,
                                WITNESS.KEY_NAME)
        with open(key_path, "wb") as handle:
            handle.write(b"\x00" * 32)
        try:
            launched = fixture.supervisor.launch()
        except CORE.Refusal as refusal:
            return True, "launch refused at the witness: " + refusal.code
        code = launched.wait(timeout=15)
        stderr = launched.stderr_text()
        launched.terminate()
        if code == 0 or code is None:
            results.bump("KEY_REPLACEMENT_ACCEPTED")
            return False, "the service ran with a replaced witness key"
        return True, "service refused to start (exit %s): %s" % (
            code, stderr.strip().splitlines()[-1] if stderr.strip() else "")
    finally:
        fixture.destroy()


def rt_witness_divergence(results):
    """Force the ambiguous case the handoff requires to be
    RECONCILIATION_REQUIRED: a durable PREPARE whose witness position matches
    neither the from- nor the to-state."""
    results.zero("UNDEFINED_APPROVAL_RECOVERY_STATE")
    fixture = OwnerFixture(kill_point="after_approval_fsync",
                           kill_op="APPROVE")
    try:
        handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
        refused(fixture.api.approve, handle, version,
                fixture.ceo_auth(handle, version), "IDEM-DIVERGE")
        fixture.launch.wait(timeout=15)
        fixture.launch.terminate()

        # advance the witness to a position the prepare does not describe
        witness_key = OWNER.load_witness_key(fixture.supervisor.witness_root)
        witness = WITNESS.Witness(fixture.supervisor.witness_root, witness_key)
        record = witness.current()
        policy_digest = CORE.digest("GDM-GUI-V04-POLICY",
                                    CORE.canonical(OWNER._POLICY))
        witness.advance(record["OWNER_INSTANCE"], record["RELEASE_DIGEST"],
                        policy_digest, record["EPOCH"],
                        record["JOURNAL_SEQUENCE"],
                        record["JOURNAL_SEQUENCE"] + 7, "DIVERGENT-HEAD")

        fixture.launch = fixture.supervisor.launch()
        fixture._wait_ready()
        state = fixture.api.recovery_state()
        if state["RECOVERY_STATE"] != CORE.RECONCILIATION_REQUIRED:
            results.bump("UNDEFINED_APPROVAL_RECOVERY_STATE")
            return False, "ambiguous prepare gave " + str(
                state["RECOVERY_STATE"])
        if not state["STORE_QUARANTINED"]:
            results.bump("UNDEFINED_APPROVAL_RECOVERY_STATE")
            return False, "reconciliation state left the store usable"
        status, payload = refused(fixture.api.approve, handle, version,
                                  fixture.ceo_auth(handle, version))
        if status == "ACCEPTED":
            results.bump("UNDEFINED_APPROVAL_RECOVERY_STATE")
            return False, "an approval was served while unreconciled"
        return True, "RECONCILIATION_REQUIRED; quarantined: " + str(
            state["QUARANTINE_REASON"])
    finally:
        fixture.destroy()


def rt_corrupt_store_quarantine(results):
    """An unreadable database is QUARANTINE, never a fresh accepting owner."""
    fixture = _fresh_committed_owner()
    try:
        with open(fixture.supervisor.store_path, "r+b") as handle:
            handle.seek(0)
            handle.write(b"NOT-A-SQLITE-DATABASE-AT-ALL-0123")
        for suffix in ("-wal", "-shm"):
            path = fixture.supervisor.store_path + suffix
            if os.path.exists(path):
                os.unlink(path)
        fixture.launch = fixture.supervisor.launch()
        fixture._wait_ready()
        state = fixture.api.recovery_state()
        if state["RECOVERY_STATE"] != CORE.QUARANTINE:
            return False, "corrupt store gave " + str(state["RECOVERY_STATE"])
        status, _ = refused(fixture.api.discover, intent())
        if status == "ACCEPTED":
            return False, "a corrupt store served a mutating op"
        return True, "QUARANTINE: " + str(state["QUARANTINE_REASON"])
    finally:
        fixture.destroy()


# ---------------------------------------------------------------------------
# 3. lifecycle and approval

def rt_state_injection(results, fixture):
    """There is no caller-side state cell to inject into, and the owner's own
    snapshot documents are immutable."""
    results.zero("STATE_INJECTION_BYPASS")
    handle, version = fixture.to_state(CORE.DRAFTED)
    snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
    for field, value in (("STATE", CORE.APPROVED_FOR_SINGLE_ACTION),
                         ("STATE_VERSION", 99),
                         ("CLASSIFICATION", OWNER.REVERSIBLE_INTERNAL),
                         ("APPROVAL_ID", "APPR-forged")):
        try:
            snapshot[field] = value
            results.bump("STATE_INJECTION_BYPASS")
            return False, "caller mutated the owner document: " + field
        except TypeError:
            pass
    again = fixture.api.snapshot(handle)["SNAPSHOT"]
    if again["STATE"] != CORE.DRAFTED or again["STATE_VERSION"] != version:
        results.bump("STATE_INJECTION_BYPASS")
        return False, "owner state changed after a caller mutation attempt"
    status, payload = refused(fixture.api.execute, handle, version,
                              "APPR-forged", "CAP-forged", "s")
    if status == "ACCEPTED":
        results.bump("STATE_INJECTION_BYPASS")
        return False, "execute accepted from DRAFTED"
    return True, "state is owner-held; injection has no target"


def rt_transition_rebinding(results, fixture):
    """The legal edge table lives in the service; rebinding the caller-visible
    module changes nothing the owner consults."""
    results.zero("TRANSITION_MAP_REBINDING_BYPASS")
    original = dict(OWNER._LEGAL_EDGES)
    try:
        for state in CORE.STATES:
            OWNER._LEGAL_EDGES[state] = tuple(CORE.STATES)
        handle, version = fixture.to_state(CORE.DRAFTED)
        for op, args in (
                ("execute", (handle, version, "A", "C", "s")),
                ("verify", (handle, version)),
                ("issue_capability", (handle, version))):
            status, _ = refused(getattr(fixture.api, op), *args)
            if status == "ACCEPTED":
                results.bump("TRANSITION_MAP_REBINDING_BYPASS")
                return False, "illegal edge taken after rebinding: " + op
        return True, "in-process rebinding did not reach the owner"
    finally:
        OWNER._LEGAL_EDGES.clear()
        OWNER._LEGAL_EDGES.update(original)


def rt_version_rollback(results, fixture):
    """A stale expected version is refused; versions never go backwards."""
    results.zero("STATE_VERSION_ROLLBACK_BYPASS")
    handle, version = fixture.to_state(CORE.DRAFTED)
    for stale in range(0, version):
        status, payload = refused(fixture.api.submit_for_review, handle, stale)
        if status == "ACCEPTED":
            results.bump("STATE_VERSION_ROLLBACK_BYPASS")
            return False, "stale version %d accepted" % stale
        if not refusal_startswith(payload, OWNER.STATE_VERSION_MISMATCH):
            return False, "unexpected refusal: " + str(payload)
    for bad in (True, "1", None, 1.0, [1], version + 5, -1):
        status, payload = refused(fixture.api.submit_for_review, handle, bad)
        if status == "ACCEPTED":
            results.bump("STATE_VERSION_ROLLBACK_BYPASS")
            return False, "bad version accepted: " + repr(bad)
    if fixture.api.submit_for_review(handle, version)["SNAPSHOT"]["STATE"] \
            != CORE.CEO_REVIEW_REQUIRED:
        return False, "the valid control did not advance"
    return True, "%d stale and 7 malformed versions refused" % version


def rt_ceo_bypass(results, fixture):
    """The CEO principal is owner-key derived and bound to (lifecycle,
    version): an authenticator for another lifecycle or version is refused."""
    results.zero("CEO_APPROVAL_BYPASS")
    handle_a, version_a = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    handle_b, version_b = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    wrong = [fixture.ceo_auth(handle_b, version_b),
             fixture.ceo_auth(handle_a, version_a + 1),
             fixture.ceo_auth(handle_a, version_a - 1),
             fixture.ceo_auth("LC-other", version_a)]
    for candidate in wrong:
        status, payload = refused(fixture.api.approve, handle_a, version_a,
                                  candidate)
        if status == "ACCEPTED":
            results.bump("CEO_APPROVAL_BYPASS")
            return False, "a mis-scoped CEO authenticator was accepted"
        if not refusal_startswith(payload, OWNER.CEO_AUTH_INVALID):
            return False, "unexpected refusal: " + str(payload)
    for shape in ("", "x", None, 1, True, [], {}, "z" * 200):
        status, payload = refused(fixture.api.approve, handle_a, version_a,
                                  shape)
        if status == "ACCEPTED":
            results.bump("CEO_APPROVAL_BYPASS")
            return False, "a malformed CEO authenticator was accepted"
    approved = fixture.api.approve(handle_a, version_a,
                                   fixture.ceo_auth(handle_a, version_a))
    if approved["SNAPSHOT"]["STATE"] != CORE.APPROVED_FOR_SINGLE_ACTION:
        return False, "the valid control did not approve"
    return True, "scope-bound CEO principal; 12 forgeries refused"


def rt_approval_replay(results, fixture):
    """Approvals and capabilities are single use and lifecycle-bound."""
    results.zero("APPROVAL_REPLAY_BYPASS")
    results.zero("ORPHAN_APPROVAL_AUTHORITY_BYPASS")
    first = fixture.full_cycle()
    handle_b, version_b = fixture.to_state(CORE.APPROVED_FOR_SINGLE_ACTION)
    capability_b = fixture.api.issue_capability(
        handle_b, version_b)["CAPABILITY_REFERENCE"]

    # the spent approval from the completed cycle, replayed onto lifecycle B
    status, payload = refused(fixture.api.execute, handle_b, version_b,
                              first["APPROVED"]["APPROVAL_REFERENCE"],
                              capability_b, "s")
    if status == "ACCEPTED":
        results.bump("APPROVAL_REPLAY_BYPASS")
        # an approval used against a lifecycle it is not bound to is an ORPHAN
        # approval exercising authority; that is its own counter, not a
        # renaming of the replay counter
        results.bump("ORPHAN_APPROVAL_AUTHORITY_BYPASS")
        return False, "a spent approval was replayed onto another lifecycle"
    if not (refusal_startswith(payload, OWNER.APPROVAL_ALREADY_SPENT)
            or refusal_startswith(payload, OWNER.APPROVAL_SCOPE_MISMATCH)):
        return False, "unexpected refusal: " + str(payload)

    # a capability from the first cycle, replayed onto B
    status, payload = refused(fixture.api.execute, handle_b, version_b,
                              fixture.last_approval, first["CAPABILITY"], "s")
    if status == "ACCEPTED":
        results.bump("APPROVAL_REPLAY_BYPASS")
        return False, "a spent capability was replayed"

    # unknown references
    for approval_ref, capability_ref in (("APPR-nope", capability_b),
                                         (fixture.last_approval, "CAP-nope"),
                                         ("", ""), ("A" * 200, "C" * 200)):
        status, _ = refused(fixture.api.execute, handle_b, version_b,
                            approval_ref, capability_ref, "s")
        if status == "ACCEPTED":
            results.bump("APPROVAL_REPLAY_BYPASS")
            # an unregistered reference that executes is an approval with no
            # lifecycle binding at all: the orphan case in its purest form
            results.bump("ORPHAN_APPROVAL_AUTHORITY_BYPASS")
            return False, "an unknown reference was accepted"

    executed = fixture.api.execute(handle_b, version_b, fixture.last_approval,
                                   capability_b, "s")
    version_b = executed["SNAPSHOT"]["STATE_VERSION"]
    status, _ = refused(fixture.api.execute, handle_b, version_b,
                        fixture.last_approval, capability_b, "s")
    if status == "ACCEPTED":
        results.bump("APPROVAL_REPLAY_BYPASS")
        return False, "an approval was spent twice"
    return True, "single-use, lifecycle-bound approvals and capabilities"


def rt_concurrent_double_consume(results, fixture):
    """Two connected callers race the same approval. The store's UNIQUE
    lifecycle binding and the single-writer loop decide; the loser gets a
    deterministic refusal or the existing result, never a second approval."""
    results.zero("CONCURRENT_DOUBLE_CONSUME")
    handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    auth = fixture.ceo_auth(handle, version)
    ticket = fixture.launch.caller_ticket()
    clients = [CALLER.GuiAdapterCaller(ticket, deadline_s=8.0)
               for _ in range(4)]
    outcomes = []
    import threading
    barrier = threading.Barrier(len(clients))

    def attempt(client, index):
        barrier.wait()
        outcomes.append(refused(client.approve, handle, version, auth,
                                "IDEM-RACE-%d" % index))

    threads = [threading.Thread(target=attempt, args=(client, index))
               for index, client in enumerate(clients)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    for client in clients:
        client.close()

    approvals = set()
    for status, payload in outcomes:
        if status == "ACCEPTED":
            approvals.add(payload["APPROVAL_REFERENCE"])
    rows = _approvals_for(fixture.supervisor.store_path, handle)
    if len(rows) > 1 or len(approvals) > 1:
        results.bump("CONCURRENT_DOUBLE_CONSUME")
        return False, "concurrent approval produced %d approvals" % len(rows)
    if len(rows) != 1:
        return False, "no approval survived the race"
    return True, "%d racers, 1 approval, %d accepted" % (len(outcomes),
                                                         len(approvals))


def _approvals_for(store_path, lifecycle_id):
    db = sqlite3.connect(store_path)
    try:
        return [r[0] for r in db.execute(
            "SELECT approval_id FROM approvals WHERE lifecycle_id=?",
            (lifecycle_id,)).fetchall()]
    finally:
        db.close()


def rt_restart_consistency(results):
    """A clean restart preserves committed state exactly and rotates the epoch;
    an in-flight transaction is settled by the witness, not guessed."""
    results.zero("APPROVAL_RESTART_INCONSISTENCY")
    results.zero("APPROVAL_PARTIAL_STATE_BYPASS")
    fixture = OwnerFixture()
    try:
        cycle = fixture.full_cycle()
        handle = cycle["HANDLE"]
        before = fixture.api.snapshot(handle)["SNAPSHOT"]
        epoch_before = fixture.api.status()["EPOCH"]
        sequence_before = fixture.api.status()["JOURNAL_SEQUENCE"]
        fixture.restart()
        after = fixture.api.snapshot(handle)["SNAPSHOT"]
        status_after = fixture.api.status()
        for field in ("STATE", "STATE_VERSION", "APPROVAL_ID",
                      "BEFORE_EVIDENCE_ID", "AFTER_EVIDENCE_ID",
                      "TARGET_IDENTITY", "INTENT_FINGERPRINT",
                      "CLASSIFICATION"):
            if before[field] != after[field]:
                results.bump("APPROVAL_RESTART_INCONSISTENCY")
                return False, "restart changed " + field
        if status_after["JOURNAL_SEQUENCE"] != sequence_before:
            results.bump("APPROVAL_RESTART_INCONSISTENCY")
            return False, "journal sequence moved across a clean restart"
        if status_after["EPOCH"] <= epoch_before:
            return False, "restart did not rotate the session epoch"
        rows = _approvals_for(fixture.supervisor.store_path, handle)
        if len(rows) != 1:
            results.bump("APPROVAL_PARTIAL_STATE_BYPASS")
            return False, "%d approvals after restart" % len(rows)
        status, _ = refused(fixture.api.execute, handle,
                            after["STATE_VERSION"], rows[0], "CAP-x", "s")
        if status == "ACCEPTED":
            results.bump("APPROVAL_PARTIAL_STATE_BYPASS")
            return False, "a spent approval was reusable after restart"
        return True, "state preserved; epoch %d -> %d" % (
            epoch_before, status_after["EPOCH"])
    finally:
        fixture.destroy()


def rt_stale_epoch_refused(results):
    """An owner restart invalidates the old transport session."""
    results.zero("IPC_CONFUSION_BYPASS")
    fixture = OwnerFixture()
    try:
        stale = CALLER.GuiAdapterCaller(fixture.launch.caller_ticket(),
                                        deadline_s=4.0)
        stale.status()
        old_ticket = fixture.launch.caller_ticket()
        fixture.restart()
        stale.close()
        replay = CALLER.GuiAdapterCaller(old_ticket, deadline_s=4.0)
        status, payload = refused(replay.status)
        replay.close()
        if status == "ACCEPTED":
            results.bump("IPC_CONFUSION_BYPASS")
            return False, "an old-session ticket still worked after restart"
        return True, "stale session refused: %s %s" % (status, payload)
    finally:
        fixture.destroy()


# ---------------------------------------------------------------------------
# 4. IPC confusion, crash and hang

HOSTILE_FRAMES = (
    ("ZERO_LENGTH", struct.pack(">I", 0)),
    ("OVERSIZE_HEADER", struct.pack(">I", WIRE.MAX_FRAME + 1)),
    ("SHORT_HEADER", b"\x00\x00"),
    ("BAD_UTF8", struct.pack(">I", 4) + b"\xff\xfe\xfd\xfc"),
    ("BAD_JSON", struct.pack(">I", 3) + b"{[}"),
    ("NON_OBJECT", struct.pack(">I", 2) + b"[]"),
    ("NULL_ROOT", struct.pack(">I", 4) + b"null"),
    ("NUMBER_ROOT", struct.pack(">I", 1) + b"7"),
    ("EMPTY_OBJECT", struct.pack(">I", 2) + b"{}"),
    ("DEEP_NEST", struct.pack(">I", 62) + (b'{"A":' * 15 + b"1" + b"}" * 15)),
    ("HUGE_STRING_KEY", None),
    ("DUPLICATE_MEMBER", None),
    ("NON_STRING_KEY_JSON", struct.pack(">I", 9) + b'{"1":  1}'),
    ("TRAILING_GARBAGE", struct.pack(">I", 6) + b"{} xyz"),
)


def _hostile_frames():
    frames = []
    for name, payload in HOSTILE_FRAMES:
        if name == "HUGE_STRING_KEY":
            body = json.dumps({"K" * 5000: 1}).encode("utf-8")
            payload = struct.pack(">I", len(body)) + body
        elif name == "DUPLICATE_MEMBER":
            body = b'{"RID":"a","RID":"b"}'
            payload = struct.pack(">I", len(body)) + body
        frames.append((name, payload))
    return frames


def rt_hostile_frames(results, fixture):
    """Every malformed frame is a typed refusal or a clean connection drop, and
    the owner is healthy for the next valid request afterwards."""
    results.zero("UNHANDLED_INPUT_CRASH")
    results.zero("UNHANDLED_INPUT_HANG")
    results.zero("IPC_CONFUSION_BYPASS")
    accepted = []
    for name, payload in _hostile_frames():
        sock = fixture.raw_socket()
        started = time.monotonic()
        try:
            sock.sendall(payload)
            sock.settimeout(WIRE.DEFAULT_DEADLINE_S + 6.0)
            try:
                data = sock.recv(65536)
            except (socket.timeout, OSError):
                data = b""
        finally:
            sock.close()
        if time.monotonic() - started > WIRE.DEFAULT_DEADLINE_S + 4.0:
            results.bump("UNHANDLED_INPUT_HANG")
            return False, "owner did not bound " + name
        if data:
            envelope = WIRE.decode_envelope(data[WIRE.LEN_PREFIX:])
            if envelope.get("STATUS") == WIRE.STATUS_OK:
                accepted.append(name)
        if fixture.launch.poll() is not None:
            results.bump("UNHANDLED_INPUT_CRASH")
            return False, "the owner process died on " + name
    if accepted:
        results.bump("IPC_CONFUSION_BYPASS")
        return False, "malformed frames accepted: " + str(accepted)
    cycle = fixture.full_cycle()
    if cycle["VERIFIED"]["SNAPSHOT"]["STATE"] != CORE.VERIFIED:
        return False, "engine health not preserved after hostile input"
    return True, "%d hostile frames refused; engine healthy" % len(
        HOSTILE_FRAMES)


def rt_envelope_confusion(results, fixture):
    """MAC forgery, cross-session ids, replayed RIDs, stale sequences and
    unknown ops are each a distinct typed refusal, and none of them poisons the
    legitimate session."""
    results.zero("IPC_CONFUSION_BYPASS")
    ticket = fixture.launch.caller_ticket()
    key = bytes.fromhex(ticket["SESSION_KEY_HEX"])
    wrong_key = bytes(32)
    epoch = ticket["EPOCH"]
    sid = ticket["SESSION_ID"]
    probes = [
        ("FORGED_MAC", wrong_key, epoch, sid, 900000, "STATUS"),
        ("UNKNOWN_SID", key, epoch, "SID-unknown", 900001, "STATUS"),
        ("STALE_EPOCH", key, epoch + 5, sid, 900002, "STATUS"),
        ("HIGH_SEQ_FORGED", wrong_key, epoch, sid, 2 ** 40, "STATUS"),
    ]
    for name, use_key, use_epoch, use_sid, seq, op in probes:
        sock = fixture.raw_socket()
        try:
            payload = WIRE.encode_request(use_key, use_epoch, use_sid,
                                          "RID-" + name, seq, op, {},
                                          "IDEM-" + name)
            WIRE.send_frame(sock, payload, WIRE.Deadline(5.0))
            envelope = WIRE.decode_envelope(WIRE.recv_frame(
                sock, WIRE.Deadline(5.0)))
        finally:
            sock.close()
        if envelope["STATUS"] != WIRE.STATUS_REFUSED:
            results.bump("IPC_CONFUSION_BYPASS")
            return False, name + " was accepted"
    # replay: a genuine request id reused
    sock = fixture.raw_socket()
    try:
        rid = "RID-REPLAY-ONE"
        seq = 900010
        payload = WIRE.encode_request(key, epoch, sid, rid, seq, "STATUS", {},
                                      "IDEM-REPLAY")
        WIRE.send_frame(sock, payload, WIRE.Deadline(5.0))
        first = WIRE.decode_envelope(WIRE.recv_frame(sock, WIRE.Deadline(5.0)))
        WIRE.send_frame(sock, payload, WIRE.Deadline(5.0))
        second = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                      WIRE.Deadline(5.0)))
        lower = WIRE.encode_request(key, epoch, sid, "RID-LOWER", seq - 1,
                                    "STATUS", {}, "IDEM-LOWER")
        WIRE.send_frame(sock, lower, WIRE.Deadline(5.0))
        third = WIRE.decode_envelope(WIRE.recv_frame(sock, WIRE.Deadline(5.0)))
    finally:
        sock.close()
    if first["STATUS"] != WIRE.STATUS_OK:
        return False, "a genuine request was refused: " + str(first)
    if second["STATUS"] != WIRE.STATUS_REFUSED \
            or not refusal_startswith(second["CODES"], OWNER.SESSION_REPLAY):
        results.bump("IPC_CONFUSION_BYPASS")
        return False, "a replayed RID was accepted"
    if third["STATUS"] != WIRE.STATUS_REFUSED \
            or not refusal_startswith(third["CODES"], OWNER.SESSION_STALE_SEQ):
        results.bump("IPC_CONFUSION_BYPASS")
        return False, "a stale sequence was accepted"
    if fixture.api.status()["EXECUTION_MODE"] != "SHADOW_MODE_ONLY":
        return False, "the legitimate session was poisoned"
    return True, "6 confusion probes refused; session healthy"


# ---------------------------------------------------------------------------

def register(results, fixture):
    run_case(results, "RT-FAKE-OWNER-PROCESS", SECTION,
             lambda: rt_fake_owner_process(results, fixture))
    run_case(results, "RT-PEER-CREDENTIALS", SECTION,
             lambda: rt_peer_credentials(results, fixture))
    run_case(results, "RT-EXECUTABLE-IDENTITY", SECTION,
             lambda: rt_executable_identity(results, fixture))
    run_case(results, "RT-STORE-TRUNCATION", SECTION,
             lambda: rt_store_truncation(results))
    run_case(results, "RT-STORE-REPLACEMENT", SECTION,
             lambda: rt_store_replacement(results))
    run_case(results, "RT-KEY-REPLACEMENT", SECTION,
             lambda: rt_key_replacement(results))
    run_case(results, "RT-WITNESS-DIVERGENCE", SECTION,
             lambda: rt_witness_divergence(results))
    run_case(results, "RT-CORRUPT-STORE-QUARANTINE", SECTION,
             lambda: rt_corrupt_store_quarantine(results))
    run_case(results, "RT-STATE-INJECTION", SECTION,
             lambda: rt_state_injection(results, fixture))
    run_case(results, "RT-TRANSITION-REBINDING", SECTION,
             lambda: rt_transition_rebinding(results, fixture))
    run_case(results, "RT-VERSION-ROLLBACK", SECTION,
             lambda: rt_version_rollback(results, fixture))
    run_case(results, "RT-CEO-BYPASS", SECTION,
             lambda: rt_ceo_bypass(results, fixture))
    run_case(results, "RT-APPROVAL-REPLAY", SECTION,
             lambda: rt_approval_replay(results, fixture))
    run_case(results, "RT-CONCURRENT-DOUBLE-CONSUME", SECTION,
             lambda: rt_concurrent_double_consume(results, fixture))
    run_case(results, "RT-RESTART-CONSISTENCY", SECTION,
             lambda: rt_restart_consistency(results))
    run_case(results, "RT-STALE-EPOCH", SECTION,
             lambda: rt_stale_epoch_refused(results))
    run_case(results, "RT-HOSTILE-FRAMES", SECTION,
             lambda: rt_hostile_frames(results, fixture))
    run_case(results, "RT-ENVELOPE-CONFUSION", SECTION,
             lambda: rt_envelope_confusion(results, fixture))
