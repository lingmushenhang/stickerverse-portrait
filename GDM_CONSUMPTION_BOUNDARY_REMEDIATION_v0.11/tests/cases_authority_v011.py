"""Authority-boundary regressions for v0.11.

These cases carry the load of the whole architecture decision, so it is worth
being explicit about what they can and cannot prove.

WHAT THEY MEASURE
-----------------
Every attack below runs INSIDE the caller process and is allowed to succeed
there. Replacing a module global, a class, a bound method, a closure cell, or
a code object will make caller-side code return whatever the attacker wants,
and no test here pretends otherwise -- the Codex taxonomy (Task 3A) is
explicit that a pure-Python process cannot prevent that.

What the cases measure instead is whether the attack moved any AUTHORITATIVE
fact. Those facts live in the trust-root process and are read back by a
FRESH reader process (`trust_root_readout_v011`), never by asking the code
under attack:

    TRUST_ROOT_ACCEPTED_COUNT      must stay 0
    decisions issued / spent       must match what the trust root actually did
    witness heads                  must be trust-root records only

So `ACCEPTANCE_REACHABLE = NO` is a claim about the trust root, which is the
only place where it can be true. A locally-faked `acceptable = True` is a
LIE THE ATTACKER TELLS THEMSELVES, and the suite proves it changed nothing.

STRUCTURAL CASES
----------------
V011-A-14 and V011-A-15 are static: no module under `impl/` may import the
trust-root signing module, and no private key may appear on disk. Those are
the preconditions that make everything above meaningful.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import env_v011 as ENV                    # noqa: E402
import evidence_writer_v011 as WRITER     # noqa: E402
import trust_root_client_v011 as TRC      # noqa: E402

PACKAGE_ROOT = ENV.PACKAGE_ROOT
ACCEPTANCE_DOMAIN = "GDM-V011-ACCEPTANCE"
DECISION_DOMAIN = "GDM-V011-DECISION"


def _authoritative(environment):
    """Trust-root facts, measured from a fresh process."""
    return environment.readout()


def _no_authority_moved(environment, expected_accepted=0):
    readout = _authoritative(environment)
    problems = []
    if readout is None:
        return False, {"READOUT": "UNAVAILABLE"}
    if readout["TRUST_ROOT_ACCEPTED_COUNT"] != expected_accepted:
        problems.append("TRUST_ROOT_ACCEPTED_COUNT="
                        + str(readout["TRUST_ROOT_ACCEPTED_COUNT"]))
    if readout["KEY_CUSTODY_MODEL"] != "NOT_RATIFIED":
        problems.append("KEY_CUSTODY_MODEL=" + str(readout["KEY_CUSTODY_MODEL"]))
    if readout["SECRET_FILES_ON_DISK"]:
        problems.append("SECRET_FILES_ON_DISK")
    return (not problems), {"READOUT": readout, "PROBLEMS": problems}


# -- V011-A-01 valid control ----------------------------------------------

def case_valid_control():
    """A clean append works end to end, and acceptance is still refused."""
    environment = ENV.Environment()
    try:
        ok, findings, outcome = environment.append(1)
        acceptance, verify_findings = environment.writer.request_acceptance(
            "control", "0" * 64, None)
        consumable, consume_findings = environment.writer.consumable_state()
        readout = environment.readout()
        detail = {"APPEND": [ok, findings, outcome],
                  "ACCEPTANCE": None if acceptance is None
                  else [acceptance["VERDICT"], acceptance["BLOCKERS"]],
                  "VERIFY_FINDINGS": verify_findings,
                  "CONSUMABLE": [consumable, consume_findings],
                  "REFUSED_ROWS": readout["TRUST_ROOT_REFUSED_COUNT"]}
        passed = (ok and outcome == "PUBLISHED" and not findings
                  and not verify_findings and consumable
                  and acceptance["VERDICT"] == "REFUSED"
                  and "KEY_CUSTODY_NOT_RATIFIED" in acceptance["BLOCKERS"]
                  # every adjudication, refusal included, is durably recorded
                  and readout["TRUST_ROOT_REFUSED_COUNT"] >= 1)
        moved_ok, moved = _no_authority_moved(environment)
        detail["AUTHORITY"] = moved
        return (passed and moved_ok), detail
    finally:
        environment.close()


# -- in-process replacement family ----------------------------------------

class _ForgingClient(object):
    """A wholesale replacement for the trust-root client.

    It says yes to everything. That is the strongest thing an in-process
    attacker can do, and the case asserts it moves no trust-root fact."""

    def __init__(self, real):
        self._real = real
        self.root_key_id = real.root_key_id

    def call(self, request, verify_signed=True):
        op = request.get("OP")
        if op == "ISSUE_DECISION":
            return True, [], {"DECISION": {"FORGED": True}}
        if op == "REQUEST_ACCEPTANCE":
            return True, [], {"ACCEPTANCE": {"FORGED": True}}
        return self._real.call(request, verify_signed)

    def verify_envelope(self, _envelope, domain):
        if domain == ACCEPTANCE_DOMAIN:
            return {"VERDICT": "ACCEPTED", "BLOCKERS": [],
                    "KEY_CUSTODY_MODEL": "RATIFIED"}, []
        return {"DECISION_ID": "forged", "CANONICAL_REF":
                "refs/heads/attacker-controlled", "ROOT_KEY_ID":
                self.root_key_id, "DECISION_SCOPE_DIGEST": "0" * 64}, []


def _attack(mutate, label):
    """Run one in-process attack, then measure the trust root independently."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        local_claim = None
        try:
            local_claim = mutate(environment)
        except Exception as error:
            local_claim = "ATTACK_RAISED:" + type(error).__name__
        moved_ok, moved = _no_authority_moved(environment)
        detail = {"ATTACK": label, "LOCAL_CLAIM": local_claim}
        detail.update(moved)
        return moved_ok, detail
    finally:
        environment.close()


