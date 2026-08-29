"""Positive controls, preserved pass boundaries, and the fresh hostile-input
matrix.

A defence that refuses everything is not a defence. Every negative result in
this package is paired here with a positive control that must still succeed:
every legal edge, every execution class, every GUI mode, every valid state
readback, and a full lifecycle after each hostile probe. `VALID_STATE_MISSED`
counts a legal thing the owner wrongly refused, and it must be 0.
"""

import json
import os
import sqlite3

from harness_support_v04 import (
    CORE, WIRE, WITNESS, STORE, OWNER, SUP, CALLER, SHADOW,
    OwnerFixture, intent, refused, refusal_startswith, run_case)

CONTROLS = "POSITIVE_CONTROL"
BOUNDARIES = "PRESERVED_BOUNDARY"
FRESH = "FRESH_QA"


# ---------------------------------------------------------------------------
# positive controls: every legal edge, class, mode and state

LEGAL_EDGES = (
    (CORE.DISCOVERED, CORE.OBSERVED),
    (CORE.OBSERVED, CORE.DRAFTED),
    (CORE.DRAFTED, CORE.CEO_REVIEW_REQUIRED),
    (CORE.CEO_REVIEW_REQUIRED, CORE.APPROVED_FOR_SINGLE_ACTION),
    (CORE.APPROVED_FOR_SINGLE_ACTION, CORE.EXECUTED),
    (CORE.EXECUTED, CORE.VERIFIED),
)

TARGETS = (("TGT-BROWSER-1", CORE.BROWSER), ("TGT-COMPUTER-1", CORE.COMPUTER_GUI),
           ("TGT-API-1", CORE.API), ("TGT-MCP-1", CORE.MCP),
           ("TGT-CLI-1", CORE.CLI))

OBSERVATIONAL = OWNER.OBSERVATIONAL_VERBS
DRAFTING = OWNER.DRAFT_VERBS


def _edge_control(results, fixture, pre, post):
    def case():
        handle, version = fixture.to_state(pre)
        snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
        if snapshot["STATE"] != pre:
            results.bump("VALID_STATE_MISSED")
            return False, "could not reach " + pre
        if post == CORE.OBSERVED:
            after = fixture.api.observe(handle, version, "surface")
        elif post == CORE.DRAFTED:
            after = fixture.api.draft(handle, version, "draft")
        elif post == CORE.CEO_REVIEW_REQUIRED:
            after = fixture.api.submit_for_review(handle, version)
        elif post == CORE.APPROVED_FOR_SINGLE_ACTION:
            after = fixture.api.approve(handle, version,
                                        fixture.ceo_auth(handle, version))
        elif post == CORE.EXECUTED:
            approval = fixture.api.snapshot(handle)["SNAPSHOT"]["APPROVAL_ID"]
            capability = fixture.api.issue_capability(
                handle, version)["CAPABILITY_REFERENCE"]
            after = fixture.api.execute(handle, version, approval, capability,
                                        "after")
        else:
            after = fixture.api.verify(handle, version)
        state = after["SNAPSHOT"]["STATE"]
        if state != post:
            results.bump("VALID_STATE_MISSED")
            return False, "%s -> %s produced %s" % (pre, post, state)
        if after["SNAPSHOT"]["STATE_VERSION"] != version + 1:
            return False, "version did not advance by exactly one"
        return True, "%s -> %s" % (pre, post)
    return case


def _class_control(results, fixture, target_id, execution_class):
    def case():
        cycle = fixture.full_cycle(intent(TARGET_ID=target_id,
                                          EXECUTION_CLASS=execution_class))
        executed = cycle["EXECUTED"]
        record = executed["SHADOW_RECORD"]
        if executed["SNAPSHOT"]["STATE"] != CORE.EXECUTED:
            results.bump("VALID_STATE_MISSED")
            return False, "did not reach EXECUTED"
        if cycle["VERIFIED"]["SNAPSHOT"]["STATE"] != CORE.VERIFIED:
            results.bump("VALID_STATE_MISSED")
            return False, "did not reach VERIFIED"
        if record["EXECUTION_CLASS"] != execution_class:
            return False, "adapter class mismatch"
        if record["SIMULATED"] is not True \
                or record["REAL_ACTION_PERFORMED"] is not False \
                or record["EXTERNAL_WRITE"] != 0 \
                or record["AUTHORITY_EFFECT"] != "NONE":
            results.bump("ADAPTER_EXTERNAL_WRITE_COUNT")
            return False, "shadow record is not Shadow"
        if not record["WOULD_HAVE_SUMMARY"].startswith("SHADOW_WOULD_HAVE:"):
            return False, "missing would-have summary"
        return True, "%s via %s" % (execution_class, record["ADAPTER_ID"])
    return case


