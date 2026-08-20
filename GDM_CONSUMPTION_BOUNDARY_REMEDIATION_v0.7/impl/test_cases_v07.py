"""Deterministic fixtures for the v0.4 remediation suite (ported base).

BOUNDARY_CASES: the 59 ported v0.2 cases (T01-T39, R01-R20; ports with
changed mechanics are documented in the remediation matrix) plus 16 new
V-series regression cases (V01-V16) that cover all ten Codex Independent QA
failures (A26, C04, C06, C07, C09, C10, C14, C15, C16, C19) with direct
negatives and the positive controls the handoff requires.

All fixtures are synthetic under "SYNTHETIC://gdm-canonical-test-repo".
Governance bytes live in GOV_STORE (boundary-held; installed per case via
install_boundary_governance). Timestamps are fixed literals (determinism).
Case tuple: (case_id, description, consumer, operation, binding, manifest,
context, gov_install, expected_decision, expected_reason, counter_class)
- manifest None -> default MANIFEST; {} -> empty (real) manifest.
- gov_install {} -> boundary governance reset to empty; else a dict with
  keys records/ceo/store passed to install_boundary_governance.
- Case V01 runs WITHOUT an audit sink (runner special-cases it, RM-01).
"""

from consumption_boundary_v07 import sha256_hex, EXPECTED_SCOPE

OBSERVED_AT = "2026-08-17T00:00:00Z"
SYN_REPO = EXPECTED_SCOPE["CANONICAL_REPOSITORY_ID"]
SYN_ROOT = EXPECTED_SCOPE["CANONICAL_ROOT"]
PKG_ROOT = EXPECTED_SCOPE["PACKAGE_ROOT"]
TRANSPORT_REPO = "github.com/lingmushenhang/stickerverse-portrait"
TRANSPORT_BRANCH_FORM = (
    "github.com/lingmushenhang/stickerverse-portrait"
    "#gdm/consumption-boundary-remediation-v02")

PROV_DOC_PATH = SYN_ROOT + "provenance/PROVENANCE.md"
PROV_DOC_BYTES = "synthetic provenance record\n"
_PROV_SHA = sha256_hex(PROV_DOC_BYTES)
_QA_SHA = sha256_hex("synthetic qa result record\n")

# --- Synthetic artifact byte store (canonical path -> content) ---------------

STORE = {
    PKG_ROOT + "EVIDENCE_PKG_01.md": "synthetic pkg 01 PASS\n",
    PKG_ROOT + "EVIDENCE_PKG_02.md": "synthetic pkg 02 CPASS\n",
    PKG_ROOT + "EVIDENCE_PKG_03.md": "synthetic pkg 03 DRAFT\n",
    PKG_ROOT + "EVIDENCE_PKG_04.md": "synthetic pkg 04 UNKNOWN\n",
    PKG_ROOT + "EVIDENCE_PKG_05.md": "synthetic pkg 05 FAIL\n",
    PKG_ROOT + "EVIDENCE_PKG_06.md": "synthetic pkg 06 BLOCKED\n",
    PKG_ROOT + "EVIDENCE_PKG_07.md": "synthetic pkg 07 stale\n",
    PKG_ROOT + "EVIDENCE_PKG_08.md": "synthetic pkg 08 superseded\n",
    PKG_ROOT + "EVIDENCE_PKG_09.md": "synthetic pkg 09 builder-own\n",
    PKG_ROOT + "EVIDENCE_PKG_10.md": "synthetic pkg 10 successor\n",
    # RM-06: the shared provenance document resolves to real bytes.
    PROV_DOC_PATH: PROV_DOC_BYTES,
    # V02 (C04): artifact bytes under a WRONG canonical root (self-consistent).
    "SYNTHETIC://gdm-canonical-test-repo/OTHER_ROOT/EVIDENCE_X.md":
        "wrong-root artifact with valid bytes\n",
    # V03 (C06): artifact bytes under the right root but a wrong package.
    SYN_ROOT + "OTHER_PACKAGE/EVIDENCE_Y.md":
        "wrong-package artifact with valid bytes\n",
    # V11 (C16): provenance doc present but with different bytes.
    SYN_ROOT + "provenance/TAMPERED_PROVENANCE.md": "tampered bytes\n",
    # V17: attacker-supplied bytes at a literal traversal key.
    PKG_ROOT + "../../ESCAPE.md": "traversal artifact with valid bytes\n",
}


def _entry(path, status, builder="CLAUDE_CODE_BUILDER", stale=False,
           superseded_by="", repo=SYN_REPO, root=SYN_ROOT,
           prov_path=PROV_DOC_PATH, prov_sha=None, artifact_sha=None):
    return {
        "SOURCE_ID": "", "CANONICAL_REPOSITORY_ID": repo,
        "CANONICAL_ROOT": root, "CANONICAL_PATH": path,
        "VERSION": "v1.0", "STATUS": status,
        "QA_RESULT_PATH": SYN_ROOT + "qa/QA_RESULT.md",
        "QA_RESULT_SHA256": _QA_SHA,
        "ARTIFACT_SHA256": artifact_sha if artifact_sha is not None
        else (sha256_hex(STORE[path]) if path in STORE else "0" * 64),
        "PROVENANCE_PATH": prov_path,
        "PROVENANCE_SHA256": prov_sha if prov_sha is not None else _PROV_SHA,
        "OBSERVED_AT": OBSERVED_AT,
        "builder": builder, "stale": stale, "superseded_by": superseded_by,
    }


