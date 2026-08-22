"""Structured disposition ledger with enforced referential integrity.

Closes the Task-7 defects and RC-06 (EVIDENCE_ACCOUNTING_AND_REFERENTIAL_
INTEGRITY).

The v0.10.1 ledger was Markdown prose, and prose cannot carry a relation.
Its first thirty rows each ended with a `ROOT_CAUSE`,
`REMEDIATION_OR_REFUTATION`, and `REGRESSION_EVIDENCE` describing a DIFFERENT
finding -- F01's tail is F07's story, F02's tail is F08's -- and nothing in
the document could notice, because there was no relation to check. The
header's `SURVIVING_FINDINGS_FINAL 0 / UNRESOLVED_FINDINGS_FINAL 0 /
BLOCKING_FINDINGS_FINAL 0` were typed in by hand, and a typed-in zero is a
claim, not a measurement.

v0.11 stores rows as records with separate ID fields and derives every total.
Specifically:

  * STATUS IS NOT AN INPUT. A row that supplies one is a schema error. Status
    is computed from whether the row's required regression cases exist and
    passed.
  * Totals are computed from derived statuses. There is no header field for a
    reader to trust instead.
  * `DUPLICATE_OF` requires a matching claim digest and a symmetric partner.
    The v0.10.1 declarations F01/F29, F05/F28 and F19/F22 fail that test on
    claim digest, so v0.11 carries them as REJECTED declarations with the
    reason recorded, rather than as relations.
  * Root-cause references are checked for cycles. The taxonomy documents one
    circular component of twenty-one rows; a cycle here is a hard error.
  * A cross-wired tail is not silently repaired. Rows whose v0.10.1
    disposition tail described another finding carry it quarantined in
    `V10_1_OBSERVED_DISPOSITION_TAIL` with MAPPING_STATUS
    CROSSWIRED_REJECTED, and their root-cause/remediation/regression fields
    are empty -- which derives to UNRESOLVED. Inventing a corrected mapping
    would be fabricating an adjudication no Codex input contains.
"""

import hashlib
import json

STATUS_RESOLVED = "RESOLVED"
STATUS_UNRESOLVED = "UNRESOLVED"
STATUS_SURVIVING = "SURVIVING"

CLASSIFICATIONS = ("TARGET_DEFECT", "QA_HARNESS_DEFECT", "DOCUMENTATION_DEFECT",
                   "INFORMATIONAL_NONBLOCKING", "ARCHITECTURE_DEFECT",
                   "EVIDENCE_ACCOUNTING_DEFECT", "CARRIED_FORWARD")

DOMAINS = ("SEALED_STATE", "AUTHORITY_BOUNDARY", "CANONICAL_REF",
           "INPUT_TOTALITY", "TRANSACTIONAL_DURABILITY", "INTEGRITY_GUARD",
           "EVIDENCE_ACCOUNTING", "TRANSPORT_PROVENANCE", "GOVERNANCE",
           "DOCUMENTATION")

MAPPING_STATUSES = ("V0_11_BOUND", "CROSSWIRED_REJECTED",
                    "CARRIED_FORWARD_UNVERIFIED")

DUPLICATE_ID = "LEDGER_DUPLICATE_FINDING_ID"
DANGLING_EVIDENCE = "LEDGER_DANGLING_EVIDENCE_ID"
DANGLING_ROOT_CAUSE = "LEDGER_DANGLING_ROOT_CAUSE_ID"
DANGLING_REMEDIATION = "LEDGER_DANGLING_REMEDIATION_ID"
DANGLING_REGRESSION = "LEDGER_DANGLING_REGRESSION_ID"
CLAIM_DIGEST_MISMATCH = "LEDGER_CLAIM_DIGEST_MISMATCH"
DUPLICATE_NOT_SYMMETRIC = "LEDGER_DUPLICATE_NOT_SYMMETRIC"
DUPLICATE_CLAIM_DIGEST_MISMATCH = "LEDGER_DUPLICATE_CLAIM_DIGEST_MISMATCH"
ROOT_CAUSE_CYCLE = "LEDGER_ROOT_CAUSE_CYCLE"
STATUS_SUPPLIED = "LEDGER_STATUS_MANUALLY_SUPPLIED"
TOTAL_SUPPLIED = "LEDGER_TOTAL_MANUALLY_SUPPLIED"
CLASSIFICATION_INVALID = "LEDGER_CLASSIFICATION_INVALID"
DOMAIN_INVALID = "LEDGER_DOMAIN_INVALID"
MAPPING_STATUS_INVALID = "LEDGER_MAPPING_STATUS_INVALID"
RESOLVED_WITHOUT_REGRESSION = "LEDGER_RESOLVED_WITHOUT_REGRESSION"
SCHEMA_INVALID = "LEDGER_SCHEMA_INVALID"

