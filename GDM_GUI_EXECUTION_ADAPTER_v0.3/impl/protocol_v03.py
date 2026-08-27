"""GDM GUI Execution Adapter v0.3 — authenticated IPC protocol.

A pure, total wire protocol shared by the client and the owner service. It
holds no authority: it frames, canonicalizes, MACs, and validates bytes.

Wire format: a 4-byte unsigned big-endian length prefix N (0 < N <=
MAX_FRAME) followed by exactly N bytes of canonical JSON (the envelope).

Envelope fields (request):
    V    protocol version (exact string)
    SID  session id (opaque hex issued by the service)
    RID  request id / nonce (hex, unique per request within a session)
    SEQ  monotonic client sequence (strictly increasing int)
    OP   operation name (closed ASCII token)
    ARG  closed argument document
    MAC  hex HMAC over canonical(envelope without MAC) with the session key

Envelope fields (response): V, SID, RID (echoes the request), SEQ (server
monotonic), STATUS ("OK"/"REFUSED"), RESULT (closed doc) or CODES (list of
typed refusal codes), MAC.

Binding and replay defenses live in the service, which tracks the last client
SEQ and a spent-nonce set and re-checks the MAC and SID on every frame; the
protocol module only guarantees that a tampered or truncated frame is a typed
refusal, never a crash or hang.
"""

import struct

import gui_core_v03 as CORE

PROTOCOL_VERSION = "GDM_GUI_V03_IPC/1"

MAX_FRAME = CORE.MAX_BYTES_LEN
LEN_PREFIX = 4

FRAME_INVALID = CORE.FRAME_INPUT_INVALID
ENVELOPE_INVALID = "ENVELOPE_INVALID"
MAC_INVALID = "ENVELOPE_MAC_INVALID"

STATUS_OK = "OK"
STATUS_REFUSED = "REFUSED"

REQUEST_KEYS = ("V", "SID", "RID", "SEQ", "OP", "ARG", "MAC")
RESPONSE_KEYS_OK = ("V", "SID", "RID", "SEQ", "STATUS", "RESULT", "MAC")
RESPONSE_KEYS_REFUSED = ("V", "SID", "RID", "SEQ", "STATUS", "CODES", "MAC")

# closed set of operations the service accepts
OPS = (
    "OPEN_SESSION", "DISCOVER", "OBSERVE", "DRAFT", "SUBMIT_FOR_REVIEW",
    "APPROVE", "ISSUE_CAPABILITY", "EXECUTE", "VERIFY", "SNAPSHOT",
    "STATUS", "LIVE_ACTION_PERMITTED", "EVIDENCE_RECORD",
    "VERIFY_EVIDENCE", "VERIFY_PAIR_DOCUMENTS", "PROMOTE_TO_AUTHORITY",
)


# ---------------------------------------------------------------------------
# framing

def encode_frame(payload_bytes):
    if type(payload_bytes) is not bytes:
        raise CORE.Refusal(FRAME_INVALID + ":PAYLOAD_TYPE")
    n = len(payload_bytes)
    if n == 0 or n > MAX_FRAME:
        raise CORE.Refusal(FRAME_INVALID + ":LENGTH")
    return struct.pack(">I", n) + payload_bytes


def read_frame(read_exactly):
    """Read one frame using ``read_exactly(n) -> bytes`` (which must return
    exactly n bytes or fewer on EOF). Returns the payload bytes, or raises a
    typed Refusal on truncation, EOF, zero/oversize length. Never hangs on a
    bounded reader; never calls hostile code."""
    header = read_exactly(LEN_PREFIX)
    if type(header) is not bytes:
        raise CORE.Refusal(FRAME_INVALID + ":READER_TYPE")
    if len(header) == 0:
        raise CORE.Refusal(FRAME_INVALID + ":EOF")
    if len(header) != LEN_PREFIX:
        raise CORE.Refusal(FRAME_INVALID + ":SHORT_HEADER")
    (n,) = struct.unpack(">I", header)
    if n == 0:
        raise CORE.Refusal(FRAME_INVALID + ":ZERO_LENGTH")
    if n > MAX_FRAME:
        raise CORE.Refusal(FRAME_INVALID + ":OVERSIZE")
    payload = read_exactly(n)
    if type(payload) is not bytes or len(payload) != n:
        raise CORE.Refusal(FRAME_INVALID + ":TRUNCATED_BODY")
    return payload


def decode_envelope(payload_bytes):
    """Parse a payload into a plain closed dict, or raise a typed Refusal.
    Rejects invalid UTF-8, malformed JSON, non-object roots, and any value
    outside the closed document contract."""
    import json
    if type(payload_bytes) is not bytes:
        raise CORE.Refusal(ENVELOPE_INVALID + ":TYPE")
    try:
        text = payload_bytes.decode("utf-8")
    except Exception:
        raise CORE.Refusal(ENVELOPE_INVALID + ":UTF8")
    try:
        obj = json.loads(text)
    except Exception:
        raise CORE.Refusal(ENVELOPE_INVALID + ":JSON")
    if type(obj) is not dict:
        raise CORE.Refusal(ENVELOPE_INVALID + ":NOT_OBJECT")
    code = CORE.check_closed_document(obj, ENVELOPE_INVALID)
    if code:
        raise CORE.Refusal(code)
    return obj


