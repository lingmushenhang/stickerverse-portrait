"""GDM GUI Execution Adapter v0.4 — total, bounded, deadline-bearing IPC wire.

A pure protocol module shared by the caller and the owner service. It holds no
authority: it frames, canonicalizes, MACs and validates bytes, and it enforces
deadlines on every read and write.

Wire format: 4-byte unsigned big-endian length prefix N (0 < N <= MAX_FRAME)
followed by exactly N bytes of canonical JSON.

v0.4 corrections against the independent v0.3 taxonomy:

* FT-036 — the response verifier now type-checks and enforces a strictly
  monotonic response sequence bound to the session EPOCH. A replayed or
  low-sequence response is a typed refusal.
* FT-037 — the decoder rejects duplicate JSON object members instead of
  silently taking last-key semantics, so wire identity is unambiguous.
* FT-038 — every read is deadline-bounded with an overall operation deadline,
  so a truncated body on a still-open transport cannot hang the owner.
* FT-039 — the client applies the same deadline to a silent peer and returns a
  typed timeout instead of blocking forever.
"""

import json
import socket
import struct
import time

import core_v04 as CORE

PROTOCOL_VERSION = "GDM_GUI_V04_IPC/1"

MAX_FRAME = 1 << 20
LEN_PREFIX = 4

FRAME_INVALID = CORE.FRAME_INPUT_INVALID
ENVELOPE_INVALID = "ENVELOPE_INVALID"
MAC_INVALID = "ENVELOPE_MAC_INVALID"
DEADLINE_EXCEEDED = "IPC_DEADLINE_EXCEEDED"
PEER_CLOSED = "IPC_PEER_CLOSED"

STATUS_OK = "OK"
STATUS_REFUSED = "REFUSED"

REQUEST_KEYS = ("V", "EPOCH", "SID", "RID", "SEQ", "OP", "ARG", "IDEM", "MAC")
RESPONSE_KEYS_OK = ("V", "EPOCH", "SID", "RID", "SEQ", "STATUS", "RESULT", "MAC")
RESPONSE_KEYS_REFUSED = ("V", "EPOCH", "SID", "RID", "SEQ", "STATUS", "CODES",
                         "MAC")

# closed set of operations the service accepts
OPS = (
    "STATUS", "DISCOVER", "OBSERVE", "DRAFT", "SUBMIT_FOR_REVIEW",
    "APPROVE", "ISSUE_CAPABILITY", "EXECUTE", "VERIFY", "SNAPSHOT",
    "LIVE_ACTION_PERMITTED", "EVIDENCE_RECORD", "VERIFY_EVIDENCE",
    "VERIFY_PAIR_DOCUMENTS", "PROMOTE_TO_AUTHORITY", "RECOVERY_STATE",
)

DEFAULT_DEADLINE_S = 10.0


# ---------------------------------------------------------------------------
# deadline-bounded transport

class Deadline(object):
    """Monotonic operation deadline. Total: never blocks past `remaining`."""

    __slots__ = ("_end",)

    def __init__(self, seconds=DEFAULT_DEADLINE_S):
        self._end = time.monotonic() + float(seconds)

    def remaining(self):
        return self._end - time.monotonic()

    def expired(self):
        return self.remaining() <= 0.0


def send_frame(sock, payload_bytes, deadline):
    """Write one framed payload under a deadline (FT-038/FT-039)."""
    if type(payload_bytes) is not bytes:
        raise CORE.Refusal(FRAME_INVALID + ":PAYLOAD_TYPE")
    n = len(payload_bytes)
    if n == 0 or n > MAX_FRAME:
        raise CORE.Refusal(FRAME_INVALID + ":LENGTH")
    data = struct.pack(">I", n) + payload_bytes
    view = memoryview(data)
    while view:
        rem = deadline.remaining()
        if rem <= 0:
            raise CORE.Refusal(DEADLINE_EXCEEDED + ":WRITE")
        sock.settimeout(rem)
        try:
            sent = sock.send(view)
        except socket.timeout:
            raise CORE.Refusal(DEADLINE_EXCEEDED + ":WRITE")
        except (BrokenPipeError, ConnectionResetError):
            raise CORE.Refusal(PEER_CLOSED + ":WRITE")
        except OSError:
            raise CORE.Refusal(FRAME_INVALID + ":WRITE_OS")
        if sent == 0:
            raise CORE.Refusal(PEER_CLOSED + ":WRITE")
        view = view[sent:]


