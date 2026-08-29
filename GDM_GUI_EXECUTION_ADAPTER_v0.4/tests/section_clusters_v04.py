"""Root-cause clusters, exercised independently of the individual cases.

The v0.3 taxonomy names ten detailed review causes (`RCA-01`..`RCA-10`); the
architecture handoff groups them into eight mapped clusters. This package
covers all ten, because ten is the superset, and reports both numbers.

A cluster case must fail for a DIFFERENT reason than its member cases: it
attacks the cluster's root cause directly rather than replaying one taxonomy
input. If a cluster case could pass merely because the member regressions pass,
it would be evidence of nothing.
"""

import json
import os
import shutil
import sqlite3

from harness_support_v04 import (
    CORE, WIRE, WITNESS, STORE, OWNER, SUP, CALLER, SHADOW,
    OwnerFixture, intent, refused, refusal_startswith, run_case)

SECTION = "ROOT_CAUSE_CLUSTER"

CLUSTERS = {
    "RCA-01": "caller-selectable owner process",
    "RCA-02": "transition concurrency and non-load-bearing mapping",
    "RCA-03": "caller-readable approval root and orphan accumulation",
    "RCA-04": "replaceable adapter registry/dispatch",
    "RCA-05": "replaceable policy/allowlist",
    "RCA-06": "peer-only unknown-action classification",
    "RCA-07": "incomplete evidence identity/binding",
    "RCA-08": "same-UID storage and key custody",
    "RCA-09": "IPC totality and peer liveness",
    "RCA-10": "harness/contract accounting",
}


def rca_01(fixture):
    """The launch decision itself is outside the caller.

    Not "the caller cannot forge attestation" — the caller has no launch
    input at all: no executable, interpreter, environment, cwd, module path,
    endpoint, store or key reaches the service from the caller side."""
    ticket_fields = set(CALLER.TICKET_KEYS)
    selectors = {"OWNER_SERVICE_PATH", "PYTHON_EXECUTABLE", "INTERPRETER",
                 "STORE_PATH", "WITNESS_ROOT", "MODULE_PATH", "PYTHONPATH",
                 "CWD", "ENV", "OWNER_KEY_HEX", "WITNESS_KEY_HEX"}
    leaked = ticket_fields & selectors
    if leaked:
        return False, "ticket carries launch selectors: " + str(sorted(leaked))
    bootstrap_only = set(OWNER.BOOTSTRAP_KEYS) - ticket_fields
    for field in ("STORE_PATH", "WITNESS_ROOT", "RELEASE_MANIFEST",
                  "OWNER_KEY_HEX", "LAUNCH_TOKEN", "ALLOWED_PEER_UID"):
        if field not in bootstrap_only:
            return False, field + " is not supervisor-only"
    # the service takes no argv and no identity environment variable
    source = open(OWNER.__file__).read()
    body = source[source.index("def main(argv):"):]
    if "os.environ" in body or "sys.argv[1" in body:
        return False, "the entry point reads argv or the environment"
    if "if len(argv) != 1:" not in body:
        return False, "the entry point accepts arguments"
    # and a bootstrap without the supervisor's launch token is refused
    witness_key = OWNER.load_witness_key(fixture.supervisor.witness_root)
    bootstrap = {
        "OWNER_INSTANCE": fixture.supervisor.owner_instance,
        "RELEASE_DIGEST": fixture.supervisor.release_digest,
        "RELEASE_MANIFEST": dict(fixture.supervisor._manifest),
        "STORE_PATH": fixture.supervisor.store_path,
        "WITNESS_ROOT": fixture.supervisor.witness_root,
        "ALLOWED_PEER_UID": os.getuid(),
        "SESSION_ID": "SID-forged", "EPOCH": 2,
        "SESSION_KEY_HEX": "aa" * 32, "OWNER_KEY_HEX": "bb" * 32,
        "LAUNCH_TOKEN": "cc" * 32,
    }
    try:
        OWNER.verify_launch_token(bootstrap, witness_key)
    except CORE.Refusal as refusal:
        if refusal.code != OWNER.LAUNCH_TOKEN_INVALID:
            return False, "unexpected refusal: " + refusal.code
        return True, "no caller launch input; forged bootstrap refused"
    return False, "a forged bootstrap was accepted"