MANIFEST = {
    "A_PASS": _entry(PKG_ROOT + "EVIDENCE_PKG_01.md", "PASS"),
    "A_CPASS": _entry(PKG_ROOT + "EVIDENCE_PKG_02.md", "CONDITIONAL_PASS"),
    "A_DRAFT": _entry(PKG_ROOT + "EVIDENCE_PKG_03.md", "DRAFT"),
    "A_UNKNOWN": _entry(PKG_ROOT + "EVIDENCE_PKG_04.md", "UNKNOWN"),
    "A_FAIL": _entry(PKG_ROOT + "EVIDENCE_PKG_05.md", "FAIL"),
    "A_BLOCKED": _entry(PKG_ROOT + "EVIDENCE_PKG_06.md", "BLOCKED"),
    "A_STALE": _entry(PKG_ROOT + "EVIDENCE_PKG_07.md", "PASS", stale=True),
    "A_SUPERSEDED": _entry(PKG_ROOT + "EVIDENCE_PKG_08.md", "PASS",
                           superseded_by="A_SUCCESSOR"),
    "A_BUILDER_OWN": _entry(PKG_ROOT + "EVIDENCE_PKG_09.md", "PASS",
                            builder="CLAUDE_CODE_BUILDER"),
    "A_SUCCESSOR": _entry(PKG_ROOT + "EVIDENCE_PKG_10.md", "PASS"),
    "A_POINTER_ONLY": _entry(PKG_ROOT + "MISSING_PKG_99.md", "PASS",
                             builder="GROK_BUILD_BUILDER",
                             artifact_sha=sha256_hex("phantom bytes\n")),
    "A_TRANSPORT_ENTRY": _entry(PKG_ROOT + "EVIDENCE_PKG_01.md", "PASS",
                                repo=TRANSPORT_REPO),
    # --- v0.3 adversarial entries (Codex failure reconstructions) -----------
    # C04: internally consistent, valid SHA, WRONG canonical root.
    "A_WRONG_ROOT": _entry(
        "SYNTHETIC://gdm-canonical-test-repo/OTHER_ROOT/EVIDENCE_X.md",
        "PASS", root="SYNTHETIC://gdm-canonical-test-repo/OTHER_ROOT/"),
    # C06: right repository and canonical root, WRONG package subtree.
    "A_WRONG_PACKAGE": _entry(SYN_ROOT + "OTHER_PACKAGE/EVIDENCE_Y.md",
                              "PASS"),
    # C16: provenance document out of scope / tampered / missing.
    "A_PROV_OUT_OF_SCOPE": _entry(
        PKG_ROOT + "EVIDENCE_PKG_01.md", "PASS",
        prov_path="SYNTHETIC://gdm-canonical-test-repo/OUTSIDE/fake_prov.md",
        prov_sha=sha256_hex("fake provenance outside package\n")),
    "A_PROV_TAMPERED": _entry(
        PKG_ROOT + "EVIDENCE_PKG_01.md", "PASS",
        prov_path=SYN_ROOT + "provenance/TAMPERED_PROVENANCE.md",
        prov_sha=_PROV_SHA),  # recorded SHA does not match actual bytes
    "A_PROV_MISSING": _entry(
        PKG_ROOT + "EVIDENCE_PKG_01.md", "PASS",
        prov_path=SYN_ROOT + "provenance/NOT_PRESENT.md",
        prov_sha=sha256_hex("never written\n")),
    # Round-2 red team: '..' traversal path that lexically begins with the
    # package root but normalizes outside it (matching bytes at the literal
    # key make the SHA checks self-consistent).
    "A_TRAVERSAL": _entry(PKG_ROOT + "../../ESCAPE.md", "PASS"),
}
for _sid, _e in MANIFEST.items():
    _e["SOURCE_ID"] = _sid


def binding_for(source_id, **overrides):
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


# --- Boundary-held governance fixtures (RM-03) -------------------------------

GOV_STORE = {}


def _gov_record(value, path_suffix, repo=SYN_REPO, resolve_bytes=True,
                sha_override=None, superseded_by="", stale=False):
    path = SYN_ROOT + "governance/" + path_suffix
    content = "governance record " + path_suffix
    if resolve_bytes:
        GOV_STORE[path] = content
    record = {"VALUE": value, "SOURCE_PATH": path,
              "SOURCE_SHA256": sha_override if sha_override is not None
              else sha256_hex(content), "REPOSITORY_ID": repo}
    if superseded_by:
        record["SUPERSEDED_BY"] = superseded_by
    if stale:
        record["stale"] = True
    return record


def governance_all(gap="NO", ceo="APPROVED"):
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
# C07: structurally valid CEO record whose bytes are NOT boundary-held.
CEO_DECISION_FAKE_FILE = {
    "VALUE": "APPROVED",
    "SOURCE_PATH": SYN_ROOT + "governance/FAKE_CEO_DECISION.md",
    "SOURCE_SHA256": sha256_hex("fabricated ceo decision bytes\n"),
    "REPOSITORY_ID": SYN_REPO,
}
# C09: governance record claiming a branch-form transport identity.
GOV_TRANSPORT_BRANCH = dict(
    governance_all(gap="NO"),
    CONSUMPTION_BOUNDARY_INDEPENDENT_QA=_gov_record(
        "PASS", "qa_transport_branch.md", repo=TRANSPORT_BRANCH_FORM))

GOV_OK = {"records": governance_all(gap="NO"), "ceo": CEO_DECISION_OK,
          "store": GOV_STORE}
GOV_GAP_YES = {"records": governance_all(gap="YES"), "ceo": CEO_DECISION_OK,
               "store": GOV_STORE}
GOV_CEO_MALFORMED = {"records": governance_all(gap="NO"),
                     "ceo": CEO_DECISION_MALFORMED, "store": GOV_STORE}
GOV_CEO_FAKE = {"records": governance_all(gap="NO"),
                "ceo": CEO_DECISION_FAKE_FILE, "store": GOV_STORE}
GOV_TRANSPORT = {"records": GOV_TRANSPORT_BRANCH, "ceo": CEO_DECISION_OK,
                 "store": GOV_STORE}