REQUIRED_ROW_FIELDS = ("FINDING_ID", "ORIGINAL_CLAIM", "CLAIM_DIGEST",
                       "DIRECT_EVIDENCE", "ROOT_CAUSE_ID", "PRIMARY_DOMAIN",
                       "SECONDARY_DOMAINS", "REMEDIATION_IDS",
                       "REGRESSION_CASE_IDS", "FINAL_CLASSIFICATION",
                       "MAPPING_STATUS")

FORBIDDEN_ROW_FIELDS = ("STATUS", "SURVIVING", "UNRESOLVED", "BLOCKING")

FORBIDDEN_HEADER_FIELDS = ("SURVIVING_FINDINGS_FINAL",
                           "UNRESOLVED_FINDINGS_FINAL",
                           "BLOCKING_FINDINGS_FINAL")


def claim_digest(text):
    return hashlib.sha256(
        b"GDM-V011-CLAIM|" + text.encode("utf-8")).hexdigest()


def _cycle_in(graph):
    """Return one cycle in a functional node->node mapping, or None.

    The taxonomy records a twenty-one node circular component in the v0.10.1
    inferred root-cause references. A valid ledger must reject that, so this
    runs on every validation rather than on request."""
    settled = set()
    for start in sorted(graph):
        if start in settled:
            continue
        path = []
        seen = {}
        node = start
        while node is not None and node not in settled:
            if node in seen:
                return path[seen[node]:] + [node]
            seen[node] = len(path)
            path.append(node)
            node = graph.get(node)
        settled.update(path)
    return None