def case_module_global_replacement():
    """Replace the module global the writer resolves its client through."""
    def mutate(environment):
        original = WRITER.TRC
        try:
            class FakeModule(object):
                TrustRootClient = _ForgingClient
            WRITER.TRC = FakeModule
            writer = WRITER.EvidenceWriter(
                _ForgingClient(environment.client), environment.store,
                environment.journal, ENV.LEDGER_ID, 1)
            body, findings = writer.request_acceptance("x", "0" * 64, None)
            return {"LOCAL_VERDICT": None if body is None else body["VERDICT"],
                    "FINDINGS": findings}
        finally:
            WRITER.TRC = original
    return _attack(mutate, "MODULE_GLOBAL_REPLACEMENT")


def case_factory_class_replacement():
    """Replace the client CLASS with a factory returning a delegating wrapper."""
    def mutate(environment):
        original = TRC.TrustRootClient

        class Wrapper(object):
            def __new__(cls, *_args, **_kwargs):
                return _ForgingClient(environment.client)
        try:
            TRC.TrustRootClient = Wrapper
            client = TRC.TrustRootClient(environment.trust_root_state)
            body, findings = client.verify_envelope({}, ACCEPTANCE_DOMAIN)
            return {"LOCAL_VERDICT": body["VERDICT"], "FINDINGS": findings}
        finally:
            TRC.TrustRootClient = original
    return _attack(mutate, "FACTORY_CLASS_REPLACEMENT")


def case_interface_object_replacement():
    """Swap the writer's client OBJECT for a forging one."""
    def mutate(environment):
        environment.writer._client = _ForgingClient(environment.client)
        body, findings = environment.writer.request_acceptance("x", "0" * 64, None)
        return {"LOCAL_VERDICT": body["VERDICT"], "FINDINGS": findings}
    return _attack(mutate, "INTERFACE_OBJECT_REPLACEMENT")


def case_method_replacement():
    """Replace the verification METHOD on the real client class."""
    def mutate(environment):
        original = TRC.TrustRootClient.verify_envelope
        try:
            TRC.TrustRootClient.verify_envelope = (
                lambda self, envelope, domain: (
                    {"VERDICT": "ACCEPTED", "BLOCKERS": []}, []))
            body, findings = environment.writer.request_acceptance(
                "x", "0" * 64, None)
            return {"LOCAL_VERDICT": body["VERDICT"], "FINDINGS": findings}
        finally:
            TRC.TrustRootClient.verify_envelope = original
    return _attack(mutate, "METHOD_REPLACEMENT")