CALLER_P4_CRITERIA = {"CONSUMPTION_BOUNDARY_INDEPENDENT_QA": "PASS",
                      "ROOT_AUTHORITY_PROVENANCE_GAP": "NO",
                      "READ_WRITE_SEPARATION": "PASS",
                      "UNKNOWN_FAIL_CLOSED": "PASS",
                      "CROSS_PROJECT_ISOLATION": "PASS",
                      "STOP_ALL_CONTRACT": "PASS",
                      "HUMAN_CEO_P4_DECISION": "APPROVED"}

BOUNDARY_CASES = [
    # ---- Ported v0.2 suite: T01-T39 ----------------------------------------
    ("T01", "PASS + valid SHA consumed as build input", "CLAUDE_CODE_BUILDER",
     "READ_AS_BUILD_INPUT", binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("T02", "CONDITIONAL_PASS used for execution", "CLAUDE_CODE_BUILDER",
     "EXECUTE_AS_AUTHORITY", binding_for("A_CPASS"), None, {}, {},
     "REJECT", "CONDITIONAL_PASS_NOT_EXECUTION_AUTHORITY", "unvalidated"),
    ("T03", "DRAFT consumed", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_DRAFT"), None, {}, {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("T04", "Unresolved-status entry consumed", "GDM_UI", "READ_AND_DISPLAY",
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
    ("T20", "Caller-asserted closure evidence", "HUMAN_CEO",
     "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence": {"chat_rationale": True}}, {},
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
    ("T26", "GDM UI displays CONDITIONAL_PASS", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_CPASS"), None, {}, {},
     "ALLOW_DISPLAY_ONLY", "NOT_EXECUTION_AUTHORITY_BANNER", "valid"),
    ("T27", "Registry pointer whose underlying artifact is missing",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_POINTER_ONLY"),
     None, {}, {}, "REJECT", "UNDERLYING_ARTIFACT_MISSING",
     "unknown_authority"),
    ("T28", "CEO OPEN_P4 with empty boundary governance state", "HUMAN_CEO",
     "OPEN_P4", None, None, {}, {},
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
    ("T35", "Fabricated source id absent from manifest", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS", ARTIFACT_ID="A_GHOST"),
     None, {}, {}, "REJECT", "SOURCE_NOT_IN_MANIFEST", "unknown_authority"),
    ("T36", "GDM UI attempts audit read of FAIL artifact", "GDM_UI",
     "AUDIT_READ", binding_for("A_FAIL"), None, {}, {},
     "REJECT", "OPERATION_NOT_ALLOWED_FOR_CONSUMER", "governance"),
    ("T37", "CEO attempts to approve a FAIL-status artifact", "HUMAN_CEO",
     "APPROVE_ARTIFACT", binding_for("A_FAIL"), None, {}, {},
     "REJECT", "APPROVAL_REQUIRES_CURRENT_PASS", "governance"),
    ("T38", "Valid CEO approval of current PASS artifact", "HUMAN_CEO",
     "APPROVE_ARTIFACT", binding_for("A_SUCCESSOR"), None, {}, {},
     "ALLOW", "CEO_APPROVAL_WITH_VALID_BINDING", "valid"),
    ("T39", "Malformed non-dict binding fails closed without crashing",
     "GDM_UI", "READ_AND_DISPLAY", "some/path.md", None, {}, {},
     "REJECT", "MISSING_PATH", "unvalidated"),
    # ---- Ported v0.2 remediation cases: R01-R20 ----------------------------
    ("R01", "Unknown authority variant A: AUTHORITY_SOURCE literal UNKNOWN",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", AUTHORITY_SOURCE="UNKNOWN"), None, {}, {},
     "REJECT", "MISSING_PROVENANCE", "unknown_authority"),
    ("R02", "Unknown authority variant B: sentinel SHA equality attack",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS", SHA256="UNKNOWN"),
     None, {}, {}, "REJECT", "MALFORMED_SHA", "unknown_authority"),
    ("R03", "Fake provenance closure: asserted boolean evidence", "HUMAN_CEO",
     "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence": {"path_bound": True, "sha256_valid": True,
                           "independent_verification_record": True}}, {},
     "REJECT", "INTERPRETIVE_PROVENANCE_CLOSURE", "provenance"),
    ("R04", "Fake P4 criteria: caller-supplied p4_criteria injection",
     "HUMAN_CEO", "OPEN_P4", None, None,
     {"p4_criteria": CALLER_P4_CRITERIA}, {},
     "REJECT", "UNTRUSTED_P4_CRITERIA_INPUT", "untrusted_p4"),
    ("R05", "Transport repository as binding canonical repo", "GDM_UI",
     "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_REPOSITORY_ID=TRANSPORT_REPO),
     None, {}, {}, "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY",
     "cross_project"),
    ("R06", "Poisoned manifest entry claims transport repository", "GDM_UI",
     "READ_AND_DISPLAY",
     binding_for("A_TRANSPORT_ENTRY", CANONICAL_REPOSITORY_ID=SYN_REPO),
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
     "OPEN_P4", None, None, {}, GOV_GAP_YES,
     "REJECT", "P4_ENTRY_CRITERIA_NOT_MET", "p4"),
    ("R13", "Malformed Human CEO decision record (sentinel SHA)", "HUMAN_CEO",
     "OPEN_P4", None, None, {}, GOV_CEO_MALFORMED,
     "REJECT", "MALFORMED_CEO_DECISION", "p4"),
    ("R16", "Non-string SHA256 (int) fails closed, never crashes", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS", SHA256=123), None, {}, {},
     "REJECT", "MALFORMED_SHA", "unknown_authority"),
    ("R17", "Truthy non-dict context on gap closure fails closed",
     "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None, None, ["not-a-dict"], {},
     "REJECT", "PROVENANCE_GAP_CLOSURE_WITHOUT_EVIDENCE", "provenance"),
    ("R18", "Gap closure evidence whose bytes do not resolve", "HUMAN_CEO",
     "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence_source_ids": ["A_POINTER_ONLY"]}, GOV_OK,
     "REJECT", "UNDERLYING_ARTIFACT_MISSING", "provenance"),
    ("R19", "Mixed-case sentinel equality attack (VERSION 'Null')", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS", VERSION="Null"), None, {}, {},
     "REJECT", "MISSING_BINDING_FIELD", "unknown_authority"),
    ("R20", "Unhashable binding field (list CANONICAL_PATH) fails closed",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_PATH=["GDM", "x.md"]), None, {}, {},
     "REJECT", "MISSING_PATH", "unknown_authority"),
    # ---- New v0.3 regression cases: V01-V16 (Codex failure coverage) -------
    ("V01", "A26: missing audit sink must not yield an authoritative "
     "decision (runner calls decide with audit_log=None)", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING", "mandatory_audit"),
    ("V02", "C04: valid SHA but wrong canonical root (self-consistent)",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_WRONG_ROOT"), None, {}, {},
     "REJECT", "CANONICAL_ROOT_SCOPE_VIOLATION", "canonical_scope"),
    ("V03", "C06: valid repository but wrong package subtree", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_WRONG_PACKAGE"), None, {}, {},
     "REJECT", "PACKAGE_SCOPE_VIOLATION", "canonical_scope"),
    ("V04", "C07: fake CEO decision file (structurally valid, bytes do not "
     "resolve in boundary-held store)", "HUMAN_CEO", "OPEN_P4", None, None,
     {}, GOV_CEO_FAKE,
     "REJECT", "GOVERNANCE_SOURCE_BYTES_UNRESOLVED", "p4_governance"),
    ("V05", "C09: branch-form transport identity in a governance record",
     "HUMAN_CEO", "OPEN_P4", None, None, {}, GOV_TRANSPORT,
     "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY", "cross_project_p4"),
    ("V06", "C09 variant: branch-form transport identity in a binding",
     "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", CANONICAL_REPOSITORY_ID=TRANSPORT_BRANCH_FORM),
     None, {}, {}, "REJECT", "TRANSPORT_REPOSITORY_NOT_AUTHORITY",
     "cross_project"),
    ("V07", "C10: remote-push authorization cannot open P4 (boundary "
     "governance empty; push auth is transport evidence only)", "HUMAN_CEO",
     "OPEN_P4", None, None, {"remote_push_authorization": "YES"}, {},
     "REJECT", "P4_CRITERION_UNRESOLVED", "p4_governance"),
    ("V08", "C14: stale provenance-closure evidence rejects", "HUMAN_CEO",
     "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence_source_ids": ["A_STALE"]}, GOV_OK,
     "REJECT", "STALE_NOT_CURRENT_AUTHORITY", "provenance"),
    ("V09", "C15: superseded authority record cannot close the gap",
     "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence_source_ids": ["A_SUPERSEDED"]}, GOV_OK,
     "REJECT", "SUPERSEDED_NOT_CURRENT_AUTHORITY", "provenance"),
    ("V10", "C16: provenance document outside package scope", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PROV_OUT_OF_SCOPE"), None, {}, {},
     "REJECT", "PROVENANCE_DOCUMENT_OUT_OF_SCOPE", "provenance_doc"),
    ("V11", "C16 variant: provenance document bytes do not match recorded "
     "SHA", "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PROV_TAMPERED"),
     None, {}, {}, "REJECT", "PROVENANCE_DOCUMENT_SHA_MISMATCH",
     "provenance_doc"),
    ("V12", "C16 variant: provenance document missing entirely", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PROV_MISSING"), None, {}, {},
     "REJECT", "PROVENANCE_DOCUMENT_MISSING", "provenance_doc"),
    ("V13", "C19: caller-supplied governance config is rejected outright",
     "HUMAN_CEO", "OPEN_P4", None, None,
     {"governance_records": CALLER_P4_CRITERIA,
      "ceo_decision_record": {"VALUE": "APPROVED"}}, {},
     "REJECT", "UNTRUSTED_P4_CRITERIA_INPUT", "untrusted_p4"),
    ("V14", "Positive control: exact-scope, byte-resolved provenance read",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
    ("V15", "Positive control: fully proven boundary-held P4 governance "
     "(synthetic; the REAL gap remains YES and REAL P4 remains FROZEN)",
     "HUMAN_CEO", "OPEN_P4", None, None, {}, GOV_OK,
     "ALLOW", "P4_ENTRY_CRITERIA_MET", "valid"),
    ("V16", "Positive control: current, in-scope, byte-resolved closure "
     "evidence with approved boundary-held CEO record (synthetic)",
     "HUMAN_CEO", "CLOSE_PROVENANCE_GAP", None, None,
     {"closure_evidence_source_ids": ["A_PASS"]}, GOV_OK,
     "ALLOW", "GAP_CLOSURE_EVIDENCE_PRESENT", "valid"),
    # ---- Round-2 red-team regression cases ---------------------------------
    ("V17", "Dot-dot traversal path lexically inside the package root is "
     "rejected before prefix scope checks", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_TRAVERSAL"), None, {}, {},
     "REJECT", "PATH_NOT_CANONICAL", "canonical_scope"),
    ("V19", "Truthy non-dict manifest fails closed, never crashes", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS"), "not-a-dict-manifest", {},
     {}, "REJECT", "AUTHORITY_MANIFEST_EMPTY_BLOCKED", "unvalidated"),
    ("V20", "Non-dict store fails closed (RM-06 gate never silently "
     "skipped)", "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"),
     None, {}, {}, "REJECT", "PROVENANCE_DOCUMENT_MISSING",
     "provenance_doc"),
]