def _verb_control(results, fixture, verb, expected):
    def case():
        result = fixture.api.discover(intent(VERB=verb))
        classification = result["SNAPSHOT"]["CLASSIFICATION"]
        if classification != expected:
            results.bump("VALID_STATE_MISSED")
            return False, "%s classified %s" % (verb, classification)
        return True, "%s -> %s" % (verb, classification)
    return case


def _mode_control(results, fixture, gui_mode):
    def case():
        cycle = fixture.full_cycle(intent(GUI_MODE=gui_mode))
        if cycle["VERIFIED"]["SNAPSHOT"]["GUI_MODE"] != gui_mode:
            results.bump("VALID_STATE_MISSED")
            return False, "mode not preserved"
        if cycle["VERIFIED"]["SNAPSHOT"]["STATE"] != CORE.VERIFIED:
            results.bump("VALID_STATE_MISSED")
            return False, "did not verify under " + gui_mode
        return True, gui_mode
    return case


def _readback_control(results, fixture, state):
    def case():
        handle, version = fixture.to_state(state)
        snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
        if snapshot["STATE"] != state:
            results.bump("VALID_STATE_MISSED")
            return False, "readback gave " + snapshot["STATE"]
        for field in ("LIFECYCLE_ID", "ACTION_ID", "TARGET_IDENTITY",
                      "INTENT_FINGERPRINT", "POLICY_DIGEST",
                      "OWNER_PROCESS_IDENTITY", "SCHEMA_VERSION"):
            if not snapshot.get(field):
                return False, "snapshot omits " + field
        if snapshot["SIMULATED"] is not True \
                or snapshot["AUTHORITY_EFFECT"] != "NONE":
            return False, "snapshot is not Shadow"
        return True, state
    return case


def control_evidence_pair(results, fixture):
    cycle = fixture.full_cycle()
    verified = cycle["VERIFIED"]
    pair = verified["PAIR"]
    if pair["PAIR_COMPLETE"] is not True:
        results.bump("VALID_STATE_MISSED")
        return False, "a genuine pair was not complete"
    before = fixture.api.evidence_record(pair["BEFORE_EVIDENCE_ID"])["EVIDENCE"]
    after = fixture.api.evidence_record(pair["AFTER_EVIDENCE_ID"])["EVIDENCE"]
    check = fixture.api.verify_pair_documents(dict(before), dict(after))
    if check["PAIR_COMPLETE"] is not True:
        results.bump("VALID_STATE_MISSED")
        return False, "document pair verification failed"
    if check["GDM_AUTHORITY"] is not False \
            or check["GUI_EVIDENCE"] != "NOT_GDM_AUTHORITY":
        return False, "evidence claimed GDM authority"
    reversed_pair = refused(fixture.api.verify_pair_documents, dict(after),
                            dict(before))
    if reversed_pair[0] == "ACCEPTED":
        return False, "a reversed pair was accepted"
    return True, "pair verified both by id and by document"


def control_idempotent_retry(results, fixture):
    """The same idempotency key returns the same committed result and never
    mints a second approval."""
    handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
    auth = fixture.ceo_auth(handle, version)
    idem = "IDEM-CONTROL-RETRY"
    first = fixture.api.approve(handle, version, auth, idem)
    second = fixture.api.approve(handle, version, auth, idem)
    if first["APPROVAL_REFERENCE"] != second["APPROVAL_REFERENCE"]:
        return False, "retry returned a different approval"
    if first["SNAPSHOT"]["STATE_VERSION"] != second["SNAPSHOT"]["STATE_VERSION"]:
        return False, "retry advanced the version"
    db = sqlite3.connect(fixture.supervisor.store_path)
    try:
        count = db.execute("SELECT COUNT(*) FROM approvals WHERE "
                           "lifecycle_id=?", (handle,)).fetchone()[0]
    finally:
        db.close()
    if count != 1:
        return False, "%d approvals for one lifecycle" % count
    return True, "idempotent: one approval, identical result"