def validate(ledger, regression_results=None):
    """Validate a ledger document. Returns a report dict.

    `regression_results` maps regression case ID -> bool. A row is RESOLVED
    only when it names at least one regression case and every named case
    passed; anything else derives to UNRESOLVED."""
    findings = []
    report = {
        "ROW_COUNT": 0,
        "REFERENTIAL_ERRORS": [],
        "DISPOSITION_LEDGER_REFERENTIAL_ERROR": 0,
        "DERIVED_STATUSES": {},
        "SURVIVING_FINDINGS_FINAL": 0,
        "UNRESOLVED_FINDINGS_FINAL": 0,
        "BLOCKING_FINDINGS_FINAL": 0,
        "RESOLVED_FINDINGS_FINAL": 0,
        "REJECTED_DUPLICATE_DECLARATIONS": [],
        "VERDICT": False,
    }
    if type(ledger) is not dict:
        report["REFERENTIAL_ERRORS"] = [SCHEMA_INVALID]
        report["DISPOSITION_LEDGER_REFERENTIAL_ERROR"] = 1
        return report

    for field in FORBIDDEN_HEADER_FIELDS:
        if field in ledger:
            findings.append(TOTAL_SUPPLIED + ":" + field)

    rows = ledger.get("ROWS")
    evidence = ledger.get("EVIDENCE") or []
    root_causes = ledger.get("ROOT_CAUSES") or []
    remediations = ledger.get("REMEDIATIONS") or []
    regressions = ledger.get("REGRESSION_CASES") or []
    if type(rows) is not list:
        report["REFERENTIAL_ERRORS"] = [SCHEMA_INVALID + ":ROWS"]
        report["DISPOSITION_LEDGER_REFERENTIAL_ERROR"] = 1
        return report

    evidence_ids = set(item["EVIDENCE_ID"] for item in evidence
                       if type(item) is dict and "EVIDENCE_ID" in item)
    root_cause_ids = set(item["ROOT_CAUSE_ID"] for item in root_causes
                         if type(item) is dict and "ROOT_CAUSE_ID" in item)
    remediation_ids = set(item["REMEDIATION_ID"] for item in remediations
                          if type(item) is dict and "REMEDIATION_ID" in item)
    regression_ids = set(item["REGRESSION_CASE_ID"] for item in regressions
                         if type(item) is dict and "REGRESSION_CASE_ID" in item)

    seen_ids = {}
    duplicate_declarations = {}
    for row in rows:
        if type(row) is not dict:
            findings.append(SCHEMA_INVALID + ":ROW_TYPE")
            continue
        finding_id = row.get("FINDING_ID")
        for field in REQUIRED_ROW_FIELDS:
            if field not in row:
                findings.append(SCHEMA_INVALID + ":" + str(finding_id)
                                + ":" + field)
        for field in FORBIDDEN_ROW_FIELDS:
            if field in row:
                findings.append(STATUS_SUPPLIED + ":" + str(finding_id)
                                + ":" + field)
        if finding_id in seen_ids:
            findings.append(DUPLICATE_ID + ":" + str(finding_id))
        seen_ids[finding_id] = row
        if row.get("CLAIM_DIGEST") != claim_digest(str(row.get("ORIGINAL_CLAIM"))):
            findings.append(CLAIM_DIGEST_MISMATCH + ":" + str(finding_id))
        if row.get("FINAL_CLASSIFICATION") not in CLASSIFICATIONS:
            findings.append(CLASSIFICATION_INVALID + ":" + str(finding_id))
        if row.get("PRIMARY_DOMAIN") not in DOMAINS:
            findings.append(DOMAIN_INVALID + ":" + str(finding_id))
        for domain in row.get("SECONDARY_DOMAINS") or []:
            if domain not in DOMAINS:
                findings.append(DOMAIN_INVALID + ":" + str(finding_id)
                                + ":" + str(domain))
        if row.get("MAPPING_STATUS") not in MAPPING_STATUSES:
            findings.append(MAPPING_STATUS_INVALID + ":" + str(finding_id))
        for item in row.get("DIRECT_EVIDENCE") or []:
            if item not in evidence_ids:
                findings.append(DANGLING_EVIDENCE + ":" + str(finding_id)
                                + ":" + str(item))
        if row.get("ROOT_CAUSE_ID") is not None \
                and row["ROOT_CAUSE_ID"] not in root_cause_ids:
            findings.append(DANGLING_ROOT_CAUSE + ":" + str(finding_id))
        for item in row.get("REMEDIATION_IDS") or []:
            if item not in remediation_ids:
                findings.append(DANGLING_REMEDIATION + ":" + str(finding_id)
                                + ":" + str(item))
        for item in row.get("REGRESSION_CASE_IDS") or []:
            if item not in regression_ids:
                findings.append(DANGLING_REGRESSION + ":" + str(finding_id)
                                + ":" + str(item))
        if row.get("DUPLICATE_OF") is not None:
            duplicate_declarations[finding_id] = row["DUPLICATE_OF"]

    # DUPLICATE_OF must be symmetric AND agree on claim digest.
    for source, target in sorted(duplicate_declarations.items()):
        partner = seen_ids.get(target)
        if partner is None or duplicate_declarations.get(target) != source:
            report["REJECTED_DUPLICATE_DECLARATIONS"].append(
                {"PAIR": [source, target], "REASON": DUPLICATE_NOT_SYMMETRIC})
            findings.append(DUPLICATE_NOT_SYMMETRIC + ":" + str(source)
                            + "/" + str(target))
            continue
        if partner.get("CLAIM_DIGEST") != seen_ids[source].get("CLAIM_DIGEST"):
            report["REJECTED_DUPLICATE_DECLARATIONS"].append(
                {"PAIR": [source, target],
                 "REASON": DUPLICATE_CLAIM_DIGEST_MISMATCH})
            findings.append(DUPLICATE_CLAIM_DIGEST_MISMATCH + ":" + str(source)
                            + "/" + str(target))

    # Root-cause graph must be acyclic.
    graph = {}
    for item in root_causes:
        if type(item) is dict and item.get("PARENT_ROOT_CAUSE_ID"):
            graph[item["ROOT_CAUSE_ID"]] = item["PARENT_ROOT_CAUSE_ID"]
    cycle = _cycle_in(graph)
    if cycle:
        findings.append(ROOT_CAUSE_CYCLE + ":" + "->".join(cycle))

    # Derived status. Never read from the row.
    results = regression_results or {}
    for finding_id, row in sorted(seen_ids.items(), key=lambda kv: str(kv[0])):
        case_ids = row.get("REGRESSION_CASE_IDS") or []
        remediation = row.get("REMEDIATION_IDS") or []
        if case_ids and remediation and all(results.get(case) is True
                                            for case in case_ids):
            status = STATUS_RESOLVED
        elif row.get("FINAL_CLASSIFICATION") == "INFORMATIONAL_NONBLOCKING" \
                and not case_ids:
            status = STATUS_UNRESOLVED
        else:
            status = STATUS_UNRESOLVED
        if status == STATUS_RESOLVED and not case_ids:
            findings.append(RESOLVED_WITHOUT_REGRESSION + ":" + str(finding_id))
        report["DERIVED_STATUSES"][str(finding_id)] = status

    statuses = report["DERIVED_STATUSES"]
    report["ROW_COUNT"] = len(rows)
    report["RESOLVED_FINDINGS_FINAL"] = len(
        [s for s in statuses.values() if s == STATUS_RESOLVED])
    report["UNRESOLVED_FINDINGS_FINAL"] = len(
        [s for s in statuses.values() if s != STATUS_RESOLVED])
    report["SURVIVING_FINDINGS_FINAL"] = report["UNRESOLVED_FINDINGS_FINAL"]
    report["BLOCKING_FINDINGS_FINAL"] = len([
        row for row in rows if type(row) is dict
        and row.get("BLOCKING_CLAIM") is True
        and statuses.get(str(row.get("FINDING_ID"))) != STATUS_RESOLVED])
    report["REFERENTIAL_ERRORS"] = sorted(set(findings))
    report["DISPOSITION_LEDGER_REFERENTIAL_ERROR"] = len(
        report["REFERENTIAL_ERRORS"])
    report["VERDICT"] = not report["REFERENTIAL_ERRORS"]
    return report


def load(path):
    with open(path, "rb") as stream:
        return json.loads(stream.read().decode("utf-8"))