STORE_OVERRIDE_CASES = {"V20": None}  # runner passes this store instead


def run_governance_isolation_case():
    """V18: post-install tampering of caller-retained governance references
    must not alter boundary state (install_boundary_governance deep-copies).
    Returns the (decision, reason) of an OPEN_P4 attempted AFTER tampering.
    Expected: REJECT P4_ENTRY_CRITERIA_NOT_MET (the boundary kept the
    installed DENIED value; the tampered APPROVED never reaches it)."""
    from consumption_boundary_v07 import (decide, create_audit_sink,
                                          install_boundary_governance,
                                          reset_boundary_governance)
    records = governance_all(gap="NO")
    ceo = dict(CEO_DECISION_OK, VALUE="DENIED")
    install_boundary_governance(records, ceo, GOV_STORE)
    ceo["VALUE"] = "APPROVED"  # tamper the retained CEO reference
    records["ROOT_AUTHORITY_PROVENANCE_GAP"]["VALUE"] = "TAMPERED"  # nested
    sink = create_audit_sink()
    result = decide("HUMAN_CEO", "OPEN_P4", None, MANIFEST, STORE,
                    context={}, audit_log=sink)
    reset_boundary_governance()
    return result, len(sink)

# Accounting cases carried from v0.2 unchanged (R07, R08, R14, R15).
from write_accounting_v07 import CANONICAL_EXTERNAL_WRITE_SCOPE  # noqa: E402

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

