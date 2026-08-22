"""Mutation-evidence accounting for v0.11.

Closes the Task-6 defects: MUTATION_EVIDENCE_FALSE_EQUIVALENCE = 2 and
MUTATION_SCORE_ACCOUNTING_ERROR = 1.

v0.10.1 reported 35/35 = 100% by excluding four mutants as "equivalent".
Independent re-application showed two of them -- EQ-SEAL-CONTENT-READ and
EQ-SEAL-DIGEST-READ -- CHANGED the protected behaviour, so they were not
equivalent and had to be scored. The corrected v0.10.1 arithmetic is
35 killed / 37 scored = 94.59%, carried in this package as the historical
baseline.

The rules enforced here exist so that arithmetic cannot go wrong silently:

  * stable IDs, unique across the whole manifest;
  * exact `(file, find, replace)` body digests, unique -- v0.10.1 shipped two
    byte-identical mutations counted as two;
  * no ID may appear in both the executable and equivalent populations;
  * a claimed equivalent needs BOTH a reapplication record AND a named
    protected semantic property, or the exclusion is rejected and the mutant
    is scored;
  * every exclusion carries an explicit reason;
  * the score is computed from the populations, never carried as a literal.

A v0.11 report that omits any required count is a schema error, not a
shorter report.
"""

import hashlib
import json

REQUIRED_COUNTS = ("BASELINE_CASE_COUNT", "EXECUTION_COUNT",
                   "UNIQUE_ID_COUNT", "UNIQUE_BODY_COUNT", "SCORED_COUNT",
                   "EXCLUDED_EQUIVALENT_COUNT", "KILLED_COUNT",
                   "SURVIVED_COUNT")

DUPLICATE_ID = "MUTATION_DUPLICATE_ID"
DUPLICATE_BODY = "MUTATION_DUPLICATE_BODY"
POPULATION_OVERLAP = "MUTATION_POPULATION_OVERLAP"
EQUIVALENT_WITHOUT_REAPPLICATION = "MUTATION_EQUIVALENT_WITHOUT_REAPPLICATION"
EQUIVALENT_WITHOUT_PROPERTY = "MUTATION_EQUIVALENT_WITHOUT_PROTECTED_PROPERTY"
EXCLUSION_WITHOUT_REASON = "MUTATION_EXCLUSION_WITHOUT_REASON"
SCORE_ACCOUNTING_ERROR = "MUTATION_SCORE_ACCOUNTING_ERROR"
FALSE_EQUIVALENCE = "MUTATION_EVIDENCE_FALSE_EQUIVALENCE"
SCHEMA_INVALID = "MUTATION_MANIFEST_SCHEMA_INVALID"
MISSING_COUNT = "MUTATION_REPORT_MISSING_COUNT"