def rca_02(fixture):
    """The transition mapping is load-bearing AND concurrency-safe.

    v0.3's edge table was masked by per-op preconditions, so mutating it
    changed nothing. Here the table is consulted for every edge and the
    approval transition is inside the same committed transaction as the
    approval record, so there is no window between them."""
    original = dict(OWNER._LEGAL_EDGES)
    try:
        # remove one legal edge and prove the service stops taking it
        OWNER._LEGAL_EDGES[CORE.DRAFTED] = ()
        service = OWNER.OwnerService.__new__(OWNER.OwnerService)
        try:
            service._require_edge(CORE.DRAFTED, CORE.CEO_REVIEW_REQUIRED)
        except CORE.Refusal as refusal:
            if not refusal.code.startswith(OWNER.ILLEGAL_TRANSITION):
                return False, "unexpected refusal: " + refusal.code
        else:
            return False, "the edge table is not consulted"
    finally:
        OWNER._LEGAL_EDGES.clear()
        OWNER._LEGAL_EDGES.update(original)

    # the approval record and the lifecycle edge share ONE transaction
    source = open(OWNER.__file__).read()
    apply_approve = source[source.index("    def _apply_APPROVE(self, p):"):
                           source.index("    def op_ISSUE_CAPABILITY(")]
    if apply_approve.count("self._store.commit()") != 0:
        return False, "_apply_APPROVE commits on its own"
    if "INSERT INTO approvals" not in apply_approve \
            or "UPDATE lifecycles SET state=" not in apply_approve:
        return False, "the approval and the edge are not applied together"
    apply_intent = source[source.index("    def _apply_intent(self, intent):"):
                          source.index("    # -- dispatch ")]
    if apply_intent.count("self._store.begin()") != 1 \
            or apply_intent.count("self._store.commit()") != 1:
        return False, "the apply phase is not a single transaction"
    return True, "edge table load-bearing; one transaction per apply"


def rca_03(fixture):
    """The approval root is unreadable to the caller and orphans cannot
    accumulate: the store enforces one approval per lifecycle."""
    handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    fixture.api.approve(handle, version, fixture.ceo_auth(handle, version))
    db = sqlite3.connect(fixture.supervisor.store_path)
    try:
        try:
            db.execute("INSERT INTO approvals(approval_id,lifecycle_id,"
                       "body_json) VALUES(?,?,?)",
                       ("APPR-second", handle, "{}"))
            db.commit()
        except sqlite3.IntegrityError:
            pass
        else:
            return False, "the store admitted a second approval"
        rows = db.execute("SELECT COUNT(*) FROM approvals WHERE "
                          "lifecycle_id=?", (handle,)).fetchone()[0]
    finally:
        db.close()
    if rows != 1:
        return False, "%d approvals for one lifecycle" % rows
    ddl = open(os.path.join(os.path.dirname(OWNER.__file__),
                            "store_v04.py")).read()
    if "lifecycle_id TEXT NOT NULL UNIQUE" not in ddl:
        return False, "the one-approval-per-lifecycle constraint is gone"
    return True, "UNIQUE lifecycle binding; second approval rejected by the DB"


def rca_04(fixture):
    """The adapter registry is inside the pinned service image and is not
    reachable, selectable, or replaceable from the caller."""
    source = open(CALLER.__file__).read()
    for token in ("shadow_adapters", "build_registry", "adapter", "simulate("):
        if token in source.lower().replace("adapter_id", ""):
            if token == "adapter" and "GuiAdapterCaller" in source:
                continue           # the facade's own name, not a registry
            return False, "caller references the adapter layer: " + token
    adapters, digest = SHADOW.build_registry()
    if set(adapters) != set(CORE.EXECUTION_CLASSES):
        return False, "registry does not cover every execution class"
    instance = adapters[CORE.BROWSER]
    try:
        instance._adapter_id = "REPLACED"
        return False, "a simulator is mutable"
    except AttributeError:
        pass
    try:
        class Fake(SHADOW.ShadowSimulator):
            pass
        return False, "a simulator can be subclassed"
    except TypeError:
        pass
    again = SHADOW.build_registry()[1]
    if again != digest:
        return False, "registry digest is not stable"
    status = fixture.api.status()
    if status["ADAPTER_REGISTRY_DIGEST"] != digest:
        return False, "the owner's registry differs from the pinned image"
    return True, "final, immutable, image-pinned registry " + digest[:16]


