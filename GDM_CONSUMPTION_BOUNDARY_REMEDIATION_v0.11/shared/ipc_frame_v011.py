"""Strict, fail-closed framing for the v0.11 caller <-> trust-root boundary.

The taxonomy's RC-03 (NON_TOTAL_HOSTILE_OBJECT_HANDLING) applies with extra
force to a process boundary: the bytes on the pipe are fully hostile in BOTH
directions. A malformed frame must produce a typed refusal on the reading
side and must never raise, hang, or be partially interpreted.

Frame format (deliberately boring and unambiguous):

    4-byte big-endian unsigned payload length | payload bytes

Rules enforced here:
  * length must be > 0 and <= MAX_FRAME_BYTES (no unbounded allocation);
  * payload must be valid UTF-8 (strict, no surrogates, no replacement);
  * payload must be a JSON OBJECT at the top level -- not a list, scalar,
    or NaN/Infinity;
  * decoding uses `parse_constant` to reject NaN/Infinity, which json
    otherwise accepts silently;
  * a short read (peer died mid-frame) is EOF, not a hang or a partial dict.

This module holds NO key material and NO authority. It is imported by both
sides on purpose: a shared codec is not a shared capability.
"""

import json
import struct

MAX_FRAME_BYTES = 1 << 20

FRAME_TOO_LARGE = "IPC_FRAME_TOO_LARGE"
FRAME_EMPTY = "IPC_FRAME_EMPTY"
FRAME_TRUNCATED = "IPC_FRAME_TRUNCATED"
FRAME_NOT_UTF8 = "IPC_FRAME_NOT_UTF8"
FRAME_NOT_JSON = "IPC_FRAME_NOT_JSON"
FRAME_NOT_OBJECT = "IPC_FRAME_NOT_OBJECT"
FRAME_BAD_CONSTANT = "IPC_FRAME_BAD_CONSTANT"
FRAME_CLOSED = "IPC_FRAME_CLOSED"
FRAME_WRITE_FAILED = "IPC_FRAME_WRITE_FAILED"


class _RejectConstant(Exception):
    pass


def _reject_constant(_name):
    raise _RejectConstant()


def canonical_bytes(obj):
    """Deterministic UTF-8 encoding used for both framing and signing.

    sort_keys + no whitespace + ensure_ascii=False + allow_nan=False, so the
    signed byte string is a pure function of the object."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def encode_frame(obj):
    """Returns (frame_bytes, findings). Never raises."""
    try:
        if type(obj) is not dict:
            return None, [FRAME_NOT_OBJECT]
        payload = canonical_bytes(obj)
    except Exception:
        return None, [FRAME_NOT_JSON]
    if not payload:
        return None, [FRAME_EMPTY]
    if len(payload) > MAX_FRAME_BYTES:
        return None, [FRAME_TOO_LARGE]
    return struct.pack(">I", len(payload)) + payload, []


def _read_exactly(stream, count):
    """Read exactly `count` bytes or return None. Handles short reads."""
    chunks = []
    remaining = count
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def read_frame(stream):
    """Returns (obj, findings). Never raises; EOF is a typed finding."""
    try:
        header = _read_exactly(stream, 4)
        if header is None:
            return None, [FRAME_CLOSED]
        (length,) = struct.unpack(">I", header)
        if length == 0:
            return None, [FRAME_EMPTY]
        if length > MAX_FRAME_BYTES:
            # Do NOT read the body: an oversize declaration is refused before
            # any allocation, so a hostile peer cannot exhaust memory.
            return None, [FRAME_TOO_LARGE]
        payload = _read_exactly(stream, length)
        if payload is None:
            return None, [FRAME_TRUNCATED]
        try:
            text = payload.decode("utf-8")
        except Exception:
            return None, [FRAME_NOT_UTF8]
        try:
            obj = json.loads(text, parse_constant=_reject_constant)
        except _RejectConstant:
            return None, [FRAME_BAD_CONSTANT]
        except Exception:
            return None, [FRAME_NOT_JSON]
        if type(obj) is not dict:
            return None, [FRAME_NOT_OBJECT]
        return obj, []
    except Exception:
        return None, [FRAME_NOT_JSON]


def write_frame(stream, obj):
    """Returns findings. Never raises."""
    frame, findings = encode_frame(obj)
    if findings:
        return findings
    try:
        stream.write(frame)
        stream.flush()
        return []
    except Exception:
        return [FRAME_WRITE_FAILED]