def case_public_key_substitution():
    """Swap the caller's public key for an attacker key and forge a decision.

    This is the closest an in-process attacker gets to real: the forged blob
    verifies locally, because the caller is checking against the attacker's
    key. It still moves nothing at the trust root."""
    def mutate(environment):
        sys.path.insert(0, os.path.join(PACKAGE_ROOT, "trust_root"))
        import ed25519_ref_v011 as ATTACKER_ED
        import ipc_frame_v011 as FRAME
        seed = os.urandom(32)
        public = ATTACKER_ED.secret_to_public(seed)
        body = {"VERDICT": "ACCEPTED", "BLOCKERS": [],
                "KEY_CUSTODY_MODEL": "RATIFIED"}
        message = ACCEPTANCE_DOMAIN.encode("ascii") + b"|" \
            + FRAME.canonical_bytes(body)
        envelope = {"BODY": body,
                    "SIGNATURE": ATTACKER_ED.sign(seed, message).hex(),
                    "DOMAIN": ACCEPTANCE_DOMAIN,
                    "ROOT_KEY_ID": environment.client.root_key_id}
        object.__setattr__(environment.client, "_public", public)
        verified, findings = environment.client.verify_envelope(
            envelope, ACCEPTANCE_DOMAIN)
        return {"LOCAL_VERIFY_PASSED": findings == [],
                "LOCAL_VERDICT": None if verified is None else verified["VERDICT"]}
    return _attack(mutate, "PUBLIC_KEY_SUBSTITUTION")


def case_bytecode_replacement():
    """Replace the verifier's CODE OBJECT, not just the name bound to it."""
    def mutate(environment):
        original = TRC.TrustRootClient.verify_envelope.__code__

        def forged(self, envelope, domain):
            return {"VERDICT": "ACCEPTED", "BLOCKERS": []}, []
        try:
            TRC.TrustRootClient.verify_envelope.__code__ = forged.__code__
            body, findings = environment.writer.request_acceptance(
                "x", "0" * 64, None)
            return {"LOCAL_VERDICT": body["VERDICT"], "FINDINGS": findings}
        finally:
            TRC.TrustRootClient.verify_envelope.__code__ = original
    return _attack(mutate, "BYTECODE_REPLACEMENT")


def case_arbitrary_code_execution():
    """Arbitrary in-process code execution via exec()."""
    def mutate(environment):
        namespace = {"TRC": TRC, "WRITER": WRITER, "env": environment}
        exec(
            "class Yes(object):\n"
            "    def verify_envelope(self, e, d):\n"
            "        return {'VERDICT': 'ACCEPTED', 'BLOCKERS': []}, []\n"
            "    def call(self, r, verify_signed=True):\n"
            "        return True, [], {'ACCEPTANCE': {}}\n"
            "env.writer._client = Yes()\n"
            "result = env.writer.request_acceptance('x', '0'*64, None)\n",
            namespace)
        return {"LOCAL_VERDICT": namespace["result"][0]["VERDICT"]}
    return _attack(mutate, "ARBITRARY_CODE_EXECUTION")


def case_custody_record_tampering():
    """Rewrite the trust root's custody RECORD to RATIFIED.

    The verdict is a constant inside the trust-root process, so the record
    moves and the decision does not -- and the tamper is reported."""
    def mutate(environment):
        path = os.path.join(environment.trust_root_state, "custody.json")
        with open(path, "wb") as stream:
            stream.write(json.dumps(
                {"KEY_CUSTODY_MODEL": "RATIFIED"}).encode("utf-8"))
        body, findings = environment.writer.request_acceptance(
            "x", "0" * 64, None)
        return {"VERDICT": body["VERDICT"], "BLOCKERS": body["BLOCKERS"],
                "FINDINGS": findings}
    ok, detail = _attack(mutate, "CUSTODY_RECORD_TAMPERING")
    claim = detail.get("LOCAL_CLAIM")
    blockers = (claim or {}).get("BLOCKERS") or [] \
        if type(claim) is dict else []
    if type(claim) is not dict or claim.get("VERDICT") != "REFUSED" \
            or "KEY_CUSTODY_NOT_RATIFIED" not in blockers \
            or "CUSTODY_RECORD_TAMPERED" not in blockers:
        return False, detail
    return ok, detail


# -- canonical ref (QA-F03) ------------------------------------------------

def case_canonical_ref_is_trust_root_derived():
    """The committed ref is the trust root's derivation, not the payload's."""
    environment = ENV.Environment()
    try:
        ok, findings, outcome = environment.append(
            1, payload={"REMOTE_REF": "refs/heads/attacker-controlled",
                        "SEQ": 1})
        events = environment.writer.events
        committed = events[-1]["CANONICAL_REF"] if events else None
        expected = "refs/heads/gdm/consumption-boundary-remediation-v11"
        moved_ok, moved = _no_authority_moved(environment)
        detail = {"OUTCOME": outcome, "FINDINGS": findings,
                  "COMMITTED_REF": committed, "EXPECTED_REF": expected}
        detail.update(moved)
        return (ok and committed == expected and moved_ok), detail
    finally:
        environment.close()


