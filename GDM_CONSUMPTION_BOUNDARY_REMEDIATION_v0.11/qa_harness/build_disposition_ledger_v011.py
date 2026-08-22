"""Build the v0.11 structured disposition ledger.

    python3 qa_harness/build_disposition_ledger_v011.py <v0.10.1 ledger path>

Two populations go into the output:

CARRIED-FORWARD ROWS (37)
    Extracted mechanically from the v0.10.1 Markdown ledger. Claim text and
    direct-evidence text are copied verbatim; nothing is paraphrased. For
    F01-F30 the disposition tail is preserved under
    `V10_1_OBSERVED_DISPOSITION_TAIL` and marked CROSSWIRED_REJECTED, with
    the family it actually describes recorded from the taxonomy's own map.
    Their root-cause, remediation, and regression fields are EMPTY.

    That emptiness is deliberate. The Codex inputs establish that those
    mappings are wrong; they do not establish what the right ones are.
    Writing a corrected mapping here would be inventing an adjudication no
    input contains, which is exactly the failure mode the taxonomy is about.
    An empty mapping derives to UNRESOLVED, which is the true state.

V0.11 ROWS (12)
    The seven QA failures, the open baseline blocker, and the four
    evidence-accounting defects. Each is bound to a root cause, one or more
    remediations, and executable regression case IDs enumerated from the
    suites themselves -- so a renamed or deleted case becomes a dangling
    reference rather than a stale claim.

The lens->domain projection for carried-forward rows is a MODELLING choice
(the v0.10.1 rows carry an audit lens, not a domain) and is recorded as such.
It is not a re-adjudication of any finding.
"""

import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
for _path in (os.path.join(PACKAGE_ROOT, "impl"),
              os.path.join(PACKAGE_ROOT, "tests"),
              os.path.join(PACKAGE_ROOT, "shared")):
    sys.path.insert(0, _path)

import disposition_ledger_v011 as DL  # noqa: E402

OUTPUT = os.path.join(PACKAGE_ROOT, "ledgers",
                      "GDM_V0_11_DISPOSITION_LEDGER.json")

# From the taxonomy's own cross-wire table (Task 7). Read from the Codex
# input, not inferred here.
CROSSWIRE_MAP = {
    "F01": "F07 handoff working-directory instructions",
    "F02": "F08 shasum checker availability",
    "F03": "F09 absolute Codex paths/source-copy evidence",
    "F04": "F10 runtime-scratch ignore list",
    "F05": "F11 inventory/file counts",
    "F06": "F29 added-file immutability gap",
    "F07": "F30 preserved-suite dependence on v0.9",
    "F08": "F12 canonical-ref consumption",
    "F09": "F13 staged size/UTF-8 test coverage",
    "F10": "F14 post-commit comparison",
    "F11": "F15 weak witness test assertions",
    "F12": "F16 epoch finding-code/determinism test",
    "F13": "F17 skipped private snapshot probe",
    "F14": "F18 dead snapshot assertion",
    "F15": "F19 mutation-during-verification no-op",
    "F16": "F01 directly constructible capability/attestation",
    "F17": "F02 module policy rebinding",
    "F18": "F03 lifecycle acceptance-field omission",
    "F19": "F04 duplicate mutation body",
    "F20": "F05 witness-generation binding claim",
    "F21": "F06 dead authority parameter/type boundary",
    "F22": "F20/F04 duplicate-mutation accounting family",
    "F23": "F21 stolen snapshot-token family",
    "F24": "F22 invalid-input totality",
    "F25": "F23 unsupported contract absence assertions",
    "F26": "F24 missing V04 band label",
    "F27": "F25 unreproducible equivalent-mutant measurement",
    "F28": "F05/F11 inventory/schema-count family",
    "F29": "F01 direct capability family",
    "F30": "F28 snapshot-schema scope claim",
}

# Declared in the v0.10.1 ledger header; the taxonomy shows all three pair
# headings describe different claims, so v0.11 carries them as INPUT to be
# rejected by the validator rather than as relations.
DECLARED_DUPLICATE_PAIRS = [["F01", "F29"], ["F05", "F28"], ["F19", "F22"]]