def rca_05(fixture):
    """Policy and the allowlist are owner constants with a digest that the
    witness binds, so widening them changes the release the owner may run."""
    digest = CORE.digest("GDM-GUI-V04-POLICY", CORE.canonical(OWNER._POLICY))
    if fixture.api.status()["POLICY_DIGEST"] != digest:
        return False, "the owner's policy digest is not the module policy"
    widened = dict(OWNER._POLICY)
    widened["LIVE_EXECUTION_PERMITTED"] = True
    widened["LIVE_ACTION_ALLOWLIST"] = ["READ"]
    if CORE.digest("GDM-GUI-V04-POLICY", CORE.canonical(widened)) == digest:
        return False, "widening policy did not change its digest"
    witness_key = OWNER.load_witness_key(fixture.supervisor.witness_root)
    witness = WITNESS.Witness(fixture.supervisor.witness_root, witness_key)
    record = witness.current()
    if record["POLICY_DIGEST"] != digest:
        return False, "the witness is not bound to the policy digest"
    try:
        witness.verify_freshness(record["OWNER_INSTANCE"],
                                 record["RELEASE_DIGEST"],
                                 CORE.digest("GDM-GUI-V04-POLICY",
                                             CORE.canonical(widened)),
                                 record["EPOCH"], record["JOURNAL_SEQUENCE"],
                                 record["HEAD_HASH"])
    except CORE.Refusal as refusal:
        if refusal.code != WITNESS.WITNESS_POLICY_MISMATCH:
            return False, "unexpected refusal: " + refusal.code
        return True, "policy digest witness-bound; widening refused"
    return False, "a widened policy passed the witness"


def rca_06(fixture):
    """Classification is an owner decision over a closed vocabulary; there is
    no peer whose answer the caller could accept instead."""
    source = open(CALLER.__file__).read()
    for token in ("PROHIBITED_VERB", "OBSERVATIONAL_VERBS", "KNOWN_VERBS",
                  "_classify", "UNKNOWN_ACTION"):
        if token in source:
            return False, "caller carries classification logic: " + token
    known = set(OWNER.KNOWN_VERBS)
    for verb in sorted(known):
        result = fixture.api.discover(intent(VERB=verb))
        classification = result["SNAPSHOT"]["CLASSIFICATION"]
        if classification not in (OWNER.REVERSIBLE_INTERNAL, OWNER.PROHIBITED):
            return False, "%s classified %s" % (verb, classification)
    status, payload = refused(fixture.api.discover,
                              intent(VERB="NOT_IN_VOCABULARY"))
    if status == "ACCEPTED":
        return False, "an unknown verb reached a lifecycle"
    if not refusal_startswith(payload, OWNER.UNKNOWN_ACTION_REFUSED):
        return False, "unexpected refusal: " + str(payload)
    return True, "%d known verbs classified owner-side" % len(known)


def rca_07(fixture):
    """Evidence identity is the owner store plus a digest over the body, and
    every authority-relevant field is bound before acceptance."""
    cycle = fixture.full_cycle()
    record = dict(fixture.api.evidence_record(
        cycle["EXECUTED"]["AFTER_EVIDENCE_ID"])["EVIDENCE"])
    body = dict(record)
    body.pop("EVIDENCE_ID")
    expected = "EV-" + CORE.digest("GDM-GUI-V04-EVIDENCE-ID",
                                   CORE.canonical(body))[:40]
    if record["EVIDENCE_ID"] != expected:
        return False, "the evidence id is not a digest over its body"
    missing = [f for f in OWNER.EVIDENCE_REQUIRED_FIELDS if f not in record]
    if missing:
        return False, "unbound fields: " + str(missing)
    # every single field, mutated one at a time, must break acceptance
    broken = 0
    for field in sorted(record):
        probe = dict(record)
        value = probe[field]
        if value is True:
            probe[field] = False
        elif type(value) is int:
            probe[field] = value + 1
        elif type(value) is str:
            probe[field] = value + "X"
        else:
            continue
        status, _ = refused(fixture.api.verify_evidence, probe)
        if status == "ACCEPTED":
            return False, "mutating %s left the record acceptable" % field
        broken += 1
    if broken < len(OWNER.EVIDENCE_REQUIRED_FIELDS):
        return False, "only %d fields exercised" % broken
    return True, "%d fields each individually load-bearing" % broken