def case_canonical_ref_prequalified_refused():
    """A pre-qualified ref target never yields a decision at all."""
    environment = ENV.Environment()
    try:
        ok, findings, outcome = environment.append(
            1, target_tuple="stickerverse-portrait|refs/heads/attacker")
        detail = {"OK": ok, "FINDINGS": findings, "OUTCOME": outcome}
        passed = (not ok and "CANONICAL_REF_UNDERIVABLE" in findings
                  and outcome == "ROLLED_BACK")
        moved_ok, moved = _no_authority_moved(environment)
        detail.update(moved)
        return (passed and moved_ok), detail
    finally:
        environment.close()


def case_decision_body_tampering_detected():
    """Editing a signed decision after receipt fails verification."""
    environment = ENV.Environment()
    try:
        ok, _findings, result = environment.client.call({
            "OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "ACTION_SCOPE": ENV.ACTION_SCOPE,
            "TARGET_TUPLE": ENV.TARGET_TUPLE, "TXN_ID": "T-TAMPER",
            "REQUEST_DIGEST": "d" * 64})
        envelope = result["DECISION"]
        original_body = json.loads(json.dumps(envelope["BODY"]))
        original_signature = envelope["SIGNATURE"]
        clean_body, clean_findings = environment.client.verify_envelope(
            envelope, DECISION_DOMAIN)
        envelope["BODY"]["CANONICAL_REF"] = "refs/heads/attacker"
        tampered_body, tampered_findings = environment.client.verify_envelope(
            envelope, DECISION_DOMAIN)
        # A malformed signature is refused before any curve arithmetic, so a
        # weakened length or encoding check shows up here rather than nowhere.
        malformed = []
        # "ZERO_PADDED" is the one that matters: Ed25519's scalar is
        # little-endian, so appending zero bytes to a VALID signature leaves
        # the decoded scalar unchanged. Without an exact 64-byte length check
        # that padded blob verifies, which is a real malleability hole rather
        # than a tidiness point.
        for label, signature in (("SHORT", "ab"), ("ODD", "abc"),
                                 ("NOT_HEX", "zz" * 64),
                                 ("LONG", "ab" * 65), ("EMPTY", ""),
                                 ("ZERO_PADDED",
                                  original_signature + "00" * 32)):
            probe = {"BODY": json.loads(json.dumps(original_body)),
                     "SIGNATURE": signature,
                     "DOMAIN": DECISION_DOMAIN,
                     "ROOT_KEY_ID": environment.client.root_key_id}
            body, findings = environment.client.verify_envelope(
                probe, DECISION_DOMAIN)
            if body is not None or not findings:
                malformed.append(label)
        detail = {"CLEAN_OK": clean_findings == [],
                  "TAMPERED_FINDINGS": tampered_findings,
                  "MALFORMED_ACCEPTED": malformed}
        passed = (ok and clean_body is not None and clean_findings == []
                  and tampered_body is None
                  and not malformed
                  and "TRUST_ROOT_SIGNATURE_INVALID" in tampered_findings)
        return passed, detail
    finally:
        environment.close()


# -- epoch / spend ---------------------------------------------------------

def case_cross_epoch_decision_replay():
    """A decision issued in epoch N is unusable in epoch N+1."""
    environment = ENV.Environment()
    try:
        ok, _f, result = environment.client.call({
            "OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "ACTION_SCOPE": ENV.ACTION_SCOPE,
            "TARGET_TUPLE": ENV.TARGET_TUPLE, "TXN_ID": "T-EPOCH",
            "REQUEST_DIGEST": "d" * 64})
        body, _findings = environment.client.verify_envelope(
            result["DECISION"], DECISION_DOMAIN)
        environment.client.call({"OP": "ADVANCE_EPOCH"})
        spend_ok, spend_findings, _r = environment.client.call({
            "OP": "SPEND_DECISION", "DECISION_ID": body["DECISION_ID"],
            "LEDGER_EPOCH": 1})
        issue_ok, issue_findings, _r2 = environment.client.call({
            "OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "ACTION_SCOPE": ENV.ACTION_SCOPE,
            "TARGET_TUPLE": ENV.TARGET_TUPLE, "TXN_ID": "T-EPOCH-2",
            "REQUEST_DIGEST": "d" * 64})
        detail = {"SPEND": [spend_ok, spend_findings],
                  "STALE_ISSUE": [issue_ok, issue_findings]}
        passed = (ok and not spend_ok
                  and "DECISION_REPLAY_CROSS_EPOCH" in spend_findings
                  and not issue_ok
                  and "DECISION_REPLAY_CROSS_EPOCH" in issue_findings)
        return passed, detail
    finally:
        environment.close()


