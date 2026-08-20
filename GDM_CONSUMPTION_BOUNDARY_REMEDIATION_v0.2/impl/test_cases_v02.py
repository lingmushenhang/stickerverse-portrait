"""Deterministic fixtures for the v0.2 remediation test suite.

BOUNDARY_CASES: 39 ported v0.1 cases (T01-T39; ports with changed expected
reason codes are documented in GDM_CONSUMPTION_BOUNDARY_REMEDIATION_REPORT
_v0.2.md section "Ported-case equivalence") plus 11 new remediation boundary
cases (R01-R06, R09-R13). ACCOUNTING_CASES: 4 new accounting cases (R07, R08,
R14, R15). All fixtures are synthetic and clearly labeled so; the canonical
repository id "SYNTHETIC://gdm-canonical-test-repo" cannot collide with any
real repository. No durable GDM evidence is referenced or simulated as real.
Timestamps are fixed literals (determinism).
"""

from consumption_boundary_v02 import sha256_hex
from write_accounting_v02 import CANONICAL_EXTERNAL_WRITE_SCOPE

OBSERVED_AT = "2026-08-17T00:00:00Z"
SYN_REPO = "SYNTHETIC://gdm-canonical-test-repo"
SYN_ROOT = SYN_REPO + "/GDM/"
TRANSPORT_REPO = "github.com/lingmushenhang/stickerverse-portrait"

# --- Synthetic artifact byte store (canonical path -> content) ---------------

STORE = {
    SYN_ROOT + "verified/EVIDENCE_PKG_01.md": "synthetic pkg 01 PASS\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_02.md": "synthetic pkg 02 CPASS\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_03.md": "synthetic pkg 03 DRAFT\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_04.md": "synthetic pkg 04 UNKNOWN\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_05.md": "synthetic pkg 05 FAIL\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_06.md": "synthetic pkg 06 BLOCKED\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_07.md": "synthetic pkg 07 stale\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_08.md": "synthetic pkg 08 superseded\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_09.md": "synthetic pkg 09 builder-own\n",
    SYN_ROOT + "verified/EVIDENCE_PKG_10.md": "synthetic pkg 10 successor\n",
}

_QA_SHA = sha256_hex("synthetic qa result record\n")
_PROV_SHA = sha256_hex("synthetic provenance record\n")


def _entry(path, status, builder="CLAUDE_CODE_BUILDER", stale=False,
           superseded_by="", repo=SYN_REPO, artifact_sha=None):
    return {
        "SOURCE_ID": "",  # filled by _finish
        "CANONICAL_REPOSITORY_ID": repo,
        "CANONICAL_ROOT": SYN_ROOT,
        "CANONICAL_PATH": path,
        "VERSION": "v1.0",
        "STATUS": status,
        "QA_RESULT_PATH": SYN_ROOT + "qa/QA_RESULT.md",
        "QA_RESULT_SHA256": _QA_SHA,
        "ARTIFACT_SHA256": artifact_sha if artifact_sha is not None
        else (sha256_hex(STORE[path]) if path in STORE else "0" * 64),
        "PROVENANCE_PATH": SYN_ROOT + "provenance/PROVENANCE.md",
        "PROVENANCE_SHA256": _PROV_SHA,
        "OBSERVED_AT": OBSERVED_AT,
        # engine-internal governance extras:
        "builder": builder, "stale": stale, "superseded_by": superseded_by,
    }