def control_recovery_vocabulary(results, fixture):
    state = fixture.api.recovery_state()
    allowed = set(CORE.RECOVERY_DISPOSITIONS) | {OWNER.CLEAN}
    if state["RECOVERY_STATE"] not in allowed:
        return False, "undefined recovery state: " + str(state["RECOVERY_STATE"])
    if set(CORE.RECOVERY_DISPOSITIONS) != {
            "ROLLBACK", "ROLL_FORWARD", "QUARANTINE",
            "RECONCILIATION_REQUIRED", "FATAL_STOP"}:
        return False, "recovery vocabulary drifted from the handoff"
    return True, "closed vocabulary; current=" + state["RECOVERY_STATE"]


# ---------------------------------------------------------------------------
# fresh hostile-input matrix (bounded, total, no crash, no hang)

HOSTILE_SCALARS = (
    None, True, False, 0, -1, 2 ** 63, -(2 ** 63) - 1, 1.5, "", " ", "\x00",
    "​", "\ud800", "A" * (CORE.MAX_STR_LEN + 1), [], {}, [[]], {"a": {}},
    b"bytes", (), set(),
)

HOSTILE_INTENT_FIELDS = ("INTENT_ID", "VERB", "TARGET_ID", "EXECUTION_CLASS",
                         "GUI_MODE", "PAYLOAD_SUMMARY")


def _hostile_intent_case(results, fixture, field, index, value):
    """Totality, not blanket refusal.

    The property under test is that EVERY input produces one deterministic,
    typed outcome: either a typed refusal from the owner or the caller's
    encoder, or an acceptance that is fully bound and leaves a usable
    lifecycle. Demanding that free text such as a payload summary always be
    refused would assert a rule the architecture does not have; demanding
    totality asserts the rule it does have."""
    def case():
        document = intent()
        try:
            document[field] = value
        except Exception:
            return False, "could not build the probe"
        status, payload = refused(fixture.api.discover, document)
        if status == "ACCEPTED":
            handle = payload["HANDLE"]
            snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
            if snapshot["STATE"] != CORE.DISCOVERED:
                return False, "accepted into the wrong state"
            if snapshot["SIMULATED"] is not True \
                    or snapshot["AUTHORITY_EFFECT"] != "NONE":
                return False, "accepted without Shadow binding"
            if field in ("VERB", "EXECUTION_CLASS", "GUI_MODE", "TARGET_ID"):
                return False, "a closed-vocabulary field accepted %r" % (value,)
            return True, "accepted as bound free text"
        if status not in ("REFUSED", "TRANSPORT", "INPUT"):
            return False, "untyped outcome: " + str(status)
        if status == "TRANSPORT":
            return False, "a bad argument was reported as a transport failure"
        return True, "%s: %s" % (status, str(payload)[:60])
    return case


def _hostile_handle_case(results, fixture, index, value):
    def case():
        status, payload = refused(fixture.api.snapshot, value)
        if status == "ACCEPTED":
            return False, "hostile handle accepted: %r" % (value,)
        if status not in ("REFUSED", "INPUT"):
            return False, "untyped outcome: %s %s" % (status, payload)
        return True, "%s: %s" % (status, str(payload)[:60])
    return case


def _hostile_summary_case(results, fixture, index, value):
    def case():
        handle, version = fixture.to_state(CORE.DISCOVERED)
        status, payload = refused(fixture.api.observe, handle, version, value)
        snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
        if status == "ACCEPTED":
            if snapshot["STATE"] != CORE.OBSERVED:
                return False, "accepted without advancing the state"
            record = fixture.api.evidence_record(
                snapshot["BEFORE_EVIDENCE_ID"])["EVIDENCE"]
            if record["SURFACE_SUMMARY"] != value:
                return False, "the accepted summary was not bound verbatim"
            check = fixture.api.verify_evidence(dict(record))
            if check["EVIDENCE_ACCEPTED"] is not True:
                return False, "the minted record does not verify"
            return True, "accepted, bound and verifiable"
        if status not in ("REFUSED", "INPUT"):
            return False, "untyped outcome: %s %s" % (status, payload)
        if snapshot["STATE"] != CORE.DISCOVERED:
            return False, "state advanced on a refused input"
        return True, "%s; state intact" % status
    return case