def body_digest(mutation):
    """Digest of the exact (file, find, replace) triple."""
    payload = json.dumps([mutation.get("FILE"), mutation.get("FIND"),
                          mutation.get("REPLACE")],
                         ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(b"GDM-V011-MUTATION|" + payload).hexdigest()


def validate(manifest, results=None):
    """Validate a mutation manifest and score it. Returns a report dict.

    `results` maps MUTATION_ID -> True (killed) / False (survived)."""
    report = {
        "BASELINE_CASE_COUNT": manifest.get("BASELINE_CASE_COUNT")
        if type(manifest) is dict else None,
        "EXECUTION_COUNT": 0, "UNIQUE_ID_COUNT": 0, "UNIQUE_BODY_COUNT": 0,
        "SCORED_COUNT": 0, "EXCLUDED_EQUIVALENT_COUNT": 0,
        "KILLED_COUNT": 0, "SURVIVED_COUNT": 0,
        "SURVIVORS": [], "EXCLUSIONS": [], "FINDINGS": [],
        "MUTATION_SCORE": None, "VERDICT": False,
    }
    if type(manifest) is not dict:
        report["FINDINGS"].append(SCHEMA_INVALID)
        return report
    scored = manifest.get("SCORED_MUTATIONS")
    equivalents = manifest.get("EQUIVALENT_MUTATIONS") or []
    if type(scored) is not list or type(equivalents) is not list:
        report["FINDINGS"].append(SCHEMA_INVALID + ":POPULATIONS")
        return report

    seen_ids = {}
    seen_bodies = {}
    for population, entries in (("SCORED", scored), ("EQUIVALENT", equivalents)):
        for entry in entries:
            if type(entry) is not dict:
                report["FINDINGS"].append(SCHEMA_INVALID + ":ENTRY")
                continue
            mutation_id = entry.get("MUTATION_ID")
            if mutation_id in seen_ids:
                if seen_ids[mutation_id] != population:
                    report["FINDINGS"].append(
                        POPULATION_OVERLAP + ":" + str(mutation_id))
                else:
                    report["FINDINGS"].append(
                        DUPLICATE_ID + ":" + str(mutation_id))
                continue
            seen_ids[mutation_id] = population
            digest = body_digest(entry)
            if digest in seen_bodies:
                report["FINDINGS"].append(
                    DUPLICATE_BODY + ":" + str(mutation_id) + "~"
                    + str(seen_bodies[digest]))
                continue
            seen_bodies[digest] = mutation_id

    for entry in equivalents:
        if type(entry) is not dict:
            continue
        mutation_id = entry.get("MUTATION_ID")
        if not entry.get("REAPPLICATION_RECORD"):
            report["FINDINGS"].append(
                EQUIVALENT_WITHOUT_REAPPLICATION + ":" + str(mutation_id))
        if not entry.get("PROTECTED_SEMANTIC_PROPERTY"):
            report["FINDINGS"].append(
                EQUIVALENT_WITHOUT_PROPERTY + ":" + str(mutation_id))
        if not entry.get("EXCLUSION_REASON"):
            report["FINDINGS"].append(
                EXCLUSION_WITHOUT_REASON + ":" + str(mutation_id))
        if entry.get("REAPPLICATION_CHANGED_PROTECTED_BEHAVIOUR") is True:
            # This is precisely the v0.10.1 error: an exclusion whose own
            # reapplication record contradicts the exclusion.
            report["FINDINGS"].append(FALSE_EQUIVALENCE + ":" + str(mutation_id))
        report["EXCLUSIONS"].append({
            "MUTATION_ID": mutation_id,
            "REASON": entry.get("EXCLUSION_REASON"),
            "PROTECTED_SEMANTIC_PROPERTY":
                entry.get("PROTECTED_SEMANTIC_PROPERTY")})

    report["UNIQUE_ID_COUNT"] = len(seen_ids)
    report["UNIQUE_BODY_COUNT"] = len(seen_bodies)
    report["SCORED_COUNT"] = len(scored)
    report["EXCLUDED_EQUIVALENT_COUNT"] = len(equivalents)

    outcomes = results or {}
    executed = 0
    for entry in scored:
        if type(entry) is not dict:
            continue
        mutation_id = entry.get("MUTATION_ID")
        if mutation_id not in outcomes:
            continue
        executed += 1
        if outcomes[mutation_id] is True:
            report["KILLED_COUNT"] += 1
        else:
            report["SURVIVED_COUNT"] += 1
            report["SURVIVORS"].append(mutation_id)
    report["EXECUTION_COUNT"] = executed

    if report["SCORED_COUNT"]:
        report["MUTATION_SCORE"] = round(
            100.0 * report["KILLED_COUNT"] / report["SCORED_COUNT"], 2)
    if outcomes and report["EXECUTION_COUNT"] != report["SCORED_COUNT"]:
        report["FINDINGS"].append(
            SCORE_ACCOUNTING_ERROR + ":EXECUTED_%d_OF_%d"
            % (report["EXECUTION_COUNT"], report["SCORED_COUNT"]))
    if report["KILLED_COUNT"] + report["SURVIVED_COUNT"] \
            != report["EXECUTION_COUNT"]:
        report["FINDINGS"].append(SCORE_ACCOUNTING_ERROR + ":POPULATION")
    for name in REQUIRED_COUNTS:
        if report.get(name) is None:
            report["FINDINGS"].append(MISSING_COUNT + ":" + name)

    report["VERDICT"] = bool(
        not report["FINDINGS"]
        and report["SCORED_COUNT"] > 0
        and report["SURVIVED_COUNT"] == 0
        and report["EXECUTION_COUNT"] == report["SCORED_COUNT"])
    return report


def load(path):
    with open(path, "rb") as stream:
        return json.loads(stream.read().decode("utf-8"))