def _recv_exactly(sock, n, deadline):
    buf = b""
    while len(buf) < n:
        rem = deadline.remaining()
        if rem <= 0:
            raise CORE.Refusal(DEADLINE_EXCEEDED + ":READ")
        sock.settimeout(rem)
        try:
            chunk = sock.recv(n - len(buf))
        except socket.timeout:
            raise CORE.Refusal(DEADLINE_EXCEEDED + ":READ")
        except (ConnectionResetError, BrokenPipeError):
            raise CORE.Refusal(PEER_CLOSED + ":READ")
        except OSError:
            raise CORE.Refusal(FRAME_INVALID + ":READ_OS")
        if not chunk:
            raise CORE.Refusal(PEER_CLOSED + ":EOF")
        buf += chunk
    return buf


def recv_frame(sock, deadline):
    """Read exactly one frame under a deadline. A truncated body on a still
    open transport raises DEADLINE_EXCEEDED instead of hanging (FT-038)."""
    header = _recv_exactly(sock, LEN_PREFIX, deadline)
    (n,) = struct.unpack(">I", header)
    if n == 0:
        raise CORE.Refusal(FRAME_INVALID + ":ZERO_LENGTH")
    if n > MAX_FRAME:
        raise CORE.Refusal(FRAME_INVALID + ":OVERSIZE")
    return _recv_exactly(sock, n, deadline)


# ---------------------------------------------------------------------------
# strict decoding: duplicate members are refused (FT-037)

def _no_duplicate_pairs(pairs):
    seen = set()
    out = {}
    for k, v in pairs:
        if k in seen:
            raise ValueError("duplicate member")
        seen.add(k)
        out[k] = v
    return out


def decode_envelope(payload_bytes):
    """Parse a payload into a plain closed dict, or raise a typed Refusal.
    Rejects invalid UTF-8, malformed JSON, DUPLICATE OBJECT MEMBERS (FT-037),
    non-object roots, and any value outside the closed document contract."""
    if type(payload_bytes) is not bytes:
        raise CORE.Refusal(ENVELOPE_INVALID + ":TYPE")
    try:
        text = payload_bytes.decode("utf-8")
    except Exception:
        raise CORE.Refusal(ENVELOPE_INVALID + ":UTF8")
    try:
        obj = json.loads(text, object_pairs_hook=_no_duplicate_pairs)
    except ValueError as exc:
        if "duplicate member" in str(exc):
            raise CORE.Refusal(ENVELOPE_INVALID + ":DUPLICATE_MEMBER")
        raise CORE.Refusal(ENVELOPE_INVALID + ":JSON")
    except Exception:
        raise CORE.Refusal(ENVELOPE_INVALID + ":JSON")
    if type(obj) is not dict:
        raise CORE.Refusal(ENVELOPE_INVALID + ":NOT_OBJECT")
    code = CORE.check_closed_document(obj, ENVELOPE_INVALID)
    if code:
        raise CORE.Refusal(code)
    return obj


# ---------------------------------------------------------------------------
# envelope MAC and binding

def _mac_over(envelope, session_key):
    body = dict((k, v) for k, v in envelope.items() if k != "MAC")
    return CORE.mac_hex(session_key, CORE.canonical(body))


def encode_request(session_key, epoch, sid, rid, seq, op, arg, idem):
    if not (CORE.exact_nonempty_str(sid) and CORE.exact_nonempty_str(rid)):
        raise CORE.Refusal(ENVELOPE_INVALID + ":IDS")
    if not CORE.exact_int(seq) or seq < 0:
        raise CORE.Refusal(ENVELOPE_INVALID + ":SEQ")
    if not CORE.exact_int(epoch) or epoch < 0:
        raise CORE.Refusal(ENVELOPE_INVALID + ":EPOCH")
    if op not in OPS:
        raise CORE.Refusal(ENVELOPE_INVALID + ":OP")
    if not CORE.exact_nonempty_str(idem, 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":IDEM")
    CORE.require_closed_document(arg, ENVELOPE_INVALID)
    env = {"V": PROTOCOL_VERSION, "EPOCH": epoch, "SID": sid, "RID": rid,
           "SEQ": seq, "OP": op, "ARG": arg, "IDEM": idem}
    env["MAC"] = _mac_over(env, session_key)
    return CORE.canonical(env)


