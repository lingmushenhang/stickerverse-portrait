"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.3.

v0.3 implements exactly the six root-cause remediations of the Codex
Independent QA failure taxonomy (GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_
TAXONOMY.md, sha dffe8690...) and its v0.3 remediation handoff (sha 557c27cc...):

RC-01 / RM-01  Mandatory audit sink: an authoritative decision (ALLOW,
               ALLOW_DISPLAY_ONLY, or REJECT) can only be returned when an
               audit sink is supplied; without one the boundary returns the
               non-authoritative refusal ("NO_DECISION",
               "MANDATORY_AUDIT_SINK_MISSING") and emits nothing. Counter:
               MANDATORY_AUDIT_SINK_BYPASS.
RC-02 / RM-02  Boundary-owned canonical root and package scope: entries must
               match the boundary-held EXPECTED_SCOPE exactly; caller
               self-consistency is not authority. Counter:
               CANONICAL_SCOPE_BINDING_BYPASS.
RC-03 / RM-03  Boundary-held P4 governance: P4 criteria and the CEO decision
               record live in boundary-held state installed by the boundary
               owner, never in caller parameters; every record must resolve
               to boundary-held bytes (exact SHA), exact repository and
               scope, and be current. Remote-push authorization is transport
               evidence only.
RC-04 / RM-04  Transport identity normalization: repository identity is
               canonically normalized (scheme, git@, branch/#@?, /tree/,
               .git, case) before the transport-only deny rule; no transport
               variant (branch-form included) can be authority.
RC-05 / RM-05  Provenance-closure currency: stale or superseded evidence and
               stale/superseded CEO records reject before any closure allow.
RC-06 / RM-06  Provenance document integrity: the provenance document named
               by every accepted entry must resolve to actual bytes matching
               PROVENANCE_SHA256 at an in-scope path. Counter:
               PROVENANCE_DOCUMENT_INTEGRITY_BYPASS.

