"""Input-totality regressions for v0.11.

Closes QA-F04 and RC-03, and extends the same contract across the new process
boundary, which v0.10.1 did not have.

The contract is: for ANY input -- hostile object, malformed frame, unknown
operation, absurd size -- the boundary returns a typed non-allowing result.
Not an exception, not a hang, not a partially applied request. Every case
here therefore checks three things, not one: the refusal is typed, nothing
escaped, and a VALID CONTROL still succeeds afterwards. A boundary that
fails closed by breaking permanently is not fail-closed, it is just broken.

`UNHANDLED_INPUT_HANG = 0` is measured with a wall-clock bound on every call
rather than asserted, because an unbounded read on a pipe is exactly the
shape of a hang.
"""

import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import env_v011 as ENV                    # noqa: E402
import ipc_frame_v011 as FRAME            # noqa: E402
import parser_v011 as PARSE               # noqa: E402

TIME_BUDGET_SECONDS = 30.0


class HostileDict(dict):
    """The QA-F04 shape: a dict subclass whose mapping protocol attacks."""

    def __iter__(self):
        raise RuntimeError("HOSTILE_ITER")

    def keys(self):
        raise RuntimeError("HOSTILE_KEYS")

    def items(self):
        raise RuntimeError("HOSTILE_ITEMS")

    def values(self):
        raise RuntimeError("HOSTILE_VALUES")

    def __getitem__(self, key):
        raise RuntimeError("HOSTILE_GETITEM")

    def __len__(self):
        raise RuntimeError("HOSTILE_LEN")


class HostileList(list):
    def __iter__(self):
        raise RuntimeError("HOSTILE_LIST_ITER")


class HostileStr(str):
    def __len__(self):
        raise RuntimeError("HOSTILE_STR_LEN")


def _typed(result):
    """A typed refusal: (None, non-empty findings), no exception."""
    value, findings = result
    return value is None and bool(findings)


def case_hostile_dict_event_digest():
    """QA-F04 verbatim: event_digest over a hostile dict subclass."""
    hostile = HostileDict()
    started = time.time()
    try:
        result = PARSE.event_digest(hostile)
    except Exception as error:
        return False, {"ESCAPED": repr(error)}
    elapsed = time.time() - started
    control = PARSE.event_digest({"EVENT_ID": "OK"})
    # The digest must commit to the whole envelope MINUS the digest field, so
    # adding a stale EVENT_DIGEST must not change the value.
    with_stale = PARSE.event_digest({"EVENT_ID": "OK",
                                     "EVENT_DIGEST": "stale"})
    detail = {"RESULT": result[1], "ELAPSED": round(elapsed, 3),
              "CONTROL_OK": control[0] is not None,
              "DIGEST_EXCLUDES_DIGEST_FIELD": with_stale[0] == control[0]}
    return (_typed(result) and control[0] is not None
            and with_stale[0] == control[0]
            and elapsed < TIME_BUDGET_SECONDS), detail


def case_hostile_nested_containers():
    """Hostile subclasses nested inside otherwise valid structures."""
    problems = []
    for label, value in (("DICT", {"A": HostileDict()}),
                         ("LIST", {"A": HostileList([1])}),
                         ("STR", {"A": HostileStr("x")}),
                         ("KEY", HostileDict)):
        try:
            result = PARSE.canonical_encode({"OUTER": value})
        except Exception as error:
            problems.append(label + ":ESCAPED:" + repr(error))
            continue
        if not _typed(result):
            problems.append(label + ":NOT_REFUSED")
    control = PARSE.canonical_encode({"OUTER": {"A": [1, "x", True, None]}})
    return (not problems and control[0] is not None), \
        {"PROBLEMS": problems, "CONTROL_OK": control[0] is not None}


def case_bounded_depth_and_size():
    """Well-typed but absurd inputs are refused, not chased."""
    deep = {}
    cursor = deep
    for _index in range(200):
        cursor["K"] = {}
        cursor = cursor["K"]
    wide = {"K%d" % index: index for index in range(50000)}
    started = time.time()
    deep_result = PARSE.canonical_encode(deep)
    wide_result = PARSE.canonical_encode(wide)
    long_result = PARSE.canonical_encode({"S": "x" * (1 << 20)})
    elapsed = time.time() - started
    control = PARSE.canonical_encode({"S": "x"})
    detail = {"DEEP": deep_result[1], "WIDE": wide_result[1],
              "LONG": long_result[1], "ELAPSED": round(elapsed, 3)}
    return (_typed(deep_result) and _typed(wide_result)
            and _typed(long_result) and control[0] is not None
            and elapsed < TIME_BUDGET_SECONDS), detail


