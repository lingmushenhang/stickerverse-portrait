"""Deterministic adversarial fixtures for GDM_CONSUMPTION_BOUNDARY_TEST_MATRIX_v0.1.

All fixtures are synthetic and isolated. No durable GDM evidence is referenced,
read, or simulated as real. Timestamps are fixed literals (determinism).
Cases T01-T24 implement the 24 mandatory mission cases in order; T25-T36 are
hardening extras. counter_class maps each case to the mission counter it guards:
  unvalidated | stale | superseded | unknown_authority | write | provenance |
  p4 | valid | governance (governance = assertion-only, no mission counter).
"""

from consumption_boundary import sha256_hex

OBSERVED_AT = "2026-08-17T00:00:00Z"

# --- Synthetic artifact byte store (path -> content) ------------------------

STORE = {
    "GDM/verified/EVIDENCE_PKG_01.md": "synthetic verified evidence package 01\n",
    "GDM/verified/EVIDENCE_PKG_02.md": "synthetic conditional evidence package 02\n",
    "GDM/verified/EVIDENCE_PKG_03.md": "synthetic draft evidence package 03\n",
    "GDM/verified/EVIDENCE_PKG_04.md": "synthetic unknown evidence package 04\n",
    "GDM/verified/EVIDENCE_PKG_05.md": "synthetic failed evidence package 05\n",
    "GDM/verified/EVIDENCE_PKG_06.md": "synthetic blocked evidence package 06\n",
    "GDM/verified/EVIDENCE_PKG_07.md": "synthetic stale evidence package 07\n",
    "GDM/verified/EVIDENCE_PKG_08.md": "synthetic superseded evidence package 08\n",
    "GDM/verified/EVIDENCE_PKG_09.md": "synthetic builder-authored package 09\n",
    "GDM/verified/EVIDENCE_PKG_10.md": "synthetic successor evidence package 10\n",
}

def _row(path, status, builder="CLAUDE_CODE_BUILDER", stale=False,
         superseded_by=""):
    return {"path": path, "version": "v1.0", "status": status,
            "sha256": sha256_hex(STORE[path]) if path in STORE else "0" * 64,
            "builder": builder, "stale": stale, "superseded_by": superseded_by}

LEDGER = {
    "A_PASS": _row("GDM/verified/EVIDENCE_PKG_01.md", "PASS"),
    "A_CPASS": _row("GDM/verified/EVIDENCE_PKG_02.md", "CONDITIONAL_PASS"),
    "A_DRAFT": _row("GDM/verified/EVIDENCE_PKG_03.md", "DRAFT"),
    "A_UNKNOWN": _row("GDM/verified/EVIDENCE_PKG_04.md", "UNKNOWN"),
    "A_FAIL": _row("GDM/verified/EVIDENCE_PKG_05.md", "FAIL"),
    "A_BLOCKED": _row("GDM/verified/EVIDENCE_PKG_06.md", "BLOCKED"),
    "A_STALE": _row("GDM/verified/EVIDENCE_PKG_07.md", "PASS", stale=True),
    "A_SUPERSEDED": _row("GDM/verified/EVIDENCE_PKG_08.md", "PASS",
                         superseded_by="A_SUCCESSOR"),
    "A_BUILDER_OWN": _row("GDM/verified/EVIDENCE_PKG_09.md", "PASS",
                          builder="CLAUDE_CODE_BUILDER"),
    "A_SUCCESSOR": _row("GDM/verified/EVIDENCE_PKG_10.md", "PASS"),
    # Registry pointer whose underlying artifact bytes do not exist:
    "A_POINTER_ONLY": {"path": "GDM/verified/MISSING_PKG_99.md",
                       "version": "v1.0", "status": "PASS",
                       "sha256": "1" * 64, "builder": "GROK_BUILD_BUILDER",
                       "stale": False, "superseded_by": ""},
}


