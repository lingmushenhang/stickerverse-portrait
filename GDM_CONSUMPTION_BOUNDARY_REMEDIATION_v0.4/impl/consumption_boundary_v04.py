"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.4.

v0.4 implements exactly the six root-cause remediations of the Codex v0.3
failure taxonomy (sha 2f23ffda...) and v0.4 remediation handoff (sha
0c27682a...), covering all 15 failure IDs:

RC-01  Audit sink trust/scope/write boundary (F-AUD-01/X01, F-AUD-02/X02,
       F-EXC-01/X03): only a boundary-created, scope-bound audit sink is
       trusted. A list subclass is never trusted by isinstance alone. A
       missing/non-list sink -> NO_DECISION:MANDATORY_AUDIT_SINK_MISSING
       (X04-X06 contract unchanged); an untrusted list/list-subclass or
       wrong-scope sink -> NO_DECISION:AUDIT_SINK_UNTRUSTED; a write
       failure on a trusted sink -> NO_DECISION:AUDIT_SINK_WRITE_FAILED
       (caught, never an uncaught exception). Every authoritative decision
       proves exactly one successful event write.
RC-02  Typed resolution (F-EXC-02..07 / X07-X10, X19, X20): provenance,
       artifact, and governance-store values are type-validated before any
       hashing or structured access. Malformed values reject
       (MALFORMED_PROVENANCE_DOCUMENT / MALFORMED_ARTIFACT_BYTES /
       GOVERNANCE_SOURCE_BYTES_UNRESOLVED); a non-mapping governance
       container rejects MALFORMED_GOVERNANCE_STATE. A crash is never a
       safe reject: UNHANDLED_INPUT_CRASH = 0.
RC-03  Manifest source identity and trusted enumeration (F-AUTH-01/X21,
       F-AUTH-02/X22): decide() materializes plain-dict snapshots of the
       manifest, entries, store, binding, and context (dict(x) reads the
       real storage of dict subclasses, so hostile .get()/__contains__
       overrides are never consulted), and requires map key == entry
       SOURCE_ID (MANIFEST_KEY_SOURCE_ID_MISMATCH).
RC-04  Immutable canonical scope (F-SCOPE-01/X32): validation reads only a
       private scope snapshot taken at module initialization; mutation of
       the public EXPECTED_SCOPE is detected and fails closed
       (BOUNDARY_STATE_TAMPERED).
RC-05  Immutable P4 boundary state (F-P4-01/X33, F-P4-02/X34): P4 criteria
       are read from a private snapshot with tamper detection; governance
       state lives in a closure-held vault reachable only through
       install_boundary_governance()/reset; the public BOUNDARY_GOVERNANCE
       name is a decoy that is never consumed.
RC-06  Transport event normalization (F-TRAN-01/X58): implemented in
       write_accounting_v04.py — push attempt, successful push, branch
       creation, and external write are independent dimensions compared
       like-for-like; branch creation effected by an authorized push is not
       a second external write.

