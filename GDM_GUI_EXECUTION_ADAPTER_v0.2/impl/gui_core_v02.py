"""GDM GUI Execution Adapter v0.2 — total fail-closed input boundary.

Every public boundary of the v0.2 adapter validates its inputs HERE before
any equality, hashing, string conversion, iteration, canonicalization or
state mutation can touch a caller object. The contract is closed:

  * types are checked by IDENTITY (``type(x) is str``), so subclasses with
    hostile ``__str__``/``__eq__``/``__hash__``/``__iter__`` are refused
    without any of their methods being invoked;
  * strings, bytes, collections and nesting are bounded;
  * cycles are detected before recursive canonicalization or freezing;
  * every failure is one deterministic typed refusal built from CONSTANT
    code strings — no hostile value is ever formatted into a message;
  * a refusal leaves lifecycle, authority, policy, registry and evidence
    state unchanged.

This module holds no authority. It imports nothing but the standard library
and can reach no driver, subprocess, network or external writer.
"""

import hashlib
import hmac
import json
import types

SCHEMA_VERSION = "GDM_GUI_EXECUTION_ADAPTER/0.2"

# bounded input contract
MAX_STR_LEN = 4096
MAX_BYTES_LEN = 4096
MAX_ITEMS = 128
MAX_DEPTH = 8
MAX_CANONICAL_BYTES = 65536

# typed refusal codes (constants only; never derived from caller data)
INTENT_INPUT_INVALID = "INTENT_INPUT_INVALID"
EVIDENCE_INPUT_INVALID = "EVIDENCE_INPUT_INVALID"
AUTHORITY_INPUT_INVALID = "AUTHORITY_INPUT_INVALID"
TARGET_IDENTITY_INVALID = "TARGET_IDENTITY_INVALID"
DIGEST_INPUT_INVALID = "DIGEST_INPUT_INVALID"
CANONICAL_INPUT_INVALID = "CANONICAL_INPUT_INVALID"
FREEZE_INPUT_INVALID = "FREEZE_INPUT_INVALID"
APPROVAL_INPUT_INVALID = "APPROVAL_INPUT_INVALID"


class Refusal(Exception):
    """Typed internal refusal. Owner-boundary code raises it; the public
    facade translates it into a typed Outcome. The code is always a constant
    string joined from module constants — hostile input is never formatted."""

    __slots__ = ("code",)

    def __init__(self, code):
        if type(code) is not str:
            code = "REFUSAL_CODE_INVALID"
        super(Refusal, self).__init__(code)
        self.code = code


