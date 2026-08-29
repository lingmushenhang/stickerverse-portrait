"""GDM GUI Execution Adapter v0.4 — pure shared core.

Closed, bounded, total input contract plus canonicalization, digests and MACs.
Shared by the untrusted caller, the owner supervisor, the witness and the owner
service, because it holds no authority: it only validates and canonicalizes
bytes.

Types are checked by IDENTITY (``type(x) is str``), so a subclass carrying a
hostile ``__str__``/``__eq__``/``__hash__``/``__iter__`` is refused without any
of those methods being invoked. Every failure is one deterministic typed
refusal built from constant codes; a hostile value is never formatted into a
message.

v0.4 corrections against the independent v0.3 taxonomy:

* FT-001 — ``is_canonical_timestamp`` now performs strict calendar validation
  (a real date), not just field-range checks, so ``2026-02-31T00:00:00Z`` is
  refused.
* FT-002..FT-011 — ``check_closed_document`` keeps its documented
  return-a-code contract, and the raising wrapper is made explicit as
  ``require_closed_document`` so a caller cannot mistake one for the other.
  Both contracts are asserted by regression.
"""

import datetime
import hashlib
import hmac
import json
import types

SCHEMA_VERSION = "GDM_GUI_EXECUTION_ADAPTER/0.4"

# bounded input contract
MAX_STR_LEN = 4096
MAX_BYTES_LEN = 1 << 20
MAX_ITEMS = 256
MAX_DEPTH = 8
MAX_CANONICAL_BYTES = 1 << 20

# typed refusal codes (constants only; never derived from caller data)
INPUT_INVALID = "INPUT_INVALID"
CANONICAL_INPUT_INVALID = "CANONICAL_INPUT_INVALID"
DIGEST_INPUT_INVALID = "DIGEST_INPUT_INVALID"
INTENT_INPUT_INVALID = "INTENT_INPUT_INVALID"
EVIDENCE_INPUT_INVALID = "EVIDENCE_INPUT_INVALID"
FRAME_INPUT_INVALID = "FRAME_INPUT_INVALID"


class Refusal(Exception):
    """Typed internal refusal. Its code is always a constant string joined
    from module constants — hostile input is never formatted into it."""

    __slots__ = ("code",)

    def __init__(self, code):
        if type(code) is not str:
            code = "REFUSAL_CODE_INVALID"
        super(Refusal, self).__init__(code)
        self.code = code


# ---------------------------------------------------------------------------
# exact primitive checks — identity, not isinstance; no caller method calls

def exact_str(value, max_len=MAX_STR_LEN):
    return type(value) is str and len(value) <= max_len


def exact_nonempty_str(value, max_len=MAX_STR_LEN):
    return type(value) is str and 0 < len(value) <= max_len


def exact_bool(value):
    return value is True or value is False


def exact_int(value):
    return type(value) is int and -(2 ** 63) <= value < 2 ** 63


def exact_bytes(value, max_len=MAX_BYTES_LEN):
    return type(value) is bytes and len(value) <= max_len


def is_ascii_token(value, max_len=64):
    """Exact canonical ASCII token: A-Z, 0-9, underscore; starts with a letter.
    Unicode confusables, zero-width characters, whitespace, case variants and
    punctuation never normalize into a token — they are simply not tokens."""
    if type(value) is not str or not (1 <= len(value) <= max_len):
        return False
    if not ("A" <= value[0] <= "Z"):
        return False
    for char in value:
        if not ("A" <= char <= "Z" or "0" <= char <= "9" or char == "_"):
            return False
    return True


def is_plain_text(value, max_len=MAX_STR_LEN, allow_empty=True):
    """Exact well-formed summary text.

    A ``str`` within bounds that contains no C0/C1 control character and no
    unpaired surrogate, so it can always be encoded as UTF-8 and re-read by any
    consumer. A lone surrogate survives ``ensure_ascii`` canonicalisation as an
    escape and would otherwise be minted into an evidence record that no UTF-8
    consumer can reproduce; that is refused at the door instead."""
    if type(value) is not str or len(value) > max_len:
        return False
    if not allow_empty and not value:
        return False
    for char in value:
        code = ord(char)
        if code < 0x20 or 0x7F <= code <= 0x9F:
            return False
        if 0xD800 <= code <= 0xDFFF:
            return False
    return True


