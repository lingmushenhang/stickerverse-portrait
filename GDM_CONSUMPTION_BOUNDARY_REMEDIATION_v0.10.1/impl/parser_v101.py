"""GDM v0.10 total bounded parser.

Handoff invariant 7: "Fail closed is total. Malformed input, hostile types,
capability exceptions, provider errors, and commit/readback errors become
typed UNKNOWN/REJECT results; no exception is an acceptance path."

Every function here returns (value, findings) and NEVER raises outward.
Bounds are fixed constants, not caller parameters, so a caller cannot widen
them (same reasoning as the frozen policy).
"""

import json

MAX_BYTES = 4 * 1024 * 1024
MAX_RECORDS = 4096
MAX_DEPTH = 12
MAX_KEYS = 256
MAX_STR = 8192


def _walk(value, depth, findings):
    """Bounded structural check. Returns True when acceptable."""
    if depth > MAX_DEPTH:
        findings.append("PARSE_DEPTH_EXCEEDED")
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        if abs(value) > 2 ** 53:
            findings.append("PARSE_INT_OUT_OF_RANGE")
            return False
        return True
    if type(value) is float:
        if value != value or value in (float("inf"), float("-inf")):
            findings.append("PARSE_NON_FINITE")
            return False
        return True
    if type(value) is str:
        if len(value) > MAX_STR:
            findings.append("PARSE_STRING_TOO_LONG")
            return False
        return True
    if type(value) is list:
        if len(value) > MAX_RECORDS:
            findings.append("PARSE_ARRAY_TOO_LONG")
            return False
        for item in value:
            if not _walk(item, depth + 1, findings):
                return False
        return True
    if type(value) is dict:
        if len(value) > MAX_KEYS:
            findings.append("PARSE_TOO_MANY_KEYS")
            return False
        for key, item in value.items():
            if type(key) is not str:
                findings.append("PARSE_NON_STRING_KEY")
                return False
            if len(key) > MAX_STR:
                findings.append("PARSE_KEY_TOO_LONG")
                return False
            if not _walk(item, depth + 1, findings):
                return False
        return True
    findings.append("PARSE_UNSUPPORTED_TYPE")
    return False


def _no_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError("DUPLICATE_KEY")
        seen[key] = value
    return seen


def _reject_constant(name):
    raise ValueError("NON_FINITE")


def parse_bytes(raw):
    """bytes -> (value, findings). Total."""
    findings = []
    try:
        if type(raw) is not bytes:
            return None, ["PARSE_INPUT_NOT_BYTES"]
        if len(raw) > MAX_BYTES:
            return None, ["PARSE_SIZE_EXCEEDED"]
        try:
            text = raw.decode("utf-8")
        except Exception:
            return None, ["PARSE_NOT_UTF8"]
        try:
            value = json.loads(text, object_pairs_hook=_no_duplicate_keys,
                               parse_constant=_reject_constant)
        except ValueError as exc:
            if str(exc) == "DUPLICATE_KEY":
                return None, ["PARSE_DUPLICATE_KEY"]
            if str(exc) == "NON_FINITE":
                return None, ["PARSE_NON_FINITE"]
            return None, ["PARSE_MALFORMED_JSON"]
        except Exception:
            return None, ["PARSE_MALFORMED_JSON"]
        if not _walk(value, 0, findings):
            return None, findings or ["PARSE_BOUNDS_VIOLATION"]
        return value, []
    except Exception:
        return None, ["PARSE_INTERNAL_CONTAINED"]


def read_file(path):
    """path -> (value, findings). Total; missing/unreadable is typed.

    The path MUST be a string. `open()` accepts an integer as a FILE
    DESCRIPTOR, so `read_file(0)` would open stdin and block forever instead
    of failing closed -- found by the v0.10.1 independent crash probe, which
    hung on exactly this input. A non-string path is now a typed finding."""
    if type(path) is not str:
        return None, ["FILE_PATH_INVALID"]
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return None, ["FILE_MISSING"]
    except IsADirectoryError:
        return None, ["FILE_NOT_REGULAR"]
    except Exception:
        return None, ["FILE_UNREADABLE"]
    if len(raw) > MAX_BYTES:
        return None, ["PARSE_SIZE_EXCEEDED"]
    return parse_bytes(raw)


def read_object(path):
    """A JSON object at the top level, or a typed finding."""
    value, findings = read_file(path)
    if findings:
        return None, findings
    if type(value) is not dict:
        return None, ["PARSE_NOT_OBJECT"]
    return value, []


def read_records(path):
    """A JSON array of objects at the top level, or a typed finding."""
    value, findings = read_file(path)
    if findings:
        return None, findings
    if type(value) is not list:
        return None, ["PARSE_NOT_ARRAY"]
    for item in value:
        if type(item) is not dict:
            return None, ["PARSE_RECORD_NOT_OBJECT"]
    return value, []


def exact_keys(obj, required):
    """Exact key-set equality. Returns findings list."""
    if type(obj) is not dict:
        return ["SHAPE_NOT_OBJECT"]
    actual, want = set(obj), set(required)
    findings = []
    for key in sorted(want - actual):
        findings.append("SHAPE_MISSING_KEY:%s" % key)
    for key in sorted(actual - want):
        findings.append("SHAPE_UNEXPECTED_KEY:%s" % key)
    return findings


def exact_types(obj, spec):
    """Exact `type(x) is T` checks. No bool-as-int, no subclass coercion."""
    findings = []
    if type(obj) is not dict:
        return ["SHAPE_NOT_OBJECT"]
    for key, expected in sorted(spec.items()):
        if key not in obj:
            findings.append("TYPE_MISSING:%s" % key)
            continue
        if type(obj[key]) is not expected:
            findings.append("TYPE_MISMATCH:%s" % key)
    return findings