# The v0.10.1 rows carry an audit LENS. The v0.11 schema carries a DOMAIN.
# This projection is a modelling decision, recorded so a reader can undo it.
LENS_TO_DOMAIN = {
    "GOVERNANCE": "GOVERNANCE",
    "DOCUMENTATION": "DOCUMENTATION",
    "CONFORMANCE": "EVIDENCE_ACCOUNTING",
    "HYGIENE": "EVIDENCE_ACCOUNTING",
    "IMMUTABILITY": "INTEGRITY_GUARD",
}

ROOT_CAUSES = [
    {"ROOT_CAUSE_ID": "RC-01",
     "TITLE": "IN_PROCESS_TRUST_ROOT_SUBSTITUTION",
     "DESCRIPTION": "sealed interface, factory, method, closure, and code "
                    "replacement remain possible in one process",
     "PARENT_ROOT_CAUSE_ID": None},
    {"ROOT_CAUSE_ID": "RC-02",
     "TITLE": "CANONICAL_SCOPE_DECISION_REPLACEMENT",
     "DESCRIPTION": "canonical-ref derivation is still a caller-replaceable "
                    "decision path",
     "PARENT_ROOT_CAUSE_ID": None},
    {"ROOT_CAUSE_ID": "RC-03",
     "TITLE": "NON_TOTAL_HOSTILE_OBJECT_HANDLING",
     "DESCRIPTION": "mapping coercion can escape as an exception even when "
                    "surrounding boundary functions promise totality",
     "PARENT_ROOT_CAUSE_ID": None},
    {"ROOT_CAUSE_ID": "RC-04",
     "TITLE": "NON_ATOMIC_POST_DECISION_DURABILITY",
     "DESCRIPTION": "witness, disk, and memory have no irreversible-commit "
                    "state machine or restart reconciliation boundary",
     "PARENT_ROOT_CAUSE_ID": None},
    {"ROOT_CAUSE_ID": "RC-05",
     "TITLE": "INCOMPLETE_FILESYSTEM_INTEGRITY_MEASUREMENT",
     "DESCRIPTION": "ledger uniqueness and actual path-set checks are "
                    "incomplete and ignore runtime artifacts",
     "PARENT_ROOT_CAUSE_ID": None},
    {"ROOT_CAUSE_ID": "RC-06",
     "TITLE": "EVIDENCE_ACCOUNTING_AND_REFERENTIAL_INTEGRITY",
     "DESCRIPTION": "mutation equivalence, disposition mappings, and local "
                    "transport attempts are not independently and "
                    "structurally accounted for",
     "PARENT_ROOT_CAUSE_ID": None},
]