_TS_LEN = len("2026-01-01T00:00:00Z")


def is_canonical_timestamp(value):
    """Exact canonical UTC timestamp ``YYYY-MM-DDTHH:MM:SSZ`` with STRICT
    calendar validation (FT-001).

    v0.3 checked only field ranges, so an impossible calendar date such as
    ``2026-02-31T00:00:00Z`` passed. v0.4 constructs a real ``datetime``; an
    impossible date raises ValueError inside and is refused. Total: touches
    only str/int primitives and the stdlib calendar."""
    if type(value) is not str or len(value) != _TS_LEN:
        return False
    pattern = "dddd-dd-ddTdd:dd:ddZ"
    for char, kind in zip(value, pattern):
        if kind == "d":
            if not ("0" <= char <= "9"):
                return False
        elif char != kind:
            return False
    try:
        year = int(value[0:4]); month = int(value[5:7]); day = int(value[8:10])
        hour = int(value[11:13]); minute = int(value[14:16])
        second = int(value[17:19])
        datetime.datetime(year, month, day, hour, minute, second)
    except ValueError:
        return False
    return True


# ---------------------------------------------------------------------------
# closed documents: plain dict/list trees of bounded primitives, cycle-free

def check_closed_document(value, error_code=INPUT_INVALID):
    """Validate a closed document.

    CONTRACT: returns a typed code STRING on refusal, or ``None`` when
    admissible. It does NOT raise for an inadmissible document (FT-002..FT-011
    were a fixture that expected an exception from this return-code contract).
    Use ``require_closed_document`` when a raising contract is wanted."""
    seen = set()

    def walk(node, depth):
        if depth > MAX_DEPTH:
            return error_code + ":DEPTH"
        t = type(node)
        if t is dict:
            if id(node) in seen:
                return error_code + ":CYCLE"
            if len(node) > MAX_ITEMS:
                return error_code + ":SIZE"
            seen.add(id(node))
            for key in node.keys():
                if not exact_str(key):
                    return error_code + ":KEY_TYPE"
            for item in node.values():
                code = walk(item, depth + 1)
                if code:
                    return code
            seen.discard(id(node))
            return None
        if t is list or t is tuple:
            if id(node) in seen:
                return error_code + ":CYCLE"
            if len(node) > MAX_ITEMS:
                return error_code + ":SIZE"
            seen.add(id(node))
            for item in node:
                code = walk(item, depth + 1)
                if code:
                    return code
            seen.discard(id(node))
            return None
        if t is str:
            return None if len(node) <= MAX_STR_LEN else error_code + ":SIZE"
        if node is None or node is True or node is False:
            return None
        if t is int:
            return None if exact_int(node) else error_code + ":INT_RANGE"
        return error_code + ":TYPE"

    return walk(value, 0)


def require_closed_document(value, error_code=INPUT_INVALID):
    """RAISING contract counterpart of ``check_closed_document`` (FT-002..011).
    Returns the value, or raises the typed Refusal."""
    code = check_closed_document(value, error_code)
    if code:
        raise Refusal(code)
    return value


def _plain(value):
    t = type(value)
    if t is dict:
        return dict((k, _plain(v)) for k, v in value.items())
    if t in (list, tuple):
        return [_plain(v) for v in value]
    return value