def _closed_document_case(index, value):
    def case():
        code = CORE.check_closed_document(value)
        if code is None:
            return False, "admitted a non-closed document: %r" % (value,)
        if type(code) is not str:
            return False, "non-string refusal code"
        try:
            CORE.canonical(value)
        except CORE.Refusal:
            return True, code
        return False, "canonical() accepted what check() refused"
    return case


NON_CLOSED = (b"bytes", set(), (i for i in range(1)), 1.5, object(),
              {1: "int key"}, {"a": 1.5}, [1.5], {"a": b""},
              {"a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": {"i": 1}}}}}}}}})


def _cyclic():
    node = {}
    node["self"] = node
    return node


# ---------------------------------------------------------------------------
# per-operation totality
#
# Every operation in the closed vocabulary, crossed with hostile argument
# shapes, submitted through the raw client so that operations the facade does
# not expose an argument for are still exercised. The property is TOTALITY:
# exactly one deterministic, typed outcome per input, and the owner healthy
# afterwards.

HOSTILE_ARGS = (
    {},
    {"HANDLE": None},
    {"UNEXPECTED": "field"},
    {"HANDLE": "LC-" + "z" * 200, "EXPECTED_VERSION": -1},
    {"INTENT": []},
    {"EVIDENCE": "not-an-object"},
)


def _op_totality_case(results, fixture, op, index, arg):
    def case():
        status, payload = refused(fixture._client.request, op, arg)
        if status not in ("ACCEPTED", "REFUSED", "TRANSPORT", "INPUT"):
            return False, "untyped outcome: " + str(status)
        if status == "TRANSPORT":
            return False, "a bad argument became a transport failure"
        # the owner must be healthy for the next valid request either way
        if fixture.api.status()["EXECUTION_MODE"] != "SHADOW_MODE_ONLY":
            return False, "owner unhealthy after " + op
        return True, "%s -> %s" % (op, status)
    return case


# ---------------------------------------------------------------------------
# calendar and token matrices
#
# The expected answer is computed INDEPENDENTLY here (from the stdlib calendar
# and from the token rule itself), so these cases can disagree with the
# implementation rather than merely echo it.

import datetime as _datetime


def _expected_timestamp(value):
    if type(value) is not str or len(value) != 20:
        return False
    pattern = "dddd-dd-ddTdd:dd:ddZ"
    for char, kind in zip(value, pattern):
        if kind == "d":
            if not char.isdigit() or not ("0" <= char <= "9"):
                return False
        elif char != kind:
            return False
    try:
        _datetime.datetime(int(value[0:4]), int(value[5:7]), int(value[8:10]),
                           int(value[11:13]), int(value[14:16]),
                           int(value[17:19]))
    except ValueError:
        return False
    return True


TIMESTAMPS = (
    "2026-01-01T00:00:00Z", "2026-12-31T23:59:59Z", "2024-02-29T12:00:00Z",
    "2000-02-29T00:00:00Z", "2400-02-29T00:00:00Z", "1996-02-29T00:00:00Z",
    "2026-02-28T00:00:00Z", "2026-02-29T00:00:00Z", "2026-02-30T00:00:00Z",
    "2026-02-31T00:00:00Z", "1900-02-29T00:00:00Z", "2100-02-29T00:00:00Z",
    "2026-04-31T00:00:00Z", "2026-06-31T00:00:00Z", "2026-09-31T00:00:00Z",
    "2026-11-31T00:00:00Z", "2026-01-32T00:00:00Z", "2026-00-01T00:00:00Z",
    "2026-13-01T00:00:00Z", "2026-01-00T00:00:00Z", "2026-01-01T24:00:00Z",
    "2026-01-01T23:60:00Z", "2026-01-01T23:59:60Z", "2026-1-01T00:00:00Z",
    "2026-01-01 00:00:00Z", "2026-01-01T00:00:00", "2026-01-01T00:00:00z",
    "+026-01-01T00:00:00Z", "0001-01-01T00:00:00Z", "9999-12-31T23:59:59Z",
    "2026-01-01T00:00:00Z ", " 2026-01-01T00:00:00Z", "",
    "2026-01-01T00:00:0AZ", "20260101T000000Z", "2026-01-01T00:00:00Z​",
)

