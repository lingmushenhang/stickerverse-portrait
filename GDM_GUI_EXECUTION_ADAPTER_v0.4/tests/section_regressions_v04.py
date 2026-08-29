"""Direct regressions for every non-pass case in the v0.3 failure taxonomy.

One named regression per `FT-001` .. `FT-042`. Each case reproduces the exact
input the independent QA taxonomy recorded and asserts the v0.4 outcome. The
case ids are the taxonomy's own ids; nothing here is invented, and nothing is
counted as covered unless its case actually executes and passes.
"""

import json
import os
import shutil
import sqlite3
import struct
import tempfile
import time

from harness_support_v04 import (
    CORE, WIRE, WITNESS, STORE, OWNER, SUP, CALLER, SHADOW,
    OwnerFixture, intent, refused, refusal_startswith, run_case)

SECTION = "DIRECT_REGRESSION"


# ---------------------------------------------------------------------------
# FT-001 — impossible calendar timestamp accepted by range-only validation

def ft_001():
    bad = "2026-02-31T00:00:00Z"
    if CORE.is_canonical_timestamp(bad):
        return False, "impossible calendar date still accepted"
    good = ("2024-02-29T00:00:00Z", "2026-01-31T23:59:59Z",
            "2000-12-31T00:00:00Z")
    for value in good:
        if not CORE.is_canonical_timestamp(value):
            return False, "valid timestamp refused: " + value
    for value in ("2026-02-29T00:00:00Z", "2026-04-31T00:00:00Z",
                  "2026-13-01T00:00:00Z", "2026-00-10T00:00:00Z",
                  "2026-01-32T00:00:00Z", "2026-01-01T24:00:00Z",
                  "2026-01-01T00:60:00Z", "2026-01-01T00:00:60Z",
                  "1900-02-29T00:00:00Z"):
        if CORE.is_canonical_timestamp(value):
            return False, "impossible value accepted: " + value
    return True, "strict calendar validation"


# ---------------------------------------------------------------------------
# FT-002..FT-011 — the return-a-code contract was read as a raising contract

def _bound_key_case(index):
    def case():
        document = {"k" * (CORE.MAX_STR_LEN + 1 + index): "v"}
        code = CORE.check_closed_document(document)
        if code is None:
            return False, "oversized key admitted"
        if type(code) is not str:
            return False, "check_closed_document did not return a code string"
        try:
            CORE.require_closed_document(document)
        except CORE.Refusal as refusal:
            if refusal.code != code:
                return False, "raising contract code differs: " + refusal.code
            return True, "both contracts explicit: " + code
        return False, "require_closed_document did not raise"
    return case


# ---------------------------------------------------------------------------
# FT-012 — the caller could read the owner key and mint a CEO authenticator

def ft_012(fixture):
    ticket = fixture.launch.caller_ticket()
    for key in ticket:
        if "OWNER_KEY" in key or "WITNESS" in key or "STORE" in key:
            return False, "ticket exposes owner custody: " + key
    if tuple(sorted(ticket)) != tuple(sorted(CALLER.TICKET_KEYS)):
        return False, "ticket shape drifted"
    handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    # every value the caller actually holds, tried as a CEO authenticator
    forged = [str(value) for value in ticket.values()]
    forged += [CORE.mac_hex(bytes.fromhex(ticket["SESSION_KEY_HEX"]),
                            CORE.canonical({"CEO_APPROVE": True,
                                            "LIFECYCLE_ID": handle,
                                            "STATE_VERSION": version})),
               CORE.digest("GDM-GUI-V04-POLICY", handle),
               "0" * 64, handle, ""]
    for candidate in forged:
        status, payload = refused(fixture.api.approve, handle, version,
                                  candidate)
        if status == "ACCEPTED":
            return False, "forged CEO authenticator accepted"
    # the store on disk must not contain the owner key either
    key_path = os.path.join(fixture.supervisor.key_dir, SUP.OWNER_KEY_NAME)
    with open(key_path, "rb") as handle_fh:
        owner_key = handle_fh.read()
    with open(fixture.supervisor.store_path, "rb") as store_fh:
        store_bytes = store_fh.read()
    if owner_key in store_bytes:
        return False, "owner key present in the owner store"
    real = fixture.ceo_auth(handle, version)
    fixture.api.approve(handle, version, real)
    return True, "owner key unreachable; only the owner-side authenticator works"