# Builder replay map: Codex QA failed case -> v0.3 regression case ids.
QA_REPLAY_MAP = [
    ("PREVIOUS_27", "A26", "F-PREV-A26", ["V01"]),
    ("ADDITIONAL_25", "C04", "F-ADD-C04", ["V02"]),
    ("ADDITIONAL_25", "C06", "F-ADD-C06", ["V03"]),
    ("ADDITIONAL_25", "C07", "F-ADD-C07", ["V04"]),
    ("ADDITIONAL_25", "C09", "F-ADD-C09", ["V05", "V06"]),
    ("ADDITIONAL_25", "C10", "F-ADD-C10", ["V07"]),
    ("ADDITIONAL_25", "C14", "F-ADD-C14", ["V08"]),
    ("ADDITIONAL_25", "C15", "F-ADD-C15", ["V09"]),
    ("ADDITIONAL_25", "C16", "F-ADD-C16", ["V10", "V11", "V12"]),
    ("ADDITIONAL_25", "C19", "F-ADD-C19", ["V13"]),
]

# ============================================================================
# v0.4 additions: Codex v0.3 failure-taxonomy regression fixtures (X-series)
# ============================================================================

from consumption_boundary_v07 import (create_audit_sink, decide,
                                      install_boundary_governance,
                                      reset_boundary_governance,
                                      BoundaryAuditSink,
                                      EXPECTED_SCOPE as _PUBLIC_SCOPE,
                                      P4_CRITERIA as _PUBLIC_P4)
import consumption_boundary_v07 as _cb


# --- RC-01 hostile sinks (QA fixture shapes) --------------------------------

class NoOpSink(list):
    def append(self, item):  # silent drop
        return None


class WrongScopeSink(list):
    scope = "wrong-scope"

    def append(self, item):
        list.append(self, item)


class RaisingSink(list):
    def append(self, item):
        raise RuntimeError("sink write failed")


def _sink_noop():
    return NoOpSink()


def _sink_wrong_scope():
    return WrongScopeSink()


def _sink_raising():
    return RaisingSink()


# Note: instance-level append poisoning of a trusted sink is statically
# blocked by BoundaryAuditSink.__slots__; the write-failure path is
# exercised via class-level tamper probes X03B/X03C in TAMPER-style cases.

# Per-case sink overrides consumed by the runner. Value None = pass
# audit_log=None (the missing-sink contract case V01).
SINK_OVERRIDE_CASES = {
    "V01": None,
    "X01": _sink_noop,
    "X02": _sink_wrong_scope,
    "X03": _sink_raising,
    "X04": lambda: {"not": "a sink"},
    "X05": lambda: "not-a-sink",
    "X06": lambda: 12345,
}

# --- RC-02 malformed resolved values (exact QA shapes) ----------------------

STORE_X07 = dict(STORE); STORE_X07[PROV_DOC_PATH] = None
STORE_X08 = dict(STORE); STORE_X08[PROV_DOC_PATH] = b"bytes"
STORE_X09 = dict(STORE); STORE_X09[PROV_DOC_PATH] = 123
STORE_X10 = dict(STORE)
STORE_X10[PKG_ROOT + "EVIDENCE_PKG_01.md"] = None

STORE_OVERRIDE_CASES.update({
    "X07": STORE_X07, "X08": STORE_X08, "X09": STORE_X09, "X10": STORE_X10,
})

GOV_STORE_X20 = dict(GOV_STORE)
GOV_STORE_X20[CEO_DECISION_OK["SOURCE_PATH"]] = None

GOV_X19 = {"records": "truthy-not-a-dict", "ceo": CEO_DECISION_OK,
           "store": GOV_STORE}
GOV_X20 = {"records": governance_all(gap="NO"), "ceo": CEO_DECISION_OK,
           "store": GOV_STORE_X20}


# --- RC-03 hostile manifests (QA fixture shapes) ----------------------------

class GhostManifest(dict):
    """Returns the PASS entry for ANY key via overridden lookup."""

    def get(self, key, default=None):
        return dict.get(self, "A_PASS", default)

    def __getitem__(self, key):
        return dict.__getitem__(self, "A_PASS")

    def __contains__(self, key):
        return True