class Outcome(object):
    """Immutable total result of a public API call. ``ok`` is True with a
    ``value``, or False with a non-empty tuple of typed ``codes``. There is
    no third shape and no ALLOW-by-default path."""

    __slots__ = ("_ok", "_codes", "_value")

    def __init__(self, ok, codes, value):
        object.__setattr__(self, "_ok", bool(ok))
        object.__setattr__(self, "_codes", tuple(codes))
        object.__setattr__(self, "_value", value)

    def __setattr__(self, name, value):
        raise AttributeError("OUTCOME_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("OUTCOME_IMMUTABLE")

    @property
    def ok(self):
        return self._ok

    @property
    def codes(self):
        return self._codes

    @property
    def value(self):
        return self._value

    def __repr__(self):
        if self._ok:
            return "<Outcome ok>"
        return "<Outcome refused %s>" % (",".join(self._codes),)


def ok(value=None):
    return Outcome(True, (), value)


def refused(*codes):
    safe = tuple(code for code in codes if type(code) is str) or (
        "REFUSAL_CODE_INVALID",)
    return Outcome(False, safe, None)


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
    """Exact canonical ASCII verb/token: A-Z, 0-9, underscore; must start
    with a letter. Unicode confusables, zero-width characters, whitespace,
    case variants and punctuation never normalize into a token — they are
    simply not tokens."""
    if type(value) is not str or not (1 <= len(value) <= max_len):
        return False
    first = value[0]
    if not ("A" <= first <= "Z"):
        return False
    for char in value:
        if not ("A" <= char <= "Z" or "0" <= char <= "9" or char == "_"):
            return False
    return True


_TIMESTAMP_LEN = len("2026-01-01T00:00:00Z")


def is_canonical_timestamp(value):
    """Exact canonical UTC timestamp: YYYY-MM-DDTHH:MM:SSZ. Total; touches
    only str/int primitives."""
    if type(value) is not str or len(value) != _TIMESTAMP_LEN:
        return False
    pattern = "dddd-dd-ddTdd:dd:ddZ"
    for char, kind in zip(value, pattern):
        if kind == "d":
            if not ("0" <= char <= "9"):
                return False
        elif char != kind:
            return False
    try:
        year = int(value[0:4])
        month = int(value[5:7])
        day = int(value[8:10])
        hour = int(value[11:13])
        minute = int(value[14:16])
        second = int(value[17:19])
    except ValueError:
        return False
    return (1970 <= year <= 9999 and 1 <= month <= 12 and 1 <= day <= 31
            and hour <= 23 and minute <= 59 and second <= 59)


def timestamp_key(value):
    """Sortable key for a canonical timestamp. Caller must have validated
    with is_canonical_timestamp first."""
    return value


# ---------------------------------------------------------------------------
# closed documents: plain dict/list trees of bounded primitives, cycle-free

def check_closed_document(value, error_code):
    """Validate that ``value`` is a closed document: dict/list/str/int/bool/
    None with exact types, bounded sizes, bounded depth and no cycles.
    Returns a typed code string on refusal, or None when the document is
    admissible. Never calls a caller method: containers are checked by type
    identity before iteration, and leaves by type identity only."""
    seen = set()

    def walk(node, depth):
        if depth > MAX_DEPTH:
            return error_code + ":DEPTH"
        node_type = type(node)
        if node_type is dict:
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
        if node_type is list or node_type is tuple:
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
        if node_type is str:
            return None if len(node) <= MAX_STR_LEN else error_code + ":SIZE"
        if node is None or node is True or node is False:
            return None
        if node_type is int:
            return None if exact_int(node) else error_code + ":INT_RANGE"
        return error_code + ":TYPE"

    return walk(value, 0)


def canonical(value, error_code=CANONICAL_INPUT_INVALID):
    """Canonical bytes of a closed document. Raises Refusal on any input
    outside the closed contract; never invokes caller behavior."""
    code = check_closed_document(value, error_code)
    if code:
        raise Refusal(code)
    encoded = json.dumps(_plain(value), sort_keys=True,
                         separators=(",", ":"), ensure_ascii=True)
    data = encoded.encode("utf-8")
    if len(data) > MAX_CANONICAL_BYTES:
        raise Refusal(error_code + ":CANONICAL_SIZE")
    return data


def _plain(value):
    """Convert validated closed document to plain json-encodable types."""
    node_type = type(value)
    if node_type is dict:
        return dict((key, _plain(item)) for key, item in value.items())
    if node_type in (list, tuple):
        return [_plain(item) for item in value]
    return value


def deep_freeze(value, error_code=FREEZE_INPUT_INVALID):
    """Immutable view of a closed document: dicts become MappingProxyType,
    lists become tuples. Validates the closed contract first, so cycles and
    hostile objects are typed refusals, never RecursionError."""
    code = check_closed_document(value, error_code)
    if code:
        raise Refusal(code)

    def freeze(node):
        node_type = type(node)
        if node_type is dict:
            return types.MappingProxyType(
                dict((key, freeze(item)) for key, item in node.items()))
        if node_type in (list, tuple):
            return tuple(freeze(item) for item in node)
        return node

    return freeze(value)


def thaw(value):
    """Plain mutable copy of a frozen closed document."""
    if type(value) is types.MappingProxyType or type(value) is dict:
        return dict((key, thaw(item)) for key, item in value.items())
    if type(value) is tuple or type(value) is list:
        return [thaw(item) for item in value]
    return value


# ---------------------------------------------------------------------------
# digests and MACs over closed values only

def digest(domain, *parts):
    """SHA-256 over a domain plus bounded str/bytes parts. Anything outside
    the closed contract is a typed refusal; hostile conversion methods are
    never called."""
    if not exact_nonempty_str(domain, 128):
        raise Refusal(DIGEST_INPUT_INVALID + ":DOMAIN")
    hasher = hashlib.sha256()
    hasher.update(domain.encode("utf-8"))
    hasher.update(b"\x1f")
    for part in parts:
        if type(part) is bytes:
            if len(part) > MAX_CANONICAL_BYTES:
                raise Refusal(DIGEST_INPUT_INVALID + ":SIZE")
            hasher.update(part)
        elif type(part) is str:
            if len(part) > MAX_STR_LEN:
                raise Refusal(DIGEST_INPUT_INVALID + ":SIZE")
            hasher.update(part.encode("utf-8"))
        elif type(part) is int and exact_int(part):
            hasher.update(str(part).encode("ascii"))
        else:
            raise Refusal(DIGEST_INPUT_INVALID + ":TYPE")
        hasher.update(b"\x1f")
    return hasher.hexdigest()


def mac_hex(key, data):
    if type(key) is not bytes or type(data) is not bytes:
        raise Refusal(DIGEST_INPUT_INVALID + ":MAC_TYPE")
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def mac_equal(left, right):
    if type(left) is not str or type(right) is not str:
        return False
    return hmac.compare_digest(left, right)