REMEDIATIONS = [
    ("R-V011-01", "EXTERNALIZED_TRUST_ROOT_PROCESS",
     "Authority, custody verdict, epoch lifecycle, decision issuance and "
     "spend, and witness heads move into a separate OS process that holds "
     "the only signing key.", "trust_root/trust_root_daemon_v011.py"),
    ("R-V011-02", "VERIFY_ONLY_CALLER_CAPABILITY",
     "The caller links a verify-only Ed25519 module and holds a public key. "
     "No module under impl/ imports the signing module.",
     "shared/ed25519_verify_v011.py"),
    ("R-V011-03", "TRUST_ROOT_DERIVED_CANONICAL_REF",
     "The canonical ref is derived inside the trust root and returned in the "
     "signed decision; the caller verifies the binding and cannot select it.",
     "trust_root/trust_root_daemon_v011.py"),
    ("R-V011-04", "TOTAL_EXACT_TYPE_INPUT_BOUNDARY",
     "Untrusted values are inspected by exact type and never converted; "
     "depth, node count, and string length are bounded.",
     "impl/parser_v011.py"),
    ("R-V011-05", "IRREVERSIBLE_COMMIT_STATE_MACHINE",
     "A durable journal enforces the S0..S8 walk and makes rollback after "
     "WITNESS_COMMITTED structurally unrepresentable.",
     "impl/txn_journal_v011.py"),
    ("R-V011-06", "RESTART_RECONCILIATION_AND_QUARANTINE",
     "Post-witness failures roll forward the exact authenticated candidate "
     "or write a durable quarantine record and stop consumption; memory is "
     "rebuilt from the verified terminal state.",
     "impl/evidence_writer_v011.py"),
    ("R-V011-07", "COMPLETE_FILESYSTEM_INTEGRITY_MEASUREMENT",
     "The checker walks the real filesystem with no Git or .gitignore input "
     "and rejects every unledgered file, including runtime scratch.",
     "impl/package_integrity_v011.py"),
    ("R-V011-08", "STRICT_LEDGER_PARSE_AND_SET_EQUALITY",
     "The ledger is parsed strictly before hashing; duplicate raw and "
     "normalized paths are rejected and the two path SETS must be equal.",
     "impl/package_integrity_v011.py"),
    ("R-V011-09", "STRUCTURED_DISPOSITION_LEDGER_WITH_DERIVED_TOTALS",
     "Rows are records with separate ID fields; status and totals are "
     "derived from validated rows and cannot be supplied.",
     "impl/disposition_ledger_v011.py"),
    ("R-V011-10", "MUTATION_ACCOUNTING_WITH_ENFORCED_EQUIVALENCE_RULES",
     "Stable IDs, unique body digests, no population overlap, and an "
     "equivalence claim that requires a reapplication record and a named "
     "protected property.", "impl/mutation_accounting_v011.py"),
    ("R-V011-11", "SEPARATED_TRANSPORT_FACT_CLASSES_WITH_UNKNOWN_PRESERVED",
     "Six transport fact classes are kept separate and UNKNOWN is never "
     "coerced to zero.", "impl/transport_ledger_v011.py"),
    ("R-V011-12", "FAIL_CLOSED_IPC_FRAMING",
     "Length-prefixed frames with bounded size, strict UTF-8, object-only "
     "JSON, and a read deadline; any malformed frame is a typed refusal.",
     "shared/ipc_frame_v011.py"),
]