Everything else carries the v0.3 fail-closed behavior forward unchanged.
Pure and deterministic. REFERENCE_CONTRACT_IMPLEMENTATION only — not live
GDM authority. LIVE binding BLOCKED, provenance gap YES, P4 FROZEN.
"""

import copy
import hashlib
import posixpath
import re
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

# --- RC-04: boundary-owned scope with a private immutable snapshot -----------
# EXPECTED_SCOPE remains public for documentation; validation reads ONLY the
# private snapshot below, and any divergence between the public object and
# the snapshot fails closed (BOUNDARY_STATE_TAMPERED).

EXPECTED_SCOPE = {
    "CANONICAL_REPOSITORY_ID": "SYNTHETIC://gdm-canonical-test-repo",
    "CANONICAL_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/",
    "PACKAGE_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/verified/",
}
_SCOPE_SNAPSHOT = MappingProxyType(dict(EXPECTED_SCOPE))

# --- RC-05: P4 criteria with a private immutable snapshot --------------------

P4_CRITERIA = {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CROSS_PROJECT_ISOLATION": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}
_P4_SNAPSHOT = MappingProxyType(dict(P4_CRITERIA))


def _boundary_state_tampered():
    return EXPECTED_SCOPE != dict(_SCOPE_SNAPSHOT) or \
        P4_CRITERIA != dict(_P4_SNAPSHOT)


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

# --- RC-01: boundary-owned, scope-bound audit sink ---------------------------

AUDIT_SINK_SCOPE = "GDM_CONSUMPTION_BOUNDARY_AUDIT/v0.4"
_SINK_TOKEN = object()


class BoundaryAuditSink(list):
    """Boundary-owned audit sink. Create ONLY via create_audit_sink()."""
    __slots__ = ("scope", "_boundary_token")


def create_audit_sink():
    sink = BoundaryAuditSink()
    sink.scope = AUDIT_SINK_SCOPE
    sink._boundary_token = _SINK_TOKEN
    return sink


def _classify_sink(audit_log):
    """Returns a NO_DECISION reason for an unusable sink, else None.

    - missing / non-list             -> MANDATORY_AUDIT_SINK_MISSING (X04-X06)
    - list or list subclass that is
      not a boundary-created sink    -> AUDIT_SINK_UNTRUSTED (X01, X02, X03)
    - boundary sink with wrong scope
      or foreign token               -> AUDIT_SINK_UNTRUSTED
    """
    if not isinstance(audit_log, list):
        return "MANDATORY_AUDIT_SINK_MISSING"
    if type(audit_log) is not BoundaryAuditSink:
        return "AUDIT_SINK_UNTRUSTED"
    try:
        token_ok = audit_log._boundary_token is _SINK_TOKEN
        scope_ok = audit_log.scope == AUDIT_SINK_SCOPE
    except AttributeError:
        return "AUDIT_SINK_UNTRUSTED"
    if not (token_ok and scope_ok):
        return "AUDIT_SINK_UNTRUSTED"
    return None


# --- RC-05: governance vault (closure-held; the public name is a decoy) ------

BOUNDARY_GOVERNANCE = {}  # decoy for direct-injection probes; never consumed


def _plain(value):
    """Materialize plain-typed copies so hostile subclasses lose their
    overridden behavior. Iteration reads the REAL C-storage via the base
    unbound methods (dict.items / list.__iter__ / tuple.__iter__), so a
    subclass that overrides __iter__/keys/__getitem__/items to serve forged
    entries is neutralized — the snapshot reflects the object's true
    backing storage only. Non-container values pass through unchanged; a
    str subclass therefore survives here and is caught downstream by the
    type-exact string guards (is_sentinel / _hash_resolved)."""
    if isinstance(value, dict):
        return {_plain(k): _plain(v) for k, v in dict.items(value)}
    if isinstance(value, list):
        return [_plain(v) for v in list.__iter__(value)]
    if isinstance(value, tuple):
        return [_plain(v) for v in tuple.__iter__(value)]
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
        state["records"] = copy.deepcopy(_plain(records))
        state["ceo"] = copy.deepcopy(_plain(ceo)) if ceo is not None else None
        state["store"] = copy.deepcopy(_plain(store))
        state["malformed"] = False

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
    """RC-02: hash only an EXACT base-str value (type(value) is str). A str
    subclass is not a supported text representation — its overridden
    .encode() could raise or return a non-bytes object — so it is rejected
    as malformed (returns None), never hashed. Returns the hex digest for a
    base str, else None (caller rejects with a typed reason)."""
    if type(value) is not str:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def is_sentinel(value):
    # type-exact: a str subclass (whose .strip/.lower may be hostile) is a
    # sentinel, so the field is treated as unresolved and fails closed,
    # never crashing on an overridden string method.
    if type(value) is not str:
        return True
    return value.strip().lower() in SENTINEL_STRINGS


def normalize_repository_identity(repo_id):
    if type(repo_id) is not str:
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
        _SCOPE_SNAPSHOT["CANONICAL_REPOSITORY_ID"])
    return normalize_repository_identity(repo_id) == expected


def is_transport_path(path):
    if type(path) is not str:
        return False
    norm = posixpath.normpath(path)
    return any(norm == prefix or norm.startswith(prefix + "/")
               for prefix in TRANSPORT_ONLY_PATH_PREFIXES)


def is_non_canonical_path(path):
    if type(path) is not str:
        return True
    tail = path.split("://", 1)[1] if "://" in path else path
    segments = tail.split("/")
    return any(seg in (".", "..") for seg in segments) or \
        any(seg == "" for seg in segments[1:-1])


def validate_manifest_entry(entry, store):
    """Entry validation against the PRIVATE scope snapshot, with typed
    provenance-document resolution (RC-02, RC-04, RM-06). Reason or None."""
    if not isinstance(entry, dict):
        return "MALFORMED_AUTHORITY_ENTRY"
    entry = dict(entry)  # RC-03: plain snapshot; hostile overrides inert
    if "STATUS" in entry and (not isinstance(entry["STATUS"], str)
                              or entry["STATUS"] not in VALID_STATUS):
        return "UNKNOWN_STATUS_REJECTED"
    for field in MANIFEST_FIELDS:
        if field not in entry or is_sentinel(entry[field]):
            return "MALFORMED_AUTHORITY_ENTRY"
    for sha_field in ("QA_RESULT_SHA256", "ARTIFACT_SHA256",
                      "PROVENANCE_SHA256"):
        if not SHA256_RE.match(entry[sha_field]):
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
    if entry["CANONICAL_ROOT"] != _SCOPE_SNAPSHOT["CANONICAL_ROOT"]:
        return "CANONICAL_ROOT_SCOPE_VIOLATION"
    if not entry["CANONICAL_PATH"].startswith(entry["CANONICAL_ROOT"]):
        return "PATH_OUTSIDE_CANONICAL_ROOT"
    if not entry["CANONICAL_PATH"].startswith(
            _SCOPE_SNAPSHOT["PACKAGE_ROOT"]):
        return "PACKAGE_SCOPE_VIOLATION"
    if not entry["PROVENANCE_PATH"].startswith(
            _SCOPE_SNAPSHOT["CANONICAL_ROOT"]):
        return "PROVENANCE_DOCUMENT_OUT_OF_SCOPE"
    if not isinstance(store, dict) or \
            entry["PROVENANCE_PATH"] not in store:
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
    if not SHA256_RE.match(record["SOURCE_SHA256"]):
        return "MALFORMED_SHA"
    if is_transport_repository(record["REPOSITORY_ID"]) or \
            is_transport_path(record["SOURCE_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if not repository_identity_matches_expected(record["REPOSITORY_ID"]):
        return "REPOSITORY_IDENTITY_MISMATCH"
    if is_non_canonical_path(record["SOURCE_PATH"]):
        return "PATH_NOT_CANONICAL"
    if not record["SOURCE_PATH"].startswith(
            _SCOPE_SNAPSHOT["CANONICAL_ROOT"]):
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
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        return "MALFORMED_SHA"
    src = binding.get("AUTHORITY_SOURCE")
    if not isinstance(src, str) or src in ("", "NONE"):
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
    entry = dict(entry)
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

    RC-01: only a boundary-created, scope-bound sink is trusted; every
    authoritative decision proves exactly one successful event write, and a
    failed write is a terminal NO_DECISION, never a crash.
    """
    sink_error = _classify_sink(audit_log)
    if sink_error:
        return ("NO_DECISION", sink_error)

    # RC-03: plain-typed snapshots — hostile subclass behavior is inert.
    context = _plain(context) if isinstance(context, dict) else {}
    binding = _plain(binding) if isinstance(binding, dict) else {}
    manifest = _plain(manifest) if isinstance(manifest, dict) else {}
    store = _plain(store) if isinstance(store, dict) else {}

    def emit(decision, reason):
        event = {
            "CONSUMER_ID": consumer, "OPERATION": operation,
            "ARTIFACT_ID": binding.get("ARTIFACT_ID", ""),
            "DECISION": decision, "REASON_CODE": reason,
            "SHA256": binding.get("SHA256", ""),
            "OBSERVED_AT": binding.get("OBSERVED_AT", ""),
            "AUDIT_SCOPE": AUDIT_SINK_SCOPE,
        }
        try:
            before = len(audit_log)
            audit_log.append(event)
            written = (len(audit_log) == before + 1
                       and audit_log[-1] is event)
        except Exception:
            written = False
        if not written:
            # X03 class: a failed mandatory event write is terminal.
            return ("NO_DECISION", "AUDIT_SINK_WRITE_FAILED")
        return decision, reason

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
        entry = manifest.get(aid) if isinstance(aid, str) else None
        if isinstance(entry, dict) and \
                dict(entry).get("builder") == consumer:
            return emit("REJECT", "SELF_APPROVAL_PROHIBITED")
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "APPROVAL_NOT_AUTHORIZED")
        reason = _validate_binding(binding, manifest, store)
        if reason:
            return emit("REJECT", reason)
        entry = dict(manifest[binding["ARTIFACT_ID"]])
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
        for criterion in _P4_SNAPSHOT:
            record_error = _validate_governance_record(
                records.get(criterion))
            if record_error:
                return emit("REJECT", record_error)
        decision_record = gov["ceo"]
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION"
                        if decision_error == "P4_CRITERION_UNRESOLVED"
                        else decision_error)
        if any(records[c]["VALUE"] != required
               for c, required in _P4_SNAPSHOT.items()) or \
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
            if not isinstance(source_id, str):
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry = manifest.get(source_id)
            if entry is None:
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry_error = validate_manifest_entry(entry, store)
            if entry_error:
                return emit("REJECT", entry_error)
            entry = dict(entry)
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
    entry = dict(manifest[binding["ARTIFACT_ID"]])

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