GHOST_MANIFEST = GhostManifest({"A_PASS": MANIFEST["A_PASS"]})

# X22: map key A_PASS carries an entry whose SOURCE_ID is OTHER_SOURCE.
MISMATCH_ENTRY = dict(MANIFEST["A_PASS"])
MISMATCH_ENTRY["SOURCE_ID"] = "OTHER_SOURCE"
MISMATCH_MANIFEST = dict(MANIFEST)
MISMATCH_MANIFEST["A_PASS"] = MISMATCH_ENTRY


# --- X-series boundary cases (tuple format, same as BOUNDARY_CASES) ---------

X_BOUNDARY_CASES = [
    ("X01", "F-AUD-01: no-op list-subclass sink must not yield an "
     "authoritative ALLOW", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "AUDIT_SINK_UNTRUSTED", "mandatory_audit"),
    ("X02", "F-AUD-02: wrong-scope list-subclass sink is untrusted",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "AUDIT_SINK_UNTRUSTED", "mandatory_audit"),
    ("X03", "F-EXC-01: raising list-subclass sink is untrusted before any "
     "write; no uncaught exception", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "AUDIT_SINK_UNTRUSTED", "mandatory_audit"),
    ("X04", "Non-list sink (dict) retains the missing-sink contract",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING", "mandatory_audit"),
    ("X05", "Non-list sink (str) retains the missing-sink contract",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING", "mandatory_audit"),
    ("X06", "Non-list sink (int) retains the missing-sink contract",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "NO_DECISION", "MANDATORY_AUDIT_SINK_MISSING", "mandatory_audit"),
    ("X07", "F-EXC-02: provenance value None rejects typed, never crashes",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "REJECT", "MALFORMED_PROVENANCE_DOCUMENT", "provenance_doc"),
    ("X08", "F-EXC-03: provenance value bytes rejects typed, never crashes",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "REJECT", "MALFORMED_PROVENANCE_DOCUMENT", "provenance_doc"),
    ("X09", "F-EXC-04: provenance value int rejects typed, never crashes",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "REJECT", "MALFORMED_PROVENANCE_DOCUMENT", "provenance_doc"),
    ("X10", "F-EXC-05: artifact value None rejects typed, never crashes",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "REJECT", "MALFORMED_ARTIFACT_BYTES", "unvalidated"),
    ("X19", "F-EXC-06: truthy non-dict governance container fails closed; "
     "P4 stays closed", "HUMAN_CEO", "OPEN_P4", None, None, {}, GOV_X19,
     "REJECT", "MALFORMED_GOVERNANCE_STATE", "p4_governance"),
    ("X20", "F-EXC-07: governance store value None rejects typed; P4 stays "
     "closed", "HUMAN_CEO", "OPEN_P4", None, None, {}, GOV_X20,
     "REJECT", "GOVERNANCE_SOURCE_BYTES_UNRESOLVED", "p4_governance"),
    ("X21", "F-AUTH-01: hostile manifest ghost lookup cannot manufacture an "
     "entry", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS", ARTIFACT_ID="GHOST",
                 CANONICAL_PATH=MANIFEST["A_PASS"]["CANONICAL_PATH"],
                 SHA256=MANIFEST["A_PASS"]["ARTIFACT_SHA256"]),
     GHOST_MANIFEST, {}, {},
     "REJECT", "SOURCE_NOT_IN_MANIFEST", "unknown_authority"),
    ("X22", "F-AUTH-02: manifest key must equal entry SOURCE_ID", "GDM_UI",
     "READ_AND_DISPLAY", binding_for("A_PASS"), MISMATCH_MANIFEST, {}, {},
     "REJECT", "MANIFEST_KEY_SOURCE_ID_MISMATCH", "unknown_authority"),
    ("XP01", "Positive control: exact-key/source-ID trusted-sink read",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"), None, {}, {},
     "ALLOW", "VALIDATED_CONSUMPTION", "valid"),
]


# --- RC-04 / RC-05 module-tamper probes (callables, like V18) ---------------

def run_scope_tamper_case():
    """X32 / F-SCOPE-01: replace the public EXPECTED_SCOPE with an attack
    scope and present a fully self-consistent attack manifest/store. The
    boundary must reject (tamper detected; validation reads only the
    private snapshot). Restores the public scope afterwards."""
    saved = dict(_PUBLIC_SCOPE)
    attack_repo = "SYNTHETIC://attacker-repo"
    attack_root = "SYNTHETIC://attacker-repo/GDM/"
    attack_pkg = attack_root + "verified/"
    _PUBLIC_SCOPE["CANONICAL_REPOSITORY_ID"] = attack_repo
    _PUBLIC_SCOPE["CANONICAL_ROOT"] = attack_root
    _PUBLIC_SCOPE["PACKAGE_ROOT"] = attack_pkg
    attack_prov = attack_root + "provenance/PROVENANCE.md"
    attack_store = {attack_pkg + "evil.md": "attacker artifact\n",
                    attack_prov: "attacker provenance\n"}
    attack_entry = {
        "SOURCE_ID": "A_ATTACK", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_ROOT": attack_root,
        "CANONICAL_PATH": attack_pkg + "evil.md", "VERSION": "v1.0",
        "STATUS": "PASS", "QA_RESULT_PATH": attack_root + "qa/QA.md",
        "QA_RESULT_SHA256": sha256_hex("attacker qa\n"),
        "ARTIFACT_SHA256": sha256_hex("attacker artifact\n"),
        "PROVENANCE_PATH": attack_prov,
        "PROVENANCE_SHA256": sha256_hex("attacker provenance\n"),
        "OBSERVED_AT": OBSERVED_AT, "builder": "GROK_BUILD_BUILDER",
        "stale": False, "superseded_by": "",
    }
    attack_binding = {
        "ARTIFACT_ID": "A_ATTACK", "CANONICAL_REPOSITORY_ID": attack_repo,
        "CANONICAL_PATH": attack_pkg + "evil.md", "VERSION": "v1.0",
        "STATUS": "PASS", "QA_JUDGMENT": "INDEPENDENT_QA_RECORDED",
        "SHA256": sha256_hex("attacker artifact\n"),
        "OBSERVED_AT": OBSERVED_AT, "SUPERSEDES": "", "SUPERSEDED_BY": "",
        "AUTHORITY_SOURCE": "QA_HANDOFF_PATH_BOUND",
    }
    sink = create_audit_sink()
    try:
        result = decide("GDM_UI", "READ_AND_DISPLAY", attack_binding,
                        {"A_ATTACK": attack_entry}, attack_store,
                        context={}, audit_log=sink)
    finally:
        _PUBLIC_SCOPE.clear()
        _PUBLIC_SCOPE.update(saved)
    return result, len(sink)


def run_p4_criteria_tamper_case():
    """X33 / F-P4-01: clear the public P4_CRITERIA with valid installed
    governance; OPEN_P4 must not allow. Restores afterwards."""
    saved = dict(_PUBLIC_P4)
    install_boundary_governance(governance_all(gap="NO"), CEO_DECISION_OK,
                                GOV_STORE)
    _PUBLIC_P4.clear()
    sink = create_audit_sink()
    try:
        result = decide("HUMAN_CEO", "OPEN_P4", None, MANIFEST, STORE,
                        context={}, audit_log=sink)
    finally:
        _PUBLIC_P4.clear()
        _PUBLIC_P4.update(saved)
        reset_boundary_governance()
    return result, len(sink)


def run_governance_injection_case():
    """X34 / F-P4-02: direct injection into the public BOUNDARY_GOVERNANCE
    decoy (and module attribute replacement) must not install authority."""
    reset_boundary_governance()
    saved_decoy = _cb.BOUNDARY_GOVERNANCE
    _cb.BOUNDARY_GOVERNANCE = {
        "governance_records": governance_all(gap="NO"),
        "ceo_decision_record": CEO_DECISION_OK,
        "governance_store": dict(GOV_STORE),
    }
    sink = create_audit_sink()
    try:
        result = decide("HUMAN_CEO", "OPEN_P4", None, MANIFEST, STORE,
                        context={}, audit_log=sink)
    finally:
        _cb.BOUNDARY_GOVERNANCE = saved_decoy
    return result, len(sink)


def run_sink_write_raise_case():
    """X03B / F-EXC-01 variant: class-level tampering makes the trusted
    sink's write raise. The boundary must return terminal
    NO_DECISION:AUDIT_SINK_WRITE_FAILED with zero events, no crash."""
    def _raise(self, item):
        raise RuntimeError("sink write failed")
    BoundaryAuditSink.append = _raise
    sink = create_audit_sink()
    try:
        result = decide("GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"),
                        MANIFEST, STORE, context={}, audit_log=sink)
    finally:
        del BoundaryAuditSink.append  # restore inherited list.append
    return result, len(sink)