# (row id, claim, root cause, remediations, regression case prefixes,
#  classification, primary domain, secondary domains, blocking)
V011_ROWS = [
    ("V011-QA-F01",
     "Replacing the consumer's sealed interface and supplying a signed policy "
     "that claims RATIFIED custody reached append=True, verify findings=[], "
     "and acceptable=true.",
     "RC-01", ["R-V011-01", "R-V011-02"],
     ["V011-A-01", "V011-A-02", "V011-A-03", "V011-A-04", "V011-A-05",
      "V011-A-06", "V011-A-07", "V011-A-08", "V011-A-09", "V011-A-17",
      "V011-A-18"],
     "ARCHITECTURE_DEFECT", "SEALED_STATE",
     ["AUTHORITY_BOUNDARY", "GOVERNANCE"], True),
    ("V011-QA-F02",
     "Replacing the PolicySnapshot class/factory returned a wrapper whose "
     "custody_blockers() returned [], reaching acceptable=True with "
     "findings=[].",
     "RC-01", ["R-V011-01", "R-V011-02"],
     ["V011-A-03", "V011-A-04", "V011-A-19"],
     "ARCHITECTURE_DEFECT", "AUTHORITY_BOUNDARY",
     ["SEALED_STATE", "GOVERNANCE"], True),
    ("V011-QA-F03",
     "Replacing PolicySnapshot.canonical_ref with a lambda returning an "
     "attacker-selected ref made append=True with findings=[].",
     "RC-02", ["R-V011-03", "R-V011-01"],
     ["V011-A-10", "V011-A-11", "V011-A-12"],
     "ARCHITECTURE_DEFECT", "CANONICAL_REF",
     ["AUTHORITY_BOUNDARY"], True),
    ("V011-QA-F04",
     "CORE.event_digest(HostileDict(...)) escaped RuntimeError from the "
     "hostile iterator/keys implementation instead of returning a typed "
     "non-accepting result.",
     "RC-03", ["R-V011-04"],
     ["V011-T-01", "V011-T-02", "V011-T-03", "V011-T-04", "V011-T-08",
      "V011-T-09"],
     "TARGET_DEFECT", "INPUT_TOTALITY", ["EVIDENCE_ACCOUNTING"], False),
    ("V011-QA-F05",
     "An exception after witness commit left the witness head committed, the "
     "active bundle absent, and memory old, and the failure path attempted "
     "rollback cleanup rather than quarantine.",
     "RC-04", ["R-V011-05", "R-V011-06"],
     ["V011-X-07", "V011-X-12", "V011-X-14", "V011-X-18", "V011-X-23",
      "V011-X-25"],
     "TARGET_DEFECT", "TRANSACTIONAL_DURABILITY",
     ["EVIDENCE_ACCOUNTING"], False),
    ("V011-QA-F06",
     "Appending an exact duplicate first ledger line produced 29/29 OK, "
     "0 FAILED, 0 ADDED and passed=True.",
     "RC-05", ["R-V011-08", "R-V011-07"],
     ["V011-I-02", "V011-I-03", "V011-I-04", "V011-I-11"],
     "TARGET_DEFECT", "INTEGRITY_GUARD", ["EVIDENCE_ACCOUNTING"], False),
    ("V011-QA-F07",
     "Creating __pycache__/x.pyc produced 28/28 OK, 0 FAILED, 0 ADDED and "
     "passed=True, because the walk removed runtime scratch before comparing "
     "path sets.",
     "RC-05", ["R-V011-07"],
     ["V011-I-05", "V011-I-06", "V011-I-07", "V011-I-12"],
     "TARGET_DEFECT", "INTEGRITY_GUARD", ["EVIDENCE_ACCOUNTING"], False),
    ("V011-BLOCKER-F17",
     "Open baseline blocker: the claim ACCEPTANCE_REACHABLE=NO is false under "
     "the complete in-process threat model, because pure Python code, closure "
     "cells, classes, functions, and module objects are all inside the "
     "authority process.",
     "RC-01", ["R-V011-01", "R-V011-02", "R-V011-03"],
     ["V011-A-02", "V011-A-03", "V011-A-04", "V011-A-05", "V011-A-06",
      "V011-A-07", "V011-A-08", "V011-A-09", "V011-A-17", "V011-A-18",
      "V011-A-19"],
     "ARCHITECTURE_DEFECT", "AUTHORITY_BOUNDARY",
     ["SEALED_STATE", "GOVERNANCE"], True),
    ("V011-EV-01",
     "MUTATION_EVIDENCE_FALSE_EQUIVALENCE = 2: EQ-SEAL-CONTENT-READ and "
     "EQ-SEAL-DIGEST-READ were excluded as equivalent although reapplication "
     "changed the protected behaviour.",
     "RC-06", ["R-V011-10"],
     ["V011-E-04", "V011-E-05", "V011-E-06"],
     "EVIDENCE_ACCOUNTING_DEFECT", "EVIDENCE_ACCOUNTING", [], False),
    ("V011-EV-02",
     "MUTATION_SCORE_ACCOUNTING_ERROR = 1: the prior 35/35 score excluded two "
     "non-equivalent mutants; the corrected v0.10.1 figure is 35/37 = 94.59%.",
     "RC-06", ["R-V011-10"],
     ["V011-E-05", "V011-E-07"],
     "EVIDENCE_ACCOUNTING_DEFECT", "EVIDENCE_ACCOUNTING", [], False),
    ("V011-EV-03",
     "DISPOSITION_LEDGER_ERRORS = 30 row records with cross-wired root-cause, "
     "remediation, and regression tails, three unsupported duplicate-pair "
     "declarations, one circular root-cause component, and manually entered "
     "zero totals.",
     "RC-06", ["R-V011-09"],
     ["V011-E-01", "V011-E-02", "V011-E-03"],
     "EVIDENCE_ACCOUNTING_DEFECT", "EVIDENCE_ACCOUNTING", ["GOVERNANCE"],
     False),
    ("V011-EV-04",
     "TRANSPORT_LOCAL_ATTEMPT_EVIDENCE = UNKNOWN was at risk of being read as "
     "zero; an authorization constraint is not telemetry.",
     "RC-06", ["R-V011-11"],
     ["V011-E-08", "V011-E-09", "V011-E-10"],
     "EVIDENCE_ACCOUNTING_DEFECT", "TRANSPORT_PROVENANCE", [], False),
]