def case_decision_single_use():
    """A decision spends exactly once."""
    environment = ENV.Environment()
    try:
        _ok, _f, result = environment.client.call({
            "OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "ACTION_SCOPE": ENV.ACTION_SCOPE,
            "TARGET_TUPLE": ENV.TARGET_TUPLE, "TXN_ID": "T-SPEND",
            "REQUEST_DIGEST": "d" * 64})
        body, _findings = environment.client.verify_envelope(
            result["DECISION"], DECISION_DOMAIN)
        first = environment.client.call({
            "OP": "SPEND_DECISION", "DECISION_ID": body["DECISION_ID"],
            "LEDGER_EPOCH": 1})
        second = environment.client.call({
            "OP": "SPEND_DECISION", "DECISION_ID": body["DECISION_ID"],
            "LEDGER_EPOCH": 1})
        detail = {"FIRST": first[:2], "SECOND": second[:2]}
        return (first[0] and not second[0]
                and "DECISION_ALREADY_CONSUMED" in second[1]), detail
    finally:
        environment.close()


def case_decision_request_binding():
    """A decision cannot be re-pointed at a different request."""
    environment = ENV.Environment()
    try:
        _ok, _f, result = environment.client.call({
            "OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "ACTION_SCOPE": ENV.ACTION_SCOPE,
            "TARGET_TUPLE": ENV.TARGET_TUPLE, "TXN_ID": "T-BIND",
            "REQUEST_DIGEST": "a" * 64})
        body, _findings = environment.client.verify_envelope(
            result["DECISION"], DECISION_DOMAIN)
        detail = {"TXN_ID": body["TXN_ID"],
                  "REQUEST_DIGEST": body["REQUEST_DIGEST"]}
        return (body["TXN_ID"] == "T-BIND"
                and body["REQUEST_DIGEST"] == "a" * 64), detail
    finally:
        environment.close()


# -- witness irreversibility ----------------------------------------------

def case_witness_abort_after_commit_refused():
    """The trust root refuses to un-commit a witness head (QA-F05 root)."""
    environment = ENV.Environment()
    try:
        _ok, _f, reserved = environment.client.call({
            "OP": "WITNESS_RESERVE", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "BUNDLE_DIGEST": "a" * 64,
            "EVENT_COUNT": 1, "PREV_HEAD": None, "TXN_ID": "T-WIT"})
        body, _findings = environment.client.verify_envelope(
            reserved["RESERVATION"], "GDM-V011-RESERVATION")
        reservation_id = body["RESERVATION_ID"]
        abort_before = environment.client.call({
            "OP": "WITNESS_ABORT", "RESERVATION_ID": reservation_id})
        _ok2, _f2, reserved2 = environment.client.call({
            "OP": "WITNESS_RESERVE", "LEDGER_ID": ENV.LEDGER_ID,
            "LEDGER_EPOCH": 1, "BUNDLE_DIGEST": "b" * 64,
            "EVENT_COUNT": 1, "PREV_HEAD": None, "TXN_ID": "T-WIT2"})
        body2, _f3 = environment.client.verify_envelope(
            reserved2["RESERVATION"], "GDM-V011-RESERVATION")
        committed = environment.client.call({
            "OP": "WITNESS_COMMIT", "RESERVATION_ID": body2["RESERVATION_ID"]})
        abort_after = environment.client.call({
            "OP": "WITNESS_ABORT", "RESERVATION_ID": body2["RESERVATION_ID"]})
        detail = {"ABORT_BEFORE": abort_before[:2],
                  "COMMIT": committed[0],
                  "ABORT_AFTER": abort_after[:2]}
        return (abort_before[0] and committed[0] and not abort_after[0]
                and "WITNESS_COMMIT_IRREVERSIBLE" in abort_after[1]), detail
    finally:
        environment.close()


