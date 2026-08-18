"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.2.

Remediation of the six Independent QA failure classes of v0.1:

1. UNKNOWN_AUTHORITY_ACCEPTED  -> sentinel values (UNKNOWN/None/empty/...) are
   rejected at field validation BEFORE any equality comparison, so a sentinel
   can never "match" a sentinel. SHA fields must be 64 lowercase hex or they
   are MALFORMED and never compared.
2. PROVENANCE_BYPASS           -> gap closure accepts only manifest-bound
   evidence records (path + SHA resolving in the strict authority manifest);
   caller-asserted booleans are INTERPRETIVE_PROVENANCE_CLOSURE.
3. P4_PREMATURE_OPEN           -> P4 criteria come ONLY from governance records
   held by the boundary configuration; any caller-supplied governance field
   (p4_criteria / override_p4 / provenance_closed / authority_verified) is
   rejected outright as untrusted input.
4. CROSS_PROJECT_AUTHORITY_ESCALATION -> every source binds to an exact
   CANONICAL_REPOSITORY_ID; transport-only repositories (this repository,
   stickerverse-portrait) can never be authority, by id or by path prefix.
5. REMOTE_PUSH_UNDERCOUNT      -> write accounting is a separate validated
   metric contract (write_accounting_v02.py).
6. COUNTER_SCOPE_AMBIGUITY     -> EXTERNAL_WRITE_SCOPE is a single canonical
   constant; any narrowed or re-worded scope fails validation.