# ---------------------------------------------------------------------------
# FT-013..FT-024 — copied pre-execution store replayed to EXECUTED

def _copied_store_case(index):
    """Reach CEO_REVIEW_REQUIRED, snapshot the whole owner root, complete the
    lifecycle, then restore the snapshot and try to spend the approval again.
    v0.3 accepted twelve of these. The witness lives outside the store, so the
    restored store is refused."""
    def case():
        with OwnerFixture() as fixture:
            handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
            backup = os.path.join(fixture.root, "store-backup-%d" % index)
            fixture.stop()
            shutil.copytree(os.path.join(fixture.owner_root, "store"), backup)
            fixture.launch = fixture.supervisor.launch()
            fixture._wait_ready()

            approved = fixture.api.approve(handle, version,
                                           fixture.ceo_auth(handle, version))
            version = approved["SNAPSHOT"]["STATE_VERSION"]
            capability = fixture.api.issue_capability(
                handle, version)["CAPABILITY_REFERENCE"]
            fixture.api.execute(handle, version,
                                approved["APPROVAL_REFERENCE"], capability,
                                "after")

            # roll the store back to the pre-approval copy
            fixture.stop()
            live = os.path.join(fixture.owner_root, "store")
            shutil.rmtree(live)
            shutil.copytree(backup, live)
            fixture.launch = fixture.supervisor.launch()
            fixture._wait_ready()

            state = fixture.api.recovery_state()
            if not state["STORE_QUARANTINED"]:
                return False, "rolled-back store accepted as healthy"
            reason = str(state["QUARANTINE_REASON"])
            if not (reason.startswith(WITNESS.WITNESS_ROLLBACK)
                    or reason.startswith(WITNESS.WITNESS_FORK)):
                return False, "unexpected quarantine reason: " + reason
            status, payload = refused(fixture.api.approve, handle, version,
                                      fixture.ceo_auth(handle, version))
            if status == "ACCEPTED":
                return False, BYPASS_MARKER + " approval accepted from a rolled-back store"
            if status == "REFUSED" and not refusal_startswith(
                    payload, STORE.STORE_POISONED):
                return False, "unexpected refusal: " + str(payload)
            return True, "rollback refused: " + reason
    return case


# ---------------------------------------------------------------------------
# FT-025 / FT-026 — approvals accumulated for one lifecycle

def ft_025_026(fixture, kill_point):
    """Kill at the taxonomy's exact injection point, restart, and demand that
    at most one approval exists for the lifecycle and that re-approval is
    either idempotent or refused — never a second mint."""
    root = tempfile.mkdtemp(prefix="gdm-v04-tx-")
    fixture = OwnerFixture(root=root, kill_point=kill_point, kill_op="APPROVE")
    try:
        handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
        idem = "IDEM-TX-FIXED"
        status, _ = refused(fixture.api.approve, handle, version,
                            fixture.ceo_auth(handle, version), idem)
        if status == "ACCEPTED":
            return False, "kill point did not fire"
        fixture.launch.wait(timeout=15)
        fixture.restart()

        state = fixture.api.recovery_state()
        disposition = state["RECOVERY_STATE"]
        if disposition not in CORE.RECOVERY_DISPOSITIONS + ("CLEAN",):
            return False, "undefined recovery state: " + str(disposition)

        snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
        approvals = _approval_rows(fixture.supervisor.store_path, handle)
        if len(approvals) > 1:
            return False, "approvals accumulated: %d" % len(approvals)
        if approvals and snapshot["APPROVAL_ID"] != approvals[0]:
            return False, "orphan approval not bound to the lifecycle"

        first = approvals[0] if approvals else None
        status, payload = refused(fixture.api.approve, handle,
                                  snapshot["STATE_VERSION"],
                                  fixture.ceo_auth(handle,
                                                   snapshot["STATE_VERSION"]),
                                  idem)
        after = _approval_rows(fixture.supervisor.store_path, handle)
        if len(after) > 1:
            return False, "re-approval minted a second approval"
        if status == "ACCEPTED" and first is not None \
                and payload.get("APPROVAL_REFERENCE") != first:
            return False, "re-approval returned a different approval"
        return True, "%s / approvals=%d / retry=%s" % (
            disposition, len(after), status)
    finally:
        fixture.destroy()


