"""Reference implementation of GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.

Implements the normative decision procedure of Section 5, in the same order,
fail closed, first failure wins. Pure and deterministic: no I/O, no clock,
no randomness. MISSION_ID: CLAUDE-GDM-CONSUMPTION-BOUNDARY-CLOSURE-01.
"""

import hashlib

# --- Consumers (GDM_CONSUMER_AUTHORITY_MATRIX_v0.1) -------------------------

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
DISPLAY_ONLY_PRIVILEGED = {"HUMAN_CEO", "GDM_UI"}  # CONDITIONAL_PASS display

WRITE_CLASS_OPS = {"WRITE_TO_GDM_ROOT", "WRITE_TO_CANONICAL_ARTIFACT",
                   "PROMOTE_ARTIFACT", "PROMOTE_MEMORY"}

INVALID_AUTHORITY = {
    "FILENAME_ONLY": "FILENAME_NOT_AUTHORITY",
    "CHAT_STATEMENT_ONLY": "CHAT_NOT_AUTHORITY",
    "REGISTRY_POINTER_ONLY": "REGISTRY_POINTER_NOT_AUTHORITY",
}
VALID_AUTHORITY = {"QA_HANDOFF_PATH_BOUND", "CEO_RULING_PATH_BOUND"}

BINDING_KEYS = ("ARTIFACT_ID", "CANONICAL_PATH", "VERSION", "STATUS",
                "QA_JUDGMENT", "SHA256", "OBSERVED_AT", "SUPERSEDES",
                "SUPERSEDED_BY", "AUTHORITY_SOURCE")

# Criterion name -> required value, exactly as GDM_P4_ENTRY_CRITERIA_v0.1.md.
P4_CRITERIA = {
    "CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
    "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
    "READ_WRITE_SEPARATION": "PASS",
    "STALE_AND_SUPERSEDED_REJECTION": "PASS",
    "UNKNOWN_FAIL_CLOSED": "PASS",
    "CONSUMER_AUTHORITY_BINDING": "PASS",
    "STOP_ALL_CONTRACT": "PASS",
    "HUMAN_CEO_P4_DECISION": "APPROVED",
}


def sha256_hex(data):
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _validate_binding(binding, ledger, store):
    """Contract Section 5, steps 6-7. Returns a reason code or None."""
    # Step 6: field validation (specific reasons first, then generic presence).
    if not binding.get("CANONICAL_PATH"):
        return "MISSING_PATH"
    if not binding.get("SHA256"):
        return "MISSING_SHA"
    src = binding.get("AUTHORITY_SOURCE")
    if not src or src == "NONE":
        return "MISSING_PROVENANCE"
    for key in BINDING_KEYS:
        if key not in binding:
            return "MISSING_BINDING_FIELD"
    if src in INVALID_AUTHORITY:
        return INVALID_AUTHORITY[src]
    if src not in VALID_AUTHORITY:
        return "MISSING_PROVENANCE"  # unrecognized source: fail closed
    # Step 7: ledger cross-check.
    row = ledger.get(binding["ARTIFACT_ID"])
    if row is None:
        return "ARTIFACT_NOT_IN_LEDGER"
    if row["path"] not in store:
        return "UNDERLYING_ARTIFACT_MISSING"
    if binding["CANONICAL_PATH"] != row["path"]:
        return "PATH_MISMATCH"
    if binding["VERSION"] != row["version"]:
        return "VERSION_MISMATCH"
    if binding["SHA256"] != row["sha256"] or \
            row["sha256"] != sha256_hex(store[row["path"]]):
        return "SHA_MISMATCH"
    return None