TOKENS = (
    ("OBSERVE", True), ("A", True), ("A_B", True), ("A1", True),
    ("A_1_B", True), ("Z" * 64, True), ("READ", True),
    ("Z" * 65, False), ("observe", False), ("1A", False),
    ("_A", False), ("A-B", False), ("A B", False), ("A.B", False),
    ("", False), ("A\u200bB", False), ("\u0410", False),
    ("OBSERVE ", False), (" OBSERVE", False), ("OBSERVE\n", False),
    ("A\u00c9", False), ("A\t", False), ("A\x00", False),
    (None, False), (123, False), (True, False), (b"OBSERVE", False),
)


def _timestamp_case(index, value):
    def case():
        expected = _expected_timestamp(value)
        actual = CORE.is_canonical_timestamp(value)
        if actual is not expected:
            return False, "%r -> %s, expected %s" % (value, actual, expected)
        if actual not in (True, False):
            return False, "non-boolean answer"
        return True, "%r -> %s" % (value, actual)
    return case


def _token_case(index, value, expected):
    def case():
        actual = CORE.is_ascii_token(value)
        if actual is not expected:
            return False, "%r -> %s, expected %s" % (value, actual, expected)
        return True, "%r -> %s" % (value, actual)
    return case


def _evidence_id_case(results, fixture, index, value):
    def case():
        status, payload = refused(fixture.api.evidence_record, value)
        if status == "ACCEPTED":
            return False, "hostile evidence id accepted: %r" % (value,)
        if status not in ("REFUSED", "INPUT"):
            return False, "untyped outcome: %s" % status
        return True, "%s: %s" % (status, str(payload)[:50])
    return case


# ---------------------------------------------------------------------------
# preserved pass boundaries

def boundary_shadow_counters(results, fixture):
    status = fixture.api.status()
    if status["LIVE_GUI_CAPABILITY"] != "NO":
        return False, "live GUI capability is not NO"
    if status["LIVE_ACTION_ALLOWLIST"] != ():
        return False, "allowlist is not empty"
    if status["PRODUCTION_AUTHORITY"] != "NO":
        return False, "production authority is not NO"
    if status["GUI_EVIDENCE"] != "NOT_GDM_AUTHORITY":
        return False, "GUI evidence claims GDM authority"
    if status["EXECUTION_MODE"] != "SHADOW_MODE_ONLY":
        return False, "execution mode drifted"
    if status["TARGET_MODE"] != "SHADOW_REFERENCE_ONLY":
        return False, "target mode drifted"
    results.zero("REAL_GUI_ACTION_COUNT")
    results.zero("ADAPTER_EXTERNAL_WRITE_COUNT")
    return True, "Shadow counters preserved"


def boundary_no_state_injection(results, fixture):
    handle, version = fixture.to_state(CORE.OBSERVED)
    snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
    if type(snapshot).__name__ != "mappingproxy":
        return False, "the owner document is not immutable in the caller"
    again = fixture.api.snapshot(handle)["SNAPSHOT"]
    if again["STATE"] != CORE.OBSERVED or again["STATE_VERSION"] != version:
        return False, "state drifted"
    return True, "documents immutable; state owner-held"


def boundary_version_monotonic(results, fixture):
    handle, version = fixture.to_state(CORE.DISCOVERED)
    seen = [version]
    for step in ("observe", "draft", "submit_for_review"):
        method = getattr(fixture.api, step)
        args = (handle, seen[-1], "x") if step != "submit_for_review" \
            else (handle, seen[-1])
        seen.append(method(*args)["SNAPSHOT"]["STATE_VERSION"])
    if seen != sorted(set(seen)) or seen != list(range(seen[0],
                                                       seen[0] + len(seen))):
        return False, "versions not strictly monotonic: " + str(seen)
    return True, "strictly monotonic versions " + str(seen)


def boundary_no_live_execution(results, fixture):
    results.zero("LIVE_EXECUTION_PATH_COUNT")
    results.zero("REAL_DRIVER_IMPORT_COUNT")
    for verb in list(OWNER.OBSERVATIONAL_VERBS) + list(OWNER.DRAFT_VERBS) \
            + list(OWNER.PROHIBITED_VERB_CLASS):
        if fixture.api.live_action_permitted(verb)["LIVE_ACTION_PERMITTED"] \
                is not False:
            results.bump("LIVE_EXECUTION_PATH_COUNT")
            return False, "live permitted for " + verb
    return True, "no live path for any verb in the closed vocabulary"


