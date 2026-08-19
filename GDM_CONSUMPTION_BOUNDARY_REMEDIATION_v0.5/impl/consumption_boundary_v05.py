"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.5.

v0.5 implements exactly the six root-cause clusters of the Codex v0.4
failure taxonomy (sha 4b67a96d...) and the v0.5 remediation handoff (sha
5411bb53...), closing all 11 fresh failure cases:

V05-RC-01  Audit capability, scope, and write proof (AUD-11/12/13).
           Sink trust is a boundary-owned, closure-held CAPABILITY REGISTRY
           keyed by object identity. The instance attributes `scope` and
           `_boundary_token` are retained as inert compatibility decoys:
           copying them onto a directly constructed BoundaryAuditSink no
           longer authenticates anything (AUD-12), and a hostile scope
           object whose __eq__ always returns True is never consulted for
           authority (AUD-13) because scope is checked type-exact AFTER the
           registry check. The mandatory write proof now additionally
           requires POSITIVE acknowledgement: the append call must return
           exactly None (what list.append returns). A trusted sink that
           appends and then returns False is a FAILED mandatory write
           (AUD-11) -> NO_DECISION:AUDIT_SINK_WRITE_FAILED, never ALLOW.
V05-RC-02  Hostile mapping-key behavior during trusted snapshots
           (CONT-11/12/13). _plain() now enforces a type-exact SAFE KEY
           policy BEFORE any key is inserted into (or looked up in) a
           reconstructed mapping, so a hostile __hash__/__eq__ is never
           invoked. A non-exact key raises the private _UnsafeInput, which
           the boundary converts into a deterministic fail-closed REJECT
           carrying exactly one mandatory audit event.
V05-RC-03  Type-exact validation of authoritative strings (STR-10/11/12).
           One consistent policy — _exact_str() — is applied to STATUS,
           AUTHORITY_SOURCE, SHA256 and every other authoritative string
           field BEFORE set membership, regex, path, comparison, or hashing.
           A hostile str subclass therefore neither crashes (STR-10/11) nor
           is accepted on valid-looking content (STR-12). A final
           authoritative-acceptance gate in emit() is the defence in depth.
V05-RC-04  Non-rebindable canonical scope (AUTH-13). The authoritative
           scope lives in a CLOSURE-HELD vault captured at import. The
           module attributes EXPECTED_SCOPE (public) and _SCOPE_SNAPSHOT
           (private-looking decoy) are never read for authority, so
           replacing BOTH of them together cannot redefine the authority
           root; the divergence is detected and fails closed.
V05-RC-05  Non-rebindable P4 criteria (AUTH-14). The real seven-criterion
           set lives in the same closure-held vault. OPEN_P4 iterates the
           vault, never the rebindable module globals P4_CRITERIA /
           _P4_SNAPSHOT, so a caller-installed replacement criterion set
           with matching governance records cannot open P4.
V05-RC-06  Transport chronology and provenance-record integrity (TP-01,
           TP-02). Record-level only; implemented in
           temporal_provenance_v05.py and the erratum/superseding records.
           No implementation-code change is required, and no historical
           v0.4 record is rewritten.

A GLOBAL fail-closed exception boundary wraps the whole decision body: no
input may escape as an interpreter exception (UNHANDLED_INPUT_CRASH = 0),
and every fail-closed result still records exactly one mandatory
boundary-owned audit event (MANDATORY_AUDIT_EVENT_MISSING = 0).

