"""GDM v0.9 total bounded parser — handoff 6.3.

Every untrusted persisted file passes through this layer BEFORE any
cryptographic or semantic validation. The contract is total: no input,
however malformed, may raise past `read_records` / `read_object`. Callers
receive `(value, findings)` and findings are typed strings.

Enforced (handoff 6.3):
  * strict UTF-8 decode (invalid bytes are a finding, not an exception);
  * maximum file bytes, record count, nesting depth, scalar length,
    object keys;
  * exactly one JSON OBJECT per required record — a scalar, list or null
    top level is rejected;
  * duplicate keys rejected (json's default keeps the last silently);
  * non-finite numbers (NaN/Infinity) rejected;
  * missing keys, extra keys, and wrong exact types rejected against a
    frozen key set;
  * an unverifiable count is None/UNKNOWN, never the numeric fact 0.

Closing V09-PARSE-001: v0.8 called json.loads on untrusted bytes inside
verify() and append(), so malformed persisted input escaped as
JSONDecodeError. Nothing in this module raises for malformed input.
"""

import json

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_RECORDS = 10000
MAX_DEPTH = 12
MAX_SCALAR_LEN = 4096
MAX_KEYS = 64

ANCHOR_MALFORMED = "ANCHOR_MALFORMED"
CHECKPOINT_MALFORMED = "CHECKPOINT_MALFORMED"
EVENT_MALFORMED = "EVENT_MALFORMED"
WITNESS_MALFORMED = "WITNESS_MALFORMED"


class _Rejected(Exception):
    """Internal only. Converted to a finding before returning."""


def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if type(key) is not str:
            raise _Rejected("NONEXACT_KEY")
        if key in seen:
            raise _Rejected("DUPLICATE_KEY")
        seen[key] = value
    if len(seen) > MAX_KEYS:
        raise _Rejected("TOO_MANY_KEYS")
    return seen


def _reject_nonfinite(value):
    raise _Rejected("NON_FINITE_NUMBER")


def _check_shape(value, depth=0):
    """Bound nesting depth and scalar length. Never raises outward."""
    if depth > MAX_DEPTH:
        raise _Rejected("MAX_DEPTH_EXCEEDED")
    if type(value) is str:
        if len(value) > MAX_SCALAR_LEN:
            raise _Rejected("SCALAR_TOO_LONG")
        return
    if type(value) is dict:
        for key, item in value.items():
            if len(key) > MAX_SCALAR_LEN:
                raise _Rejected("SCALAR_TOO_LONG")
            _check_shape(item, depth + 1)
        return
    if type(value) is list:
        if len(value) > MAX_RECORDS:
            raise _Rejected("LIST_TOO_LONG")
        for item in value:
            _check_shape(item, depth + 1)
        return
    if type(value) is bool or value is None or isinstance(value, int):
        return
    if isinstance(value, float):
        raise _Rejected("FLOAT_NOT_PERMITTED")
    raise _Rejected("UNSUPPORTED_TYPE")


def _read_text(path, tag):
    """Read bytes, bound size, strict UTF-8. Returns (text, findings)."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_FILE_BYTES + 1)
    except FileNotFoundError:
        return None, ["%s:FILE_MISSING" % tag]
    except OSError:
        return None, ["%s:FILE_UNREADABLE" % tag]
    if len(raw) > MAX_FILE_BYTES:
        return None, ["%s:FILE_TOO_LARGE" % tag]
    try:
        return raw.decode("utf-8"), []
    except UnicodeDecodeError:
        return None, ["%s:INVALID_UTF8" % tag]


def _loads_object(text, tag, line=None):
    """Parse exactly one JSON object. Never raises."""
    suffix = "" if line is None else ":%d" % line
    try:
        value = json.loads(text, object_pairs_hook=_no_duplicates,
                           parse_constant=_reject_nonfinite)
    except _Rejected as rejected:
        return None, ["%s%s:%s" % (tag, suffix, rejected.args[0])]
    except (ValueError, RecursionError):
        return None, ["%s%s:INVALID_JSON" % (tag, suffix)]
    except Exception:
        return None, ["%s%s:INVALID_JSON" % (tag, suffix)]
    if type(value) is not dict:
        return None, ["%s%s:TOP_LEVEL_NOT_OBJECT" % (tag, suffix)]
    try:
        _check_shape(value)
    except _Rejected as rejected:
        return None, ["%s%s:%s" % (tag, suffix, rejected.args[0])]
    except RecursionError:
        return None, ["%s%s:MAX_DEPTH_EXCEEDED" % (tag, suffix)]
    return value, []


def read_object(path, tag):
    """Read one file containing exactly one JSON object.
    Returns (object_or_None, findings)."""
    text, findings = _read_text(path, tag)
    if text is None:
        return None, findings
    return _loads_object(text, tag)


def read_records(path, tag):
    """Read a JSONL file of JSON objects.
    Returns (list_or_None, findings). On ANY finding the list is None, so an
    unverifiable count is never reported as the numeric fact 0."""
    text, findings = _read_text(path, tag)
    if text is None:
        return None, findings
    lines = [line for line in text.split("\n") if line.strip()]
    if len(lines) > MAX_RECORDS:
        return None, ["%s:TOO_MANY_RECORDS" % tag]
    records = []
    for index, line in enumerate(lines):
        value, line_findings = _loads_object(line, tag, index)
        if line_findings:
            return None, line_findings
        records.append(value)
    return records, []


def exact_keys(obj, required, tag):
    """Frozen closed key set: no missing, no extra, no alias.
    Returns findings (empty = ok). Never raises."""
    if type(obj) is not dict:
        return ["%s:NOT_AN_OBJECT" % tag]
    have = set(obj.keys())
    want = set(required)
    findings = []
    for name in sorted(want - have):
        findings.append("%s:MISSING_KEY:%s" % (tag, name))
    for name in sorted(have - want):
        findings.append("%s:UNKNOWN_KEY:%s" % (tag, name))
    return findings


def exact_types(obj, spec, tag):
    """Exact-type check against {key: type}. `int` excludes bool.
    Returns findings. Never invokes attacker __eq__/__hash__/__bool__."""
    findings = []
    for key, expected in spec.items():
        if key not in obj:
            continue
        value = obj[key]
        if expected is int:
            ok = isinstance(value, int) and not isinstance(value, bool)
        elif expected is bool:
            ok = isinstance(value, bool)
        else:
            ok = type(value) is expected
        if not ok:
            findings.append("%s:WRONG_TYPE:%s" % (tag, key))
    return findings