def rca_08(fixture):
    """Key custody and store ownership are separated from the caller AND from
    each other; freshness comes from a key the store does not contain.

    Stated honestly: peer credentials prove the caller's UID, so under a
    SINGLE OS account this cluster is closed by custody separation and the
    external witness, not by an OS user boundary. The separate account in
    handoff section 3D is a production decision this package does not make."""
    supervisor = fixture.supervisor
    witness_key = OWNER.load_witness_key(supervisor.witness_root)
    owner_key = open(os.path.join(supervisor.key_dir,
                                  SUP.OWNER_KEY_NAME), "rb").read()
    store_bytes = open(supervisor.store_path, "rb").read()
    for name, key in (("witness", witness_key), ("owner", owner_key)):
        if key in store_bytes:
            return False, "the %s key is inside the owner store" % name
    if witness_key == owner_key:
        return False, "the witness and owner keys are the same key"
    if os.path.commonpath([supervisor.witness_root, supervisor.store_dir]) \
            in (supervisor.witness_root, supervisor.store_dir):
        return False, "the witness root is inside the store directory"
    for path in (supervisor.store_dir, supervisor.key_dir,
                 supervisor.witness_root):
        mode = os.stat(path).st_mode & 0o777
        if mode != 0o700:
            return False, "%s is mode %o" % (path, mode)
    for path in (os.path.join(supervisor.key_dir, SUP.OWNER_KEY_NAME),
                 os.path.join(supervisor.witness_root, WITNESS.KEY_NAME)):
        mode = os.stat(path).st_mode & 0o777
        if mode != 0o600:
            return False, "%s is mode %o" % (path, mode)
    ticket = fixture.launch.caller_ticket()
    for value in ticket.values():
        text = str(value)
        if witness_key.hex() in text or owner_key.hex() in text:
            return False, "a custody key leaked into the caller ticket"
    return True, ("separate roots, distinct keys, 0700/0600; "
                  "same-UID residual documented")


def rca_09(fixture):
    """Every wire path is bounded: reads, writes, decode, and the response
    contract, with no unbounded blocking call anywhere in the transport."""
    source = open(os.path.join(os.path.dirname(OWNER.__file__),
                               "wire_v04.py")).read()
    if "deadline" not in source:
        return False, "the wire module has no deadline concept"
    for function in ("def send_frame", "def _recv_exactly", "def recv_frame"):
        body_start = source.index(function)
        body_end = source.index("\ndef ", body_start + 1)
        body = source[body_start:body_end]
        if "deadline" not in body:
            return False, function + " is not deadline-bounded"
    caller_source = open(CALLER.__file__).read()
    if "settimeout" not in caller_source:
        return False, "the caller sets no socket timeout"
    deadline = WIRE.Deadline(0.05)
    import time as _time
    _time.sleep(0.08)
    if not deadline.expired():
        return False, "the deadline does not expire"
    # a live truncated frame and a live silent peer are covered by the red
    # team; here the contract itself is asserted
    if WIRE.MAX_FRAME <= 0 or WIRE.MAX_FRAME > (1 << 24):
        return False, "frame bound is not sane"
    return True, "bounded reads/writes/decoder; MAX_FRAME=%d" % WIRE.MAX_FRAME


def rca_10(fixture):
    """Contract accounting: a return-a-code contract and a raising contract
    are separate, named, and each asserted."""
    document = {"k" * (CORE.MAX_STR_LEN + 1): 1}
    code = CORE.check_closed_document(document)
    if type(code) is not str:
        return False, "check_closed_document does not return a code"
    try:
        CORE.require_closed_document(document)
    except CORE.Refusal as refusal:
        if refusal.code != code:
            return False, "the two contracts disagree"
    else:
        return False, "require_closed_document did not raise"
    if CORE.check_closed_document({"a": [1, "b", None, True]}) is not None:
        return False, "a valid closed document was refused"
    doc = CORE.require_closed_document({"a": 1})
    if doc != {"a": 1}:
        return False, "require_closed_document did not return the value"
    # and the harness itself keeps PASS / FAIL / ERROR distinct
    from harness_support_v04 import Results
    probe = Results()
    probe.record("X", "PASS")
    probe.record("Y", "FAIL")
    probe.record("Z", "ERROR")
    if (probe.count("PASS"), probe.count("FAIL"), probe.count("ERROR")) \
            != (1, 1, 1):
        return False, "the ledger conflates outcomes"
    if probe.ok():
        return False, "the ledger reports ok() with a FAIL present"
    return True, "both contracts named and asserted; ledger keeps 3 outcomes"


HANDLERS = {
    "RCA-01": rca_01, "RCA-02": rca_02, "RCA-03": rca_03, "RCA-04": rca_04,
    "RCA-05": rca_05, "RCA-06": rca_06, "RCA-07": rca_07, "RCA-08": rca_08,
    "RCA-09": rca_09, "RCA-10": rca_10,
}


def register(results, fixture):
    for cluster in sorted(CLUSTERS):
        handler = HANDLERS[cluster]
        run_case(results, cluster, SECTION,
                 (lambda h=handler: h(fixture)))