Pure and deterministic: no I/O, no clock, no randomness.
MISSION_ID: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-REMEDIATION-02.
This is a REFERENCE_CONTRACT_IMPLEMENTATION. It is NOT live GDM authority.
"""

import hashlib
import posixpath
import re

# --- Consumers (unchanged from v0.1, QA-passed portion) ----------------------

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

# --- Fail-closed value validation (Gate 3) -----------------------------------

# Any of these appearing in a required field means the field is NOT resolved.
# Matching is type-guarded (non-strings are sentinels), case-insensitive, and
# whitespace-stripped; sentinels are rejected before any comparison, so
# UNKNOWN never matches UNKNOWN — in any casing.
SENTINEL_STRINGS = {"", "unknown", "none", "n/a", "na", "null", "missing",
                    "tbd", "?"}

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

VALID_AUTHORITY = {"QA_HANDOFF_PATH_BOUND", "CEO_RULING_PATH_BOUND"}
INVALID_AUTHORITY = {
    "FILENAME_ONLY": "FILENAME_NOT_AUTHORITY",
    "CHAT_STATEMENT_ONLY": "CHAT_NOT_AUTHORITY",
    "REGISTRY_POINTER_ONLY": "REGISTRY_POINTER_NOT_AUTHORITY",
}

# Manifest STATUS vocabulary is closed. "UNKNOWN" is not a status value: an
# entry whose status cannot be resolved is an invalid entry, never a lookup key.
VALID_STATUS = {"PASS", "CONDITIONAL_PASS", "DRAFT", "FAIL", "BLOCKED"}

# Gate 4: transport-only repositories can never be authority.
TRANSPORT_ONLY_REPOSITORY_IDS = {
    "stickerverse-portrait",
    "lingmushenhang/stickerverse-portrait",
    "github.com/lingmushenhang/stickerverse-portrait",
    "https://github.com/lingmushenhang/stickerverse-portrait",
}
TRANSPORT_ONLY_PATH_PREFIXES = (
    "/home/user/stickerverse-portrait",
)

# Gate 6: caller-supplied governance fields are never trusted.
UNTRUSTED_GOVERNANCE_KEYS = {"p4_criteria", "override_p4", "provenance_closed",
                             "authority_verified"}

# P4 criteria (Gate 6): name -> required value. Defined by THIS contract only.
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


def sha256_hex(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def is_sentinel(value):
    # Type check FIRST: unhashable or non-string values are sentinels, never
    # membership-tested (a fail-closed guard, and it cannot raise).
    return not isinstance(value, str) or \
        value.strip().lower() in SENTINEL_STRINGS


def is_transport_repository(repo_id):
    return isinstance(repo_id, str) and \
        repo_id in TRANSPORT_ONLY_REPOSITORY_IDS


def is_transport_path(path):
    # Normalized (posixpath.normpath collapses '..' segments) and boundary-
    # anchored, so '/x/../stickerverse-portrait/...' is caught while
    # '/home/user/stickerverse-portraitX' is not. Defense in depth behind the
    # primary CANONICAL_REPOSITORY_ID gate.
    if not isinstance(path, str):
        return False
    norm = posixpath.normpath(path)
    return any(norm == prefix or norm.startswith(prefix + "/")
               for prefix in TRANSPORT_ONLY_PATH_PREFIXES)


def validate_manifest_entry(entry):
    """Gate 2/3/4 entry validation. Returns a reason code or None.

    An entry that fails here is not authority for anything, regardless of
    file names, repository contents, or how close it looks to a real entry.
    """
    if not isinstance(entry, dict):
        return "MALFORMED_AUTHORITY_ENTRY"
    # Specific reason first: a present-but-unresolvable status (including the
    # sentinel "UNKNOWN" and non-string values) is UNKNOWN_STATUS_REJECTED,
    # never a lookup value. Checked before the generic field sweep so a
    # status defect always carries its specific reason.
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
            is_transport_path(entry["CANONICAL_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    if not entry["CANONICAL_PATH"].startswith(entry["CANONICAL_ROOT"]):
        return "PATH_OUTSIDE_CANONICAL_ROOT"
    return None


def _validate_governance_record(record):
    """A governance record resolves one P4 criterion or closure element.

    Required: VALUE, SOURCE_PATH, SOURCE_SHA256, REPOSITORY_ID — all resolved,
    SHA well-formed, repository not transport-only. Returns reason or None.
    """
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
    return None


def _validate_binding(binding, manifest, store):
    """Contract v0.2 binding + manifest cross-check. Reason code or None."""
    # Field presence and sentinel hardening (specific reasons first). Every
    # guard is type-safe: non-string values are rejected, never hashed,
    # regex-matched, or compared.
    if "CANONICAL_PATH" not in binding or is_sentinel(
            binding.get("CANONICAL_PATH")):
        return "MISSING_PATH"
    sha = binding.get("SHA256")
    if "SHA256" not in binding or sha in (None, ""):
        return "MISSING_SHA"
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        return "MALFORMED_SHA"  # non-string, sentinel or junk: never compared
    src = binding.get("AUTHORITY_SOURCE")
    if not isinstance(src, str) or src in ("", "NONE"):
        return "MISSING_PROVENANCE"
    if "CANONICAL_REPOSITORY_ID" not in binding or is_sentinel(
            binding.get("CANONICAL_REPOSITORY_ID")):
        return "MISSING_REPOSITORY_IDENTITY"
    if is_transport_repository(binding["CANONICAL_REPOSITORY_ID"]) or \
            is_transport_path(binding["CANONICAL_PATH"]):
        return "TRANSPORT_REPOSITORY_NOT_AUTHORITY"
    for key in BINDING_KEYS:
        if key not in binding:
            return "MISSING_BINDING_FIELD"
    # Remaining identity fields must be resolved strings. SUPERSEDES /
    # SUPERSEDED_BY may legitimately be empty; binding STATUS is
    # informational (the validated manifest STATUS governs, and an
    # unresolved manifest status is UNKNOWN_STATUS_REJECTED there).
    for key in ("ARTIFACT_ID", "VERSION", "QA_JUDGMENT", "OBSERVED_AT"):
        if is_sentinel(binding[key]):
            return "MISSING_BINDING_FIELD"
    if src in INVALID_AUTHORITY:
        return INVALID_AUTHORITY[src]
    if src not in VALID_AUTHORITY:
        return "MISSING_PROVENANCE"  # unrecognized source: fail closed
    # Strict manifest lookup: exact SOURCE_ID only. No filename discovery,
    # no nearest-name matching, no fallback classification.
    if not manifest:
        return "AUTHORITY_MANIFEST_EMPTY_BLOCKED"
    entry = manifest.get(binding["ARTIFACT_ID"])
    if entry is None:
        return "SOURCE_NOT_IN_MANIFEST"
    entry_error = validate_manifest_entry(entry)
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


def decide(consumer, operation, binding, manifest, store, config=None,
           context=None, audit_log=None):
    """Evaluate one consumption request. Returns (decision, reason).

    decision: ALLOW | ALLOW_DISPLAY_ONLY | REJECT
    manifest: {SOURCE_ID: entry} strict authority manifest (Gate 2). The REAL
              manifest is empty in v0.2 (durable GDM evidence unavailable);
              tests use clearly synthetic manifests.
    config:   {"governance_records": {criterion: record},
               "ceo_decision_record": record} — boundary-held state, never
              caller input.
    Every call emits exactly one audit log entry. audit_log=None is permitted
    only for pure-function probing; production integrations MUST supply it.
    """
    # Malformed caller-supplied containers fail closed, never crash: a
    # non-dict binding/context/config is treated as empty.
    if not isinstance(context, dict):
        context = {}
    if not isinstance(config, dict):
        config = {}
    if not isinstance(binding, dict):
        binding = {}

    def emit(decision, reason):
        if audit_log is not None:
            audit_log.append({
                "CONSUMER_ID": consumer, "OPERATION": operation,
                "ARTIFACT_ID": binding.get("ARTIFACT_ID", ""),
                "DECISION": decision, "REASON_CODE": reason,
                "SHA256": binding.get("SHA256", ""),
                "OBSERVED_AT": binding.get("OBSERVED_AT", ""),
            })
        return decision, reason

    # Step 1: consumer identity.
    if consumer not in ALLOWED_OPS:
        return emit("REJECT", "UNKNOWN_CONSUMER")

    # Step 2 (Gate 6): untrusted governance input is rejected outright.
    if isinstance(context, dict) and \
            UNTRUSTED_GOVERNANCE_KEYS.intersection(context):
        return emit("REJECT", "UNTRUSTED_P4_CRITERIA_INPUT")

    # Step 3: write/promotion class — rejected for all consumers.
    if operation in WRITE_CLASS_OPS:
        return emit("REJECT", "WRITE_BOUNDARY_VIOLATION")

    # Step 4: approval (v0.1 semantics + manifest-based currency/status).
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

    # Step 5 (Gate 6): P4 hard gate — criteria only from boundary-held
    # governance records; every record must resolve; values must match the
    # contract's required values; the CEO decision record must be well-formed.
    if operation == "OPEN_P4":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "P4_FROZEN_NO_CEO_DECISION")
        records = config.get("governance_records") or {}
        for criterion in P4_CRITERIA:
            record = records.get(criterion)
            record_error = _validate_governance_record(record)
            if record_error:
                return emit("REJECT", record_error
                            if record_error != "P4_CRITERION_UNRESOLVED"
                            else "P4_CRITERION_UNRESOLVED")
        decision_record = config.get("ceo_decision_record")
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION")
        if any(records[c]["VALUE"] != required
               for c, required in P4_CRITERIA.items()) or \
                decision_record["VALUE"] != "APPROVED":
            return emit("REJECT", "P4_ENTRY_CRITERIA_NOT_MET")
        return emit("ALLOW", "P4_ENTRY_CRITERIA_MET")

    # Step 6 (Gate 5): provenance gap closure — manifest-bound evidence only.
    if operation == "CLOSE_PROVENANCE_GAP":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")
        if "closure_evidence" in context:
            # Caller-asserted evidence (v0.1's accepted shape) is exactly the
            # interpretive closure Gate 5 forbids.
            return emit("REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE")
        evidence_ids = context.get("closure_evidence_source_ids")
        decision_record = config.get("ceo_decision_record")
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
            entry_error = validate_manifest_entry(entry)
            if entry_error:
                return emit("REJECT", entry_error)
            if entry["STATUS"] != "PASS":
                return emit("REJECT",
                            "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
            # Closure is a higher-trust act than a read: evidence bytes must
            # exist and hash-match, exactly as on the read path. A registry
            # pointer whose bytes do not resolve is not closure evidence.
            if entry["CANONICAL_PATH"] not in store:
                return emit("REJECT", "UNDERLYING_ARTIFACT_MISSING")
            if entry["ARTIFACT_SHA256"] != sha256_hex(
                    store[entry["CANONICAL_PATH"]]):
                return emit("REJECT", "SHA_MISMATCH")
        decision_error = _validate_governance_record(decision_record)
        if decision_error:
            return emit("REJECT", "MALFORMED_CEO_DECISION")
        if decision_record["VALUE"] != "APPROVED":
            return emit("REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
        return emit("ALLOW", "GAP_CLOSURE_EVIDENCE_PRESENT")

    # Steps 7-8: binding + strict manifest validation.
    reason = _validate_binding(binding, manifest, store)
    if reason:
        return emit("REJECT", reason)
    entry = manifest[binding["ARTIFACT_ID"]]

    # Step 9: audit read (any status/currency, privileged consumers only,
    # never bypasses binding/manifest validation above).
    if operation == "AUDIT_READ":
        if consumer in AUDIT_PRIVILEGED:
            return emit("ALLOW", "AUDIT_READ_LOGGED")
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    # Step 10: currency (binding and manifest cross-checked).
    if binding.get("SUPERSEDED_BY") or entry.get("superseded_by"):
        return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
    if entry.get("stale"):
        return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")

    # Step 11: status policy (validated values only).
    status = entry["STATUS"]
    if status == "CONDITIONAL_PASS":
        if operation == "READ_AND_DISPLAY" and \
                consumer in DISPLAY_ONLY_PRIVILEGED:
            return emit("ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER")
        return emit("REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY")
    if status != "PASS":
        return emit("REJECT", "STATUS_NOT_CONSUMABLE")

    # Step 12: consumer x operation matrix, specific check first.
    if operation == "READ_AS_BUILD_INPUT" and \
            consumer == "CODEX_INDEPENDENT_QA":
        return emit("REJECT", "QA_ROLE_IS_NOT_BUILDER")
    if operation not in ALLOWED_OPS[consumer]:
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    # Step 13.
    return emit("ALLOW", "VALIDATED_CONSUMPTION")