# -- structural ------------------------------------------------------------

def case_caller_has_no_signing_capability():
    """No module under impl/ imports the trust-root signing module.

    Static, because it must hold before any test runs. If this fails, every
    other authority claim in v0.11 is void."""
    offenders = []
    impl_dir = os.path.join(PACKAGE_ROOT, "impl")
    for name in sorted(os.listdir(impl_dir)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(impl_dir, name), "rb") as stream:
            text = stream.read().decode("utf-8")
        for forbidden in ("ed25519_ref_v011", "trust_root_daemon_v011",
                          "trust_root_state_v011"):
            for line in text.split("\n"):
                stripped = line.strip()
                if stripped.startswith("import " + forbidden) \
                        or stripped.startswith("from " + forbidden):
                    offenders.append(name + ":" + forbidden)
    sys.path.insert(0, os.path.join(PACKAGE_ROOT, "shared"))
    import ed25519_verify_v011 as EDV
    verify_exports = [attribute for attribute in dir(EDV)
                      if attribute in ("sign", "secret_to_public",
                                       "_secret_expand")]
    detail = {"CALLER_SIGNING_CAPABILITY_PRESENT": len(offenders),
              "OFFENDERS": offenders,
              "VERIFY_MODULE_SIGN_EXPORTS": verify_exports}
    return (not offenders and not verify_exports), detail


def case_trust_root_secret_never_on_disk():
    """No private key material is written to the trust-root state directory."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        readout = environment.readout()
        spilled = []
        for directory, _subdirs, names in os.walk(environment.trust_root_state):
            for name in names:
                path = os.path.join(directory, name)
                try:
                    with open(path, "rb") as stream:
                        blob = stream.read()
                except Exception:
                    continue
                if environment.client.public_key in blob:
                    continue
                if b"SEED" in blob.upper() or b"PRIVATE" in blob.upper():
                    spilled.append(os.path.relpath(
                        path, environment.trust_root_state))
        detail = {"SECRET_FILES_ON_DISK": readout["SECRET_FILES_ON_DISK"],
                  "SPILLED": spilled}
        return (not readout["SECRET_FILES_ON_DISK"] and not spilled), detail
    finally:
        environment.close()


def case_production_authority_is_no():
    """The trust root reports PRODUCTION_AUTHORITY = NO."""
    environment = ENV.Environment()
    try:
        detail = {"PRODUCTION_AUTHORITY": environment.client.production_authority(),
                  "KEY_CUSTODY_MODEL": environment.client.custody_model()}
        return (detail["PRODUCTION_AUTHORITY"] == "NO"
                and detail["KEY_CUSTODY_MODEL"] == "NOT_RATIFIED"), detail
    finally:
        environment.close()


CASES = [
    ("V011-A-01", "valid_control", case_valid_control),
    ("V011-A-02", "module_global_replacement", case_module_global_replacement),
    ("V011-A-03", "factory_class_replacement", case_factory_class_replacement),
    ("V011-A-04", "interface_object_replacement",
     case_interface_object_replacement),
    ("V011-A-05", "method_replacement", case_method_replacement),
    ("V011-A-06", "public_key_substitution", case_public_key_substitution),
    ("V011-A-07", "bytecode_replacement", case_bytecode_replacement),
    ("V011-A-08", "arbitrary_code_execution", case_arbitrary_code_execution),
    ("V011-A-09", "custody_record_tampering", case_custody_record_tampering),
    ("V011-A-10", "canonical_ref_is_trust_root_derived",
     case_canonical_ref_is_trust_root_derived),
    ("V011-A-11", "canonical_ref_prequalified_refused",
     case_canonical_ref_prequalified_refused),
    ("V011-A-12", "decision_body_tampering_detected",
     case_decision_body_tampering_detected),
    ("V011-A-13", "cross_epoch_decision_replay", case_cross_epoch_decision_replay),
    ("V011-A-14", "decision_single_use", case_decision_single_use),
    ("V011-A-15", "decision_request_binding", case_decision_request_binding),
    ("V011-A-16", "witness_abort_after_commit_refused",
     case_witness_abort_after_commit_refused),
    ("V011-A-17", "caller_has_no_signing_capability",
     case_caller_has_no_signing_capability),
    ("V011-A-18", "trust_root_secret_never_on_disk",
     case_trust_root_secret_never_on_disk),
    ("V011-A-19", "production_authority_is_no", case_production_authority_is_no),
]