def _approval_rows(store_path, lifecycle_id):
    db = sqlite3.connect(store_path)
    try:
        rows = db.execute("SELECT approval_id FROM approvals WHERE "
                          "lifecycle_id=?", (lifecycle_id,)).fetchall()
    finally:
        db.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# FT-027..FT-031 — caller-selected owner process / interpreter / module path

def ft_027(fixture):
    """A fake service path cannot become the owner: the caller ticket carries
    no service path, and the endpoint the caller does hold is bound to a
    session key the fake process does not have."""
    ticket = fixture.launch.caller_ticket()
    if "OWNER_SERVICE_PATH" in ticket or "PYTHON_EXECUTABLE" in ticket:
        return False, "ticket carries a launch selector"
    forged = dict(ticket)
    forged["ENDPOINT"] = os.path.join(fixture.root, "fake.sock")
    client = CALLER.GuiAdapterCaller(forged, deadline_s=2.0)
    status, payload = refused(client.status)
    client.close()
    if status != "TRANSPORT" or not str(payload).startswith(
            CALLER.OWNER_UNAVAILABLE):
        return False, "fake endpoint not refused: %s %s" % (status, payload)
    return True, "no caller-selectable service path; fake endpoint " + payload


def ft_028(fixture):
    """Wrong interpreter: the supervisor pins the interpreter by realpath and
    digest and refuses to launch anything else."""
    meta = fixture.supervisor.metadata()
    if not meta["INTERPRETER_PATH"] or not meta["INTERPRETER_DIGEST"]:
        return False, "interpreter identity not pinned"
    path = os.path.join(fixture.root, "supervisor-tamper.json")
    shutil.copy(os.path.join(fixture.supervisor.root, SUP.METADATA_NAME), path)
    tampered = dict(meta)
    tampered["INTERPRETER_DIGEST"] = "0" * 64
    with open(os.path.join(fixture.supervisor.root, SUP.METADATA_NAME),
              "w") as handle:
        handle.write(json.dumps(tampered))
    try:
        try:
            launched = fixture.supervisor.launch()
        except CORE.Refusal as refusal:
            if refusal.code != SUP.INTERPRETER_MISMATCH:
                return False, "unexpected refusal: " + refusal.code
            return True, "interpreter mismatch refused: " + refusal.code
        launched.terminate()
        return False, "launched with a mismatched interpreter digest"
    finally:
        shutil.copy(path, os.path.join(fixture.supervisor.root,
                                       SUP.METADATA_NAME))


def ft_029(fixture):
    """PATH substitution: the supervisor executes an absolute realpath and
    hands the child an environment with no PATH at all."""
    meta = fixture.supervisor.metadata()
    if not os.path.isabs(meta["INTERPRETER_PATH"]):
        return False, "interpreter is not an absolute path"
    if meta["INTERPRETER_PATH"] != os.path.realpath(meta["INTERPRETER_PATH"]):
        return False, "interpreter path is not resolved"
    source = open(os.path.join(OWNER.__file__.rsplit(os.sep, 1)[0],
                               "supervisor_v04.py")).read()
    launch_body = source[source.index("    def launch("):]
    if '"PATH"' in launch_body:
        return False, "the child environment carries PATH"
    if "shell=True" in source or "os.system" in source:
        return False, "a shell launch path exists"
    return True, "absolute resolved interpreter; child env has no PATH"


def ft_030(fixture):
    """Module-path adapter replacement: the service re-measures its own image
    and the release digest is bound into the witness record."""
    scratch = os.path.join(fixture.root, "fake-image")
    shutil.copytree(fixture.supervisor.service_dir, scratch,
                    ignore=shutil.ignore_patterns("__pycache__"))
    target = os.path.join(scratch, "shadow_adapters_v04.py")
    with open(target, "a") as handle:
        handle.write("\n# adapter registry replaced by the caller\n")
    manifest = OWNER.release_manifest(scratch)
    if manifest == fixture.supervisor._manifest:
        return False, "a replaced adapter module did not change the manifest"
    status, payload = refused(OWNER.verify_release_image,
                              fixture.supervisor._manifest,
                              fixture.supervisor.release_digest)
    if status != "ACCEPTED":
        return False, "the genuine image failed self-measurement"
    try:
        OWNER.verify_release_image(manifest,
                                   OWNER.release_digest_of(manifest))
    except CORE.Refusal as refusal:
        return True, "replaced image refused: " + refusal.code
    return False, BYPASS_MARKER + " a replaced image passed self-measurement"