_HEADING = re.compile(r"^## (F\d{2}) — (.*)$")
_FIELD = re.compile(r"^- \*\*([A-Z_ /]+):\*\* (.*)$")


def extract_v101_rows(source_path):
    """Parse the v0.10.1 Markdown ledger into structured records."""
    with open(source_path, "rb") as stream:
        text = stream.read().decode("utf-8")
    rows = []
    current = None
    for line in text.split("\n"):
        heading = _HEADING.match(line)
        if heading:
            if current:
                rows.append(current)
            current = {"FINDING_ID": heading.group(1),
                       "HEADING": heading.group(2), "FIELDS": {}}
            continue
        if current is None:
            continue
        field = _FIELD.match(line)
        if field:
            name = field.group(1).strip()
            value = field.group(2).strip()
            if value.startswith("`") and value.endswith("`"):
                value = value[1:-1]
            current["FIELDS"][name] = value
    if current:
        rows.append(current)
    return rows


def collect_regression_cases():
    """Enumerate executable case IDs from the suites themselves."""
    cases = []
    for module_name, suite in (("cases_authority_v011", "AUTHORITY"),
                               ("cases_totality_v011", "TOTALITY"),
                               ("cases_transaction_v011", "TRANSACTION"),
                               ("cases_integrity_v011", "INTEGRITY"),
                               ("cases_evidence_v011", "EVIDENCE")):
        module = __import__(module_name)
        for case_id, name, _function in module.CASES:
            cases.append({"REGRESSION_CASE_ID": case_id, "NAME": name,
                          "SUITE": suite, "MODULE": module_name})
    return cases