def verify_request(envelope, session_key):
    """Total. Shape, version, id types, op membership and MAC. Session/epoch/
    sequence/nonce policy is the service's stateful responsibility."""
    if tuple(sorted(envelope.keys())) != tuple(sorted(REQUEST_KEYS)):
        raise CORE.Refusal(ENVELOPE_INVALID + ":REQUEST_SHAPE")
    if envelope["V"] != PROTOCOL_VERSION:
        raise CORE.Refusal(ENVELOPE_INVALID + ":VERSION")
    if not CORE.exact_int(envelope["EPOCH"]) or envelope["EPOCH"] < 0:
        raise CORE.Refusal(ENVELOPE_INVALID + ":EPOCH")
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
    if not CORE.exact_nonempty_str(envelope["IDEM"], 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":IDEM")
    if not CORE.exact_nonempty_str(envelope["MAC"], 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":MAC_SHAPE")
    if not CORE.mac_equal(envelope["MAC"], _mac_over(envelope, session_key)):
        raise CORE.Refusal(MAC_INVALID)
    return envelope


def encode_response_ok(session_key, epoch, sid, rid, seq, result):
    env = {"V": PROTOCOL_VERSION, "EPOCH": epoch, "SID": sid, "RID": rid,
           "SEQ": seq, "STATUS": STATUS_OK, "RESULT": result}
    env["MAC"] = _mac_over(env, session_key)
    return CORE.canonical(env)


def encode_response_refused(session_key, epoch, sid, rid, seq, codes):
    env = {"V": PROTOCOL_VERSION, "EPOCH": epoch, "SID": sid, "RID": rid,
           "SEQ": seq, "STATUS": STATUS_REFUSED, "CODES": list(codes)}
    env["MAC"] = _mac_over(env, session_key)
    return CORE.canonical(env)


def verify_response(envelope, session_key, expect_epoch, expect_sid,
                    expect_rid, min_seq):
    """Total. Verify shape, version, MAC, exact request binding (SID/RID),
    session EPOCH, and a STRICTLY MONOTONIC, type-checked response sequence
    (FT-036). Returns (status, payload, seq)."""
    keys = tuple(sorted(envelope.keys()))
    if keys not in (tuple(sorted(RESPONSE_KEYS_OK)),
                    tuple(sorted(RESPONSE_KEYS_REFUSED))):
        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SHAPE")
    if envelope["V"] != PROTOCOL_VERSION:
        raise CORE.Refusal(ENVELOPE_INVALID + ":VERSION")
    if not CORE.exact_int(envelope["EPOCH"]):
        raise CORE.Refusal(ENVELOPE_INVALID + ":EPOCH_TYPE")
    if envelope["EPOCH"] != expect_epoch:
        raise CORE.Refusal(ENVELOPE_INVALID + ":EPOCH_BINDING")
    if envelope["SID"] != expect_sid:
        raise CORE.Refusal(ENVELOPE_INVALID + ":SID_BINDING")
    if envelope["RID"] != expect_rid:
        raise CORE.Refusal(ENVELOPE_INVALID + ":RID_BINDING")
    if not CORE.exact_int(envelope["SEQ"]):
        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SEQ_TYPE")
    if envelope["SEQ"] <= min_seq:
        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SEQ_NOT_MONOTONIC")
    if not CORE.exact_nonempty_str(envelope["MAC"], 128):
        raise CORE.Refusal(ENVELOPE_INVALID + ":MAC_SHAPE")
    if not CORE.mac_equal(envelope["MAC"], _mac_over(envelope, session_key)):
        raise CORE.Refusal(MAC_INVALID)
    status = envelope["STATUS"]
    if status == STATUS_OK:
        return status, envelope["RESULT"], envelope["SEQ"]
    if status == STATUS_REFUSED:
        return status, envelope["CODES"], envelope["SEQ"]
    raise CORE.Refusal(ENVELOPE_INVALID + ":STATUS")