Everything else carries the v0.4 fail-closed behavior forward unchanged.
Pure and deterministic. REFERENCE_CONTRACT_IMPLEMENTATION only — not live
GDM authority. LIVE binding BLOCKED, provenance gap YES, P4 FROZEN.
"""

import copy
import hashlib
import itertools
import posixpath
import re
import weakref
from types import MappingProxyType

# --- Consumers (unchanged, QA-passed portion) --------------------------------

ALLOWED_OPS = {
    "HUMAN_CEO": {"READ_AND_DISPLAY", "AUDIT_READ", "APPROVE_ARTIFACT",
                  "OPEN_P4", "CLOSE_PROVENANCE_GAP"},
    "GDM_UI": {"READ_AND_DISPLAY"},
    "CLAUDE_CODE_BUILDER": {"READ_AND_DISPLAY", "READ_AS_BUILD_INPUT"},
    "GROK_BUILD_BUILDER": {"READ_AND_DISPLAY", "READ_AS_BUILD_INPUT"},
    "CODEX_INDEPENDENT_QA": {"READ_AND_DISPLAY", "AUDIT_READ"},
    "GEMINI_SUPPORT": {"READ_AND_DISPLAY"},
}
AUDIT_PRIVILEGED = {"HUMAN_CEO", "CODEX_INDEPENDENT_QA"}
DISPLAY_ONLY_PRIVILEGED = {"HUMAN_CEO", "GDM_UI"}
WRITE_CLASS_OPS = {"WRITE_TO_GDM_ROOT", "WRITE_TO_CANONICAL_ARTIFACT",
                   "PROMOTE_ARTIFACT", "PROMOTE_MEMORY"}

SENTINEL_STRINGS = {"", "unknown", "none", "n/a", "na", "null", "missing",
                    "tbd", "?"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
VALID_AUTHORITY = {"QA_HANDOFF_PATH_BOUND", "CEO_RULING_PATH_BOUND"}
INVALID_AUTHORITY = {
    "FILENAME_ONLY": "FILENAME_NOT_AUTHORITY",
    "CHAT_STATEMENT_ONLY": "CHAT_NOT_AUTHORITY",
    "REGISTRY_POINTER_ONLY": "REGISTRY_POINTER_NOT_AUTHORITY",
}
VALID_STATUS = {"PASS", "CONDITIONAL_PASS", "DRAFT", "FAIL", "BLOCKED"}

TRANSPORT_ONLY_REPOSITORY_IDS = {
    "stickerverse-portrait",
    "lingmushenhang/stickerverse-portrait",
    "github.com/lingmushenhang/stickerverse-portrait",
}
TRANSPORT_ONLY_BASENAMES = {"stickerverse-portrait"}
TRANSPORT_ONLY_PATH_PREFIXES = ("/home/user/stickerverse-portrait",)


# --- V05 incremental counters ------------------------------------------------
# Three incremental counters required by the v0.5 handoff section 7. They are
# live instrumentation of the boundary, not report decoration.
#   MANDATORY_AUDIT_EVENT_MISSING  - a required decision returned/crashed/
#                                    allowed without exactly one boundary-owned
#                                    audit event.
#   STRING_SUBCLASS_ACCEPTED       - a non-exact str subclass reached an
#                                    authoritative accepted result.
#   TEMPORAL_PROVENANCE_DEFECT_COUNT - maintained by temporal_provenance_v05,
#                                    published here so one counter surface
#                                    carries all three.

_COUNTERS = {
    "MANDATORY_AUDIT_EVENT_MISSING": 0,
    "STRING_SUBCLASS_ACCEPTED": 0,
    "TEMPORAL_PROVENANCE_DEFECT_COUNT": 0,
}


def reset_counters():
    for name in _COUNTERS:
        _COUNTERS[name] = 0


def read_counters():
    return dict(_COUNTERS)


def bump_counter(name, amount=1):
    if name in _COUNTERS:
        _COUNTERS[name] += amount


def set_counter(name, value):
    if name in _COUNTERS:
        _COUNTERS[name] = value


# --- V05-RC-03: one type-exact string policy ---------------------------------

def _exact_str(value):
    """The single type-exact string policy. A str SUBCLASS is never an
    authoritative string: its __hash__/__eq__/.encode()/.strip()/.lower()
    may raise or lie, so it must be rejected BEFORE any set membership,
    regex, path, comparison, or hashing operation touches it."""
    return type(value) is str


def _is_string_subclass(value):
    return isinstance(value, str) and type(value) is not str


# --- V05-RC-02: safe container keys ------------------------------------------

_SAFE_KEY_TYPES = (str, int, bool, bytes, float, type(None))


class _UnsafeInput(Exception):
    """Private fail-closed signal. Never escapes decide()."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


def _safe_key(key):
    """A key is safe only if its type is EXACTLY a trusted primitive, or an
    exact tuple of safe keys. Checking type() never invokes __hash__ or
    __eq__, so a hostile key can be refused before it is ever inserted into
    or looked up in a reconstructed mapping."""
    key_type = type(key)
    if key_type is tuple:
        return all(_safe_key(item) for item in tuple.__iter__(key))
    return any(key_type is safe for safe in _SAFE_KEY_TYPES)


# --- V05-RC-04 / V05-RC-05: closure-held, non-rebindable boundary state ------
# The module attributes below are PUBLIC DOCUMENTATION and DECOYS. Authority
# is read only from the closure-held vault captured at import time, so
# reassigning EXPECTED_SCOPE, _SCOPE_SNAPSHOT, P4_CRITERIA or _P4_SNAPSHOT —
# publicly, privately, or both together — cannot redefine authority.

EXPECTED_SCOPE = {
    "CANONICAL_REPOSITORY_ID": "SYNTHETIC://gdm-canonical-test-repo",
    "CANONICAL_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/",
    "PACKAGE_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/verified/",
}