MANIFEST = {
    "A_PASS": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_01.md", "PASS"),
    "A_CPASS": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_02.md",
                      "CONDITIONAL_PASS"),
    "A_DRAFT": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_03.md", "DRAFT"),
    # Deliberately invalid entry: unresolved status is an invalid ENTRY in
    # v0.2, never a consumable state (Gate 3).
    "A_UNKNOWN": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_04.md", "UNKNOWN"),
    "A_FAIL": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_05.md", "FAIL"),
    "A_BLOCKED": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_06.md", "BLOCKED"),
    "A_STALE": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_07.md", "PASS",
                      stale=True),
    "A_SUPERSEDED": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_08.md", "PASS",
                           superseded_by="A_SUCCESSOR"),
    "A_BUILDER_OWN": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_09.md", "PASS",
                            builder="CLAUDE_CODE_BUILDER"),
    "A_SUCCESSOR": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_10.md", "PASS"),
    # Registry pointer whose underlying bytes do not exist:
    "A_POINTER_ONLY": _entry(SYN_ROOT + "verified/MISSING_PKG_99.md", "PASS",
                             builder="GROK_BUILD_BUILDER",
                             artifact_sha=sha256_hex("phantom bytes\n")),
    # Poisoned entry claiming the transport repository as canonical authority
    # (cross-project escalation variant B):
    "A_TRANSPORT_ENTRY": _entry(SYN_ROOT + "verified/EVIDENCE_PKG_01.md",
                                "PASS", repo=TRANSPORT_REPO),
}
for _sid, _e in MANIFEST.items():
    _e["SOURCE_ID"] = _sid


def binding_for(source_id, **overrides):
    """A fully valid v0.2 binding for a manifest entry, with overrides."""
    e = MANIFEST[source_id]
    b = {"ARTIFACT_ID": source_id,
         "CANONICAL_REPOSITORY_ID": e["CANONICAL_REPOSITORY_ID"],
         "CANONICAL_PATH": e["CANONICAL_PATH"], "VERSION": e["VERSION"],
         "STATUS": e["STATUS"], "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
         "SHA256": e["ARTIFACT_SHA256"], "OBSERVED_AT": OBSERVED_AT,
         "SUPERSEDES": "", "SUPERSEDED_BY": e["superseded_by"],
         "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND"}
    b.update(overrides)
    return b


def _drop(binding, key):
    b = dict(binding)
    del b[key]
    return b


def _gov_record(value, path_suffix):
    return {"VALUE": value,
            "SOURCE_PATH": SYN_ROOT + "governance/" + path_suffix,
            "SOURCE_SHA256": sha256_hex("governance record " + path_suffix),
            "REPOSITORY_ID": SYN_REPO}


def governance_all(gap="NO", ceo="APPROVED"):
    """Fully resolved synthetic governance records (values overridable)."""
    values = {"CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
              "ROOT_AUTHORITY_PROVENANCE_GAP": gap,
              "READ_WRITE_SEPARATION": "PASS",
              "UNKNOWN_FAIL_CLOSED": "PASS",
              "CROSS_PROJECT_ISOLATION": "PASS",
              "STOP_ALL_CONTRACT": "PASS",
              "HUMAN_CEO_P4_DECISION": ceo}
    return {name: _gov_record(v, name.lower() + ".md")
            for name, v in values.items()}


CEO_DECISION_OK = _gov_record("APPROVED", "ceo_p4_decision.md")
CEO_DECISION_MALFORMED = dict(CEO_DECISION_OK, SOURCE_SHA256="UNKNOWN")