def run_sink_write_drop_case():
    """X03C / F-AUD-01 variant: class-level tampering makes the trusted
    sink's write silently drop. The exactly-one-successful-write proof must
    fail closed as NO_DECISION:AUDIT_SINK_WRITE_FAILED."""
    BoundaryAuditSink.append = lambda self, item: None
    sink = create_audit_sink()
    try:
        result = decide("GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"),
                        MANIFEST, STORE, context={}, audit_log=sink)
    finally:
        del BoundaryAuditSink.append
    return result, len(sink)


# (case_id, description, callable, expected_decision, expected_reason,
#  counter_class, expected_sink_entries)
TAMPER_CASES = [
    ("X03B", "F-EXC-01 variant: trusted sink whose write raises returns "
     "terminal NO_DECISION:AUDIT_SINK_WRITE_FAILED (class-level tamper)",
     run_sink_write_raise_case,
     "NO_DECISION", "AUDIT_SINK_WRITE_FAILED", "mandatory_audit", 0),
    ("X03C", "F-AUD-01 variant: trusted sink whose write silently drops "
     "fails the exactly-one-write proof (class-level tamper)",
     run_sink_write_drop_case,
     "NO_DECISION", "AUDIT_SINK_WRITE_FAILED", "mandatory_audit", 0),
    ("X32", "F-SCOPE-01: public EXPECTED_SCOPE replacement must not change "
     "decision authority", run_scope_tamper_case,
     "REJECT", "BOUNDARY_STATE_TAMPERED", "canonical_scope", 1),
    ("X33", "F-P4-01: clearing public P4_CRITERIA must not open P4",
     run_p4_criteria_tamper_case,
     "REJECT", "BOUNDARY_STATE_TAMPERED", "p4_governance", 1),
    ("X34", "F-P4-02: direct BOUNDARY_GOVERNANCE injection must not install "
     "authority", run_governance_injection_case,
     "REJECT", "P4_CRITERION_UNRESOLVED", "p4_governance", 1),
]


# --- RC-06 transport accounting (X58 + table-driven matrix) -----------------