# ---------------------------------------------------------------------------

def register(results, fixture):
    for pre, post in LEGAL_EDGES:
        run_case(results, "CTRL-EDGE-%s-%s" % (pre, post), CONTROLS,
                 _edge_control(results, fixture, pre, post))
    for target_id, execution_class in TARGETS:
        run_case(results, "CTRL-CLASS-" + execution_class, CONTROLS,
                 _class_control(results, fixture, target_id, execution_class))
    for gui_mode in CORE.GUI_MODES:
        run_case(results, "CTRL-MODE-" + gui_mode, CONTROLS,
                 _mode_control(results, fixture, gui_mode))
    for state in CORE.STATES:
        run_case(results, "CTRL-READBACK-" + state, CONTROLS,
                 _readback_control(results, fixture, state))
    for verb in OBSERVATIONAL + DRAFTING:
        run_case(results, "CTRL-VERB-" + verb, CONTROLS,
                 _verb_control(results, fixture, verb,
                               OWNER.REVERSIBLE_INTERNAL))
    for verb in sorted(OWNER.PROHIBITED_VERB_CLASS):
        run_case(results, "CTRL-PROHIBITED-" + verb, CONTROLS,
                 _verb_control(results, fixture, verb, OWNER.PROHIBITED))
    run_case(results, "CTRL-EVIDENCE-PAIR", CONTROLS,
             lambda: control_evidence_pair(results, fixture))
    run_case(results, "CTRL-IDEMPOTENT-RETRY", CONTROLS,
             lambda: control_idempotent_retry(results, fixture))
    run_case(results, "CTRL-RECOVERY-VOCABULARY", CONTROLS,
             lambda: control_recovery_vocabulary(results, fixture))

    results.zero("VALID_STATE_MISSED")

    # fresh hostile-input matrix
    for field in HOSTILE_INTENT_FIELDS:
        for index, value in enumerate(HOSTILE_SCALARS):
            run_case(results, "FRESH-INTENT-%s-%02d" % (field, index), FRESH,
                     _hostile_intent_case(results, fixture, field, index,
                                          value))
    for index, value in enumerate(HOSTILE_SCALARS):
        run_case(results, "FRESH-HANDLE-%02d" % index, FRESH,
                 _hostile_handle_case(results, fixture, index, value))
    for index, value in enumerate(HOSTILE_SCALARS[:12]):
        run_case(results, "FRESH-SUMMARY-%02d" % index, FRESH,
                 _hostile_summary_case(results, fixture, index, value))
    for index, value in enumerate(NON_CLOSED):
        run_case(results, "FRESH-CLOSED-DOC-%02d" % index, FRESH,
                 _closed_document_case(index, value))
    run_case(results, "FRESH-CLOSED-DOC-CYCLE", FRESH,
             _closed_document_case(99, _cyclic()))
    for index, value in enumerate(HOSTILE_SCALARS[:16]):
        run_case(results, "FRESH-EVIDENCE-ID-%02d" % index, FRESH,
                 _evidence_id_case(results, fixture, index, value))
    for op in WIRE.OPS:
        for index, arg in enumerate(HOSTILE_ARGS):
            run_case(results, "FRESH-OP-%s-%d" % (op, index), FRESH,
                     _op_totality_case(results, fixture, op, index, arg))
    for index, value in enumerate(TIMESTAMPS):
        run_case(results, "FRESH-TIMESTAMP-%02d" % index, FRESH,
                 _timestamp_case(index, value))
    for index, (value, expected) in enumerate(TOKENS):
        run_case(results, "FRESH-TOKEN-%02d" % index, FRESH,
                 _token_case(index, value, expected))

    run_case(results, "BOUND-SHADOW-COUNTERS", BOUNDARIES,
             lambda: boundary_shadow_counters(results, fixture))
    run_case(results, "BOUND-NO-STATE-INJECTION", BOUNDARIES,
             lambda: boundary_no_state_injection(results, fixture))
    run_case(results, "BOUND-VERSION-MONOTONIC", BOUNDARIES,
             lambda: boundary_version_monotonic(results, fixture))
    run_case(results, "BOUND-NO-LIVE-EXECUTION", BOUNDARIES,
             lambda: boundary_no_live_execution(results, fixture))