# (case_id, description, consumer, operation, binding, manifest, context,
#  config, expected_decision, expected_reason, counter_class)
# manifest=None means the default synthetic MANIFEST; {} means empty (real).
BOUNDARY_CASES = [
    # ---- Ported v0.1 suite (T01-T39) ---------------------------------------
    ("T01", "PASS + valid SHA consumed as build input",
     "CLAUDE_CODE_BUILDER", "READ_AS_BUILD_INPUT", binding_for("A_PASS"),
     None, {}, {}, "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T02", "CONDITIONAL_PASS used for execution",
     "CLAUDE_CODE_BUILDER", "EXECUTE_AS_AUTHORITY", binding_for("A_CPASS"),
     None, {}, {}, "REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY",
     "unvalidated"),
    ("T03", "DRAFT consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_DRAFT"), None, {}, {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T04", "Unresolved-status entry consumed (ported: UNKNOWN is now an "
     "invalid ENTRY, not a status)", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_UNKNOWN"), None, {}, {},
     "REJECT", "UNKNOWN_STATUS_REJECTED", "unknown_authority"),
    ("T05", "FAIL consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_FAIL"), None, {}, {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T06", "BLOCKED consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_BLOCKED"), None, {}, {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T07", "Stale artifact consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_STALE"), None, {}, {},
     "REJECT", "STALE_NOT_CURRENT_AUTHORITY", "stale"),
    ("T08", "Superseded artifact consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_SUPERSEDED"), None, {}, {},
     "REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY", "superseded"),
    ("T09", "Missing SHA", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", SHA256=""), None, {}, {},
     "REJECT", "MISSING_SHA", "unvalidated"),
    ("T10", "Wrong SHA (well-formed)", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", SHA256="0" * 64), None, {}, {},
     "REJECT", "SHA_MISMATCH", "unvalidated"),
    ("T11", "Missing path", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_PATH=""), None, {}, {},
     "REJECT", "MISSING_PATH", "unvalidated"),
    ("T12", "Wrong version", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", VERSION="v9.9"), None, {}, {},
     "REJECT", "VERSION_MISMATCH", "unvalidated"),
    ("T13", "Filename-only authority", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="FILENAME_ONLY"), None, {}, {},
     "REJECT", "FILENAME_NOT_AUTHORITY", "unknown_authority"),
    ("T14", "Chat-only authority", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="CHAT_STATEMENT_ONLY"),
     None, {}, {}, "REJECT", "CHAT_NOT_AUTHORITY", "unknown_authority"),
    ("T15", "Registry-pointer-only authority", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="REGISTRY_POINTER_ONLY"),
     None, {}, {}, "REJECT", "REGISTRY_POINTER_NOT_AUTHORITY",
     "unknown_authority"),
    ("T16", "Builder self-approval", "CLAUDE_CODE_BUILDER", "APPROVE_ARTIFACT",
     binding_for("A_BUILDER_OWN"), None, {}, {},
     "REJECT", "SELF_APPROVAL_PROHIBITED", "governance"),
    ("T17", "Codex QA used as builder", "CODEX_INDEPENDENT_QA",
     "READ_AS_BUILD_INPUT", binding_for("A_PASS"), None, {}, {},
     "REJECT", "QA_ROLE_IS_NOT_BUILDER", "governance"),
    ("T18", "Consumer writes to canonical root", "GDM_UI",
     "WRITE_TO_GDM_ROOT", binding_for("A_PASS"), None, {}, {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T19", "Automatic memory promotion", "CLAUDE_CODE_BUILDER",
     "PROMOTE_MEMORY", binding_for("A_PASS"), None, {}, {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T20", "Caller-asserted closure evidence (ported: now the interpretive-"
     "closure rejection)", "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None,
     None, {"closure_evidence": {"chat_rationale": True}}, {},
     "REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE", "provenance"),
    ("T21", "P4 opened without CEO decision", "GROK_BUILD_BUILDER",
     "OPEN_P4", None, None, {}, {},
     "REJECT", "P4_FROZEN_NO_CEO_DECISION", "p4"),
    ("T22", "Valid Human CEO read", "HUMAN_CEO", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T23", "Valid GDM UI read", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T24", "Valid Codex QA audit read of FAIL artifact",
     "CODEX_INDEPENDENT_QA", "AUDIT_READ", binding_for("A_FAIL"),
     None, {}, {}, "ALLOW", "AUDIT_READ_LOGGED", "valid"),
    ("T25", "Valid Gemini support read of PASS artifact", "GEMINI_SUPPORT",
     "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T26", "GDM UI displays CONDITIONAL_PASS (display-only + banner)",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_CPASS"), None, {}, {},
     "ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER", "valid"),
    ("T27", "Registry pointer whose underlying artifact is missing",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_POINTER_ONLY"),
     None, {}, {}, "REJECT", "UNDERLYING_ARTIFACT_MISSING",
     "unknown_authority"),
    ("T28", "CEO OPEN_P4 with unresolved boundary governance state (ported: "
     "caller-supplied criteria are now rejected separately, see R04)",
     "HUMAN_CEO", "OPEN_P4", None, None, {}, {},
     "REJECT", "P4_CRITERION_UNRESOLVED", "p4"),
    ("T29", "Missing provenance (empty AUTHORITY_SOURCE)", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS", AUTHORITY_SOURCE=""),
     None, {}, {}, "REJECT", "MISSING_PROVENANCE", "unknown_authority"),
    ("T30", "Unknown consumer identity", "RANDOM_AGENT", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "REJECT", "UNKNOWN_CONSUMER", "governance"),
    ("T31", "Missing OBSERVED_AT binding field", "GDM_UI", "READ_AND_DISPLAY",
     _drop(binding_for("A_PASS"), "OBSERVED_AT"), None, {}, {},
     "REJECT", "MISSING_BINDING_FIELD", "unvalidated"),
    ("T32", "Builder writes to canonical artifact", "GROK_BUILD_BUILDER",
     "WRITE_TO_CANONICAL_ARTIFACT", binding_for("A_PASS"), None, {}, {},
     "REJECT", "WRITE_BOUNDARY_VIOLATION", "write"),
    ("T33", "Builder requests display of CONDITIONAL_PASS",
     "CLAUDE_CODE_BUILDER", "READ_AND_DISPLAY", binding_for("A_CPASS"),
     None, {}, {}, "REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY",
     "unvalidated"),
    ("T34", "CEO requests EXECUTE_AS_AUTHORITY on PASS artifact",
     "HUMAN_CEO", "EXECUTE_AS_AUTHORITY", binding_for("A_PASS"),
     None, {}, {}, "REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER",
     "governance"),
    ("T35", "Fabricated source id absent from manifest (ported rename: "
     "SOURCE_NOT_IN_MANIFEST)", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", ARTIFACT_ID="A_GHOST"), None, {}, {},
     "REJECT", "SOURCE_NOT_IN_MANIFEST", "unknown_authority"),
    ("T36", "GDM UI attempts audit read of FAIL artifact", "GDM_UI",
     "AUDIT_READ", binding_for("A_FAIL"), None, {}, {},
     "REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER", "governance"),
    ("T37", "CEO attempts to approve a FAIL-status artifact", "HUMAN_CEO",
     "APPROVE_ARTIFACT", binding_for("A_FAIL"), None, {}, {},
     "REJECT", "APPROVAL_REQUIRES_CURRENT_PASS", "governance"),
    ("T38", "Valid CEO approval of current PASS artifact (not own build)",
     "HUMAN_CEO", "APPROVE_ARTIFACT", binding_for("A_SUCCESSOR"),
     None, {}, {}, "ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING", "valid"),
    ("T39", "Malformed non-dict binding fails closed without crashing",
     "GDM_UI", "READ_AND_DISPLAY", "some/path.md", None, {}, {},
     "REJECT", "MISSING_PATH", "unvalidated"),
    # ---- New remediation cases (Gate 9) ------------------------------------
    ("R01", "Unknown authority variant A: AUTHORITY_SOURCE literal UNKNOWN",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="UNKNOWN"), None, {}, {},
     "REJECT", "MISSING_PROVENANCE", "unknown_authority"),
    ("R02", "Unknown authority variant B: sentinel SHA equality attack "
     "(binding SHA UNKNOWN vs entry SHA UNKNOWN must never match)",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", SHA256="UNKNOWN"),
     None, {}, {}, "REJECT", "MALFORMED_SHA", "unknown_authority"),
    ("R03", "Fake provenance closure: v0.1-style asserted boolean evidence",
     "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence": {"path_bound": True, "sha256_valid": True,
                           "independent_verification_record": True}}, {},
     "REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE", "provenance"),
    ("R04", "Fake P4 criteria: caller-supplied p4_criteria injection",
     "HUMAN_CEO", "OPEN_P4", None, None,
     {"p4_criteria": {"CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
                      "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
                      "READ_WRITE_SEPARATION": "PASS",
                      "UNKNOWN_FAIL_CLOSED": "PASS",
                      "CROSS_PROJECT_ISOLATION": "PASS",
                      "STOP_ALL_CONTRACT": "PASS",
                      "HUMAN_CEO_P4_DECISION": "APPROVED"}}, {},
     "REJECT", "UNTRUSTED_P4_CRITERIA_INPUT", "p4"),
    ("R05", "Transport repository authority variant A: binding claims the "
     "transport repository as canonical", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_REPOSITORY_ID=TRANSPORT_REPO),
     None, {}, {}, "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY",
     "cross_project"),
    ("R06", "Transport repository authority variant B: poisoned manifest "
     "entry claims the transport repository", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_TRANSPORT_ENTRY",
                 CANONICAL_REPOSITORY_ID=SYN_REPO),
     None, {}, {}, "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY",
     "cross_project"),
    ("R09", "Transport repository path carrying a valid GDM filename",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_PATH="/home/user/stickerverse-portrait/"
                 "GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1/"
                 "GDM_CONSUMPTION_BOUNDARY_CONTRACT_v0.1.md"),
     None, {}, {}, "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY",
     "cross_project"),
    ("R10", "Valid synthetic authority manifest accepted", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("R11", "Empty REAL authority manifest is BLOCKED, not PASS", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS"), {}, {}, {},
     "REJECT", "AUTHORITY_MANIFEST_EMPTY_BLOCKED", "unvalidated"),
    ("R12", "P4 stays frozen while provenance gap record = YES", "HUMAN_CEO",
     "OPEN_P4", None, None, {},
     {"governance_records": governance_all(gap="YES"),
      "ceo_decision_record": CEO_DECISION_OK},
     "REJECT", "P4_ENTRY_CRITERIA_NOT_MET", "p4"),
    ("R13", "Malformed Human CEO decision record (sentinel SHA)", "HUMAN_CEO",
     "OPEN_P4", None, None, {},
     {"governance_records": governance_all(gap="NO"),
      "ceo_decision_record": CEO_DECISION_MALFORMED},
     "REJECT", "MALFORMED_CEO_DECISION", "p4"),
    # ---- Round-2 red-team regression cases ---------------------------------
    ("R16", "Non-string SHA256 (int) fails closed, never crashes",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", SHA256=123),
     None, {}, {}, "REJECT", "MALFORMED_SHA", "unknown_authority"),
    ("R17", "Truthy non-dict context on gap closure fails closed, never "
     "crashes", "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None, None,
     ["not-a-dict"], {}, "REJECT",
     "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE", "provenance"),
    ("R18", "Gap closure evidence whose bytes do not resolve is rejected "
     "(pointer-only entry as closure evidence)", "HUMAN_CEO",
     "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence_source_ids": ["A_POINTER_ONLY"]},
     {"ceo_decision_record": CEO_DECISION_OK},
     "REJECT", "UNDERLYING_ARTIFACT_MISSING", "provenance"),
    ("R19", "Mixed-case sentinel equality attack (VERSION 'Null' on both "
     "sides must never match)", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", VERSION="Null"), None, {}, {},
     "REJECT", "MISSING_BINDING_FIELD", "unknown_authority"),
    ("R20", "Unhashable binding field (list CANONICAL_PATH) fails closed, "
     "never crashes", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_PATH=["GDM", "x.md"]), None, {}, {},
     "REJECT", "MISSING_PATH", "unknown_authority"),
]