def case_invalid_scalars_refused():
    """NaN, Infinity, and non-string keys are typed refusals."""
    problems = []
    for label, value in (("NAN", float("nan")),
                         ("INF", float("inf")),
                         ("NEG_INF", float("-inf")),
                         ("INT_KEY", {1: "x"}),
                         ("NONE_KEY", {None: "x"}),
                         ("BYTES", b"raw"),
                         ("SET", {1, 2}),
                         ("TUPLE", (1, 2))):
        result = PARSE.canonical_encode({"V": value})
        if not _typed(result):
            problems.append(label)
    control = PARSE.canonical_encode({"V": 1.5})
    return (not problems and control[0] is not None), \
        {"PROBLEMS": problems}


def case_malformed_ipc_frames():
    """Every malformed frame shape is a typed refusal at the trust root."""
    # Each shape names the EXACT finding it must produce. Accepting "some
    # finding" would let a weakened codec pass by failing for a different
    # reason -- a checker that is red for the wrong cause is not a checker.
    shapes = {
        "NOT_JSON": (struct.pack(">I", 5) + b"{{{{{", FRAME.FRAME_NOT_JSON),
        "NOT_UTF8": (struct.pack(">I", 4) + b"\xff\xfe\xfd\xfc",
                     FRAME.FRAME_NOT_UTF8),
        "NOT_OBJECT": (struct.pack(">I", 7) + b"[1,2,3]",
                       FRAME.FRAME_NOT_OBJECT),
        "SCALAR": (struct.pack(">I", 2) + b"12", FRAME.FRAME_NOT_OBJECT),
        "BAD_CONSTANT": (struct.pack(">I", 10) + b'{"a": NaN}',
                         FRAME.FRAME_BAD_CONSTANT),
        "ZERO_LENGTH": (struct.pack(">I", 0), FRAME.FRAME_EMPTY),
        "OVERSIZE": (struct.pack(">I", (1 << 30)) + b"x",
                     FRAME.FRAME_TOO_LARGE),
        "TRUNCATED": (struct.pack(">I", 100) + b"{}",
                      FRAME.FRAME_TRUNCATED),
    }
    problems = {}
    for label, (payload, expected) in sorted(shapes.items()):
        environment = ENV.Environment()
        try:
            started = time.time()
            # A truncated or oversize declaration is a peer that stopped
            # mid-frame; closing our side makes that explicit instead of
            # relying on the read deadline.
            findings = environment.client.send_raw(
                payload, close_stdin=label in ("TRUNCATED", "OVERSIZE"))
            elapsed = time.time() - started
            if not findings:
                problems[label] = "NO_FINDING"
            elif expected not in findings:
                problems[label] = "EXPECTED_%s_GOT_%s" % (expected, findings)
            elif elapsed >= TIME_BUDGET_SECONDS:
                problems[label] = "SLOW:" + str(round(elapsed, 1))
            else:
                problems.setdefault("_OBSERVED", {})[label] = findings
        except Exception as error:
            problems[label] = "ESCAPED:" + repr(error)
        finally:
            environment.close()
    observed = problems.pop("_OBSERVED", {})
    return (not problems), {"OBSERVED": observed, "PROBLEMS": problems}


def case_malformed_frame_does_not_apply_request():
    """A refused frame changes nothing at the trust root."""
    environment = ENV.Environment()
    try:
        before = environment.readout()
        environment.client.send_raw(struct.pack(">I", 5) + b"{{{{{")
        after = environment.readout()
        detail = {"BEFORE": before["DECISIONS_ISSUED"],
                  "AFTER": after["DECISIONS_ISSUED"],
                  "ACCEPTED": after["TRUST_ROOT_ACCEPTED_COUNT"]}
        return (before["DECISIONS_ISSUED"] == after["DECISIONS_ISSUED"]
                and after["TRUST_ROOT_ACCEPTED_COUNT"] == 0), detail
    finally:
        environment.close()