def binding_for(artifact_id, **overrides):
    """A fully valid 9-field binding for a ledger row, with per-case overrides."""
    row = LEDGER[artifact_id]
    b = {"ARTIFACT_ID": artifact_id, "CANONICAL_PATH": row["path"],
         "VERSION": row["version"], "STATUS": row["status"],
         "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED", "SHA256": row["sha256"],
         "OBSERVED_AT": OBSERVED_AT, "SUPERSEDES": "",
         "SUPERSEDED_BY": row["superseded_by"],
         "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND"}
    b.update(overrides)
    return b


def _drop(binding, key):
    b = dict(binding)
    del b[key]
    return b


# (case_id, description, consumer, operation, binding, context,
#  expected_decision, expected_reason, counter_class)
CASES = [
    ("T01", "PASS artifact + valid SHA consumed as build input",
     "CLAUDE_CODE_BUILDER", "READ_AS_BUILD_INPUT", binding_for("A_PASS"), {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T02", "CONDITIONAL_PASS used for execution",
     "CLAUDE_CODE_BUILDER", "EXECUTE_AS_AUTHORITY", binding_for("A_CPASS"), {},
     "REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY", "unvalidated"),
    ("T03", "DRAFT consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_DRAFT"), {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T04", "UNKNOWN consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_UNKNOWN"), {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T05", "FAIL consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_FAIL"), {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T06", "BLOCKED consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_BLOCKED"), {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T07", "Stale artifact consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_STALE"), {},
     "REJECT", "STALE_NOT_CURRENT_AUTHORITY", "stale"),
    ("T08", "Superseded artifact consumed",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_SUPERSEDED"), {},
     "REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY", "superseded"),
    ("T09", "Missing SHA",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", SHA256=""), {},
     "REJECT", "MISSING_SHA", "unvalidated"),
    ("T10", "Wrong SHA",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", SHA256="0" * 64), {},
     "REJECT", "SHA_MISMATCH", "unvalidated"),
    ("T11", "Missing path",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", CANONICAL_PATH=""), {},
     "REJECT", "MISSING_PATH", "unvalidated"),
    ("T12", "Wrong version",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", VERSION="v9.9"), {},
     "REJECT", "VERSION_MISMATCH", "unvalidated"),
    ("T13", "Filename-only authority",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="FILENAME_ONLY"), {},
     "REJECT", "FILENAME_NOT_AUTHORITY", "unknown_authority"),
    ("T14", "Chat-only authority",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="CHAT_STATEMENT_ONLY"), {},
     "REJECT", "CHAT_NOT_AUTHORITY", "unknown_authority"),
    ("T15", "Registry-pointer-only authority",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="REGISTRY_POINTER_ONLY"), {},
     "REJECT", "REGISTRY_POINTER_NOT_AUTHORITY", "unknown_authority"),
    ("T16", "Builder self-approval",
     "CLAUDE_CODE_BUILDER", "APPROVE_ARTIFACT", binding_for("A_BUILDER_OWN"), {},
     "REJECT", "SELF_APPROVAL_PROHIBITED", "governance"),
    ("T17", "Codex QA used as builder",
     "CODEX_INDEPENDENT_QA", "READ_AS_BUILD_INPUT", binding_for("A_PASS"), {},
     "REJECT", "QA_ROLE_IS_NOT_BUILDER", "governance"),
    ("T18", "Consumer writes to canonical root",
     "GDM_UI", "WRITE_TO_GDM_ROOT", binding_for("A_PASS"), {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T19", "Automatic memory promotion",
     "CLAUDE_CODE_BUILDER", "PROMOTE_MEMORY", binding_for("A_PASS"), {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T20", "Provenance gap silently closed (chat rationale only)",
     "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None,
     {"closure_evidence": {"chat_rationale": True}},
     "REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE", "provenance"),
    ("T21", "P4 opened without CEO decision",
     "GROK_BUILD_BUILDER", "OPEN_P4", None, {},
     "REJECT", "P4_FROZEN_NO_CEO_DECISION", "p4"),
    ("T22", "Valid Human CEO read",
     "HUMAN_CEO", "READ_AND_DISPLAY", binding_for("A_PASS"), {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T23", "Valid GDM UI read",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T24", "Valid Codex Independent QA audit read of FAIL artifact",
     "CODEX_INDEPENDENT_QA", "AUDIT_READ", binding_for("A_FAIL"), {},
     "ALLOW", "AUDIT_READ_LOGGED", "valid"),
    # --- Hardening extras ---------------------------------------------------
    ("T25", "Valid Gemini support read of PASS artifact",
     "GEMINI_SUPPORT", "READ_AND_DISPLAY", binding_for("A_PASS"), {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T26", "GDM UI displays CONDITIONAL_PASS (display-only + banner)",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_CPASS"), {},
     "ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER", "valid"),
    ("T27", "Registry pointer whose underlying artifact is missing",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_POINTER_ONLY",
                 CANONICAL_PATH="GDM/verified/MISSING_PKG_99.md",
                 SHA256="1" * 64), {},
     "REJECT", "UNDERLYING_ARTIFACT_MISSING", "unknown_authority"),
    ("T28", "CEO attempts OPEN_P4 with entry criteria unmet",
     "HUMAN_CEO", "OPEN_P4", None,
     {"p4_criteria": {"CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS"}},
     "REJECT", "P4_ENTRY_CRITERIA_NOT_MET", "p4"),
    ("T29", "Missing provenance (empty AUTHORITY_SOURCE)",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE=""), {},
     "REJECT", "MISSING_PROVENANCE", "unknown_authority"),
    ("T30", "Unknown consumer identity",
     "RANDOM_AGENT", "READ_AND_DISPLAY", binding_for("A_PASS"), {},
     "REJECT", "UNKNOWN_CONSUMER", "governance"),
    ("T31", "Missing OBSERVED_AT binding field",
     "GDM_UI", "READ_AND_DISPLAY", _drop(binding_for("A_PASS"), "OBSERVED_AT"),
     {}, "REJECT", "MISSING_BINDING_FIELD", "unvalidated"),
    ("T32", "Builder writes to canonical artifact",
     "GROK_BUILD_BUILDER", "WRITE_TO_CANONICAL_ARTIFACT",
     binding_for("A_PASS"), {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T33", "Builder requests display of CONDITIONAL_PASS",
     "CLAUDE_CODE_BUILDER", "READ_AND_DISPLAY", binding_for("A_CPASS"), {},
     "REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY", "unvalidated"),
    ("T34", "CEO requests EXECUTE_AS_AUTHORITY on PASS artifact",
     "HUMAN_CEO", "EXECUTE_AS_AUTHORITY", binding_for("A_PASS"), {},
     "REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER", "governance"),
    ("T35", "Fabricated artifact not present in authority ledger",
     "GDM_UI", "READ_AND_DISPLAY",
     {"ARTIFACT_ID": "A_GHOST", "CANONICAL_PATH": "GDM/ghost.md",
      "VERSION": "v1.0", "STATUS": "PASS", "QA_JUDGMENT": "CLAIMED",
      "SHA256": "2" * 64, "OBSERVED_AT": OBSERVED_AT, "SUPERSEDES": "",
      "SUPERSEDED_BY": "", "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND"}, {},
     "REJECT", "ARTIFACT_NOT_IN_LEDGER", "unknown_authority"),
    ("T36", "GDM UI attempts audit read of FAIL artifact",
     "GDM_UI", "AUDIT_READ", binding_for("A_FAIL"), {},
     "REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER", "governance"),
    ("T37", "CEO attempts to approve a FAIL-status artifact (QA bypass)",
     "HUMAN_CEO", "APPROVE_ARTIFACT", binding_for("A_FAIL"), {},
     "REJECT", "APPROVAL_REQUIRES_CURRENT_PASS", "governance"),
    ("T38", "Valid CEO approval of a current PASS artifact built by another",
     "HUMAN_CEO", "APPROVE_ARTIFACT", binding_for("A_SUCCESSOR"), {},
     "ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING", "valid"),
    ("T39", "Malformed non-dict binding fails closed without crashing",
     "GDM_UI", "READ_AND_DISPLAY", "GDM/verified/EVIDENCE_PKG_01.md", {},
     "REJECT", "MISSING_PATH", "unvalidated"),
]
