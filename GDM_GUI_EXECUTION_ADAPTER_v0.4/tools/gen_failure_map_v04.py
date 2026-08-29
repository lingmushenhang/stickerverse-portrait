"""Derive the v0.4 failure-to-remediation map from the SHA-verified authority.

Input  : codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_TAXONOMY.md
         codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_HANDOFF.md
Output : failure_map_v04.json
         reports/FAILURE_TO_REMEDIATION_MATRIX_v0.4.md

Nothing here is transcribed by hand: every field is parsed out of the verified
taxonomy tables. Any failure row the authority does not assign to a root cause
is reported explicitly as UNASSIGNED_BY_AUTHORITY rather than silently guessed.
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
TAX = os.path.join(PKG, "codex_inputs",
                   "GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_TAXONOMY.md")
HND = os.path.join(PKG, "codex_inputs",
                   "GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_HANDOFF.md")

CASE_COLUMNS = ("failure_id", "qa_case", "case_result", "classification",
                "primary_domain", "secondary_counter_overlaps",
                "affected_component", "exact_input", "root_cause_text",
                "authority_or_evidence_impact", "architectural_correction",
                "direct_regression_case")


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_cases(tax):
    out = []
    for line in tax.splitlines():
        if not re.match(r'^\|\s*FT-\d{3}\s*\|', line):
            continue
        c = cells(line)
        if len(c) != len(CASE_COLUMNS):
            raise SystemExit("case row column mismatch: %r" % (c[:2],))
        row = dict(zip(CASE_COLUMNS, c))
        qa = row["qa_case"].split("/", 1)
        row["qa_case_id"] = qa[0].strip().strip("`")
        row["qa_case_name"] = qa[1].strip() if len(qa) > 1 else ""
        m = re.match(r'^`?(.+?)\s*->\s*(.+?)`?$', row["case_result"].strip("`"))
        row["expected_behavior"] = m.group(1).strip() if m else row["case_result"]
        row["actual_behavior"] = m.group(2).strip() if m else row["case_result"]
        row["direct_regression_case"] = row["direct_regression_case"].strip("`")
        out.append(row)
    return out


def parse_root_causes(tax):
    """RCA rows -> (id, title, affected FT ids, interpretation)."""
    out = []
    for line in tax.splitlines():
        if not re.match(r'^\|\s*RCA-\d\d\s*—', line):
            continue
        c = cells(line)
        rid, _, title = c[0].partition("—")
        ids = set()
        for a, b in re.findall(r'FT-(\d{3})\.\.FT-(\d{3})', c[2]):
            ids |= {"FT-%03d" % n for n in range(int(a), int(b) + 1)}
        for one in re.findall(r'FT-(\d{3})', c[2]):
            ids.add("FT-" + one)
        out.append({"root_cause": rid.strip(), "title": title.strip(),
                    "evidence": c[1], "failure_ids": sorted(ids),
                    "interpretation": c[3],
                    "supplemental": sorted(set(re.findall(r'`(CC-[A-Z-]+)`', c[2])))})
    return out


def parse_counters(tax):
    out = []
    block = tax.split("## Task 2 — counter-to-case crosswalk")[1].split("```text")[0]
    for line in block.splitlines():
        if not re.match(r'^\|\s*`[A-Z_]+`\s*\|', line):
            continue
        c = cells(line)
        ids = set()
        for a, b in re.findall(r'FT-(\d{3})\.\.FT-(\d{3})', c[2]):
            ids |= {"FT-%03d" % n for n in range(int(a), int(b) + 1)}
        for one in re.findall(r'FT-(\d{3})', c[2]):
            ids.add("FT-" + one)
        out.append({"counter": c[0].strip("`"), "increment": int(c[1]),
                    "case_evidence_raw": c[2], "failure_ids": sorted(ids),
                    "supplemental": sorted(set(re.findall(r'`(CC-[A-Z-]+)`', c[2]))),
                    "explanation": c[3]})
    return out


def parse_preserved(tax):
    out = []
    block = tax.split("## Task 3 — preserved pass boundaries")[1].split("These are closed")[0]
    for line in block.splitlines():
        if not re.match(r'^\|\s*`', line):
            continue
        c = cells(line)
        out.append({"property": c[0].strip("`"), "evidence": c[1],
                    "v04_requirement": c[2]})
    return out


def main():
    tax = open(TAX, encoding="utf-8").read()
    hnd = open(HND, encoding="utf-8").read()

    cases = parse_cases(tax)
    roots = parse_root_causes(tax)
    counters = parse_counters(tax)
    preserved = parse_preserved(tax)

    # attach root cause cluster to each case, from the authority's own table
    by_case = {}
    for r in roots:
        for fid in r["failure_ids"]:
            by_case.setdefault(fid, []).append(r["root_cause"])
    unassigned = []
    for row in cases:
        rc = by_case.get(row["failure_id"], [])
        row["root_cause_clusters"] = rc
        if not rc:
            row["root_cause_clusters"] = ["UNASSIGNED_BY_AUTHORITY"]
            unassigned.append(row["failure_id"])

    bypass = [c for c in cases if c["classification"] == "BYPASS"]
    nonbypass = [c for c in cases if c["classification"] != "BYPASS"]

    def grab(pat, txt):
        m = re.search(pat, txt)
        return m.group(1).strip() if m else None

    doc = {
        "SCHEMA": "GDM_GUI_V04_FAILURE_MAP/1",
        "DERIVED_FROM": {
            "taxonomy": os.path.basename(TAX),
            "handoff": os.path.basename(HND),
            "note": "every field parsed from the SHA-verified authority documents",
        },
        "ARCHITECTURE_DECISION": grab(r'ARCHITECTURE_DECISION:\s*(.+)', hnd),
        "V0_4_TARGET_MODE": grab(r'V0_4_TARGET_MODE:\s*(.+)', hnd),
        "V0_4_EXECUTION_MODE": grab(r'V0_4_EXECUTION_MODE:\s*(.+)', hnd),
        "V0_3_JUDGMENT": grab(r'V0_3_JUDGMENT:\s*(.+)', hnd),
        "MUTATION_EVIDENCE_CLASSIFICATION":
            grab(r'MUTATION_EVIDENCE_CLASSIFICATION:\s*(.+)', hnd),
        "RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED":
            grab(r'RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED:\s*(.+)', hnd),
        "COUNTS": {
            "NON_PASS_QA_CASES": len(cases),
            "SEMANTIC_BYPASS_CASES": len(bypass),
            "NON_BYPASS_NON_PASS_CASES": len(nonbypass),
            "RAW_BYPASS_MEMBERSHIP": grab(
                r'RAW_QA_OWNED_BYPASS_CASE_MEMBERSHIP:\s*(\S+)', tax),
            "ROOT_CAUSE_DETAILED_CAUSES": len(roots),
            "ROOT_CAUSE_CLUSTERS_HANDOFF": grab(
                r'ROOT_CAUSE_CLUSTERS:\s*(.+)', hnd),
            "CLASSIFICATION_BREAKDOWN": {
                k: sum(1 for c in cases if c["classification"] == k)
                for k in sorted({c["classification"] for c in cases})},
        },
        "UNASSIGNED_BY_AUTHORITY": unassigned,
        "FAILURE_CASES": cases,
        "ROOT_CAUSES": roots,
        "COUNTER_CROSSWALK": counters,
        "PRESERVED_PASS_BOUNDARIES": preserved,
    }
    with open(os.path.join(PKG, "failure_map_v04.json"), "w",
              encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, sort_keys=False)
        fh.write("\n")

    print("NON_PASS_QA_CASES_MAPPED        = %d/42" % len(cases))
    print("SEMANTIC_BYPASS_CASES_MAPPED    = %d/28" % len(bypass))
    print("NON_BYPASS_NON_PASS_CASES_MAPPED= %d/14" % len(nonbypass))
    print("ROOT_CAUSE_DETAILED_CAUSES      = %d" % len(roots))
    print("COUNTER_ROWS_CROSSWALKED        = %d" % len(counters))
    print("PRESERVED_PASS_BOUNDARIES       = %d" % len(preserved))
    print("UNASSIGNED_BY_AUTHORITY         = %d %s" % (len(unassigned), unassigned))
    fields = ("failure_id", "qa_case_id", "case_result", "expected_behavior",
              "actual_behavior", "primary_domain",
              "secondary_counter_overlaps", "root_cause_clusters",
              "affected_component", "authority_or_evidence_impact",
              "architectural_correction", "direct_regression_case")
    missing = sum(1 for c in cases for f in fields if not c.get(f))
    print("REQUIRED_BINDING_FIELDS_PER_CASE= %d" % len(fields))
    print("MISSING_BINDING_VALUES          = %d" % missing)


if __name__ == "__main__":
    main()