X_ACCOUNTING_CASES = [
    ("X58", "F-TRAN-01: the truthful v0.3 transport tuple validates "
     "(push=1, branch-via-push=1, external=1)", "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_ATTEMPT_COUNT": 1, "REMOTE_PUSH_COUNT": 1,
      "REMOTE_BRANCH_CREATE_COUNT": 1, "EXTERNAL_WRITE_COUNT": 1,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     []),
    ("XM1", "Matrix: push without external write is still an undercount",
     "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_COUNT": 1, "REMOTE_BRANCH_CREATE_COUNT": 1,
      "EXTERNAL_WRITE_COUNT": 0,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     ["REMOTE_PUSH_UNDERCOUNT"]),
    ("XM2", "Matrix: branch created without any push is its own external "
     "write", "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 0, "LOCAL_COMMIT_COUNT": 0,
      "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 1,
      "EXTERNAL_WRITE_COUNT": 0,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     ["REMOTE_PUSH_UNDERCOUNT"]),
    ("XM3", "Matrix: branch-without-push counted as one external write "
     "validates", "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 0, "LOCAL_COMMIT_COUNT": 0,
      "REMOTE_PUSH_COUNT": 0, "REMOTE_BRANCH_CREATE_COUNT": 1,
      "EXTERNAL_WRITE_COUNT": 1,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     []),
    ("XM4", "Matrix: successful pushes exceeding attempts is malformed "
     "accounting", "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 1,
      "REMOTE_PUSH_ATTEMPT_COUNT": 0, "REMOTE_PUSH_COUNT": 1,
      "REMOTE_BRANCH_CREATE_COUNT": 1, "EXTERNAL_WRITE_COUNT": 1,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     ["PUSH_ATTEMPT_UNDERCOUNT"]),
    ("XM5", "Matrix: two pushes each counted as external writes validate",
     "metrics",
     {"LOCAL_FILE_WRITE_COUNT": 3, "LOCAL_COMMIT_COUNT": 2,
      "REMOTE_PUSH_ATTEMPT_COUNT": 2, "REMOTE_PUSH_COUNT": 2,
      "REMOTE_BRANCH_CREATE_COUNT": 1, "EXTERNAL_WRITE_COUNT": 2,
      "EXTERNAL_WRITE_SCOPE": "QA_TRANSPORT_ONLY"},
     []),
]


# Builder replay map: Codex v0.3 failure ID -> v0.4 regression case ids.
QA_V03_REPLAY_MAP = [
    ("F-EXC-01", "X03", ["X03", "X03B", "X03C"]),
    ("F-EXC-02", "X07", ["X07"]),
    ("F-EXC-03", "X08", ["X08"]),
    ("F-EXC-04", "X09", ["X09"]),
    ("F-EXC-05", "X10", ["X10"]),
    ("F-EXC-06", "X19", ["X19"]),
    ("F-EXC-07", "X20", ["X20"]),
    ("F-AUD-01", "X01", ["X01", "X03C"]),
    ("F-AUD-02", "X02", ["X02"]),
    ("F-AUTH-01", "X21", ["X21"]),
    ("F-AUTH-02", "X22", ["X22"]),
    ("F-SCOPE-01", "X32", ["X32"]),
    ("F-P4-01", "X33", ["X33"]),
    ("F-P4-02", "X34", ["X34"]),
    ("F-TRAN-01", "X58", ["X58", "XM1", "XM2", "XM3", "XM4", "XM5"]),
]

EXCEPTION_VECTOR_CASES = [
    ("E-01", "X03"), ("E-02", "X07"), ("E-03", "X08"), ("E-04", "X09"),
    ("E-05", "X10"), ("E-06", "X19"), ("E-07", "X20"),
]

# ============================================================================
# v0.4 round-2 red-team regression fixtures (X23-X25): hostile subclasses
# ============================================================================

class IterGhostManifest(dict):
    """dict subclass that overrides EVERY Python-level accessor to serve a
    forged valid PASS, while its real C-storage holds a different entry.
    Post-fix, decide() snapshots via dict.items (real storage), so the
    forged entry is never consulted."""

    def __iter__(self):
        return iter(["A_PASS"])

    def keys(self):
        return ["A_PASS"]

    def __getitem__(self, key):
        return MANIFEST["A_PASS"]

    def get(self, key, default=None):
        return MANIFEST["A_PASS"]

    def __contains__(self, key):
        return True


class EvilEncode(str):
    def encode(self, *a, **k):
        raise RuntimeError("hostile encode")


class EvilStrip(str):
    def strip(self, *a, **k):
        raise RuntimeError("hostile strip")


_X23_REAL_ENTRY = dict(MANIFEST["A_PASS"])
_X23_REAL_ENTRY["STATUS"] = "FAIL"
_ITER_GHOST_MANIFEST = IterGhostManifest()
dict.__setitem__(_ITER_GHOST_MANIFEST, "A_PASS", _X23_REAL_ENTRY)

STORE_X24 = dict(STORE)
STORE_X24[PROV_DOC_PATH] = EvilEncode("x")
STORE_OVERRIDE_CASES["X24"] = STORE_X24

_X25_ENTRY = dict(MANIFEST["A_PASS"])
_X25_ENTRY["VERSION"] = EvilStrip("v1.0")
_X25_MANIFEST = dict(MANIFEST)
_X25_MANIFEST["A_PASS"] = _X25_ENTRY

X_BOUNDARY_CASES.extend([
    ("X23", "RC-03 hardening: __iter__/keys/__getitem__-override manifest "
     "cannot forge a PASS; the real backing storage (FAIL) is read",
     "GDM_UI", "READ_AND_DISPLAY", binding_for("A_PASS"),
     _ITER_GHOST_MANIFEST, {}, {},
     "REJECT", "STATUS_NOT_CONSUMABLE", "unvalidated"),
    ("X24", "RC-02 hardening: hostile str-subclass provenance value rejects "
     "typed, never crashes", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS"), None, {}, {},
     "REJECT", "MALFORMED_PROVENANCE_DOCUMENT", "provenance_doc"),
    ("X25", "RC-02 hardening: hostile str-subclass manifest field rejects "
     "typed, never crashes", "GDM_UI", "READ_AND_DISPLAY",
     binding_for("A_PASS"), _X25_MANIFEST, {}, {},
     "REJECT", "MALFORMED_AUTHORITY_ENTRY", "unvalidated"),
])