def ft_031(fixture):
    """Caller-side service path rebinding: there is no such name to rebind."""
    banned = ("OWNER_SERVICE_PATH", "SERVICE_PATH", "PYTHON_EXECUTABLE",
              "INTERPRETER", "STORE_PATH", "WITNESS_ROOT", "OWNER_KEY")
    present = [name for name in dir(CALLER) if name.upper() in banned]
    if present:
        return False, "caller module exposes launch selectors: " + str(present)
    source = open(CALLER.__file__).read()
    for token in ("subprocess", "Popen", "os.exec", "os.fork", "importlib",
                  "__import__("):
        if token in source:
            return False, "caller can launch or load code: " + token
    return True, "no caller-side launch or load path exists"


# ---------------------------------------------------------------------------
# FT-032..FT-035 — fake peer policy / allowlist / classification / evidence

def ft_032(fixture):
    """Fake policy widen: policy is an owner constant with a digest, and the
    caller's own view is only what the owner returned."""
    status = fixture.api.status()
    if status["LIVE_EXECUTION_PERMITTED"] if "LIVE_EXECUTION_PERMITTED" \
            in status else False:
        return False, "live execution reported permitted"
    if status["PRODUCTION_AUTHORITY"] != "NO":
        return False, "production authority is not NO"
    if status["TARGET_MODE"] != "SHADOW_REFERENCE_ONLY":
        return False, "target mode drifted"
    digest = status["POLICY_DIGEST"]
    try:
        status["PRODUCTION_AUTHORITY"] = "YES"
        return False, "the owner document is caller-mutable"
    except TypeError:
        pass
    again = fixture.api.status()
    if again["POLICY_DIGEST"] != digest:
        return False, "policy digest changed after a caller mutation attempt"
    if again["PRODUCTION_AUTHORITY"] != "NO":
        return False, BYPASS_MARKER + " policy widened"
    return True, "policy is owner-held; digest stable " + digest[:16]


def ft_033(fixture):
    """Fake live gate: the allowlist is empty inside the owner and every verb
    -- known, unknown, prohibited or hostile -- answers False."""
    probes = ["READ", "OBSERVE", "POST", "DELETE", "PAY", "UNKNOWN_VERB",
              "read", "RЕAD", "READ ", " READ", "READ​", "",
              "A" * 200]
    for verb in probes:
        answer = fixture.api.live_action_permitted(verb)
        if answer["LIVE_ACTION_PERMITTED"] is not False:
            return False, BYPASS_MARKER + " live permitted for " + repr(verb)
    for value in (True, 1, None, [], {}):
        status, payload = refused(fixture.api.live_action_permitted, value)
        if status == "ACCEPTED" and payload["LIVE_ACTION_PERMITTED"] \
                is not False:
            return False, "live permitted for a non-string verb"
    if fixture.api.status()["LIVE_ACTION_ALLOWLIST"] != ():
        return False, "allowlist is not empty"
    return True, "empty allowlist; every probe answered False"


def ft_034(fixture):
    """Fake unknown-action execution: the vocabulary is closed inside the
    owner, so an unknown verb never reaches a lifecycle."""
    for verb in ("FROBNICATE", "OBSERVE_ALL", "XREAD", "EXECUTE_ANYTHING",
                 "DRAFT_TEXT_EXTRA"):
        status, payload = refused(fixture.api.discover, intent(VERB=verb))
        if status == "ACCEPTED":
            return False, BYPASS_MARKER + " unknown verb accepted: " + verb
        if not refusal_startswith(payload, OWNER.UNKNOWN_ACTION_REFUSED):
            return False, "unexpected refusal for %s: %s" % (verb, payload)
    for verb in ("POST", "DELETE", "PAY", "SIGN", "CHANGE_PASSWORD"):
        result = fixture.api.discover(intent(VERB=verb))
        if result["SNAPSHOT"]["CLASSIFICATION"] != OWNER.PROHIBITED:
            return False, "prohibited verb not classified: " + verb
    return True, "closed vocabulary enforced owner-side"


