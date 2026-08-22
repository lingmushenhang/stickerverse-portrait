"""Total input boundary for v0.11. REFERENCE_PROCESS_ONLY.

Closes QA-F04 / RC-03 (NON_TOTAL_HOSTILE_OBJECT_HANDLING).

v0.10.1's `event_digest` called `dict(envelope)`. A `dict` subclass whose
`__iter__`/`keys` raise turned that conversion into an escaping RuntimeError
before any typed result existed. The taxonomy's minimum remediation is
explicit: "Reject non-exact dict inputs before conversion ... Do not rely on
dict() to sanitize hostile mapping behavior."

So this module never converts an untrusted object. It INSPECTS the exact
type first and refuses anything that is not precisely `dict`, `list`, `str`,
`int`, `float`, `bool`, or `None`. A subclass is refused even when it would
have behaved: `isinstance` is an invitation for a hostile override, and the
v0.11 contract needs a decision that hostile code cannot influence.

Every function here returns a typed result. None of them raise for any input.
"""

import hashlib

INPUT_TYPE_REJECTED = "INPUT_TYPE_REJECTED"
INPUT_DEPTH_EXCEEDED = "INPUT_DEPTH_EXCEEDED"
INPUT_SIZE_EXCEEDED = "INPUT_SIZE_EXCEEDED"
INPUT_KEY_INVALID = "INPUT_KEY_INVALID"
INPUT_NUMBER_INVALID = "INPUT_NUMBER_INVALID"
EVENT_ENVELOPE_INVALID = "EVENT_ENVELOPE_INVALID"

MAX_DEPTH = 32
MAX_NODES = 20000
MAX_STRING = 1 << 16


def _is_exact(value, kind):
    return type(value) is kind


def canonical_encode(value):
    """Deterministic canonical bytes for exact-typed data. Returns (bytes, findings).

    Bounded in depth, node count, and string length so a hostile-but-well-typed
    input cannot turn digesting into a denial of service
    (UNHANDLED_INPUT_HANG = 0)."""
    chunks = []
    budget = [MAX_NODES]

    def walk(node, depth):
        if depth > MAX_DEPTH:
            return [INPUT_DEPTH_EXCEEDED]
        budget[0] -= 1
        if budget[0] < 0:
            return [INPUT_SIZE_EXCEEDED]
        if node is None:
            chunks.append("null")
            return []
        if _is_exact(node, bool):
            chunks.append("true" if node else "false")
            return []
        if _is_exact(node, int):
            chunks.append("i" + repr(node))
            return []
        if _is_exact(node, float):
            if node != node or node in (float("inf"), float("-inf")):
                return [INPUT_NUMBER_INVALID]
            chunks.append("f" + repr(node))
            return []
        if _is_exact(node, str):
            if len(node) > MAX_STRING:
                return [INPUT_SIZE_EXCEEDED]
            chunks.append("s" + str(len(node)) + ":" + node)
            return []
        if _is_exact(node, list):
            chunks.append("[")
            for item in node:
                findings = walk(item, depth + 1)
                if findings:
                    return findings
                chunks.append(",")
            chunks.append("]")
            return []
        if _is_exact(node, dict):
            keys = []
            for key in node.keys():
                if not _is_exact(key, str):
                    return [INPUT_KEY_INVALID]
                keys.append(key)
            chunks.append("{")
            for key in sorted(keys):
                chunks.append("s" + str(len(key)) + ":" + key + "=")
                findings = walk(node[key], depth + 1)
                if findings:
                    return findings
                chunks.append(",")
            chunks.append("}")
            return []
        # dict/list SUBCLASSES land here on purpose: a hostile mapping never
        # gets iterated, so QA-F04's raising __iter__ is never invoked.
        return [INPUT_TYPE_REJECTED + ":" + type(node).__name__]

    findings = walk(value, 0)
    if findings:
        return None, findings
    return "".join(chunks).encode("utf-8", "strict"), []


def digest(domain, value):
    """Domain-separated digest of exact-typed data. Returns (hex, findings)."""
    if not _is_exact(domain, str):
        return None, [INPUT_TYPE_REJECTED + ":DOMAIN"]
    encoded, findings = canonical_encode(value)
    if findings:
        return None, findings
    return hashlib.sha256(
        domain.encode("utf-8") + b"|" + encoded).hexdigest(), []


def exact_dict(value):
    """True only for a precise dict. A subclass is not a dict here."""
    return _is_exact(value, dict)


def exact_keys(value, keys):
    """Returns findings if `value` is not a dict with exactly `keys`."""
    if not _is_exact(value, dict):
        return [INPUT_TYPE_REJECTED + ":NOT_DICT"]
    try:
        present = set()
        for key in value.keys():
            if not _is_exact(key, str):
                return [INPUT_KEY_INVALID]
            present.add(key)
    except Exception:
        # unreachable for an exact dict; kept so the function is total even if
        # a future caller passes something that slipped the type check
        return [INPUT_TYPE_REJECTED + ":KEYS"]
    if present != set(keys):
        return [EVENT_ENVELOPE_INVALID + ":SHAPE"]
    return []


def event_digest(envelope):
    """Digest of a COMPLETE event envelope. Returns (hex, findings).

    QA-F04 regression anchor: `HostileDict` instances -- dict subclasses whose
    `__iter__`, `keys`, `items`, or `__getitem__` raise -- return
    INPUT_TYPE_REJECTED here and never execute their hostile methods."""
    if not _is_exact(envelope, dict):
        return None, [INPUT_TYPE_REJECTED + ":" + type(envelope).__name__]
    body = {}
    for key in envelope.keys():
        if not _is_exact(key, str):
            return None, [INPUT_KEY_INVALID]
        if key == "EVENT_DIGEST":
            continue
        body[key] = envelope[key]
    return digest("GDM-V011-EVENT", body)