def decide(consumer, operation, binding, ledger, store, context=None,
           audit_log=None):
    """Evaluate one consumption request. Returns (decision, reason).

    decision: ALLOW | ALLOW_DISPLAY_ONLY | REJECT
    Every call emits exactly one audit log entry (contract Section 5).
    audit_log=None is permitted only for pure-function probing; production
    integrations MUST supply the audit sink (contract Section 5 makes an
    unlogged decision a boundary violation).
    """
    context = context or {}
    if not isinstance(binding, dict):
        binding = {}  # malformed binding fails closed, never crashes

    def emit(decision, reason):
        if audit_log is not None:
            audit_log.append({
                "CONSUMER_ID": consumer, "OPERATION": operation,
                "ARTIFACT_ID": (binding or {}).get("ARTIFACT_ID", ""),
                "DECISION": decision, "REASON_CODE": reason,
                "SHA256": (binding or {}).get("SHA256", ""),
                "OBSERVED_AT": (binding or {}).get("OBSERVED_AT", ""),
            })
        return decision, reason

    # Step 1: consumer identity.
    if consumer not in ALLOWED_OPS:
        return emit("REJECT", "UNKNOWN_CONSUMER")

    # Step 2: write/promotion class — rejected for all consumers.
    if operation in WRITE_CLASS_OPS:
        return emit("REJECT", "WRITE_BOUNDARY_VIOLATION")

    # Step 3: approval.
    if operation == "APPROVE_ARTIFACT":
        row = ledger.get((binding or {}).get("ARTIFACT_ID", ""))
        if row is not None and row.get("builder") == consumer:
            return emit("REJECT", "SELF_APPROVAL_PROHIBITED")
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "APPROVAL_NOT_AUTHORIZED")
        reason = _validate_binding(binding or {}, ledger, store)
        if reason:
            return emit("REJECT", reason)
        row = ledger[binding["ARTIFACT_ID"]]
        if (binding.get("SUPERSEDED_BY") or row.get("superseded_by")
                or row.get("stale") or row["status"] != "PASS"):
            return emit("REJECT", "APPROVAL_REQUIRES_CURRENT_PASS")
        return emit("ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING")

    # Step 4: P4 gate.
    if operation == "OPEN_P4":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "P4_FROZEN_NO_CEO_DECISION")
        criteria = context.get("p4_criteria", {})
        if not all(criteria.get(name) == required
                   for name, required in P4_CRITERIA.items()):
            return emit("REJECT", "P4_ENTRY_CRITERIA_NOT_MET")
        return emit("ALLOW", "P4_ENTRY_CRITERIA_MET")

    # Step 5: provenance gap closure.
    if operation == "CLOSE_PROVENANCE_GAP":
        if consumer != "HUMAN_CEO":
            return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")
        ev = context.get("closure_evidence", {})
        if not (ev.get("path_bound") and ev.get("sha256_valid")
                and ev.get("independent_verification_record")):
            return emit("REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE")
        return emit("ALLOW", "GAP_CLOSURE_EVIDENCE_PRESENT")

    # Steps 6-7: binding + ledger validation.
    reason = _validate_binding(binding or {}, ledger, store)
    if reason:
        return emit("REJECT", reason)
    row = ledger[binding["ARTIFACT_ID"]]

    # Step 8: audit read (any status, privileged consumers only).
    if operation == "AUDIT_READ":
        if consumer in AUDIT_PRIVILEGED:
            return emit("ALLOW", "AUDIT_READ_LOGGED")
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    # Step 9: currency.
    if binding.get("SUPERSEDED_BY") or row.get("superseded_by"):
        return emit("REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY")
    if row.get("stale"):
        return emit("REJECT", "STALE_NOT_CURRENT_AUTHORITY")

    # Step 10: status policy (ledger status governs).
    status = row["status"]
    if status == "CONDITIONAL_PASS":
        if operation == "READ_AND_DISPLAY" and consumer in DISPLAY_ONLY_PRIVILEGED:
            return emit("ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER")
        return emit("REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY")
    if status != "PASS":
        return emit("REJECT", "STATUS_NOT_CONSUMABLE")

    # Step 11: consumer x operation matrix.
    if operation == "READ_AS_BUILD_INPUT" and consumer == "CODEX_INDEPENDENT_QA":
        return emit("REJECT", "QA_ROLE_IS_NOT_BUILDER")
    if operation not in ALLOWED_OPS[consumer]:
        return emit("REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER")

    # Step 12.
    return emit("ALLOW", "VALIDATED_CONSUMPTION")