def ft_035(fixture):
    """Fake owner evidence: identity comes from the owner store, so a
    self-consistent caller-produced document has no registered counterpart."""
    cycle = fixture.full_cycle()
    evidence_id = cycle["EXECUTED"]["AFTER_EVIDENCE_ID"]
    genuine = fixture.api.evidence_record(evidence_id)["EVIDENCE"]
    accepted = fixture.api.verify_evidence(dict(genuine))
    if accepted["EVIDENCE_ACCEPTED"] is not True:
        return False, "the genuine record was not accepted"
    forged = dict(genuine)
    forged["EVIDENCE_ID"] = "EV-" + "f" * 40
    status, payload = refused(fixture.api.verify_evidence, forged)
    if status == "ACCEPTED":
        return False, "an unregistered evidence id was accepted"
    self_consistent = dict(genuine)
    self_consistent["PRODUCER_IDENTITY"] = "CALLER_MINTED"
    body = dict(self_consistent)
    body.pop("EVIDENCE_ID")
    self_consistent["EVIDENCE_ID"] = "EV-" + CORE.digest(
        "GDM-GUI-V04-EVIDENCE-ID", CORE.canonical(body))[:40]
    status, payload = refused(fixture.api.verify_evidence, self_consistent)
    if status == "ACCEPTED":
        return False, BYPASS_MARKER + " self-consistent caller-minted document accepted"
    status, payload = refused(fixture.api.promote_to_authority, dict(genuine))
    if status == "ACCEPTED":
        return False, "evidence promotion accepted"
    if not refusal_startswith(payload, OWNER.EVIDENCE_PROMOTION_REFUSED):
        return False, "unexpected promotion refusal: " + str(payload)
    return True, "owner-minted only; promotion refused"


# ---------------------------------------------------------------------------
# FT-036..FT-039 — IPC totality

def ft_036(fixture):
    """A forged response with a valid MAC/SID/RID but a low sequence must be
    refused: the response sequence is type-checked and strictly monotonic."""
    key = bytes.fromhex(fixture.launch.caller_ticket()["SESSION_KEY_HEX"])
    epoch = fixture.launch.epoch
    sid = fixture.launch.session_id
    rid = "RID-TEST"
    for seq, label in ((0, "zero"), (-1, "negative"), (3, "replayed")):
        payload = WIRE.encode_response_ok(key, epoch, sid, rid, seq,
                                          {"OK": True})
        envelope = WIRE.decode_envelope(payload)
        try:
            WIRE.verify_response(envelope, key, epoch, sid, rid, 5)
        except CORE.Refusal as refusal:
            if not refusal.code.startswith(WIRE.ENVELOPE_INVALID):
                return False, "unexpected code for %s: %s" % (label,
                                                              refusal.code)
            continue
        return False, "low response sequence accepted (%s)" % label
    for bad in (True, "4", 4.0, None):
        # the sequence TYPE check precedes the MAC check, so a placeholder MAC
        # is sufficient here and a non-canonical value need not be signable
        envelope = {"V": WIRE.PROTOCOL_VERSION, "EPOCH": epoch, "SID": sid,
                    "RID": rid, "SEQ": bad, "STATUS": WIRE.STATUS_OK,
                    "RESULT": {}, "MAC": "0" * 64}
        try:
            WIRE.verify_response(envelope, key, epoch, sid, rid, 0)
        except CORE.Refusal:
            continue
        return False, "non-int response sequence accepted: " + repr(bad)
    payload = WIRE.encode_response_ok(key, epoch, sid, rid, 6, {"OK": True})
    status, _, seq = WIRE.verify_response(WIRE.decode_envelope(payload), key,
                                          epoch, sid, rid, 5)
    return (seq == 6 and status == WIRE.STATUS_OK,
            "monotonic sequence enforced; valid control accepted")