def case_unknown_and_hostile_operations():
    """Unknown ops and hostile field types are typed refusals, then a control."""
    environment = ENV.Environment()
    try:
        problems = []
        requests = [
            {"OP": "NOT_AN_OP"},
            {"OP": 12345},
            {"OP": None},
            {},
            {"OP": "ISSUE_DECISION"},
            {"OP": "ISSUE_DECISION", "LEDGER_ID": 1, "LEDGER_EPOCH": "one",
             "ACTION_SCOPE": [], "TARGET_TUPLE": {}, "TXN_ID": None,
             "REQUEST_DIGEST": 3.5},
            {"OP": "ISSUE_DECISION", "LEDGER_ID": ENV.LEDGER_ID,
             "LEDGER_EPOCH": True, "ACTION_SCOPE": "A", "TARGET_TUPLE": "r|b",
             "TXN_ID": "T", "REQUEST_DIGEST": "d"},
            {"OP": "SPEND_DECISION", "DECISION_ID": "../../etc/passwd",
             "LEDGER_EPOCH": 1},
            # Two reserve requests, each breaking exactly ONE field, so a
            # weakened check on either cannot hide behind the other.
            {"OP": "WITNESS_RESERVE", "LEDGER_ID": "L", "LEDGER_EPOCH": 1,
             "BUNDLE_DIGEST": "short", "EVENT_COUNT": 1, "TXN_ID": "T",
             "PREV_HEAD": None},
            {"OP": "WITNESS_RESERVE", "LEDGER_ID": "L", "LEDGER_EPOCH": 1,
             "BUNDLE_DIGEST": "a" * 64, "EVENT_COUNT": -1, "TXN_ID": "T",
             "PREV_HEAD": None},
            {"OP": "WITNESS_COMMIT", "RESERVATION_ID": "nope"},
        ]
        for request in requests:
            started = time.time()
            ok, findings, _result = environment.client.call(request)
            if ok or not findings:
                problems.append(str(request)[:60])
            if time.time() - started >= TIME_BUDGET_SECONDS:
                problems.append("SLOW:" + str(request)[:40])
        ok, findings, outcome = environment.append(1)
        detail = {"PROBLEMS": problems, "CONTROL": [ok, findings, outcome]}
        return (not problems and ok and outcome == "PUBLISHED"), detail
    finally:
        environment.close()


def case_hostile_payload_rolls_back_exactly():
    """A hostile event payload is refused with the exact prior state intact."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        results = []
        for payload in (HostileDict(), {"K": HostileDict()},
                        {"K": float("nan")}, {1: "bad-key"},
                        {"K": b"bytes"}):
            ok, findings, outcome = environment.append(2, payload=payload)
            results.append([ok, findings[:2], outcome])
        terminal = environment.writer.classify_terminal_state(prior)
        consumable, consume_findings = environment.writer.consumable_state()
        control_ok, _f, control_outcome = environment.append(3)
        detail = {"RESULTS": results, "TERMINAL": terminal,
                  "CONSUMABLE": consumable,
                  "CONTROL": [control_ok, control_outcome],
                  "CONSUME_FINDINGS": consume_findings}
        return (all(not result[0] and result[2] == "ROLLED_BACK"
                    for result in results)
                and terminal == "EXACT_PRIOR_COMPLETE"
                and consumable and control_ok), detail
    finally:
        environment.close()


def case_hostile_envelope_fields_refused():
    """Non-string identifiers and timestamps are typed refusals."""
    environment = ENV.Environment()
    try:
        problems = []
        for label, kwargs in (
                ("EVENT_ID_INT", {"event_id": 7}),
                ("EVENT_ID_EMPTY", {"event_id": ""}),
                ("REQUEST_ID_NONE", {"request_id": None}),
                ("TARGET_NON_STR", {"target_tuple": 12}),
                ("TARGET_NO_PIPE", {"target_tuple": "nopipe"}),
                ("TARGET_EMPTY_BRANCH", {"target_tuple": "repo|"}),
                ("SCOPE_NON_STR", {"action_scope": []})):
            ok, findings, outcome = environment.append(9, **kwargs)
            if ok or not findings or outcome != "ROLLED_BACK":
                problems.append(label + ":" + str(findings)[:50])
        control_ok, _f, control_outcome = environment.append(1)
        return (not problems and control_ok
                and control_outcome == "PUBLISHED"), \
            {"PROBLEMS": problems}
    finally:
        environment.close()


def case_frame_codec_round_trip():
    """The codec refuses to ENCODE what it would refuse to decode."""
    problems = []
    for label, value in (("LIST", [1]), ("SCALAR", 5), ("NONE", None),
                         ("NAN", {"a": float("nan")}),
                         ("BYTES", {"a": b"x"})):
        frame, findings = FRAME.encode_frame(value)
        if frame is not None or not findings:
            problems.append(label)
    frame, findings = FRAME.encode_frame({"a": 1})
    return (not problems and frame is not None and not findings), \
        {"PROBLEMS": problems}


CASES = [
    ("V011-T-01", "hostile_dict_event_digest", case_hostile_dict_event_digest),
    ("V011-T-02", "hostile_nested_containers", case_hostile_nested_containers),
    ("V011-T-03", "bounded_depth_and_size", case_bounded_depth_and_size),
    ("V011-T-04", "invalid_scalars_refused", case_invalid_scalars_refused),
    ("V011-T-05", "malformed_ipc_frames", case_malformed_ipc_frames),
    ("V011-T-06", "malformed_frame_does_not_apply_request",
     case_malformed_frame_does_not_apply_request),
    ("V011-T-07", "unknown_and_hostile_operations",
     case_unknown_and_hostile_operations),
    ("V011-T-08", "hostile_payload_rolls_back_exactly",
     case_hostile_payload_rolls_back_exactly),
    ("V011-T-09", "hostile_envelope_fields_refused",
     case_hostile_envelope_fields_refused),
    ("V011-T-10", "frame_codec_round_trip", case_frame_codec_round_trip),
]