# ---------------------------------------------------------------------------
# envelope MAC

def _mac_over(envelope, session_key):
    body = dict((k, v) for k, v in envelope.items() if k != "MAC")
    return CORE.mac_hex(session_key, CORE.canonical(body))


def encode_request(session_key, sid, rid, seq, op, arg):
    if not (CORE.exact_nonempty_str(sid) and CORE.exact_nonempty_str(rid)):
        raise CORE.Refusal(ENVELOPE_INVALID + ":IDS")
    if not CORE.exact_int(seq) or seq < 0:
        raise CORE.Refusal(ENVELOPE_INVALID + ":SEQ")
    if op not in OPS:
        raise CORE.Refusal(ENVELOPE_INVALID + ":OP")
    code = CORE.check_closed_document(arg, ENVELOPE_INVALID)
    if code:
        raise CORE.Refusal(code)
    env = {"V": PROTOCOL_VERSION, "SID": sid, "RID": rid, "SEQ": seq,
           "OP": op, "ARG": arg}
    env["MAC"] = _mac_over(env, session_key)
    return encode_frame(CORE.canonical(env))


def verify_request(envelope, session_key):
    """Total. Returns the envelope if its shape and MAC are valid, else
    raises a typed Refusal. Does NOT check SID/SEQ/nonce policy — that is the
    service's stateful responsibility."""
    if tuple(sorted(envelope.keys())) != tuple(sorted(REQUEST_KEYS)):
        raise CORE.Refusal(ENVELOPE_INVALID + ":REQUEST_SHAPE")
    if envelope["V"] != PROTOCOL_VERSION:
        raise CORE.Refusal(ENVELOPE_INVALID + ":VERSION")
    if not CORE.exact_nonempty_str(envelope["SID"]):
        raise CORE.Refusal(ENVELOPE_INVALID + ":SID")
    if not CORE.exact_nonempty_str(envelope["RID"]):
        raise CORE.Refusal(ENVELOPE_INVALID + ":RID")
    if not CORE.exact_int(envelope["SEQ"]) or envelope["SEQ"] < 0:
        raise CORE.Refusal(ENVELOPE_INVALID + ":SEQ")
    if envelope["OP"] not in OPS:
        raise CORE.Refusal(ENVELOPE_INVALID + ":OP")
    if type(envelope["ARG"]) is not dict:
        raise CORE.Refusal(ENVELOPE_INVALID + ":ARG")
    if not CORE.exact_nonempty_str(envelope["MAC"], 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":MAC_SHAPE")
    if not CORE.mac_equal(envelope["MAC"], _mac_over(envelope, session_key)):
        raise CORE.Refusal(MAC_INVALID)
    return envelope


def encode_response_ok(session_key, sid, rid, seq, result):
    env = {"V": PROTOCOL_VERSION, "SID": sid, "RID": rid, "SEQ": seq,
           "STATUS": STATUS_OK, "RESULT": result}
    env["MAC"] = _mac_over(env, session_key)
    return encode_frame(CORE.canonical(env))


def encode_response_refused(session_key, sid, rid, seq, codes):
    env = {"V": PROTOCOL_VERSION, "SID": sid, "RID": rid, "SEQ": seq,
           "STATUS": STATUS_REFUSED, "CODES": list(codes)}
    env["MAC"] = _mac_over(env, session_key)
    return encode_frame(CORE.canonical(env))


def verify_response(envelope, session_key, expect_sid, expect_rid):
    """Total. Verify the response shape, version, MAC, and that it is bound to
    the exact request (SID and RID). Returns (status, payload)."""
    keys = tuple(sorted(envelope.keys()))
    if keys not in (tuple(sorted(RESPONSE_KEYS_OK)),
                    tuple(sorted(RESPONSE_KEYS_REFUSED))):
        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SHAPE")
    if envelope["V"] != PROTOCOL_VERSION:
        raise CORE.Refusal(ENVELOPE_INVALID + ":VERSION")
    if envelope["SID"] != expect_sid:
        raise CORE.Refusal(ENVELOPE_INVALID + ":SID_BINDING")
    if envelope["RID"] != expect_rid:
        raise CORE.Refusal(ENVELOPE_INVALID + ":RID_BINDING")
    if not CORE.exact_nonempty_str(envelope["MAC"], 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":MAC_SHAPE")
    if not CORE.mac_equal(envelope["MAC"], _mac_over(envelope, session_key)):
        raise CORE.Refusal(MAC_INVALID)
    status = envelope["STATUS"]
    if status == STATUS_OK:
        return status, envelope["RESULT"]
    if status == STATUS_REFUSED:
        return status, envelope["CODES"]
    raise CORE.Refusal(ENVELOPE_INVALID + ":STATUS")
