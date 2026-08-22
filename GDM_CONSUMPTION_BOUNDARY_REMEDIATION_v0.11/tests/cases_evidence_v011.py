"""Evidence-accounting regressions for v0.11.

Closes RC-06 and the Task-6, Task-7 and Task-8 defects.

The pattern in every case is the same, and it is the point: the validator is
shown a CORRECT document and then a document with exactly one injected
defect, and it must accept the first and name the second. A validator that
only ever sees valid input proves nothing, which is how the v0.10.1 ledger
shipped with thirty cross-wired rows and a header of hand-typed zeroes.

The historical v0.10.1 mutation arithmetic (35 killed / 37 scored = 94.59%)
is carried as a transcribed record and checked for internal consistency. It is
evidence about v0.10.1 and is deliberately kept separate from v0.11's own
mutation population, which is measured by the probe.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import disposition_ledger_v011 as DL         # noqa: E402
import env_v011 as ENV                       # noqa: E402
import mutation_accounting_v011 as ACCOUNT   # noqa: E402
import transport_ledger_v011 as TRANSPORT    # noqa: E402

LEDGERS = os.path.join(ENV.PACKAGE_ROOT, "ledgers")
DISPOSITION_PATH = os.path.join(LEDGERS, "GDM_V0_11_DISPOSITION_LEDGER.json")
MUTATION_MANIFEST_PATH = os.path.join(LEDGERS,
                                      "GDM_V0_11_MUTATION_MANIFEST.json")
MUTATION_RESULTS_PATH = os.path.join(LEDGERS, "GDM_V0_11_MUTATION_RESULTS.json")
RECALCULATION_PATH = os.path.join(LEDGERS,
                                  "GDM_V10_1_MUTATION_RECALCULATION.json")
TRANSPORT_PATH = os.path.join(LEDGERS, "GDM_V0_11_TRANSPORT_LEDGER.json")


def _load(path):
    with open(path, "rb") as stream:
        return json.loads(stream.read().decode("utf-8"))


def _passing_results(ledger):
    """Treat every enumerated regression case as passing.

    The status derivation is what is under test here, not the suites; the
    suites are measured by the runner and fed in for the shipped report."""
    return {case["REGRESSION_CASE_ID"]: True
            for case in ledger["REGRESSION_CASES"]}


# -- disposition ledger ----------------------------------------------------

def case_disposition_ledger_has_zero_referential_errors():
    ledger = _load(DISPOSITION_PATH)
    report = DL.validate(ledger, _passing_results(ledger))
    detail = {"ROW_COUNT": report["ROW_COUNT"],
              "DISPOSITION_LEDGER_REFERENTIAL_ERROR":
                  report["DISPOSITION_LEDGER_REFERENTIAL_ERROR"],
              "ERRORS": report["REFERENTIAL_ERRORS"][:8],
              "RESOLVED": report["RESOLVED_FINDINGS_FINAL"],
              "UNRESOLVED": report["UNRESOLVED_FINDINGS_FINAL"],
              "BLOCKING": report["BLOCKING_FINDINGS_FINAL"]}
    return (report["DISPOSITION_LEDGER_REFERENTIAL_ERROR"] == 0
            and report["VERDICT"] and report["ROW_COUNT"] == 49), detail


def case_disposition_validator_catches_injected_defects():
    """Each v0.10.1 defect class, injected one at a time, must be named."""
    base = _load(DISPOSITION_PATH)
    problems = []

    def mutated(change):
        copy = json.loads(json.dumps(base))
        change(copy)
        return DL.validate(copy, _passing_results(copy))

    def expect(label, change, token):
        report = mutated(change)
        if report["VERDICT"] or not any(
                error.startswith(token)
                for error in report["REFERENTIAL_ERRORS"]):
            problems.append(label + ":" + str(report["REFERENTIAL_ERRORS"][:3]))

    def duplicate_id(copy):
        copy["ROWS"].append(json.loads(json.dumps(copy["ROWS"][0])))

    def dangling_remediation(copy):
        copy["ROWS"][-1]["REMEDIATION_IDS"] = ["R-DOES-NOT-EXIST"]

    def dangling_regression(copy):
        copy["ROWS"][-1]["REGRESSION_CASE_IDS"] = ["V011-Z-99"]

    def dangling_root_cause(copy):
        copy["ROWS"][-1]["ROOT_CAUSE_ID"] = "RC-99"

    def dangling_evidence(copy):
        copy["ROWS"][0]["DIRECT_EVIDENCE"] = ["EV-NOPE"]

    def claim_digest(copy):
        copy["ROWS"][0]["ORIGINAL_CLAIM"] = "rewritten claim"

    def supplied_status(copy):
        copy["ROWS"][0]["STATUS"] = "RESOLVED"

    def supplied_total(copy):
        copy["SURVIVING_FINDINGS_FINAL"] = 0

    def root_cause_cycle(copy):
        for record in copy["ROOT_CAUSES"]:
            if record["ROOT_CAUSE_ID"] == "RC-01":
                record["PARENT_ROOT_CAUSE_ID"] = "RC-02"
            if record["ROOT_CAUSE_ID"] == "RC-02":
                record["PARENT_ROOT_CAUSE_ID"] = "RC-01"

    def bad_classification(copy):
        copy["ROWS"][0]["FINAL_CLASSIFICATION"] = "TOTALLY_FINE"

    def bad_domain(copy):
        copy["ROWS"][0]["PRIMARY_DOMAIN"] = "VIBES"

    expect("DUPLICATE_ID", duplicate_id, DL.DUPLICATE_ID)
    expect("DANGLING_REMEDIATION", dangling_remediation, DL.DANGLING_REMEDIATION)
    expect("DANGLING_REGRESSION", dangling_regression, DL.DANGLING_REGRESSION)
    expect("DANGLING_ROOT_CAUSE", dangling_root_cause, DL.DANGLING_ROOT_CAUSE)
    expect("DANGLING_EVIDENCE", dangling_evidence, DL.DANGLING_EVIDENCE)
    expect("CLAIM_DIGEST", claim_digest, DL.CLAIM_DIGEST_MISMATCH)
    expect("SUPPLIED_STATUS", supplied_status, DL.STATUS_SUPPLIED)
    expect("SUPPLIED_TOTAL", supplied_total, DL.TOTAL_SUPPLIED)
    expect("ROOT_CAUSE_CYCLE", root_cause_cycle, DL.ROOT_CAUSE_CYCLE)
    expect("BAD_CLASSIFICATION", bad_classification, DL.CLASSIFICATION_INVALID)
    expect("BAD_DOMAIN", bad_domain, DL.DOMAIN_INVALID)
    return (not problems), {"PROBLEMS": problems}


def case_declared_duplicate_pairs_are_rejected():
    """F01/F29, F05/F28, F19/F22 are declarations, not relations."""
    base = _load(DISPOSITION_PATH)
    declared = base["DECLARED_DUPLICATE_PAIRS_FROM_V10_1"]
    copy = json.loads(json.dumps(base))
    index = {row["FINDING_ID"]: row for row in copy["ROWS"]}
    for left, right in declared:
        index["V101-" + left]["DUPLICATE_OF"] = "V101-" + right
        index["V101-" + right]["DUPLICATE_OF"] = "V101-" + left
    report = DL.validate(copy, _passing_results(copy))
    rejected = report["REJECTED_DUPLICATE_DECLARATIONS"]
    reasons = sorted(set(entry["REASON"] for entry in rejected))
    detail = {"DECLARED": declared, "REJECTED_COUNT": len(rejected),
              "REASONS": reasons}
    return (len(declared) == 3 and len(rejected) == 6
            and reasons == [DL.DUPLICATE_CLAIM_DIGEST_MISMATCH]), detail


def case_totals_are_derived_not_declared():
    """The header carries no totals, and derived totals contradict v0.10.1."""
    ledger = _load(DISPOSITION_PATH)
    header_totals = [name for name in DL.FORBIDDEN_HEADER_FIELDS
                     if name in ledger]
    row_statuses = [name for row in ledger["ROWS"]
                    for name in DL.FORBIDDEN_ROW_FIELDS if name in row]
    report = DL.validate(ledger, _passing_results(ledger))
    detail = {"HEADER_TOTALS_PRESENT": header_totals,
              "ROW_STATUS_FIELDS_PRESENT": row_statuses,
              "V10_1_DECLARED": {"SURVIVING": 0, "UNRESOLVED": 0,
                                 "BLOCKING": 0},
              "V0_11_DERIVED": {
                  "SURVIVING": report["SURVIVING_FINDINGS_FINAL"],
                  "UNRESOLVED": report["UNRESOLVED_FINDINGS_FINAL"],
                  "BLOCKING": report["BLOCKING_FINDINGS_FINAL"],
                  "RESOLVED": report["RESOLVED_FINDINGS_FINAL"]}}
    return (not header_totals and not row_statuses
            and report["UNRESOLVED_FINDINGS_FINAL"] == 37
            and report["RESOLVED_FINDINGS_FINAL"] == 12), detail


def case_crosswired_rows_are_quarantined_not_repaired():
    """All thirty cross-wired rows carry the tail unmapped, not rewritten."""
    ledger = _load(DISPOSITION_PATH)
    crosswired = [row for row in ledger["ROWS"]
                  if row.get("MAPPING_STATUS") == "CROSSWIRED_REJECTED"]
    problems = []
    for row in crosswired:
        if row["ROOT_CAUSE_ID"] is not None or row["REMEDIATION_IDS"] \
                or row["REGRESSION_CASE_IDS"]:
            problems.append(row["FINDING_ID"] + ":MAPPED")
        if not row.get("TAIL_ACTUALLY_DESCRIBES"):
            problems.append(row["FINDING_ID"] + ":NO_TAIL_SOURCE")
        if not row.get("V10_1_OBSERVED_DISPOSITION_TAIL"):
            problems.append(row["FINDING_ID"] + ":TAIL_DROPPED")
    detail = {"CROSSWIRED_ROWS": len(crosswired), "PROBLEMS": problems[:6]}
    return (len(crosswired) == 30 and not problems), detail


# -- mutation accounting ---------------------------------------------------

def case_mutation_manifest_is_well_formed():
    manifest = _load(MUTATION_MANIFEST_PATH)
    report = ACCOUNT.validate(manifest)
    detail = {"SCORED_COUNT": report["SCORED_COUNT"],
              "UNIQUE_ID_COUNT": report["UNIQUE_ID_COUNT"],
              "UNIQUE_BODY_COUNT": report["UNIQUE_BODY_COUNT"],
              "EXCLUDED_EQUIVALENT_COUNT": report["EXCLUDED_EQUIVALENT_COUNT"],
              "FINDINGS": [f for f in report["FINDINGS"]
                           if not f.startswith(ACCOUNT.SCORE_ACCOUNTING_ERROR)
                           and not f.startswith(ACCOUNT.MISSING_COUNT)][:6]}
    structural = [f for f in report["FINDINGS"]
                  if not f.startswith(ACCOUNT.SCORE_ACCOUNTING_ERROR)
                  and not f.startswith(ACCOUNT.MISSING_COUNT)]
    return (report["SCORED_COUNT"] == 37
            and report["UNIQUE_ID_COUNT"] == report["SCORED_COUNT"]
            + report["EXCLUDED_EQUIVALENT_COUNT"]
            and report["UNIQUE_BODY_COUNT"] == report["UNIQUE_ID_COUNT"]
            and not structural), detail


def case_mutation_accounting_rejects_bad_evidence():
    """Duplicate bodies, population overlap, and false equivalence."""
    base = _load(MUTATION_MANIFEST_PATH)
    problems = []

    def expect(label, change, token):
        copy = json.loads(json.dumps(base))
        change(copy)
        report = ACCOUNT.validate(copy)
        if not any(finding.startswith(token)
                   for finding in report["FINDINGS"]):
            problems.append(label + ":" + str(report["FINDINGS"][:3]))

    def duplicate_body(copy):
        clone = json.loads(json.dumps(copy["SCORED_MUTATIONS"][0]))
        clone["MUTATION_ID"] = clone["MUTATION_ID"] + "-CLONE"
        copy["SCORED_MUTATIONS"].append(clone)

    def duplicate_id(copy):
        copy["SCORED_MUTATIONS"].append(
            json.loads(json.dumps(copy["SCORED_MUTATIONS"][0])))

    def population_overlap(copy):
        clone = json.loads(json.dumps(copy["SCORED_MUTATIONS"][0]))
        clone["EXCLUSION_REASON"] = "claimed equivalent"
        clone["REAPPLICATION_RECORD"] = "x"
        clone["PROTECTED_SEMANTIC_PROPERTY"] = "y"
        copy["EQUIVALENT_MUTATIONS"].append(clone)

    def equivalent_without_reapplication(copy):
        copy["EQUIVALENT_MUTATIONS"][0]["REAPPLICATION_RECORD"] = None

    def equivalent_without_property(copy):
        copy["EQUIVALENT_MUTATIONS"][0]["PROTECTED_SEMANTIC_PROPERTY"] = None

    def false_equivalence(copy):
        copy["EQUIVALENT_MUTATIONS"][0][
            "REAPPLICATION_CHANGED_PROTECTED_BEHAVIOUR"] = True

    expect("DUPLICATE_BODY", duplicate_body, ACCOUNT.DUPLICATE_BODY)
    expect("DUPLICATE_ID", duplicate_id, ACCOUNT.DUPLICATE_ID)
    expect("POPULATION_OVERLAP", population_overlap, ACCOUNT.POPULATION_OVERLAP)
    expect("EQUIVALENT_WITHOUT_REAPPLICATION",
           equivalent_without_reapplication,
           ACCOUNT.EQUIVALENT_WITHOUT_REAPPLICATION)
    expect("EQUIVALENT_WITHOUT_PROPERTY", equivalent_without_property,
           ACCOUNT.EQUIVALENT_WITHOUT_PROPERTY)
    expect("FALSE_EQUIVALENCE", false_equivalence, ACCOUNT.FALSE_EQUIVALENCE)
    return (not problems), {"PROBLEMS": problems}


def case_mutation_score_is_computed():
    """The score is arithmetic over populations, not a carried literal."""
    manifest = _load(MUTATION_MANIFEST_PATH)
    # BASELINE_CASE_COUNT is a PROBE measurement, not a manifest constant, so
    # the shipped manifest carries null and the probe fills it in. Supplying it
    # here keeps this case about the arithmetic rather than about that gap --
    # the gap itself is asserted by the missing-count branch below.
    manifest = dict(manifest, BASELINE_CASE_COUNT=len(
        set(case for entry in manifest["SCORED_MUTATIONS"]
            for case in entry["KILL_CASES"])))
    scored_ids = [entry["MUTATION_ID"] for entry in
                  manifest["SCORED_MUTATIONS"]]
    all_killed = ACCOUNT.validate(manifest,
                                  {mid: True for mid in scored_ids})
    one_survived = ACCOUNT.validate(
        manifest, dict({mid: True for mid in scored_ids},
                       **{scored_ids[0]: False}))
    partial = ACCOUNT.validate(manifest,
                               {scored_ids[0]: True})
    unmeasured = ACCOUNT.validate(_load(MUTATION_MANIFEST_PATH),
                                  {mid: True for mid in scored_ids})
    detail = {"ALL_KILLED_SCORE": all_killed["MUTATION_SCORE"],
              "ONE_SURVIVED_SCORE": one_survived["MUTATION_SCORE"],
              "ONE_SURVIVED_VERDICT": one_survived["VERDICT"],
              "PARTIAL_FINDINGS": partial["FINDINGS"][:2],
              "UNMEASURED_BASELINE_FINDINGS": unmeasured["FINDINGS"][:2]}
    expected_survived_score = round(
        100.0 * (len(scored_ids) - 1) / len(scored_ids), 2)
    return (all_killed["MUTATION_SCORE"] == 100.0 and all_killed["VERDICT"]
            # the score must MOVE when a mutant survives, which a carried
            # literal would not
            and one_survived["MUTATION_SCORE"] == expected_survived_score
            and not unmeasured["VERDICT"]
            and any(finding.startswith(ACCOUNT.MISSING_COUNT)
                    for finding in unmeasured["FINDINGS"])
            and not one_survived["VERDICT"]
            and one_survived["SURVIVED_COUNT"] == 1
            and any(finding.startswith(ACCOUNT.SCORE_ACCOUNTING_ERROR)
                    for finding in partial["FINDINGS"])), detail


def case_v10_1_recalculation_is_internally_consistent():
    """35 killed / 37 scored = 94.59%, with two reclassified non-equivalents."""
    record = _load(RECALCULATION_PATH)
    computed = round(100.0 * record["KILLED"] / record["SCORED_MUTATIONS"], 2)
    detail = {"SCORED": record["SCORED_MUTATIONS"], "KILLED": record["KILLED"],
              "SURVIVED": record["SURVIVED"],
              "EQUIVALENT_AND_EXCLUDED": record["EQUIVALENT_AND_EXCLUDED"],
              "RECORDED": record["RECALCULATED_MUTATION_SCORE_PERCENT"],
              "COMPUTED": computed,
              "FALSE_EQUIVALENCE": record["MUTATION_EVIDENCE_FALSE_EQUIVALENCE"]}
    return (record["SCORED_MUTATIONS"] == 37
            and record["KILLED"] == 35
            and record["SURVIVED"] == 2
            and record["EQUIVALENT_AND_EXCLUDED"] == 2
            and record["BUILDER_EXECUTABLE_MUTATIONS"]
            + len(record["RECLASSIFIED_NON_EQUIVALENT"])
            == record["SCORED_MUTATIONS"]
            and len(record["RECLASSIFIED_NON_EQUIVALENT"]) == 2
            and record["MUTATION_EVIDENCE_FALSE_EQUIVALENCE"] == 2
            and record["MUTATION_SCORE_ACCOUNTING_ERROR"] == 1
            and computed == record["RECALCULATED_MUTATION_SCORE_PERCENT"]), \
        detail


# -- transport -------------------------------------------------------------

def case_transport_ledger_validates():
    ledger = _load(TRANSPORT_PATH)
    report = TRANSPORT.validate(ledger)
    detail = {"FACT_COUNTS": report["FACT_COUNTS"],
              "LOCAL_FAILED": report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"],
              "EVIDENCE": report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"],
              "REMOTE_WRITES": report["REMOTE_EXTERNAL_WRITE_COUNT"],
              "SCOPE": report["EXTERNAL_WRITE_SCOPE"],
              "FINDINGS": report["FINDINGS"]}
    return (report["VERDICT"]
            and report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"]
            == TRANSPORT.UNKNOWN
            and report["REMOTE_EXTERNAL_WRITE_COUNT"] == 1
            and report["EXTERNAL_WRITE_SCOPE"] == "QA_TRANSPORT_ONLY"
            and not report["TRANSPORT_EVIDENCE_IS_GDM_AUTHORITY"]), detail


def case_transport_unknown_is_never_zero():
    """A declared zero with no attempt ledger is a finding, and the coercion
    helper refuses by construction."""
    base = _load(TRANSPORT_PATH)
    copy = json.loads(json.dumps(base))
    copy["DECLARED_LOCAL_FAILED_ATTEMPT_COUNT"] = 0
    report = TRANSPORT.validate(copy)
    value, finding = TRANSPORT.coerce_unknown_to_zero(report)
    detail = {"FINDINGS": report["FINDINGS"], "COERCE": [value, finding]}
    return (not report["VERDICT"]
            and any(f.startswith(TRANSPORT.UNKNOWN_COERCED_TO_ZERO)
                    for f in report["FINDINGS"])
            and value is None
            and finding == TRANSPORT.UNKNOWN_COERCED_TO_ZERO), detail


def case_transport_fact_classes_stay_separate():
    """A remote fact may not carry a local-attempt count or imply authority."""
    base = _load(TRANSPORT_PATH)
    problems = []

    def expect(change, token):
        copy = json.loads(json.dumps(base))
        change(copy)
        report = TRANSPORT.validate(copy)
        if not any(finding.startswith(token)
                   for finding in report["FINDINGS"]):
            problems.append(token + ":" + str(report["FINDINGS"][:2]))

    def conflate(copy):
        copy["FACTS"][0]["LOCAL_FAILED_ATTEMPT_COUNT"] = 0

    def claim_authority(copy):
        copy["FACTS"][0]["IMPLIES_GDM_AUTHORITY"] = True

    def bad_class(copy):
        copy["FACTS"][0]["FACT_CLASS"] = "REMOTE_VIBES"

    expect(conflate, TRANSPORT.FACT_CLASS_CONFLATED)
    expect(claim_authority, TRANSPORT.AUTHORITY_CLAIMED)
    expect(bad_class, TRANSPORT.FACT_CLASS_INVALID)
    return (not problems), {"PROBLEMS": problems}


CASES = [
    ("V011-E-01", "disposition_ledger_has_zero_referential_errors",
     case_disposition_ledger_has_zero_referential_errors),
    ("V011-E-02", "disposition_validator_catches_injected_defects",
     case_disposition_validator_catches_injected_defects),
    ("V011-E-03", "declared_duplicate_pairs_are_rejected",
     case_declared_duplicate_pairs_are_rejected),
    ("V011-E-04", "mutation_manifest_is_well_formed",
     case_mutation_manifest_is_well_formed),
    ("V011-E-05", "mutation_accounting_rejects_bad_evidence",
     case_mutation_accounting_rejects_bad_evidence),
    ("V011-E-06", "v10_1_recalculation_is_internally_consistent",
     case_v10_1_recalculation_is_internally_consistent),
    ("V011-E-07", "mutation_score_is_computed", case_mutation_score_is_computed),
    ("V011-E-08", "transport_ledger_validates", case_transport_ledger_validates),
    ("V011-E-09", "transport_unknown_is_never_zero",
     case_transport_unknown_is_never_zero),
    ("V011-E-10", "transport_fact_classes_stay_separate",
     case_transport_fact_classes_stay_separate),
    ("V011-E-11", "totals_are_derived_not_declared",
     case_totals_are_derived_not_declared),
    ("V011-E-12", "crosswired_rows_are_quarantined_not_repaired",
     case_crosswired_rows_are_quarantined_not_repaired),
]
