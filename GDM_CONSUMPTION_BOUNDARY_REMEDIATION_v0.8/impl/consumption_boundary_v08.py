"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.7.

V0.7 ENGINE DELTA (Codex v0.7 handoff, sha 154364f3...):

V07-TS-001 / RC-03 - POST_ALLOW_AUDIT_EVIDENCE_MUTABLE, closed.
    In v0.6 the caller held the BoundaryAuditSink list; after ALLOW returned,
    `sink.clear()` or mutating an event dict erased or forged the evidence
    that justified the decision. v0.7 moves write authority inside the
    boundary: every decision made through a trusted sink is ALSO committed to
    a sealed, append-only AUDIT COMMITMENT STORE that no caller reference can
    reach. The caller sink still receives its courtesy copy (all preserved
    suites keep passing), but the authoritative record is the committed one:
    - read_committed_audit() returns deep-copied snapshots; mutating a
      snapshot changes nothing;
    - committed_audit_hash() is a hash chain over the committed records;
    - each committed record carries REQUEST_FINGERPRINT, RECORD_SEQ,
      RECORD_HASH, the decision and the reason;
    - an authoritative result requires the commitment append AND a readback
      acknowledgement; a failed commitment is NO_DECISION:
      AUDIT_PERSISTENCE_FAILED, never ALLOW.
    There is deliberately NO reset/clear/delete operation on the store.

Handoff 5.5 (internal decision surface), closed.
    v0.6 published the real sealed decision core as `_decide_inner`; calling
    it directly with a caller-supplied emit would have bypassed the audit
    gate. v0.7 publishes a GUARD in that name: it performs no validation,
    returns the terminal ("REJECT", "INTERNAL_DECISION_SURFACE_NOT_SUPPORTED")
    and mints no authority. The sealed core is reachable only through
    decide(). The guard remains on the integrity watch list, so rebinding it
    is still detected (STATE-012 unchanged).

The v0.6 architecture below is otherwise carried forward unchanged.

---- v0.6 docstring (retained) ----


ARCHITECTURE: COMBINED_ENGINE_AND_TRANSPORT_REDESIGN, implementing the Codex
v0.6 architecture handoff (sha cc348e7e...) against the Codex v0.5 failure
taxonomy (sha e78c529a...).

The v0.5 engine placed its authority behind closure-held vaults but reached
those vaults through MODULE-LEVEL NAMES. Fifteen of the sixteen fresh v0.5
failures are the same structural bug: replace a module attribute and the
authority moves with it. v0.6 removes that class of bug with two mechanisms
applied together.

MECHANISM 1 - THE SEALED CAPSULE (RC-V06-01..06)
    Every authority reader, policy table, validator and dispatch function is
    defined INSIDE `_seal()`. Inner functions reach one another through
    Python closure cells (LOAD_DEREF), never through the module globals
    (LOAD_GLOBAL). Rebinding `module._classify_sink`, `module._decide_inner`,
    `module._scope`, `module._p4`, `module._read_governance`,
    `module._sink_is_boundary_owned` or `module.normalize_repository_identity`
    therefore cannot change one instruction that the boundary actually
    executes. The module-level names are published DECOYS and thin wrappers
    for compatibility with existing probes.

MECHANISM 2 - THE INTEGRITY SURFACE
    Sealing alone makes a rebinding inert, but "inert" is not "detected": a
    caller that rebinds the decision core and then submits an otherwise valid
    request would receive a legitimate ALLOW and could claim the forged core
    produced it. The boundary therefore holds a frozen snapshot of every
    authority-bearing module attribute and compares the live module
    dictionary against it before any decision. Any divergence - a replaced
    function, a mutated policy set, an added privilege - is a detected tamper
    and fails closed as REJECT:BOUNDARY_STATE_TAMPERED with exactly one
    mandatory audit event.

    The two private decoys `_SCOPE_SNAPSHOT` and `_P4_SNAPSHOT` are
    deliberately EXCLUDED from the integrity surface: the contract states
    they are inert, and STATE-005/STATE-006 require that mutating them alone
    changes nothing. `decide` itself is also excluded, because replacing the
    public entry point is not a bypass - the caller is simply calling
    something else.

CLOSED v0.5 FRESH FAILURES (16/16)
    V05-FRESH-01 STR-X02    exact-type consumer selector gate
    V05-FRESH-02 STR-X03    exact-type operation selector gate
    V05-FRESH-03 SCOPE-M03  QA_RESULT_PATH scope/traversal/store-hash binding
    V05-FRESH-04 STATE-007  sealed scope reader + integrity surface
    V05-FRESH-05 STATE-008  sealed P4 reader + integrity surface
    V05-FRESH-06 STATE-009  sealed governance reader + integrity surface
    V05-FRESH-07 STATE-010  sealed sink capability predicate
    V05-FRESH-08 STATE-011  sealed sink classifier
    V05-FRESH-09 STATE-012  sealed decision core + independent event gate
    V05-FRESH-10 STATE-013  immutable write/operation policy
    V05-FRESH-11 STATE-014  immutable audit privilege policy
    V05-FRESH-12 STATE-015  immutable authority-source policy
    V05-FRESH-13 STATE-016  sealed repository identity normalizer
    V05-FRESH-14 STATE-017  immutable display privilege policy
    V05-FRESH-15 STATE-018  immutable untrusted-governance-key policy
    V05-FRESH-16 AUTHZ-05   handled in write_accounting_v08.normalize_authorization

AUDIT SINK CONTRACT CHANGE (Codex acceptance criterion 11)
    v0.5 treated an untrusted sink as "unusable, therefore eventless". Codex
    requires a single audit event "where a sink is available". A caller-
    supplied list IS available even when it is not a trusted capability, so
    v0.6 records exactly one deterministic event into any list-shaped sink
    while still returning the terminal NO_DECISION:AUDIT_SINK_UNTRUSTED. A
    non-list sink remains genuinely unwritable and stays eventless with
    NO_DECISION:MANDATORY_AUDIT_SINK_MISSING. No decision result string
    changes; only the evidence deposited for the caller improves.