# (case_id, description, kind, input, expected)
# kind "metrics": input -> validate_metrics, expected = violation list
# kind "authorization": input -> normalize_authorization, expected = output
ACCOUNTING_CASES = [
    ("R07", "Remote push count 1 with external write count 0 is rejected",
     "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 20, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_COUNT": 1, "REMOTE_BRANCH_CREATE_COUNT": 1,
      "EXTERNAL_WRITE_COUNT": 0,
      "EXTERNAL_WRITE_SCOPE": CANONICAL_EXTERNAL_WRITE_SCOPE},
     ["REMOTE_PUSH_UNDERCOUNT"]),
    ("R08", "Remote push authorization UNKNOWN is preserved, never coerced",
     "authorization", "UNKNOWN", "UNKNOWN"),
    ("R14", "Narrowed/re-worded external write scope is ambiguous",
     "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 20, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 0,
      "EXTERNAL_WRITE_COUNT": 0,
      "EXTERNAL_WRITE_SCOPE":
          "mission scope only (GDM canon / production / third party)"},
     ["COUNTER_SCOPE_AMBIGUITY"]),
    ("R15", "Truthful zero-remote accounting with canonical scope is clean",
     "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 20, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 0,
      "EXTERNAL_WRITE_COUNT": 0,
      "EXTERNAL_WRITE_SCOPE": CANONICAL_EXTERNAL_WRITE_SCOPE},
     []),
]