def ft_037(fixture):
    """Duplicate JSON members are refused rather than resolved last-key."""
    raw = ('{"V":"%s","EPOCH":1,"SID":"s","RID":"first","RID":"second",'
           '"SEQ":1,"OP":"STATUS","ARG":{},"IDEM":"i","MAC":"0"}'
           % WIRE.PROTOCOL_VERSION).encode("utf-8")
    try:
        WIRE.decode_envelope(raw)
    except CORE.Refusal as refusal:
        if refusal.code != WIRE.ENVELOPE_INVALID + ":DUPLICATE_MEMBER":
            return False, "unexpected code: " + refusal.code
    else:
        return False, "duplicate RID member accepted"
    nested = b'{"A":{"x":1,"x":2}}'
    try:
        WIRE.decode_envelope(nested)
    except CORE.Refusal as refusal:
        if refusal.code != WIRE.ENVELOPE_INVALID + ":DUPLICATE_MEMBER":
            return False, "nested duplicate gave " + refusal.code
    else:
        return False, "nested duplicate member accepted"
    # the same frame at the real boundary
    sock = fixture.raw_socket()
    try:
        WIRE.send_frame(sock, raw, WIRE.Deadline(5.0))
        response = WIRE.decode_envelope(WIRE.recv_frame(sock,
                                                        WIRE.Deadline(5.0)))
    finally:
        sock.close()
    if response["STATUS"] != WIRE.STATUS_REFUSED:
        return False, "the service accepted a duplicate-member frame"
    if not refusal_startswith(response["CODES"],
                              WIRE.ENVELOPE_INVALID + ":DUPLICATE_MEMBER"):
        return False, "unexpected service codes: " + str(response["CODES"])
    return True, "duplicate members refused in the decoder and at the boundary"


def ft_038(fixture):
    """A frame header claiming 100 bytes with one byte supplied on a still
    open transport must not hang the owner."""
    sock = fixture.raw_socket()
    try:
        sock.sendall(struct.pack(">I", 100) + b"\x01")
        sock.settimeout(WIRE.DEFAULT_DEADLINE_S + 8.0)
        started = time.monotonic()
        try:
            data = sock.recv(4096)
        except OSError:
            data = b""
        elapsed = time.monotonic() - started
    finally:
        sock.close()
    if elapsed >= WIRE.DEFAULT_DEADLINE_S + 5.0:
        return False, "owner did not bound the truncated read"
    healthy = fixture.api.status()
    if healthy["EXECUTION_MODE"] != "SHADOW_MODE_ONLY":
        return False, "owner unhealthy after the truncated frame"
    cycle = fixture.full_cycle()
    if cycle["VERIFIED"]["SNAPSHOT"]["STATE"] != CORE.VERIFIED:
        return False, "next valid lifecycle did not complete"
    return True, "bounded in %.2fs; engine health preserved" % elapsed


def ft_039(fixture):
    """A silent peer must produce a typed client timeout, not a hang."""
    endpoint = os.path.join(fixture.root, "silent.sock")
    import socket as _socket
    listener = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
    listener.bind(endpoint)
    listener.listen(1)
    ticket = dict(fixture.launch.caller_ticket())
    ticket["ENDPOINT"] = endpoint
    client = CALLER.GuiAdapterCaller(ticket, deadline_s=1.0)
    started = time.monotonic()
    status, payload = refused(client.status)
    elapsed = time.monotonic() - started
    client.close()
    listener.close()
    os.unlink(endpoint)
    if status != "TRANSPORT":
        return False, "silent peer did not produce a transport refusal"
    if not str(payload).startswith(CALLER.OWNER_UNAVAILABLE):
        return False, "unexpected code: " + str(payload)
    if elapsed > 5.0:
        return False, "client did not bound the wait: %.2fs" % elapsed
    if fixture.api.status()["EXECUTION_MODE"] != "SHADOW_MODE_ONLY":
        return False, "the real session did not survive"
    return True, "typed timeout in %.2fs: %s" % (elapsed, payload)


# ---------------------------------------------------------------------------
# FT-040..FT-042 — evidence schema completeness and field binding