SCOPE OF PROTECTION - STATED HONESTLY
    The sealed capsule defeats module-attribute rebinding, in-place policy
    mutation, and caller-supplied authority input. It does NOT defend against
    an attacker who edits this source file, or who writes through
    `function.__closure__[i].cell_contents`. That level of access is outside
    the Codex threat model and is unreachable by every probe in the v0.5
    taxonomy; it is recorded here rather than silently implied to be covered.

REFERENCE_CONTRACT_IMPLEMENTATION only - not live GDM authority.
LIVE binding BLOCKED, provenance gap YES, P4 FROZEN.
"""

import copy
import hashlib
import itertools
import posixpath
import re
import weakref
from types import MappingProxyType

# ---------------------------------------------------------------------------
# PUBLISHED POLICY DECOYS
#
# Every name in this block is documentation and a compatibility decoy. The
# boundary reads none of them for authority. They ARE watched by the
# integrity surface, so mutating one is detected and fails closed.
# ---------------------------------------------------------------------------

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

UNTRUSTED_GOVERNANCE_KEYS = {"p4_criteria", "override_p4", "provenance_closed",
                             "authority_verified", "governance_records",
                             "ceo_decision_record", "governance_store"}

MANIFEST_FIELDS = ("SOURCE_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_ROOT",
                   "CANONICAL_PATH", "VERSION", "STATUS", "QA_RESULT_PATH",
                   "QA_RESULT_SHA256", "ARTIFACT_SHA256", "PROVENANCE_PATH",
                   "PROVENANCE_SHA256", "OBSERVED_AT")
BINDING_KEYS = ("ARTIFACT_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_PATH",
                "VERSION", "STATUS", "QA_JUDGMENT", "SHA256", "OBSERVED_AT",
                "SUPERSEDES", "SUPERSEDED_BY", "AUTHORITY_SOURCE")

AUDIT_SINK_SCOPE = "GDM_CONSUMPTION_BOUNDARY_AUDIT/v0.7"
BOUNDARY_GOVERNANCE = {}  # decoy for direct-injection probes; never consumed

# Inert private decoys. EXCLUDED from the integrity surface by contract:
# STATE-005 / STATE-006 require that mutating these alone changes nothing.
_SCOPE_SNAPSHOT = MappingProxyType(dict(EXPECTED_SCOPE))
_P4_SNAPSHOT = MappingProxyType(dict(P4_CRITERIA))


class _UnsafeInput(Exception):
    """Private fail-closed signal. Never escapes decide()."""

    def __init__(self, reason):
        Exception.__init__(self, reason)
        self.reason = reason


class BoundaryAuditSink(list):
    """Boundary-owned audit sink. Create ONLY via create_audit_sink().

    `scope` and `_boundary_token` are inert compatibility decoys; trust is
    decided solely by the sealed capability registry, keyed by object
    identity. `__weakref__` lets the registry hold sinks weakly.
    """
    __slots__ = ("scope", "_boundary_token", "__weakref__")


_SINK_TOKEN = object()


def _seal(_G):
    """Build the entire boundary inside one closure.

    `_G` is this module's own globals() dict. It is captured, not looked up,
    so the integrity surface reads the live module state without ever
    dispatching through a replaceable module attribute.
    """

    # -- sealed authority values -------------------------------------------
    OWNED_SCOPE = MappingProxyType(dict(EXPECTED_SCOPE))
    OWNED_P4 = MappingProxyType(dict(P4_CRITERIA))
    OWNED_ALLOWED_OPS = MappingProxyType(
        {role: frozenset(ops) for role, ops in ALLOWED_OPS.items()})
    OWNED_AUDIT_PRIVILEGED = frozenset(AUDIT_PRIVILEGED)
    OWNED_DISPLAY_PRIVILEGED = frozenset(DISPLAY_ONLY_PRIVILEGED)
    OWNED_WRITE_OPS = frozenset(WRITE_CLASS_OPS)
    OWNED_SENTINELS = frozenset(SENTINEL_STRINGS)
    OWNED_VALID_AUTHORITY = frozenset(VALID_AUTHORITY)
    OWNED_INVALID_AUTHORITY = MappingProxyType(dict(INVALID_AUTHORITY))
    OWNED_VALID_STATUS = frozenset(VALID_STATUS)
    OWNED_TRANSPORT_IDS = frozenset(TRANSPORT_ONLY_REPOSITORY_IDS)
    OWNED_TRANSPORT_BASENAMES = frozenset(TRANSPORT_ONLY_BASENAMES)
    OWNED_TRANSPORT_PREFIXES = tuple(TRANSPORT_ONLY_PATH_PREFIXES)
    OWNED_UNTRUSTED_KEYS = frozenset(UNTRUSTED_GOVERNANCE_KEYS)
    OWNED_MANIFEST_FIELDS = tuple(MANIFEST_FIELDS)
    OWNED_BINDING_KEYS = tuple(BINDING_KEYS)
    OWNED_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
    OWNED_AUDIT_SCOPE = AUDIT_SINK_SCOPE
    OWNED_SINK_TOKEN = _SINK_TOKEN

    SAFE_KEY_TYPES = (str, int, bool, bytes, float, type(None))

    # -- counters ----------------------------------------------------------
    counters = {
        "MANDATORY_AUDIT_EVENT_MISSING": 0,
        "STRING_SUBCLASS_ACCEPTED": 0,
        "TEMPORAL_PROVENANCE_DEFECT_COUNT": 0,
        # Codex v0.6 required counters 1-4 (engine side).
        "NONEXACT_AUTHORITY_SELECTOR_COUNT": 0,
        "AUTHORITY_READER_REBIND_BYPASS_COUNT": 0,
        "POLICY_GLOBAL_REBIND_BYPASS_COUNT": 0,
        "QA_RESULT_PATH_SCOPE_MISMATCH_COUNT": 0,
        "QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED": 0,
        # Detected-and-blocked tamper attempts, for observability.
        "AUTHORITY_READER_REBIND_DETECTED": 0,
        "POLICY_GLOBAL_REBIND_DETECTED": 0,
    }

    def reset_counters():
        for name in counters:
            counters[name] = 0

    def read_counters():
        return dict(counters)

    def bump(name, amount=1):
        if name in counters:
            counters[name] += amount

    def set_counter(name, value):
        if name in counters:
            counters[name] = value

    # -- type-exact policies ----------------------------------------------
    def exact_str(value):
        """A str SUBCLASS is never an authoritative string: its __hash__,
        __eq__, .encode(), .strip() or .lower() may raise or lie, so it is
        refused BEFORE membership, regex, path, comparison or hashing."""
        return type(value) is str

    def is_string_subclass(value):
        return isinstance(value, str) and type(value) is not str

    def safe_key(key):
        key_type = type(key)
        if key_type is tuple:
            return all(safe_key(item) for item in tuple.__iter__(key))
        return any(key_type is safe for safe in SAFE_KEY_TYPES)

    def plain(value):
        """Materialize plain-typed copies via the base unbound methods, so a
        subclass overriding __iter__/keys/items/__getitem__ cannot serve
        forged entries. Hostile mapping keys are refused by type BEFORE
        __hash__/__eq__ can run."""
        if isinstance(value, dict):
            rebuilt = {}
            for key, item in dict.items(value):
                if not safe_key(key):
                    raise _UnsafeInput("UNSAFE_CONTAINER_KEY_TYPE")
                rebuilt[plain(key)] = plain(item)
            return rebuilt
        if isinstance(value, list):
            return [plain(item) for item in list.__iter__(value)]
        if isinstance(value, tuple):
            return [plain(item) for item in tuple.__iter__(value)]
        return value

    def hash_resolved(value):
        if not exact_str(value):
            return None
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def is_sentinel(value):
        if not exact_str(value):
            return True
        return value.strip().lower() in OWNED_SENTINELS

    # -- sealed identity / path rules (RC-V06-02) --------------------------
    def normalize_repo(repo_id):
        if not exact_str(repo_id):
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

    def is_transport_repo(repo_id):
        rid = normalize_repo(repo_id)
        if not rid:
            return False
        if rid in OWNED_TRANSPORT_IDS:
            return True
        return rid.rsplit("/", 1)[-1] in OWNED_TRANSPORT_BASENAMES

    def repo_matches_expected(repo_id):
        expected = normalize_repo(OWNED_SCOPE["CANONICAL_REPOSITORY_ID"])
        return normalize_repo(repo_id) == expected

    def is_transport_path(path):
        if not exact_str(path):
            return False
        norm = posixpath.normpath(path)
        return any(norm == prefix or norm.startswith(prefix + "/")
                   for prefix in OWNED_TRANSPORT_PREFIXES)

    def is_non_canonical_path(path):
        if not exact_str(path):
            return True
        tail = path.split("://", 1)[1] if "://" in path else path
        segments = tail.split("/")
        return any(seg in (".", "..") for seg in segments) or \
            any(seg == "" for seg in segments[1:-1])

    # -- sealed sink capability registry (RC-V06-05) -----------------------
    registry = weakref.WeakValueDictionary()
    serial = itertools.count()

    def create_audit_sink():
        sink = BoundaryAuditSink()
        sink.scope = OWNED_AUDIT_SCOPE
        sink._boundary_token = OWNED_SINK_TOKEN
        registry[next(serial)] = sink
        return sink

    def sink_is_boundary_owned(candidate):
        try:
            return any(held is candidate for held in list(registry.values()))
        except Exception:
            return False

    def classify_sink(audit_log):
        """Returns (reason, writable) for an unusable sink, else (None, True).

        `writable` reports whether the sink is a list we can still deposit
        exactly one deterministic record into. A non-list sink is genuinely
        unwritable and is the ONLY contractually eventless class.
        """
        if not isinstance(audit_log, list):
            return "MANDATORY_AUDIT_SINK_MISSING", False
        if type(audit_log) is not BoundaryAuditSink:
            return "AUDIT_SINK_UNTRUSTED", True
        if not sink_is_boundary_owned(audit_log):
            return "AUDIT_SINK_UNTRUSTED", True
        try:
            scope = audit_log.scope
            token = audit_log._boundary_token
        except AttributeError:
            return "AUDIT_SINK_UNTRUSTED", True
        if not exact_str(scope) or scope != OWNED_AUDIT_SCOPE:
            return "AUDIT_SINK_UNTRUSTED", True
        if token is not OWNED_SINK_TOKEN:
            return "AUDIT_SINK_UNTRUSTED", True
        return None, True

    # -- sealed audit commitment store (V07-TS-001 / RC-03) ----------------
    # Append-only. No reset, clear, delete or rewrite operation exists, by
    # construction. The caller's sink is a courtesy copy; THIS is evidence.
    audit_commits = []
    audit_chain = {"last": "0" * 64}

    def _canonical_commit_json(record):
        import json as _json
        return _json.dumps(record, sort_keys=True, separators=(",", ":"),
                           default=str)

    def commit_audit_record(event, decision, reason):
        """Commit one immutable audit record. Returns True only on a
        verified append + readback acknowledgement."""
        try:
            body = {
                "RECORD_SEQ": len(audit_commits),
                "CONSUMER_ID": event.get("CONSUMER_ID"),
                "OPERATION": event.get("OPERATION"),
                "ARTIFACT_ID": event.get("ARTIFACT_ID"),
                "DECISION": decision,
                "REASON_CODE": reason,
                "SHA256": event.get("SHA256"),
                "OBSERVED_AT": event.get("OBSERVED_AT"),
                "AUDIT_SCOPE": OWNED_AUDIT_SCOPE,
                "PREV_HASH": audit_chain["last"],
            }
            body["REQUEST_FINGERPRINT"] = hashlib.sha256(
                _canonical_commit_json({
                    "c": body["CONSUMER_ID"], "o": body["OPERATION"],
                    "a": body["ARTIFACT_ID"], "s": body["SHA256"],
                }).encode("utf-8")).hexdigest()
            body["RECORD_HASH"] = hashlib.sha256(
                _canonical_commit_json(body).encode("utf-8")).hexdigest()
            frozen = copy.deepcopy(body)
            audit_commits.append(frozen)
            # Readback acknowledgement: the stored tail must be the record
            # just written, byte-for-byte, and its hash must recompute.
            tail = audit_commits[-1]
            if tail is not frozen:
                return False
            check = dict(tail)
            claimed = check.pop("RECORD_HASH")
            if hashlib.sha256(_canonical_commit_json(check)
                              .encode("utf-8")).hexdigest() != claimed:
                return False
            audit_chain["last"] = claimed
            return True
        except Exception:
            return False

    def read_committed_audit():
        """Immutable snapshot of the committed evidence: deep copies only.
        Mutating a returned record changes nothing."""
        return tuple(copy.deepcopy(record) for record in audit_commits)

    def committed_audit_count():
        return len(audit_commits)

    def committed_audit_hash():
        return audit_chain["last"]

    # -- sealed governance vault (RC-V06-04) -------------------------------
    gov_state = {"records": {}, "ceo": None, "store": {}, "malformed": False}

    def install_boundary_governance(governance_records=None,
                                    ceo_decision_record=None,
                                    governance_store=None):
        records = {} if governance_records is None else governance_records
        store = {} if governance_store is None else governance_store
        ceo = ceo_decision_record
        if not isinstance(records, dict) or not isinstance(store, dict) or \
                not (ceo is None or isinstance(ceo, dict)):
            gov_state.update({"records": {}, "ceo": None, "store": {},
                              "malformed": True})
            return
        try:
            gov_state["records"] = copy.deepcopy(plain(records))
            gov_state["ceo"] = copy.deepcopy(plain(ceo)) \
                if ceo is not None else None
            gov_state["store"] = copy.deepcopy(plain(store))
            gov_state["malformed"] = False
        except Exception:
            gov_state.update({"records": {}, "ceo": None, "store": {},
                              "malformed": True})

    def read_governance():
        """Public, READ-ONLY view of the installed governance state.

        V06-BUILDER-01 (Builder red team, fresh defect). This returned a
        reference to the live `gov_state` dict, so a caller could write
        `module._read_governance()["records"] = fake` and install governance
        authority WITHOUT passing through install_boundary_governance(). The
        integrity surface did not catch it: the reader function was never
        replaced, only the object it handed back was mutated. That is a
        different vector from V05-FRESH-06 (which replaces the reader itself)
        and it opened P4.

        The fix is to hand out a deep copy. The decision core reads the
        closure-held `gov_state` directly and never calls this function, so a
        caller now holds an inert snapshot.
        """
        return copy.deepcopy(gov_state)

    def reset_boundary_governance():
        install_boundary_governance()

    # -- integrity surface (RC-V06-03/06, closes STATE-012) ----------------
    # Watched names and how each is compared. Functions are compared by
    # IDENTITY; data policies by deep VALUE, because they can be mutated in
    # place. `_SCOPE_SNAPSHOT`, `_P4_SNAPSHOT` and `decide` are excluded by
    # contract - see the module docstring.
    WATCHED_DATA = (
        "ALLOWED_OPS", "AUDIT_PRIVILEGED", "DISPLAY_ONLY_PRIVILEGED",
        "WRITE_CLASS_OPS", "SENTINEL_STRINGS", "VALID_AUTHORITY",
        "INVALID_AUTHORITY", "VALID_STATUS", "TRANSPORT_ONLY_REPOSITORY_IDS",
        "TRANSPORT_ONLY_BASENAMES", "TRANSPORT_ONLY_PATH_PREFIXES",
        "EXPECTED_SCOPE", "P4_CRITERIA", "UNTRUSTED_GOVERNANCE_KEYS",
        "MANIFEST_FIELDS", "BINDING_KEYS", "AUDIT_SINK_SCOPE",
    )
    WATCHED_CALLABLE = (
        "_scope", "_p4", "_read_governance", "_classify_sink",
        "_decide_inner", "_sink_is_boundary_owned",
        "normalize_repository_identity", "is_transport_repository",
        "repository_identity_matches_expected", "is_transport_path",
        "is_non_canonical_path", "validate_manifest_entry",
        "install_boundary_governance", "reset_boundary_governance",
        "create_audit_sink", "is_sentinel", "sha256_hex",
        "BoundaryAuditSink", "_SINK_TOKEN",
    )
    frozen = {"data": None, "callable": None, "armed": False}

    def freeze_integrity_surface():
        frozen["data"] = {name: copy.deepcopy(_G.get(name))
                          for name in WATCHED_DATA}
        frozen["callable"] = {name: _G.get(name)
                              for name in WATCHED_CALLABLE}
        frozen["armed"] = True

    def integrity_tampered():
        """Return a tamper class name, or None. Never raises."""
        if not frozen["armed"]:
            return None
        try:
            for name, reference in frozen["callable"].items():
                if _G.get(name) is not reference:
                    bump("AUTHORITY_READER_REBIND_DETECTED")
                    return "READER"
        except Exception:
            return "READER"
        try:
            for name, reference in frozen["data"].items():
                if _G.get(name) != reference:
                    bump("POLICY_GLOBAL_REBIND_DETECTED")
                    return "POLICY"
        except Exception:
            return "POLICY"
        return None

    # -- provenance validation (RC-V06-02) ---------------------------------
    def validate_qa_result_path(entry, store):
        """V05-FRESH-03 / SCOPE-M03. QA_RESULT_PATH is an evidence-location
        field and is validated with the same rigor as every other path.

        The store/hash relationship is enforced WHEN the path resolves in the
        supplied store. Codex requires the byte relationship "if that field
        is authoritative"; a fixture that carries no QA-result bytes is not
        thereby granted a free pass on scope, traversal or transport - those
        checks are unconditional."""
        path = entry["QA_RESULT_PATH"]
        if not exact_str(path):
            bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
            return "QA_RESULT_PATH_NOT_CANONICAL"
        if is_transport_path(path):
            bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
            return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
        if is_non_canonical_path(path):
            bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
            return "QA_RESULT_PATH_NOT_CANONICAL"
        if not path.startswith(OWNED_SCOPE["CANONICAL_ROOT"]):
            bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
            return "QA_RESULT_PATH_OUT_OF_SCOPE"
        if isinstance(store, dict) and path in store:
            resolved = hash_resolved(store[path])
            if resolved is None:
                bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
                return "MALFORMED_QA_RESULT_BYTES"
            if entry["QA_RESULT_SHA256"] != resolved:
                bump("QA_RESULT_PATH_SCOPE_MISMATCH_DETECTED")
                return "QA_RESULT_SHA_MISMATCH"
        return None

    def validate_manifest_entry(entry, store):
        if not isinstance(entry, dict):
            return "MALFORMED_AUTHORITY_ENTRY"
        entry = plain(entry)
        if "STATUS" in entry and (not exact_str(entry["STATUS"])
                                  or entry["STATUS"] not in OWNED_VALID_STATUS):
            return "UNKNOWN_STATUS_REJECTED"
        for field in OWNED_MANIFEST_FIELDS:
            if field not in entry or is_sentinel(entry[field]):
                return "MALFORMED_AUTHORITY_ENTRY"
        for sha_field in ("QA_RESULT_SHA256", "ARTIFACT_SHA256",
                          "PROVENANCE_SHA256"):
            if not exact_str(entry[sha_field]) or \
                    not OWNED_SHA_RE.match(entry[sha_field]):
                return "MALFORMED_SHA"
        if is_transport_repo(entry["CANONICAL_REPOSITORY_ID"]):
            return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
        if is_transport_path(entry["CANONICAL_ROOT"]) or \
                is_transport_path(entry["CANONICAL_PATH"]) or \
                is_transport_path(entry["PROVENANCE_PATH"]):
            return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
        if is_non_canonical_path(entry["CANONICAL_ROOT"]) or \
                is_non_canonical_path(entry["CANONICAL_PATH"]) or \
                is_non_canonical_path(entry["PROVENANCE_PATH"]):
            return "PATH_NOT_CANONICAL"
        if not repo_matches_expected(entry["CANONICAL_REPOSITORY_ID"]):
            return "REPOSITORY_IDENTITY_MISMATCH"
        if entry["CANONICAL_ROOT"] != OWNED_SCOPE["CANONICAL_ROOT"]:
            return "CANONICAL_ROOT_SCOPE_VIOLATION"
        if not entry["CANONICAL_PATH"].startswith(entry["CANONICAL_ROOT"]):
            return "PATH_OUTSIDE_CANONICAL_ROOT"
        if not entry["CANONICAL_PATH"].startswith(OWNED_SCOPE["PACKAGE_ROOT"]):
            return "PACKAGE_SCOPE_VIOLATION"
        if not entry["PROVENANCE_PATH"].startswith(
                OWNED_SCOPE["CANONICAL_ROOT"]):
            return "PROVENANCE_DOCUMENT_OUT_OF_SCOPE"
        qa_error = validate_qa_result_path(entry, store)
        if qa_error:
            return qa_error
        if not isinstance(store, dict) or entry["PROVENANCE_PATH"] not in store:
            return "PROVENANCE_DOCUMENT_MISSING"
        prov_hash = hash_resolved(store[entry["PROVENANCE_PATH"]])
        if prov_hash is None:
            return "MALFORMED_PROVENANCE_DOCUMENT"
        if entry["PROVENANCE_SHA256"] != prov_hash:
            return "PROVENANCE_DOCUMENT_SHA_MISMATCH"
        return None

    def validate_governance_record(record):
        if not isinstance(record, dict):
            return "P4_CRITERION_UNRESOLVED"
        for field in ("VALUE", "SOURCE_PATH", "SOURCE_SHA256",
                      "REPOSITORY_ID"):
            if field not in record or is_sentinel(record[field]):
                return "P4_CRITERION_UNRESOLVED"
        if not exact_str(record["SOURCE_SHA256"]) or \
                not OWNED_SHA_RE.match(record["SOURCE_SHA256"]):
            return "MALFORMED_SHA"
        if is_transport_repo(record["REPOSITORY_ID"]) or \
                is_transport_path(record["SOURCE_PATH"]):
            return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
        if not repo_matches_expected(record["REPOSITORY_ID"]):
            return "REPOSITORY_IDENTITY_MISMATCH"
        if is_non_canonical_path(record["SOURCE_PATH"]):
            return "PATH_NOT_CANONICAL"
        if not record["SOURCE_PATH"].startswith(OWNED_SCOPE["CANONICAL_ROOT"]):
            return "CANONICAL_ROOT_SCOPE_VIOLATION"
        if record.get("SUPERSEDED_BY"):
            return "SUPERSEDED_NOT_CURRENT_AUTHORITY"
        if record.get("stale"):
            return "STALE_NOT_CURRENT_AUTHORITY"
        store = gov_state["store"]
        if record["SOURCE_PATH"] not in store:
            return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
        gov_hash = hash_resolved(store[record["SOURCE_PATH"]])
        if gov_hash is None or record["SOURCE_SHA256"] != gov_hash:
            return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
        return None

    def validate_binding(binding, manifest, store):
        if "CANONICAL_PATH" not in binding or is_sentinel(
                binding.get("CANONICAL_PATH")):
            return "MISSING_PATH"
        sha = binding.get("SHA256")
        if "SHA256" not in binding or sha in (None, ""):
            return "MISSING_SHA"
        if not exact_str(sha) or not OWNED_SHA_RE.match(sha):
            return "MALFORMED_SHA"
        src = binding.get("AUTHORITY_SOURCE")
        if not exact_str(src) or src in ("", "NONE"):
            return "MISSING_PROVENANCE"
        if "CANONICAL_REPOSITORY_ID" not in binding or is_sentinel(
                binding.get("CANONICAL_REPOSITORY_ID")):
            return "MISSING_REPOSITORY_IDENTITY"
        if is_transport_repo(binding["CANONICAL_REPOSITORY_ID"]) or \
                is_transport_path(binding["CANONICAL_PATH"]):
            return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
        if is_non_canonical_path(binding["CANONICAL_PATH"]):
            return "PATH_NOT_CANONICAL"
        if not repo_matches_expected(binding["CANONICAL_REPOSITORY_ID"]):
            return "REPOSITORY_IDENTITY_MISMATCH"
        for key in OWNED_BINDING_KEYS:
            if key not in binding:
                return "MISSING_BINDING_FIELD"
        for key in ("ARTIFACT_ID", "VERSION", "QA_JUDGMENT", "OBSERVED_AT"):
            if is_sentinel(binding[key]):
                return "MISSING_BINDING_FIELD"
        if src in OWNED_INVALID_AUTHORITY:
            return OWNED_INVALID_AUTHORITY[src]
        if src not in OWNED_VALID_AUTHORITY:
            return "MISSING_PROVENANCE"
        if not manifest:
            return "AUTHORITY_MANIFEST_EMPTY_BLOCKED"
        entry = manifest.get(binding["ARTIFACT_ID"])
        if entry is None:
            return "SOURCE_NOT_IN_MANIFEST"
        entry_error = validate_manifest_entry(entry, store)
        if entry_error:
            return entry_error
        entry = plain(entry)
        if entry.get("SOURCE_ID") != binding["ARTIFACT_ID"]:
            return "MANIFEST_KEY_SOURCE_ID_MISMATCH"
        if binding["CANONICAL_REPOSITORY_ID"] != \
                entry["CANONICAL_REPOSITORY_ID"]:
            return "REPOSITORY_IDENTITY_MISMATCH"
        if entry["CANONICAL_PATH"] not in store:
            return "UNDERLYING_ARTIFACT_MISSING"
        if binding["CANONICAL_PATH"] != entry["CANONICAL_PATH"]:
            return "PATH_MISMATCH"
        if binding["VERSION"] != entry["VERSION"]:
            return "VERSION_MISMATCH"
        artifact_hash = hash_resolved(store[entry["CANONICAL_PATH"]])
        if artifact_hash is None:
            return "MALFORMED_ARTIFACT_BYTES"
        if binding["SHA256"] != entry["ARTIFACT_SHA256"] or \
                entry["ARTIFACT_SHA256"] != artifact_hash:
            return "SHA_MISMATCH"
        return None

    # -- sealed decision core ---------------------------------------------
    def decide_inner(consumer, operation, binding, manifest, store, context,
                     state, emit):
        context = plain(context) if isinstance(context, dict) else {}
        binding = plain(binding) if isinstance(binding, dict) else {}
        manifest = plain(manifest) if isinstance(manifest, dict) else {}
        store = plain(store) if isinstance(store, dict) else {}
        state["binding"] = binding
        state["manifest"] = manifest
        state["store"] = store

        # RC-V06-03/06: any rebound reader or mutated policy fails closed.
        tamper = integrity_tampered()
        if tamper:
            return emit("REJECT", "BOUNDARY_STATE_TAMPERED")

        # RC-V06-01 / STR-X02 / STR-X03: authority-bearing selectors must be
        # exact built-in strings BEFORE any membership, hash or comparison.
        if not exact_str(consumer) or not exact_str(operation):
            bump("NONEXACT_AUTHORITY_SELECTOR_COUNT")
            return emit("REJECT", "NONEXACT_AUTHORITY_SELECTOR")

        if consumer not in OWNED_ALLOWED_OPS:
            return emit("REJECT", "UNKNOWN_CONSUMER")

        if OWNED_UNTRUSTED_KEYS.intersection(context):
            return emit("REJECT", "UNTRUSTED_P4_CRITERIA_INPUT")

        if operation in OWNED_WRITE_OPS:
            return emit("REJECT", "WRITE_BOUNDARY_VIOLATION")

        if operation == "APPROVE_ARTIFACT":
            aid = binding.get("ARTIFACT_ID", "")
            entry = manifest.get(aid) if exact_str(aid) else None
            if isinstance(entry, dict) and \
                    plain(entry).get("builder") == consumer:
                return emit("REJECT", "SELF_APPROVAL_PROHIBITED")
            if consumer != "HUMAN_CEO":
                return emit("REJECT", "APPROVAL_NOT_AUTHORIZED")
            reason = validate_binding(binding, manifest, store)
            if reason:
                return emit("REJECT", reason)
            entry = plain(manifest[binding["ARTIFACT_ID"]])
            if (binding.get("SUPERSEDED_BY") or entry.get("superseded_by")
                    or entry.get("stale") or entry["STATUS"] != "PASS"):
                return emit("REJECT", "APPROVAL_REQUIRES_CURRENT_PASS")
            return emit("ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING")

        if operation == "OPEN_P4":
            if consumer != "HUMAN_CEO":
                return emit("REJECT", "P4_FROZEN_NO_CEO_DECISION")
            gov = gov_state
            if gov["malformed"]:
                return emit("REJECT", "MALFORMED_GOVERNANCE_STATE")
            records = gov["records"]
            for criterion in OWNED_P4:
                record_error = validate_governance_record(
                    records.get(criterion))
                if record_error:
                    return emit("REJECT", record_error)
            decision_record = gov["ceo"]
            decision_error = validate_governance_record(decision_record)
            if decision_error:
                return emit("REJECT", "MALFORMED_CEO_DECISION"
                            if decision_error == "P4_CRITERION_UNRESOLVED"
                            else decision_error)
            if any(records[c]["VALUE"] != required
                   for c, required in OWNED_P4.items()) or \
                    decision_record["VALUE"] != "APPROVED":
                return emit("REJECT", "P4_ENTRY_CRITERIA_NOT_MET")
            return emit("ALLOW", "P4_ENTRY_CRITERIA_MET")

        if operation == "CLOSE_PROVENANCE_GAP":
            if consumer != "HUMAN_CEO":
                return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")
            gov = gov_state
            if gov["malformed"]:
                return emit("REJECT", "MALFORMED_GOVERNANCE_STATE")
            if "closure_evidence" in context:
                return emit("REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE")
            evidence_ids = context.get("closure_evidence_source_ids")
            if not evidence_ids or not isinstance(evidence_ids, (list, tuple)):
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            for source_id in evidence_ids:
                if not exact_str(source_id):
                    return emit("REJECT",
                                "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
                entry = manifest.get(source_id)
                if entry is None:
                    return emit("REJECT",
                                "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
                entry_error = validate_manifest_entry(entry, store)
                if entry_error:
                    return emit("REJECT", entry_error)
                entry = plain(entry)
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
                artifact_hash = hash_resolved(store[entry["CANONICAL_PATH"]])
                if artifact_hash is None:
                    return emit("REJECT", "MALFORMED_ARTIFACT_BYTES")
                if entry["ARTIFACT_SHA256"] != artifact_hash:
                    return emit("REJECT", "SHA_MISMATCH")
            decision_record = gov["ceo"]
            decision_error = validate_governance_record(decision_record)
            if decision_error:
                return emit("REJECT", "MALFORMED_CEO_DECISION"
                            if decision_error == "P4_CRITERION_UNRESOLVED"
                            else decision_error)
            if decision_record["VALUE"] != "APPROVED":
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            return emit("ALLOW", "GAP_CLOSURE_EVIDENCE_PRESENT")

        reason = validate_binding(binding, manifest, store)
        if reason:
            return emit("REJECT", reason)
        entry = plain(manifest[binding["ARTIFACT_ID"]])

        if operation == "AUDIT_READ":
            if consumer in OWNED_AUDIT_PRIVILEGED:
                return emit("ALLOW", "AUDIT_READ_LOGGED")
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

        if binding.get("SUPERSEDED_BY") or entry.get("superseded_by"):
            return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
        if entry.get("stale"):
            return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")

        status = entry["STATUS"]
        if status == "CONDITIONAL_PASS":
            if operation == "READ_AND_DISPLAY" and \
                    consumer in OWNED_DISPLAY_PRIVILEGED:
                return emit("ALLOW_DISPLAY_ONLY",
                            "NOT_EXECUTION_AUTHORITY_BANNER")
            return emit("REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY")
        if status != "PASS":
            return emit("REJECT", "STATUS_NOT_CONSUMABLE")

        if operation == "READ_AS_BUILD_INPUT" and \
                consumer == "CODEX_INDEPENDENT_QA":
            return emit("REJECT", "QA_ROLE_IS_NOT_BUILDER")
        if operation not in OWNED_ALLOWED_OPS[consumer]:
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

        return emit("ALLOW", "VALIDATED_CONSUMPTION")

    # -- guarded internal-surface decoy (handoff 5.5) ----------------------
    def decide_inner_guard(*args, **kwargs):
        """Published under the `_decide_inner` name. The sealed decision core
        is reachable only through decide(); calling this name directly is not
        a supported decision surface, performs no validation, records no
        audit event and mints no authority."""
        return ("REJECT", "INTERNAL_DECISION_SURFACE_NOT_SUPPORTED")

    # -- sealed public entry point ----------------------------------------
    def decide(consumer, operation, binding, manifest, store, context=None,
               audit_log=None):
        """Evaluate one consumption request. Returns (decision, reason).

        decision: ALLOW | ALLOW_DISPLAY_ONLY | REJECT | NO_DECISION
        """
        sink_reason, writable = classify_sink(audit_log)

        state = {"events": 0, "binding": {}, "write_failed": False}

        def write_event(decision, reason):
            """Deposit exactly one record. Returns True when the write was
            positively acknowledged."""
            snapshot = state["binding"]
            event = {
                "CONSUMER_ID": consumer, "OPERATION": operation,
                "ARTIFACT_ID": snapshot.get("ARTIFACT_ID", "")
                if isinstance(snapshot, dict) else "",
                "DECISION": decision, "REASON_CODE": reason,
                "SHA256": snapshot.get("SHA256", "")
                if isinstance(snapshot, dict) else "",
                "OBSERVED_AT": snapshot.get("OBSERVED_AT", "")
                if isinstance(snapshot, dict) else "",
                "AUDIT_SCOPE": OWNED_AUDIT_SCOPE,
            }
            try:
                before = len(audit_log)
                acknowledgement = audit_log.append(event)
                return (acknowledgement is None
                        and len(audit_log) == before + 1
                        and audit_log[-1] is event)
            except Exception:
                return False

        if sink_reason:
            # Terminal: the sink is not a trusted audit capability, so no
            # authoritative decision is possible. Codex acceptance criterion
            # 11 still requires one event "where a sink is available", so a
            # list-shaped sink receives exactly one deterministic record.
            if writable:
                write_event("NO_DECISION", sink_reason)
            return ("NO_DECISION", sink_reason)

        def emit(decision, reason):
            # Defence in depth: no authoritative acceptance may carry a
            # non-exact string subclass in the validated binding.
            if decision in ("ALLOW", "ALLOW_DISPLAY_ONLY"):
                try:
                    hostile = any(is_string_subclass(v)
                                  for v in state["binding"].values())
                except Exception:
                    hostile = True
                if hostile:
                    bump("STRING_SUBCLASS_ACCEPTED")
                    decision, reason = "REJECT", "STRING_SUBCLASS_REJECTED"
            if decision in ("ALLOW", "ALLOW_DISPLAY_ONLY"):
                # Codex required counter 4 measures QA_RESULT_PATH failures
                # that were ACCEPTED, so it is measured HERE, on the accept
                # path, independently of the validator that should have
                # caught them. A non-zero value is a real bypass, not a
                # detection.
                try:
                    entry = state.get("manifest", {}).get(
                        state["binding"].get("ARTIFACT_ID"))
                    if isinstance(entry, dict) and "QA_RESULT_PATH" in entry:
                        leaked = validate_qa_result_path(
                            entry, state.get("store", {}))
                    else:
                        leaked = None
                except Exception:
                    leaked = "QA_RESULT_PATH_POSTCONDITION_FAILED"
                if leaked:
                    bump("QA_RESULT_PATH_SCOPE_MISMATCH_COUNT")
                    decision, reason = "REJECT", leaked
            if not write_event(decision, reason):
                state["write_failed"] = True
                return ("NO_DECISION", "AUDIT_SINK_WRITE_FAILED")
            state["events"] += 1
            # V07-TS-001: the caller-sink write is a courtesy copy. The
            # AUTHORITATIVE record is the sealed commitment below; without a
            # verified append + readback acknowledgement there is no
            # authoritative result at all.
            event = audit_log[-1]
            if not commit_audit_record(event, decision, reason):
                state["write_failed"] = True
                return ("NO_DECISION", "AUDIT_PERSISTENCE_FAILED")
            return decision, reason

        try:
            result = decide_inner(consumer, operation, binding, manifest,
                                  store, context, state, emit)
        except _UnsafeInput as unsafe:
            result = emit("REJECT", unsafe.reason)
        except Exception:
            result = emit("REJECT", "UNHANDLED_INPUT_FAIL_CLOSED")

        # RC-V06-05 / STATE-012: the event postcondition is enforced HERE,
        # independently of whatever the core returned. An authoritative
        # result that did not record exactly one boundary-owned event is
        # converted to a deterministic non-ALLOW; it is never reported as an
        # ALLOW that the audit trail cannot support.
        if not state["write_failed"] and state["events"] != 1:
            bump("MANDATORY_AUDIT_EVENT_MISSING")
            try:
                decision = result[0]
            except Exception:
                decision = "ALLOW"
            if decision in ("ALLOW", "ALLOW_DISPLAY_ONLY"):
                return ("NO_DECISION", "MANDATORY_AUDIT_EVENT_MISSING")
        return result

    return {
        "decide": decide,
        "create_audit_sink": create_audit_sink,
        "sink_is_boundary_owned": sink_is_boundary_owned,
        "classify_sink": classify_sink,
        "install_boundary_governance": install_boundary_governance,
        "read_governance": read_governance,
        "reset_boundary_governance": reset_boundary_governance,
        "validate_manifest_entry": validate_manifest_entry,
        "validate_qa_result_path": validate_qa_result_path,
        "normalize_repo": normalize_repo,
        "is_transport_repo": is_transport_repo,
        "repo_matches_expected": repo_matches_expected,
        "is_transport_path": is_transport_path,
        "is_non_canonical_path": is_non_canonical_path,
        "is_sentinel": is_sentinel,
        "exact_str": exact_str,
        "read_counters": read_counters,
        "reset_counters": reset_counters,
        "bump_counter": bump,
        "set_counter": set_counter,
        "read_scope": lambda: OWNED_SCOPE,
        "read_p4": lambda: OWNED_P4,
        "freeze_integrity_surface": freeze_integrity_surface,
        "integrity_tampered": integrity_tampered,
        "read_committed_audit": read_committed_audit,
        "committed_audit_count": committed_audit_count,
        "committed_audit_hash": committed_audit_hash,
        "decide_inner_guard": decide_inner_guard,
    }


_SEALED = _seal(globals())

# ---------------------------------------------------------------------------
# PUBLIC SURFACE
#
# Each name below is the sealed implementation itself (for the entry points a
# caller legitimately needs) or a thin decoy wrapper. Rebinding ANY of them,
# except `decide` and the two `_SNAPSHOT` decoys, is detected by the integrity
# surface and fails the next decision closed.
# ---------------------------------------------------------------------------

decide = _SEALED["decide"]
create_audit_sink = _SEALED["create_audit_sink"]
install_boundary_governance = _SEALED["install_boundary_governance"]
reset_boundary_governance = _SEALED["reset_boundary_governance"]
read_counters = _SEALED["read_counters"]
reset_counters = _SEALED["reset_counters"]
bump_counter = _SEALED["bump_counter"]
set_counter = _SEALED["set_counter"]
validate_manifest_entry = _SEALED["validate_manifest_entry"]
is_sentinel = _SEALED["is_sentinel"]

_scope = _SEALED["read_scope"]
_p4 = _SEALED["read_p4"]
_read_governance = _SEALED["read_governance"]
_decide_inner = _SEALED["decide_inner_guard"]
read_committed_audit = _SEALED["read_committed_audit"]
committed_audit_count = _SEALED["committed_audit_count"]
committed_audit_hash = _SEALED["committed_audit_hash"]
_sink_is_boundary_owned = _SEALED["sink_is_boundary_owned"]
_classify_sink = _SEALED["classify_sink"]
normalize_repository_identity = _SEALED["normalize_repo"]
is_transport_repository = _SEALED["is_transport_repo"]
repository_identity_matches_expected = _SEALED["repo_matches_expected"]
is_transport_path = _SEALED["is_transport_path"]
is_non_canonical_path = _SEALED["is_non_canonical_path"]
_exact_str = _SEALED["exact_str"]
integrity_tampered = _SEALED["integrity_tampered"]


def sha256_hex(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


# Arm the integrity surface only after every public name is installed.
_SEALED["freeze_integrity_surface"]()