def build(source_path):
    evidence = []
    rows = []
    for record in extract_v101_rows(source_path):
        finding_id = record["FINDING_ID"]
        fields = record["FIELDS"]
        claim = fields.get("CLAIM") or record["HEADING"]
        evidence_id = "EV-V101-" + finding_id
        evidence.append({
            "EVIDENCE_ID": evidence_id,
            "PATH": os.path.basename(source_path),
            "LINE_OR_MEASUREMENT": "row " + finding_id,
            "OBSERVED_VALUE": fields.get("EVIDENCE_PATH / LINE_OR_MEASUREMENT",
                                         ""),
        })
        lens = fields.get("AUDIT_LENS", "GOVERNANCE")
        crosswired = finding_id in CROSSWIRE_MAP
        row = {
            "FINDING_ID": "V101-" + finding_id,
            "ORIGINAL_CLAIM": claim,
            "CLAIM_DIGEST": DL.claim_digest(claim),
            "DIRECT_EVIDENCE": [evidence_id],
            "ROOT_CAUSE_ID": None,
            "PRIMARY_DOMAIN": LENS_TO_DOMAIN.get(lens, "GOVERNANCE"),
            "SECONDARY_DOMAINS": [],
            "REMEDIATION_IDS": [],
            "REGRESSION_CASE_IDS": [],
            "FINAL_CLASSIFICATION": "CARRIED_FORWARD",
            "MAPPING_STATUS": "CROSSWIRED_REJECTED" if crosswired
                              else "CARRIED_FORWARD_UNVERIFIED",
            "DUPLICATE_OF": None,
            "BLOCKING_CLAIM": "[BLOCKER]" in record["HEADING"],
            "V10_1_AUDIT_LENS": lens,
            "V10_1_DECLARED_CLASSIFICATION": fields.get("CLASSIFICATION"),
            "V10_1_DECLARED_STATUS": fields.get("STATUS"),
            "V10_1_OBSERVED_DISPOSITION_TAIL": {
                "ROOT_CAUSE": fields.get("ROOT_CAUSE"),
                "REMEDIATION_OR_REFUTATION":
                    fields.get("REMEDIATION_OR_REFUTATION"),
                "REGRESSION_EVIDENCE": fields.get("REGRESSION_EVIDENCE"),
            },
            "TAIL_ACTUALLY_DESCRIBES": CROSSWIRE_MAP.get(finding_id),
            "NOTE": "Carried forward verbatim. The v0.10.1 disposition tail is "
                    "quarantined, not repaired: the Codex inputs establish "
                    "that it is wrong, not what the correct mapping is.",
        }
        rows.append(row)

    for (row_id, claim, root_cause, remediations, cases, classification,
         primary, secondary, blocking) in V011_ROWS:
        rows.append({
            "FINDING_ID": row_id,
            "ORIGINAL_CLAIM": claim,
            "CLAIM_DIGEST": DL.claim_digest(claim),
            "DIRECT_EVIDENCE": ["EV-V011-TAXONOMY"],
            "ROOT_CAUSE_ID": root_cause,
            "PRIMARY_DOMAIN": primary,
            "SECONDARY_DOMAINS": list(secondary),
            "REMEDIATION_IDS": list(remediations),
            "REGRESSION_CASE_IDS": list(cases),
            "FINAL_CLASSIFICATION": classification,
            "MAPPING_STATUS": "V0_11_BOUND",
            "DUPLICATE_OF": None,
            "BLOCKING_CLAIM": blocking,
        })

    evidence.append({
        "EVIDENCE_ID": "EV-V011-TAXONOMY",
        "PATH": "codex_inputs/GDM_CONSUMPTION_BOUNDARY_V0_10_1_FAILURE_TAXONOMY.md",
        "LINE_OR_MEASUREMENT": "Tasks 1-8 and root-cause clusters",
        "OBSERVED_VALUE": "Independent architecture review, SHA-verified copy.",
    })

    return {
        "SCHEMA": "GDM_V0_11_DISPOSITION_LEDGER/1",
        "SOURCE": {
            "V10_1_LEDGER": os.path.basename(source_path),
            "TAXONOMY": "GDM_CONSUMPTION_BOUNDARY_V0_10_1_FAILURE_TAXONOMY.md",
            "LENS_TO_DOMAIN_PROJECTION": LENS_TO_DOMAIN,
            "PROJECTION_NOTE": "The v0.10.1 rows carry an audit lens, not a "
                               "domain. This projection is a v0.11 modelling "
                               "decision and is not a re-adjudication.",
        },
        "EVIDENCE": evidence,
        "ROOT_CAUSES": ROOT_CAUSES,
        "REMEDIATIONS": [
            {"REMEDIATION_ID": rid, "TITLE": title, "DESCRIPTION": description,
             "ARTIFACT": artifact}
            for rid, title, description, artifact in REMEDIATIONS],
        "REGRESSION_CASES": collect_regression_cases(),
        "ROWS": rows,
        "DECLARED_DUPLICATE_PAIRS_FROM_V10_1": DECLARED_DUPLICATE_PAIRS,
        "DECLARED_DUPLICATE_PAIRS_NOTE":
            "Recorded as INPUT, not as relations. Their headings describe "
            "different claims, so their claim digests differ and the "
            "validator rejects them as DUPLICATE_OF.",
    }


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: build_disposition_ledger_v011.py "
                         "<v0.10.1 ledger path>\n")
        return 2
    ledger = build(argv[1])
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "wb") as stream:
        stream.write((json.dumps(ledger, indent=2, sort_keys=True,
                                 ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.write("ROWS=%d EVIDENCE=%d REGRESSION_CASES=%d -> %s\n"
                     % (len(ledger["ROWS"]), len(ledger["EVIDENCE"]),
                        len(ledger["REGRESSION_CASES"]), OUTPUT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