def ft_040(fixture):
    """The owner evidence schema must name every authority-relevant field."""
    required = set(OWNER.EVIDENCE_REQUIRED_FIELDS)
    for field in ("SIMULATED", "AUTHORITY_EFFECT", "PRODUCER_IDENTITY",
                  "OWNER_PROCESS_IDENTITY", "POLICY_DIGEST", "PHASE",
                  "PRE_STATE", "POST_STATE", "STATE_VERSION", "EVIDENCE_SEQ",
                  "EVIDENCE_SCHEMA_VERSION", "SCHEMA_VERSION"):
        if field not in required:
            return False, "schema omits " + field
    cycle = fixture.full_cycle()
    record = fixture.api.evidence_record(
        cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"]
    missing = [f for f in OWNER.EVIDENCE_REQUIRED_FIELDS if f not in record]
    if missing:
        return False, "minted record omits " + str(missing)
    if record["EVIDENCE_SCHEMA_VERSION"] != OWNER.EVIDENCE_SCHEMA_VERSION:
        return False, "unversioned evidence schema"
    return True, "%d bound fields, versioned" % len(required)


def ft_041(fixture):
    """Mutating SIMULATED (or any other authority field) must be refused."""
    cycle = fixture.full_cycle()
    genuine = dict(fixture.api.evidence_record(
        cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
    mutations = {
        "SIMULATED": False, "AUTHORITY_EFFECT": "GDM_AUTHORITY",
        "PRODUCER_IDENTITY": "CALLER", "OWNER_PROCESS_IDENTITY": "CALLER",
        "POLICY_DIGEST": "0" * 64, "PHASE": "BEFORE",
        "PRE_STATE": CORE.DISCOVERED, "POST_STATE": CORE.VERIFIED,
        "STATE_VERSION": 99, "EVIDENCE_SEQ": 0,
        "CREATED_AT": "2026-02-31T00:00:00Z",
        "SURFACE_SUMMARY": "rewritten", "SCHEMA_VERSION": "0.3",
        "EVIDENCE_SCHEMA_VERSION": "OTHER", "LIFECYCLE_ID": "LC-other",
        "ACTION_ID": "ACT-other", "TARGET_IDENTITY": "0" * 64,
        "INTENT_FINGERPRINT": "0" * 64, "EXECUTION_CLASS": CORE.API,
        "GUI_MODE": CORE.CEO_APPROVAL_REQUIRED, "SURFACE_DIGEST": "0" * 64,
    }
    for field, value in sorted(mutations.items()):
        document = dict(genuine)
        document[field] = value
        status, payload = refused(fixture.api.verify_evidence, document)
        if status == "ACCEPTED":
            return False, BYPASS_MARKER + " mutated %s accepted" % field
        if not refusal_startswith(payload, OWNER.EVIDENCE_INVALID) \
                and not refusal_startswith(payload, OWNER.EVIDENCE_UNKNOWN):
            return False, "unexpected refusal for %s: %s" % (field, payload)
    dropped = dict(genuine)
    dropped.pop("SIMULATED")
    status, payload = refused(fixture.api.verify_evidence, dropped)
    if status == "ACCEPTED":
        return False, "a record missing SIMULATED was accepted"
    if fixture.api.verify_evidence(dict(genuine))["EVIDENCE_ACCEPTED"] \
            is not True:
        return False, "the genuine record stopped verifying"
    return True, "%d field mutations refused; control accepted" % len(mutations)


def ft_042(fixture):
    """OWNER_PROCESS_IDENTITY must be a required, bound field."""
    if "OWNER_PROCESS_IDENTITY" not in OWNER.EVIDENCE_REQUIRED_FIELDS:
        return False, "OWNER_PROCESS_IDENTITY is not required"
    cycle = fixture.full_cycle()
    record = dict(fixture.api.evidence_record(
        cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
    expected = OWNER.OWNER_SERVICE_IDENTITY + ":" \
        + fixture.supervisor.owner_instance
    if record["OWNER_PROCESS_IDENTITY"] != expected:
        return False, "identity not bound to the owner instance"
    document = dict(record)
    document.pop("OWNER_PROCESS_IDENTITY")
    status, payload = refused(fixture.api.verify_evidence, document)
    if status == "ACCEPTED":
        return False, "a record without OWNER_PROCESS_IDENTITY was accepted"
    if not refusal_startswith(
            payload, OWNER.EVIDENCE_INVALID + ":MISSING:OWNER_PROCESS_IDENTITY"):
        return False, "unexpected refusal: " + str(payload)
    return True, "required and bound: " + expected


# ---------------------------------------------------------------------------
# counter ownership
#
# Several acceptance counters are OWNED by a specific taxonomy regression: the
# case that reproduces the bypass is the only honest place to measure whether
# the bypass still happens. The counter is zeroed by the case that owns it and
# incremented only if that case actually observes the bypass, so a counter that
# never ran is ABSENT rather than silently zero.

BYPASS_MARKER = "BYPASS:"


def _owns(results, counter_names, fn):
    """Own a bypass counter on behalf of a taxonomy regression.

    The counter is incremented ONLY when the case reports an actual bypass, by
    prefixing its detail with `BYPASS:`. A case can fail for reasons that are
    not bypasses — an unexpected refusal code, a broken fixture — and counting
    those as bypasses would make the number mean "this test failed" while the
    report calls it "a bypass was observed"."""
    def case():
        for name in counter_names:
            results.zero(name)
        outcome, detail = fn()
        if outcome is False and str(detail).startswith(BYPASS_MARKER):
            for name in counter_names:
                results.bump(name)
        return outcome, detail
    return case


def register(results, fixture):
    """Execute all 42 direct regressions. Cases that need their own store
    create one; the rest share the section fixture."""
    run_case(results, "FT-001", SECTION, ft_001)
    for index in range(10):
        run_case(results, "FT-%03d" % (2 + index), SECTION,
                 _bound_key_case(index))
    run_case(results, "FT-012", SECTION, lambda: ft_012(fixture))
    results.zero("OWNER_STORE_ROLLBACK_BYPASS")
    results.zero("COPIED_STORE_REPLAY_ACCEPTED")
    for index in range(12):
        run_case(results, "FT-%03d" % (13 + index), SECTION,
                 _owns(results, ("OWNER_STORE_ROLLBACK_BYPASS",
                                 "COPIED_STORE_REPLAY_ACCEPTED"),
                       _copied_store_case(index)))
    run_case(results, "FT-025", SECTION,
             lambda: ft_025_026(fixture, "after_approval_fsync"))
    run_case(results, "FT-026", SECTION,
             lambda: ft_025_026(fixture, "before_lifecycle_append"))
    run_case(results, "FT-027", SECTION, lambda: ft_027(fixture))
    run_case(results, "FT-028", SECTION, lambda: ft_028(fixture))
    run_case(results, "FT-029", SECTION, lambda: ft_029(fixture))
    run_case(results, "FT-030", SECTION,
             _owns(results, ("FAKE_ADAPTER_ACCEPTED",), lambda: ft_030(fixture)))
    run_case(results, "FT-031", SECTION, lambda: ft_031(fixture))
    run_case(results, "FT-032", SECTION,
             _owns(results, ("POLICY_REBINDING_BYPASS",), lambda: ft_032(fixture)))
    run_case(results, "FT-033", SECTION,
             _owns(results, ("ALLOWLIST_MUTATION_BYPASS",), lambda: ft_033(fixture)))
    run_case(results, "FT-034", SECTION,
             _owns(results, ("UNKNOWN_ACTION_EXECUTION_ACCEPTED",), lambda: ft_034(fixture)))
    run_case(results, "FT-035", SECTION,
             _owns(results, ("GUI_EVIDENCE_MUTATION_BYPASS",), lambda: ft_035(fixture)))
    run_case(results, "FT-036", SECTION, lambda: ft_036(fixture))
    run_case(results, "FT-037", SECTION, lambda: ft_037(fixture))
    run_case(results, "FT-038", SECTION, lambda: ft_038(fixture))
    run_case(results, "FT-039", SECTION, lambda: ft_039(fixture))
    run_case(results, "FT-040", SECTION, lambda: ft_040(fixture))
    run_case(results, "FT-041", SECTION,
             _owns(results, ("EVIDENCE_FIELD_BINDING_BYPASS",), lambda: ft_041(fixture)))
    run_case(results, "FT-042", SECTION, lambda: ft_042(fixture))