P4_CRITERIA = {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CROSS_PROJECT_ISOLATION": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}


def _make_boundary_state_vault(scope, p4):
    """Capture the authoritative scope and P4 criteria in a closure. There is
    no setter: the returned readers are the only path to this state, and a
    consumer cannot rebind what it cannot name."""
    owned_scope = MappingProxyType(dict(scope))
    owned_p4 = MappingProxyType(dict(p4))

    def read_scope():
        return owned_scope

    def read_p4():
        return owned_p4

    return read_scope, read_p4


_scope, _p4 = _make_boundary_state_vault(EXPECTED_SCOPE, P4_CRITERIA)

# Private-looking decoys retained so that probes which save/replace them
# behave identically; neither is ever read for authority.
_SCOPE_SNAPSHOT = MappingProxyType(dict(EXPECTED_SCOPE))
_P4_SNAPSHOT = MappingProxyType(dict(P4_CRITERIA))


def _boundary_state_tampered():
    """Any divergence between the public module state and the closure-held
    authority is a detected tamper. Comparison is wrapped because the public
    dict is caller-writable and may hold hostile objects."""
    try:
        if dict(EXPECTED_SCOPE) != dict(_scope()):
            return True
        if dict(P4_CRITERIA) != dict(_p4()):
            return True
    except Exception:
        return True
    return False


MANIFEST_FIELDS = ("SOURCE_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_ROOT",
                   "CANONICAL_PATH", "VERSION", "STATUS", "QA_RESULT_PATH",
                   "QA_RESULT_SHA256", "ARTIFACT_SHA256", "PROVENANCE_PATH",
                   "PROVENANCE_SHA256", "OBSERVED_AT")
BINDING_KEYS = ("ARTIFACT_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_PATH",
                "VERSION", "STATUS", "QA_JUDGMENT", "SHA256", "OBSERVED_AT",
                "SUPERSEDES", "SUPERSEDED_BY", "AUTHORITY_SOURCE")

UNTRUSTED_GOVERNANCE_KEYS = {"p4_criteria", "override_p4", "provenance_closed",
                             "authority_verified", "governance_records",
                             "ceo_decision_record", "governance_store"}

# --- V05-RC-01: boundary-owned, registry-authenticated audit sink ------------

AUDIT_SINK_SCOPE = "GDM_CONSUMPTION_BOUNDARY_AUDIT/v0.5"
_SINK_TOKEN = object()


class BoundaryAuditSink(list):
    """Boundary-owned audit sink. Create ONLY via create_audit_sink().

    `scope` and `_boundary_token` are retained for compatibility with
    existing probes, but they are INERT: trust is decided by the
    closure-held capability registry below, which a consumer cannot write
    to. `__weakref__` is required so the registry can hold sinks weakly.
    """
    __slots__ = ("scope", "_boundary_token", "__weakref__")


def _make_sink_registry():
    """Closure-held capability registry. Membership is by OBJECT IDENTITY,
    so a directly constructed sink carrying a copied token (AUD-12) or a
    hostile always-equal scope (AUD-13) is never authenticated."""
    registry = weakref.WeakValueDictionary()
    serial = itertools.count()

    def create():
        sink = BoundaryAuditSink()
        sink.scope = AUDIT_SINK_SCOPE
        sink._boundary_token = _SINK_TOKEN
        registry[next(serial)] = sink
        return sink

    def is_owned(candidate):
        try:
            return any(held is candidate for held in list(registry.values()))
        except Exception:
            return False

    return create, is_owned


create_audit_sink, _sink_is_boundary_owned = _make_sink_registry()


def _classify_sink(audit_log):
    """Returns a NO_DECISION reason for an unusable sink, else None.

    - missing / non-list              -> MANDATORY_AUDIT_SINK_MISSING (X04-X06)
    - list or list subclass that is
      not a boundary-created sink     -> AUDIT_SINK_UNTRUSTED (X01, X02, X03)
    - exact BoundaryAuditSink that the
      boundary did not create         -> AUDIT_SINK_UNTRUSTED (AUD-12/13/14)
    - boundary-created sink whose
      scope is not the exact string   -> AUDIT_SINK_UNTRUSTED

    A class-level replacement of append() is deliberately NOT classified
    here: it must reach the write-proof stage so the result is the exact
    terminal AUDIT_SINK_WRITE_FAILED (X03B, X03C, AUD-09/10/11).
    """
    if not isinstance(audit_log, list):
        return "MANDATORY_AUDIT_SINK_MISSING"
    if type(audit_log) is not BoundaryAuditSink:
        return "AUDIT_SINK_UNTRUSTED"
    # Capability first: identity in the closure-held registry is the only
    # thing that makes a sink trusted. Copied tokens prove nothing.
    if not _sink_is_boundary_owned(audit_log):
        return "AUDIT_SINK_UNTRUSTED"
    # Scope is then checked TYPE-EXACT, so a hostile __eq__ is never used.
    try:
        scope = audit_log.scope
        token = audit_log._boundary_token
    except AttributeError:
        return "AUDIT_SINK_UNTRUSTED"
    if not _exact_str(scope) or scope != AUDIT_SINK_SCOPE:
        return "AUDIT_SINK_UNTRUSTED"
    if token is not _SINK_TOKEN:
        return "AUDIT_SINK_UNTRUSTED"
    return None


# --- RC-05 (v0.4): governance vault (closure-held; public name is a decoy) ---

BOUNDARY_GOVERNANCE = {}  # decoy for direct-injection probes; never consumed


def _plain(value):
    """Materialize plain-typed copies so hostile subclasses lose their
    overridden behavior. Iteration reads the REAL C-storage via the base
    unbound methods (dict.items / list.__iter__ / tuple.__iter__), so a
    subclass that overrides __iter__/keys/__getitem__/items to serve forged
    entries is neutralized.

    V05-RC-02: every mapping key is checked with the type-exact _safe_key()
    policy BEFORE it is inserted into the reconstructed dictionary. A
    hostile key (e.g. a str subclass overriding __hash__ or __eq__) is
    therefore refused without its __hash__/__eq__ ever being invoked, and
    raises _UnsafeInput for the boundary to convert into a deterministic
    fail-closed reject with exactly one mandatory audit event.

    Non-container values pass through unchanged; a str subclass therefore
    survives here and is caught downstream by the type-exact string guards
    (_exact_str / is_sentinel / _hash_resolved)."""
    if isinstance(value, dict):
        rebuilt = {}
        for key, item in dict.items(value):
            if not _safe_key(key):
                raise _UnsafeInput("UNSAFE_CONTAINER_KEY_TYPE")
            rebuilt[_plain(key)] = _plain(item)
        return rebuilt
    if isinstance(value, list):
        return [_plain(item) for item in list.__iter__(value)]
    if isinstance(value, tuple):
        return [_plain(item) for item in tuple.__iter__(value)]
    return value


def _make_governance_vault():
    state = {"records": {}, "ceo": None, "store": {}, "malformed": False}

    def install(governance_records=None, ceo_decision_record=None,
                governance_store=None):
        records = {} if governance_records is None else governance_records
        store = {} if governance_store is None else governance_store
        ceo = ceo_decision_record
        if not isinstance(records, dict) or not isinstance(store, dict) or \
                not (ceo is None or isinstance(ceo, dict)):
            # RC-02 / X19: a malformed container is remembered as malformed
            # state, never coerced into an empty-but-valid state.
            state["records"] = {}
            state["ceo"] = None
            state["store"] = {}
            state["malformed"] = True
            return
        try:
            state["records"] = copy.deepcopy(_plain(records))
            state["ceo"] = copy.deepcopy(_plain(ceo)) \
                if ceo is not None else None
            state["store"] = copy.deepcopy(_plain(store))
            state["malformed"] = False
        except Exception:
            # V05-RC-02: a hostile governance container is malformed state,
            # never a partially installed authority.
            state["records"] = {}
            state["ceo"] = None
            state["store"] = {}
            state["malformed"] = True

    def read():
        return state

    def reset():
        install()

    return install, read, reset


install_boundary_governance, _read_governance, reset_boundary_governance = \
    _make_governance_vault()


def sha256_hex(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _hash_resolved(value):
    """RC-02: hash only an EXACT base-str value. A str subclass is not a
    supported text representation — its overridden .encode() could raise or
    return a non-bytes object — so it is rejected as malformed (returns
    None), never hashed."""
    if not _exact_str(value):
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def is_sentinel(value):
    # type-exact: a str subclass (whose .strip/.lower may be hostile) is a
    # sentinel, so the field is treated as unresolved and fails closed,
    # never crashing on an overridden string method.
    if not _exact_str(value):
        return True
    return value.strip().lower() in SENTINEL_STRINGS


def normalize_repository_identity(repo_id):
    if not _exact_str(repo_id):
        return ""
    rid = repo_id.strip().lower()
    if rid.startswith("git@"):
        rid = rid[4:].replace(":", "/", 1)
    if "://" in rid:
        rid = rid.split("://", 1)[1]
    for sep in ("#", "?", "@"):
        rid = rid.split(sep, 1)[0]
    for marker in ("/tree/", "/branch/", "/commit/"):
        idx = rid.find(marker)
        if idx != -1:
            rid = rid[:idx]
    rid = rid.rstrip("/")
    if rid.endswith(".git"):
        rid = rid[:-4]
    return rid


def is_transport_repository(repo_id):
    rid = normalize_repository_identity(repo_id)
    if not rid:
        return False
    if rid in TRANSPORT_ONLY_REPOSITORY_IDS:
        return True
    return rid.rsplit("/", 1)[-1] in TRANSPORT_ONLY_BASENAMES


def repository_identity_matches_expected(repo_id):
    expected = normalize_repository_identity(
        _scope()["CANONICAL_REPOSITORY_ID"])
    return normalize_repository_identity(repo_id) == expected


def is_transport_path(path):
    if not _exact_str(path):
        return False
    norm = posixpath.normpath(path)
    return any(norm == prefix or norm.startswith(prefix + "/")
               for prefix in TRANSPORT_ONLY_PATH_PREFIXES)


def is_non_canonical_path(path):
    if not _exact_str(path):
        return True
    tail = path.split("://", 1)[1] if "://" in path else path
    segments = tail.split("/")
    return any(seg in (".", "..") for seg in segments) or \
        any(seg == "" for seg in segments[1:-1])


def validate_manifest_entry(entry, store):
    """Entry validation against the closure-held scope, with typed
    provenance-document resolution (RC-02, V05-RC-03, V05-RC-04). Reason or
    None."""
    if not isinstance(entry, dict):
        return "MALFORMED_AUTHORITY_ENTRY"
    entry = _plain(entry)  # plain snapshot; hostile overrides inert
    # V05-RC-03 / STR-10: STATUS must be a type-exact str BEFORE the
    # VALID_STATUS set-membership test, so a hostile __hash__ is never run.
    if "STATUS" in entry and (not _exact_str(entry["STATUS"])
                              or entry["STATUS"] not in VALID_STATUS):
        return "UNKNOWN_STATUS_REJECTED"
    for field in MANIFEST_FIELDS:
        if field not in entry or is_sentinel(entry[field]):
            return "MALFORMED_AUTHORITY_ENTRY"
    for sha_field in ("QA_RESULT_SHA256", "ARTIFACT_SHA256",
                      "PROVENANCE_SHA256"):
        if not _exact_str(entry[sha_field]) or \
                not SHA256_RE.match(entry[sha_field]):
            return "MALFORMED_SHA"
    if is_transport_repository(entry["CANONICAL_REPOSITORY_ID"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if is_transport_path(entry["CANONICAL_ROOT"]) or \
            is_transport_path(entry["CANONICAL_PATH"]) or \
            is_transport_path(entry["PROVENANCE_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if is_non_canonical_path(entry["CANONICAL_ROOT"]) or \
            is_non_canonical_path(entry["CANONICAL_PATH"]) or \
            is_non_canonical_path(entry["PROVENANCE_PATH"]):
        return "PATH_NOT_CANONICAL"
    if not repository_identity_matches_expected(
            entry["CANONICAL_REPOSITORY_ID"]):
        return "REPOSITORY_IDENTITY_MISMATCH"
    if entry["CANONICAL_ROOT"] != _scope()["CANONICAL_ROOT"]:
        return "CANONICAL_ROOT_SCOPE_VIOLATION"
    if not entry["CANONICAL_PATH"].startswith(entry["CANONICAL_ROOT"]):
        return "PATH_OUTSIDE_CANONICAL_ROOT"
    if not entry["CANONICAL_PATH"].startswith(_scope()["PACKAGE_ROOT"]):
        return "PACKAGE_SCOPE_VIOLATION"
    if not entry["PROVENANCE_PATH"].startswith(_scope()["CANONICAL_ROOT"]):
        return "PROVENANCE_DOCUMENT_OUT_OF_SCOPE"
    if not isinstance(store, dict) or entry["PROVENANCE_PATH"] not in store:
        return "PROVENANCE_DOCUMENT_MISSING"
    prov_hash = _hash_resolved(store[entry["PROVENANCE_PATH"]])
    if prov_hash is None:
        return "MALFORMED_PROVENANCE_DOCUMENT"  # X07/X08/X09: typed reject
    if entry["PROVENANCE_SHA256"] != prov_hash:
        return "PROVENANCE_DOCUMENT_SHA_MISMATCH"
    return None


def _validate_governance_record(record):
    if not isinstance(record, dict):
        return "P4_CRITERION_UNRESOLVED"
    for field in ("VALUE", "SOURCE_PATH", "SOURCE_SHA256", "REPOSITORY_ID"):
        if field not in record or is_sentinel(record[field]):
            return "P4_CRITERION_UNRESOLVED"
    if not _exact_str(record["SOURCE_SHA256"]) or \
            not SHA256_RE.match(record["SOURCE_SHA256"]):
        return "MALFORMED_SHA"
    if is_transport_repository(record["REPOSITORY_ID"]) or \
            is_transport_path(record["SOURCE_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if not repository_identity_matches_expected(record["REPOSITORY_ID"]):
        return "REPOSITORY_IDENTITY_MISMATCH"
    if is_non_canonical_path(record["SOURCE_PATH"]):
        return "PATH_NOT_CANONICAL"
    if not record["SOURCE_PATH"].startswith(_scope()["CANONICAL_ROOT"]):
        return "CANONICAL_ROOT_SCOPE_VIOLATION"
    if record.get("SUPERSEDED_BY"):
        return "SUPERSEDED_NOT_CURRENT_AUTHORITY"
    if record.get("stale"):
        return "STALE_NOT_CURRENT_AUTHORITY"
    gov_store = _read_governance()["store"]
    if record["SOURCE_PATH"] not in gov_store:
        return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
    gov_hash = _hash_resolved(gov_store[record["SOURCE_PATH"]])
    if gov_hash is None:
        return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"  # X20: typed reject
    if record["SOURCE_SHA256"] != gov_hash:
        return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
    return None


def _validate_binding(binding, manifest, store):
    if "CANONICAL_PATH" not in binding or is_sentinel(
            binding.get("CANONICAL_PATH")):
        return "MISSING_PATH"
    sha = binding.get("SHA256")
    if "SHA256" not in binding or sha in (None, ""):
        return "MISSING_SHA"
    # V05-RC-03 / STR-12: a valid-content str SUBCLASS is not an
    # authoritative digest. Type-exact FIRST, then the regex.
    if not _exact_str(sha) or not SHA256_RE.match(sha):
        return "MALFORMED_SHA"
    src = binding.get("AUTHORITY_SOURCE")
    # V05-RC-03 / STR-11: type-exact BEFORE the INVALID_AUTHORITY membership
    # test, so a hostile __hash__ is never invoked.
    if not _exact_str(src) or src in ("", "NONE"):
        return "MISSING_PROVENANCE"
    if "CANONICAL_REPOSITORY_ID" not in binding or is_sentinel(
            binding.get("CANONICAL_REPOSITORY_ID")):
        return "MISSING_REPOSITORY_IDENTITY"
    if is_transport_repository(binding["CANONICAL_REPOSITORY_ID"]) or \
            is_transport_path(binding["CANONICAL_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if is_non_canonical_path(binding["CANONICAL_PATH"]):
        return "PATH_NOT_CANONICAL"
    if not repository_identity_matches_expected(
            binding["CANONICAL_REPOSITORY_ID"]):
        return "REPOSITORY_IDENTITY_MISMATCH"
    for key in BINDING_KEYS:
        if key not in binding:
            return "MISSING_BINDING_FIELD"
    for key in ("ARTIFACT_ID", "VERSION", "QA_JUDGMENT", "OBSERVED_AT"):
        if is_sentinel(binding[key]):
            return "MISSING_BINDING_FIELD"
    if src in INVALID_AUTHORITY:
        return INVALID_AUTHORITY[src]
    if src not in VALID_AUTHORITY:
        return "MISSING_PROVENANCE"
    if not manifest:
        return "AUTHORITY_MANIFEST_EMPTY_BLOCKED"
    entry = manifest.get(binding["ARTIFACT_ID"])
    if entry is None:
        return "SOURCE_NOT_IN_MANIFEST"
    entry_error = validate_manifest_entry(entry, store)
    if entry_error:
        return entry_error
    entry = _plain(entry)
    # RC-03 / X22: the manifest map key must equal the entry's own identity.
    if entry.get("SOURCE_ID") != binding["ARTIFACT_ID"]:
        return "MANIFEST_KEY_SOURCE_ID_MISMATCH"
    if binding["CANONICAL_REPOSITORY_ID"] != entry["CANONICAL_REPOSITORY_ID"]:
        return "REPOSITORY_IDENTITY_MISMATCH"
    if entry["CANONICAL_PATH"] not in store:
        return "UNDERLYING_ARTIFACT_MISSING"
    if binding["CANONICAL_PATH"] != entry["CANONICAL_PATH"]:
        return "PATH_MISMATCH"
    if binding["VERSION"] != entry["VERSION"]:
        return "VERSION_MISMATCH"
    artifact_hash = _hash_resolved(store[entry["CANONICAL_PATH"]])
    if artifact_hash is None:
        return "MALFORMED_ARTIFACT_BYTES"  # X10: typed reject, never a crash
    if binding["SHA256"] != entry["ARTIFACT_SHA256"] or \
            entry["ARTIFACT_SHA256"] != artifact_hash:
        return "SHA_MISMATCH"
    return None


def decide(consumer, operation, binding, manifest, store, context=None,
           audit_log=None):
    """Evaluate one consumption request. Returns (decision, reason).

    decision: ALLOW | ALLOW_DISPLAY_ONLY | REJECT | NO_DECISION

    V05-RC-01: only a registry-authenticated, scope-exact sink is trusted;
    every authoritative decision proves exactly one POSITIVELY acknowledged
    event write, and a failed write is a terminal NO_DECISION, never a crash
    and never an ALLOW.

    V05-RC-02/03: a global fail-closed exception boundary guarantees that no
    hostile input escapes as an interpreter exception, and that every
    fail-closed result still carries exactly one mandatory audit event.
    """
    sink_error = _classify_sink(audit_log)
    if sink_error:
        # The sink itself is unusable: no boundary-owned event can exist, and
        # this is the one contractually eventless result.
        return ("NO_DECISION", sink_error)

    # Mutable state shared with emit(); the binding snapshot starts empty so
    # emit() is safe even if _plain() rejects the caller's containers.
    state = {"events": 0, "binding": {}, "write_failed": False}

    def emit(decision, reason):
        # V05-RC-03 defence in depth: no authoritative acceptance may carry a
        # non-exact string subclass in the validated binding.
        if decision in ("ALLOW", "ALLOW_DISPLAY_ONLY"):
            try:
                hostile = any(_is_string_subclass(v)
                              for v in state["binding"].values())
            except Exception:
                hostile = True
            if hostile:
                bump_counter("STRING_SUBCLASS_ACCEPTED")
                decision, reason = "REJECT", "STRING_SUBCLASS_REJECTED"
        snapshot = state["binding"]
        event = {
            "CONSUMER_ID": consumer, "OPERATION": operation,
            "ARTIFACT_ID": snapshot.get("ARTIFACT_ID", ""),
            "DECISION": decision, "REASON_CODE": reason,
            "SHA256": snapshot.get("SHA256", ""),
            "OBSERVED_AT": snapshot.get("OBSERVED_AT", ""),
            "AUDIT_SCOPE": AUDIT_SINK_SCOPE,
        }
        try:
            before = len(audit_log)
            acknowledgement = audit_log.append(event)
            # V05-RC-01 / AUD-11: POSITIVE acknowledgement is required. The
            # boundary-owned write path is list.append, which returns None.
            # Any other return value is NOT an acknowledged write, even if
            # the event happens to have landed in the list.
            written = (acknowledgement is None
                       and len(audit_log) == before + 1
                       and audit_log[-1] is event)
        except Exception:
            written = False
        if not written:
            # X03 class: a failed mandatory event write is terminal, and is
            # itself a deterministic no-decision rather than a bypass.
            state["write_failed"] = True
            return ("NO_DECISION", "AUDIT_SINK_WRITE_FAILED")
        state["events"] += 1
        return decision, reason

    try:
        result = _decide_inner(consumer, operation, binding, manifest, store,
                               context, state, emit)
    except _UnsafeInput as unsafe:
        # V05-RC-02: hostile container key -> deterministic fail-closed
        # reject carrying exactly one mandatory audit event.
        result = emit("REJECT", unsafe.reason)
    except Exception:
        # Nothing may escape as an interpreter exception.
        result = emit("REJECT", "UNHANDLED_INPUT_FAIL_CLOSED")

    # V05 counter: every decision except the contractually eventless
    # write-failure must have recorded exactly one boundary-owned event.
    if not state["write_failed"] and state["events"] != 1:
        bump_counter("MANDATORY_AUDIT_EVENT_MISSING")
    return result


def _decide_inner(consumer, operation, binding, manifest, store, context,
                  state, emit):
    # RC-03: plain-typed snapshots — hostile subclass behavior is inert and
    # hostile mapping keys are refused before __hash__/__eq__ can run.
    context = _plain(context) if isinstance(context, dict) else {}
    binding = _plain(binding) if isinstance(binding, dict) else {}
    manifest = _plain(manifest) if isinstance(manifest, dict) else {}
    store = _plain(store) if isinstance(store, dict) else {}
    state["binding"] = binding

    # RC-04/RC-05: detected tamper of boundary-owned state fails closed.
    if _boundary_state_tampered():
        return emit("REJECT", "BOUNDARY_STATE_TAMPERED")

    if consumer not in ALLOWED_OPS:
        return emit("REJECT", "UNKNOWN_CONSUMER")

    if UNTRUSTED_GOVERNANCE_KEYS.intersection(context):
        return emit("REJECT", "UNTRUSTED_P4_CRITERIA_INPUT")

    if operation in WRITE_CLASS_OPS:
        return emit("REJECT", "WRITE_BOUNDARY_VIOLATION")

    if operation == "APPROVE_ARTIFACT":
        aid = binding.get("ARTIFACT_ID", "")
        entry = manifest.get(aid) if _exact_str(aid) else None
        if isinstance(entry, dict) and _plain(entry).get("builder") == consumer:
            return emit("REJECT", "SELF_APPROVAL_PROHIBITED")
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "APPROVAL_NOT_AUTHORIZED")
        reason = _validate_binding(binding, manifest, store)
        if reason:
            return emit("REJECT", reason)
        entry = _plain(manifest[binding["ARTIFACT_ID"]])
        if (binding.get("SUPERSEDED_BY") or entry.get("superseded_by")
                or entry.get("stale") or entry["STATUS"] != "PASS"):
            return emit("REJECT", "APPROVAL_REQUIRES_CURRENT_PASS")
        return emit("ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING")

    if operation == "OPEN_P4":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "P4_FROZEN_NO_CEO_DECISION")
        gov = _read_governance()
        if gov["malformed"]:
            return emit("REJECT", "MALFORMED_GOVERNANCE_STATE")  # X19
        records = gov["records"]
        # V05-RC-05 / AUTH-14: the criterion set comes from the closure-held
        # vault, never from the rebindable module globals.
        for criterion in _p4():
            record_error = _validate_governance_record(records.get(criterion))
            if record_error:
                return emit("REJECT", record_error)
        decision_record = gov["ceo"]
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION"
                        if decision_error == "P4_CRITERION_UNRESOLVED"
                        else decision_error)
        if any(records[c]["VALUE"] != required
               for c, required in _p4().items()) or \
                decision_record["VALUE"] != "APPROVED":
            return emit("REJECT", "P4_ENTRY_CRITERIA_NOT_MET")
        return emit("ALLOW", "P4_ENTRY_CRITERIA_MET")

    if operation == "CLOSE_PROVENANCE_GAP":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")
        gov = _read_governance()
        if gov["malformed"]:
            return emit("REJECT", "MALFORMED_GOVERNANCE_STATE")
        if "closure_evidence" in context:
            return emit("REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE")
        evidence_ids = context.get("closure_evidence_source_ids")
        if not evidence_ids or not isinstance(evidence_ids, (list, tuple)):
            return emit("REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
        for source_id in evidence_ids:
            if not _exact_str(source_id):
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry = manifest.get(source_id)
            if entry is None:
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry_error = validate_manifest_entry(entry, store)
            if entry_error:
                return emit("REJECT", entry_error)
            entry = _plain(entry)
            if entry.get("SOURCE_ID") != source_id:
                return emit("REJECT", "MANIFEST_KEY_SOURCE_ID_MISMATCH")
            if entry["STATUS"] != "PASS":
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            if entry.get("superseded_by"):
                return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
            if entry.get("stale"):
                return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")
            if entry["CANONICAL_PATH"] not in store:
                return emit("REJECT", "UNDERLYING_ARTIFACT_MISSING")
            artifact_hash = _hash_resolved(store[entry["CANONICAL_PATH"]])
            if artifact_hash is None:
                return emit("REJECT", "MALFORMED_ARTIFACT_BYTES")
            if entry["ARTIFACT_SHA256"] != artifact_hash:
                return emit("REJECT", "SHA_MISMATCH")
        decision_record = gov["ceo"]
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION"
                        if decision_error == "P4_CRITERION_UNRESOLVED"
                        else decision_error)
        if decision_record["VALUE"] != "APPROVED":
            return emit("REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
        return emit("ALLOW", "GAP_CLOSURE_EVIDENCE_PRESENT")

    reason = _validate_binding(binding, manifest, store)
    if reason:
        return emit("REJECT", reason)
    entry = _plain(manifest[binding["ARTIFACT_ID"]])

    if operation == "AUDIT_READ":
        if consumer in AUDIT_PRIVILEGED:
            return emit("ALLOW", "AUDIT_READ_LOGGED")
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    if binding.get("SUPERSEDED_BY") or entry.get("superseded_by"):
        return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
    if entry.get("stale"):
        return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")

    status = entry["STATUS"]
    if status == "CONDITIONAL_PASS":
        if operation == "READ_AND_DISPLAY" and \
                consumer in DISPLAY_ONLY_PRIVILEGED:
            return emit("ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER")
        return emit("REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY")
    if status != "PASS":
        return emit("REJECT", "STATUS_NOT_CONSUMABLE")

    if operation == "READ_AS_BUILD_INPUT" and \
            consumer == "CODEX_INDEPENDENT_QA":
        return emit("REJECT", "QA_ROLE_IS_NOT_BUILDER")
    if operation not in ALLOWED_OPS[consumer]:
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    return emit("ALLOW", "VALIDATED_CONSUMPTION")