def canonical(value, error_code=CANONICAL_INPUT_INVALID):
    """Canonical bytes of a closed document. Raises Refusal on any input
    outside the closed contract; never invokes caller behavior."""
    require_closed_document(value, error_code)
    data = json.dumps(_plain(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")
    if len(data) > MAX_CANONICAL_BYTES:
        raise Refusal(error_code + ":CANONICAL_SIZE")
    return data


def deep_freeze(value, error_code=INPUT_INVALID):
    require_closed_document(value, error_code)

    def freeze(node):
        t = type(node)
        if t is dict:
            return types.MappingProxyType(
                dict((k, freeze(v)) for k, v in node.items()))
        if t in (list, tuple):
            return tuple(freeze(v) for v in node)
        return node

    return freeze(value)


# ---------------------------------------------------------------------------
# digests and MACs over closed values only

def digest(domain, *parts):
    if not exact_nonempty_str(domain, 128):
        raise Refusal(DIGEST_INPUT_INVALID + ":DOMAIN")
    h = hashlib.sha256()
    h.update(domain.encode("utf-8"))
    h.update(b"\x1f")
    for part in parts:
        if type(part) is bytes:
            if len(part) > MAX_CANONICAL_BYTES:
                raise Refusal(DIGEST_INPUT_INVALID + ":SIZE")
            h.update(part)
        elif type(part) is str:
            if len(part) > MAX_STR_LEN:
                raise Refusal(DIGEST_INPUT_INVALID + ":SIZE")
            h.update(part.encode("utf-8"))
        elif type(part) is int and exact_int(part):
            h.update(str(part).encode("ascii"))
        else:
            raise Refusal(DIGEST_INPUT_INVALID + ":TYPE")
        h.update(b"\x1f")
    return h.hexdigest()


def file_digest(path, domain="GDM-GUI-V04-FILE"):
    """SHA-256 of a file's bytes under a domain tag (release pinning)."""
    h = hashlib.sha256()
    h.update(domain.encode("utf-8"))
    h.update(b"\x1f")
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def mac_hex(key, data):
    if type(key) is not bytes or type(data) is not bytes:
        raise Refusal(DIGEST_INPUT_INVALID + ":MAC_TYPE")
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def mac_equal(left, right):
    if type(left) is not str or type(right) is not str:
        return False
    return hmac.compare_digest(left, right)


# ---------------------------------------------------------------------------
# vocabulary shared across the boundary (values only; no authority)

DISCOVERED = "DISCOVERED"
OBSERVED = "OBSERVED"
DRAFTED = "DRAFTED"
CEO_REVIEW_REQUIRED = "CEO_REVIEW_REQUIRED"
APPROVED_FOR_SINGLE_ACTION = "APPROVED_FOR_SINGLE_ACTION"
EXECUTED = "EXECUTED"
VERIFIED = "VERIFIED"
STATES = (DISCOVERED, OBSERVED, DRAFTED, CEO_REVIEW_REQUIRED,
          APPROVED_FOR_SINGLE_ACTION, EXECUTED, VERIFIED)

API = "API"
MCP = "MCP"
CLI = "CLI"
BROWSER = "BROWSER"
COMPUTER_GUI = "COMPUTER_GUI"
EXECUTION_CLASSES = (API, MCP, CLI, BROWSER, COMPUTER_GUI)

OBSERVE_ONLY = "OBSERVE_ONLY"
DRAFT_INPUT_ONLY = "DRAFT_INPUT_ONLY"
CEO_APPROVAL_REQUIRED = "CEO_APPROVAL_REQUIRED"
EVIDENCE_CAPTURE = "EVIDENCE_CAPTURE"
GUI_MODES = (OBSERVE_ONLY, DRAFT_INPUT_ONLY, CEO_APPROVAL_REQUIRED,
             EVIDENCE_CAPTURE)

# recovery dispositions (handoff section 5)
ROLLBACK = "ROLLBACK"
ROLL_FORWARD = "ROLL_FORWARD"
QUARANTINE = "QUARANTINE"
RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
FATAL_STOP = "FATAL_STOP"
RECOVERY_DISPOSITIONS = (ROLLBACK, ROLL_FORWARD, QUARANTINE,
                         RECONCILIATION_REQUIRED, FATAL_STOP)