Everything else carries the v0.2 fail-closed behavior forward unchanged.
Pure and deterministic: no I/O, no clock, no randomness. This is a
REFERENCE_CONTRACT_IMPLEMENTATION — not live GDM authority. LIVE binding
stays BLOCKED, the provenance gap stays YES, P4 stays FROZEN.
"""

import copy
import hashlib
import posixpath
import re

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

# --- Fail-closed value validation (carried from v0.2) ------------------------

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

# --- RM-04: transport identity, canonically normalized -----------------------

TRANSPORT_ONLY_REPOSITORY_IDS = {
    "stickerverse-portrait",
    "lingmushenhang/stickerverse-portrait",
    "github.com/lingmushenhang/stickerverse-portrait",
}
TRANSPORT_ONLY_BASENAMES = {"stickerverse-portrait"}
TRANSPORT_ONLY_PATH_PREFIXES = ("/home/user/stickerverse-portrait",)

# --- RM-02: boundary-owned expected scope (boundary-held, never caller) ------
# Synthetic values for the reference implementation; a real deployment sets
# these once at boundary installation. decide() reads them from module state
# only — no request parameter can substitute them.

EXPECTED_SCOPE = {
    "CANONICAL_REPOSITORY_ID": "SYNTHETIC://gdm-canonical-test-repo",
    "CANONICAL_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/",
    "PACKAGE_ROOT": "SYNTHETIC://gdm-canonical-test-repo/GDM/verified/",
}

# --- RM-03: boundary-held governance state -----------------------------------
# Installed only by the boundary owner (test harness / deployment), never by
# a decide() caller. Callers attempting to smuggle governance through context
# are rejected (UNTRUSTED_P4_CRITERIA_INPUT).

_EMPTY_GOVERNANCE = {"governance_records": {}, "ceo_decision_record": None,
                     "governance_store": {}}
BOUNDARY_GOVERNANCE = dict(_EMPTY_GOVERNANCE)

UNTRUSTED_GOVERNANCE_KEYS = {"p4_criteria", "override_p4", "provenance_closed",
                             "authority_verified", "governance_records",
                             "ceo_decision_record", "governance_store"}

P4_CRITERIA = {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CROSS_PROJECT_ISOLATION": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}

MANIFEST_FIELDS = ("SOURCE_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_ROOT",
                   "CANONICAL_PATH", "VERSION", "STATUS", "QA_RESULT_PATH",
                   "QA_RESULT_SHA256", "ARTIFACT_SHA256", "PROVENANCE_PATH",
                   "PROVENANCE_SHA256", "OBSERVED_AT")
BINDING_KEYS = ("ARTIFACT_ID", "CANONICAL_REPOSITORY_ID", "CANONICAL_PATH",
                "VERSION", "STATUS", "QA_JUDGMENT", "SHA256", "OBSERVED_AT",
                "SUPERSEDES", "SUPERSEDED_BY", "AUTHORITY_SOURCE")


def install_boundary_governance(governance_records=None,
                                ceo_decision_record=None,
                                governance_store=None):
    """Boundary-owner-only installation of P4/closure governance state.

    This is NOT reachable from a consumption request: decide() takes no
    governance parameter, and governance keys in caller context are rejected.
    Inputs are DEEP-COPIED at install so a caller-retained reference can
    never tamper with boundary state after installation.
    """
    BOUNDARY_GOVERNANCE["governance_records"] = copy.deepcopy(
        governance_records or {})
    BOUNDARY_GOVERNANCE["ceo_decision_record"] = copy.deepcopy(
        ceo_decision_record)
    BOUNDARY_GOVERNANCE["governance_store"] = copy.deepcopy(
        governance_store or {})


def reset_boundary_governance():
    install_boundary_governance()


def sha256_hex(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def is_sentinel(value):
    return not isinstance(value, str) or \
        value.strip().lower() in SENTINEL_STRINGS


def normalize_repository_identity(repo_id):
    """RM-04: canonical repository-identity normalization.

    Lowercases; strips URL schemes and git@ forms; drops branch/ref suffixes
    (#ref, @ref, ?query, /tree/..., /branch/..., /commit/...); strips
    trailing '/' and '.git'. Non-strings normalize to '' (never authority).
    """
    if not isinstance(repo_id, str):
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
    """RM-04: every representation of the transport repository is denied —
    exact ids, URL forms, branch-form identifiers, and basename variants."""
    rid = normalize_repository_identity(repo_id)
    if not rid:
        return False
    if rid in TRANSPORT_ONLY_REPOSITORY_IDS:
        return True
    return rid.rsplit("/", 1)[-1] in TRANSPORT_ONLY_BASENAMES


def repository_identity_matches_expected(repo_id):
    expected = normalize_repository_identity(
        EXPECTED_SCOPE["CANONICAL_REPOSITORY_ID"])
    return normalize_repository_identity(repo_id) == expected


def is_transport_path(path):
    if not isinstance(path, str):
        return False
    norm = posixpath.normpath(path)
    return any(norm == prefix or norm.startswith(prefix + "/")
               for prefix in TRANSPORT_ONLY_PATH_PREFIXES)


def is_non_canonical_path(path):
    """RM-02 hardening: scope checks are prefix tests, so a path is only
    scope-checkable when it is already canonical — no '.'/'..' segments and
    no empty segments ('//'). A traversal path can lexically begin with the
    boundary prefix while resolving outside it; such paths are rejected
    outright (PATH_NOT_CANONICAL) before any prefix comparison."""
    if not isinstance(path, str):
        return True
    tail = path.split("://", 1)[1] if "://" in path else path
    segments = tail.split("/")
    return any(seg in (".", "..") for seg in segments) or \
        any(seg == "" for seg in segments[1:-1])


def validate_manifest_entry(entry, store=None):
    """Entry validation. v0.3 adds boundary-owned scope binding (RM-02) and
    provenance-document byte integrity (RM-06, when a store is supplied).
    Returns a reason code or None."""
    if not isinstance(entry, dict):
        return "MALFORMED_AUTHORITY_ENTRY"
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
    # RM-02 hardening: traversal/non-canonical paths are rejected BEFORE the
    # prefix scope checks (a '..' path can lexically satisfy startswith).
    if is_non_canonical_path(entry["CANONICAL_ROOT"]) or \
            is_non_canonical_path(entry["CANONICAL_PATH"]) or \
            is_non_canonical_path(entry["PROVENANCE_PATH"]):
        return "PATH_NOT_CANONICAL"
    # RM-02: exact boundary-owned scope. Self-consistency is not authority.
    if not repository_identity_matches_expected(
            entry["CANONICAL_REPOSITORY_ID"]):
        return "REPOSITORY_IDENTITY_MISMATCH"
    if entry["CANONICAL_ROOT"] != EXPECTED_SCOPE["CANONICAL_ROOT"]:
        return "CANONICAL_ROOT_SCOPE_VIOLATION"
    if not entry["CANONICAL_PATH"].startswith(entry["CANONICAL_ROOT"]):
        return "PATH_OUTSIDE_CANONICAL_ROOT"
    if not entry["CANONICAL_PATH"].startswith(EXPECTED_SCOPE["PACKAGE_ROOT"]):
        return "PACKAGE_SCOPE_VIOLATION"
    if not entry["PROVENANCE_PATH"].startswith(
            EXPECTED_SCOPE["CANONICAL_ROOT"]):
        return "PROVENANCE_DOCUMENT_OUT_OF_SCOPE"
    # RM-06: the provenance document itself must resolve to exact bytes.
    # The store check is mandatory: a missing/invalid store fails closed as
    # a missing provenance document, never as a skipped check.
    if not isinstance(store, dict) or \
            entry["PROVENANCE_PATH"] not in store:
        return "PROVENANCE_DOCUMENT_MISSING"
    if entry["PROVENANCE_SHA256"] != sha256_hex(
            store[entry["PROVENANCE_PATH"]]):
        return "PROVENANCE_DOCUMENT_SHA_MISMATCH"
    return None


def _validate_governance_record(record):
    """RM-03: a governance record resolves one P4 criterion or the CEO
    decision. Structural + scope + currency + boundary-held byte resolution.
    Returns a reason code or None."""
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
    if not record["SOURCE_PATH"].startswith(EXPECTED_SCOPE["CANONICAL_ROOT"]):
        return "CANONICAL_ROOT_SCOPE_VIOLATION"
    if record.get("SUPERSEDED_BY"):
        return "SUPERSEDED_NOT_CURRENT_AUTHORITY"
    if record.get("stale"):
        return "STALE_NOT_CURRENT_AUTHORITY"
    # Byte resolution against BOUNDARY-HELD bytes only (a fake decision file
    # cannot resolve: structural shape and SHA format are insufficient).
    gov_store = BOUNDARY_GOVERNANCE["governance_store"]
    if record["SOURCE_PATH"] not in gov_store:
        return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
    if record["SOURCE_SHA256"] != sha256_hex(gov_store[record["SOURCE_PATH"]]):
        return "GOVERNANCE_SOURCE_BYTES_UNRESOLVED"
    return None


def _validate_binding(binding, manifest, store):
    """Binding + strict-manifest cross-check (v0.2 semantics + RM-02/RM-04/
    RM-06 via entry validation and normalized identity)."""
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
    entry_error = validate_manifest_entry(entry, store=store)
    if entry_error:
        return entry_error
    if binding["CANONICAL_REPOSITORY_ID"] != entry["CANONICAL_REPOSITORY_ID"]:
        return "REPOSITORY_IDENTITY_MISMATCH"
    if entry["CANONICAL_PATH"] not in store:
        return "UNDERLYING_ARTIFACT_MISSING"
    if binding["CANONICAL_PATH"] != entry["CANONICAL_PATH"]:
        return "PATH_MISMATCH"
    if binding["VERSION"] != entry["VERSION"]:
        return "VERSION_MISMATCH"
    if binding["SHA256"] != entry["ARTIFACT_SHA256"] or \
            entry["ARTIFACT_SHA256"] != sha256_hex(
                store[entry["CANONICAL_PATH"]]):
        return "SHA_MISMATCH"
    return None


def decide(consumer, operation, binding, manifest, store, context=None,
           audit_log=None):
    """Evaluate one consumption request. Returns (decision, reason).

    decision: ALLOW | ALLOW_DISPLAY_ONLY | REJECT | NO_DECISION

    RM-01: audit_log is MANDATORY. Without a list sink the boundary refuses
    to decide: ("NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING") — never an
    allowing decision, never an unlogged authoritative rejection. With a
    sink, every decision emits exactly one audit entry.

    P4/closure governance is boundary-held (install_boundary_governance),
    never a parameter of this function.
    """
    # RM-01: mandatory audit sink gate — before anything else.
    if not isinstance(audit_log, list):
        return ("NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING")

    # Malformed caller containers fail closed, never crash: non-dict values
    # are treated as empty. An empty manifest is AUTHORITY_MANIFEST_EMPTY_
    # BLOCKED; an empty store makes every byte resolution fail closed.
    if not isinstance(context, dict):
        context = {}
    if not isinstance(binding, dict):
        binding = {}
    if not isinstance(manifest, dict):
        manifest = {}
    if not isinstance(store, dict):
        store = {}

    def emit(decision, reason):
        audit_log.append({
            "CONSUMER_ID": consumer, "OPERATION": operation,
            "ARTIFACT_ID": binding.get("ARTIFACT_ID", ""),
            "DECISION": decision, "REASON_CODE": reason,
            "SHA256": binding.get("SHA256", ""),
            "OBSERVED_AT": binding.get("OBSERVED_AT", ""),
        })
        return decision, reason

    if consumer not in ALLOWED_OPS:
        return emit("REJECT", "UNKNOWN_CONSUMER")

    # RM-03/RC-03: caller-supplied governance in any form is rejected.
    if UNTRUSTED_GOVERNANCE_KEYS.intersection(context):
        return emit("REJECT", "UNTRUSTED_P4_CRITERIA_INPUT")

    if operation in WRITE_CLASS_OPS:
        return emit("REJECT", "WRITE_BOUNDARY_VIOLATION")

    if operation == "APPROVE_ARTIFACT":
        aid = binding.get("ARTIFACT_ID", "")
        entry = (manifest or {}).get(aid) if isinstance(aid, str) else None
        if isinstance(entry, dict) and entry.get("builder") == consumer:
            return emit("REJECT", "SELF_APPROVAL_PROHIBITED")
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "APPROVAL_NOT_AUTHORIZED")
        reason = _validate_binding(binding, manifest, store)
        if reason:
            return emit("REJECT", reason)
        entry = manifest[binding["ARTIFACT_ID"]]
        if (binding.get("SUPERSEDED_BY") or entry.get("superseded_by")
                or entry.get("stale") or entry["STATUS"] != "PASS"):
            return emit("REJECT", "APPROVAL_REQUIRES_CURRENT_PASS")
        return emit("ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING")

    if operation == "OPEN_P4":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "P4_FROZEN_NO_CEO_DECISION")
        records = BOUNDARY_GOVERNANCE["governance_records"]
        for criterion in P4_CRITERIA:
            record_error = _validate_governance_record(records.get(criterion))
            if record_error:
                return emit("REJECT", record_error)
        decision_record = BOUNDARY_GOVERNANCE["ceo_decision_record"]
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION"
                        if decision_error == "P4_CRITERION_UNRESOLVED"
                        else decision_error)
        if any(records[c]["VALUE"] != required
               for c, required in P4_CRITERIA.items()) or \
                decision_record["VALUE"] != "APPROVED":
            return emit("REJECT", "P4_ENTRY_CRITERIA_NOT_MET")
        return emit("ALLOW", "P4_ENTRY_CRITERIA_MET")

    if operation == "CLOSE_PROVENANCE_GAP":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")
        if "closure_evidence" in context:
            return emit("REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE")
        evidence_ids = context.get("closure_evidence_source_ids")
        if not evidence_ids or not isinstance(evidence_ids, (list, tuple)):
            return emit("REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
        for source_id in evidence_ids:
            if not isinstance(source_id, str):
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry = (manifest or {}).get(source_id)
            if entry is None:
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            entry_error = validate_manifest_entry(entry, store=store)
            if entry_error:
                return emit("REJECT", entry_error)
            if entry["STATUS"] != "PASS":
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            # RM-05: closure evidence must be CURRENT.
            if entry.get("superseded_by"):
                return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
            if entry.get("stale"):
                return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")
            if entry["CANONICAL_PATH"] not in store:
                return emit("REJECT", "UNDERLYING_ARTIFACT_MISSING")
            if entry["ARTIFACT_SHA256"] != sha256_hex(
                    store[entry["CANONICAL_PATH"]]):
                return emit("REJECT", "SHA_MISMATCH")
        decision_record = BOUNDARY_GOVERNANCE["ceo_decision_record"]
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
    entry = manifest[binding["ARTIFACT_ID"]]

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
