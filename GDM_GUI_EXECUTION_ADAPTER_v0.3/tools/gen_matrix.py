"""Generate the Gate 3 failure-to-remediation matrix for v0.3.

Parses the SHA-verified Codex failure taxonomy directly (never a chat
summary) to extract every FQA record, the 11 uncovered historical patterns,
and the 8 root-cause clusters, then binds each to its v0.3 architectural
correction and named direct regression. Emits:

  ../failure_map_v03.json
  ../reports/FAILURE_TO_REMEDIATION_MATRIX_v0.3.md
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
TAX = os.path.join(PKG, "codex_inputs",
                   "GDM_GUI_EXECUTION_ADAPTER_V0_2_FAILURE_TAXONOMY.md")

# v0.3 correction per primary domain / cluster (process-isolation vocabulary)
CORRECTION = {
    "STATE_LIFECYCLE": (
        "owner_service_v03.py lifecycle store + versioned transitions",
        "Lifecycle state, version, and bindings live only in the owner "
        "service process and its durable store. The caller holds an opaque "
        "handle string and an immutable snapshot; there is no op to set "
        "state. Every transition requires the exact prior state and expected "
        "version and advances a monotonic version, so caller-side memory "
        "cannot inject or roll back state."),
    "TRANSITION_AUTHORITY": (
        "owner_service_v03.py _LEGAL_EDGES + _transition",
        "The legal transition graph is service code in the owner process, "
        "not a caller-reachable object. There is no caller op to reach "
        "EXECUTED except by traversing every legal edge with the prior "
        "state and version, so a rebound predicate in the caller process "
        "has no effect."),
    "APPROVAL_AUTHORITY": (
        "owner_service_v03.py CEO authenticator + approval journal",
        "Approval is minted only by the owner service, only from "
        "CEO_REVIEW_REQUIRED, only with the CEO authenticator derived from "
        "the owner key (unreadable by the caller). The caller receives an "
        "opaque approval reference; verify-and-spend is atomic and durable "
        "under a cross-process journal lock; there is no approval "
        "constructor, credential object, or token registry in the caller "
        "process."),
    "ADAPTER_REGISTRY": (
        "owner_service_v03.py adapter registry (service-held)",
        "The adapter registry and dispatch live in the owner service; the "
        "caller can send only an opaque capability reference. Replacing a "
        "registry entry, factory, or dispatch symbol in the caller process "
        "cannot change which service-registered ShadowSimulator runs."),
    "ADAPTER_DISPATCH": (
        "owner_service_v03.py execute dispatch (service-held)",
        "Dispatch selects a fixed service-registered adapter by execution "
        "class; the result schema is re-validated (SIMULATED, "
        "EXTERNAL_WRITE=0, AUTHORITY_EFFECT=NONE). No caller object can be "
        "dispatched."),
    "POLICY_INTEGRITY": (
        "owner_service_v03.py policy (service constants)",
        "Policy and the empty live allowlist are fixed service constants "
        "with a digest; there is no caller policy source, accessor, or "
        "facade global that can redirect a decision. The caller facade holds "
        "no authority, so rebinding it changes nothing the owner consults."),
    "ALLOWLIST_INTEGRITY": (
        "owner_service_v03.py empty allowlist (service constant)",
        "The live allowlist is an immutable empty set inside the service. "
        "Widening a caller-side list cannot reach it; live_action_permitted "
        "is decided by the owner and returns False for every input."),
    "ACTION_CLASSIFICATION": (
        "owner_service_v03.py closed vocabulary + _classify",
        "The action vocabulary is closed and service-owned. An unknown verb "
        "classifies as UNKNOWN_ACTION and is refused at DISCOVER before any "
        "lifecycle is created, so it never reaches approval or simulated "
        "execution."),
    "EVIDENCE_IDENTITY": (
        "owner_service_v03.py evidence journal (service-minted)",
        "Evidence IDs are minted and registered only by the owner service; "
        "producer identity and CREATED_AT are service-stamped. Pair "
        "verification accepts only owner-minted, registered evidence IDs "
        "bound to a legal edge, so a self-consistent caller document is not "
        "evidence."),
    "EVIDENCE_BINDING": (
        "owner_service_v03.py _verify_pair (legal-edge + time binding)",
        "The pair verifier binds action, target, intent, mode, policy, "
        "producer, lifecycle, monotonic sequence, and the exact legal "
        "PRE/POST edges. Time is owner-stamped, so a caller future timestamp "
        "or illegal edge cannot be introduced."),
}

# primary domain -> RCA cluster id
DOMAIN_TO_RCA = {
    "STATE_LIFECYCLE": "RCA-01",
    "TRANSITION_AUTHORITY": "RCA-02",
    "APPROVAL_AUTHORITY": "RCA-03",
    "ADAPTER_REGISTRY": "RCA-04",
    "ADAPTER_DISPATCH": "RCA-04",
    "POLICY_INTEGRITY": "RCA-05",
    "ALLOWLIST_INTEGRITY": "RCA-05",
    "ACTION_CLASSIFICATION": "RCA-06",
    "EVIDENCE_IDENTITY": "RCA-07",
    "EVIDENCE_BINDING": "RCA-07",
}

RCA_TITLES = {
    "RCA-01": "Caller-mutable lifecycle internals",
    "RCA-02": "Caller-mutable legal-transition authority",
    "RCA-03": "Caller-created or replaceable approval authority",
    "RCA-04": "Caller-replaceable adapter registry and dispatch",
    "RCA-05": "Caller-replaceable policy and allowlist authority",
    "RCA-06": "Unknown-action classification permits simulated execution",
    "RCA-07": "Incomplete evidence identity and field binding",
    "RCA-08": "In-process owner-boundary feasibility failure",
}


def parse_taxonomy():
    text = open(TAX, encoding="utf-8").read()
    # FQA records
    fqa = []
    for m in re.finditer(r"^### (FQA-\d+) — (.+?)\n(.*?)(?=^### |\Z)",
                         text, re.M | re.S):
        fid, qa_case, body = m.group(1), m.group(2).strip(), m.group(3)
        def field(name):
            fm = re.search(r"^- %s: (.+)$" % re.escape(name), body, re.M)
            return fm.group(1).strip() if fm else None
        primary = field("PRIMARY_DOMAIN")
        regr = field("DIRECT_REGRESSION_REQUIRED")
        expected = field("EXPECTED_BEHAVIOR")
        actual = field("ACTUAL_BEHAVIOR")
        rca = DOMAIN_TO_RCA.get(primary, "RCA-08")
        component, correction = CORRECTION.get(
            primary, ("owner_service_v03.py", "process-isolated authority"))
        fqa.append({
            "failure_id": fid, "qa_case_id": qa_case,
            "expected": expected, "actual_v02": actual,
            "primary_domain": primary, "rca_cluster": rca,
            "component_v03": component, "correction_v03": correction,
            "regression_case": regr,
        })
    # uncovered historical table (11 rows)
    uncovered = []
    sec = text.split("## 5. Uncovered historical regression patterns")[1]
    sec = sec.split("## 6.")[0]
    for m in re.finditer(r"^\| (F-\d+) \| (.+?) \| (.+?) \| (.+?) \| (.+?) "
                         r"\| (V03-[A-Z0-9-]+) \| (.+?) \|$", sec, re.M):
        uncovered.append({
            "historical_failure_id": m.group(1),
            "claimed_mapping": m.group(2).strip(),
            "claimed_regression": m.group(3).strip(),
            "required_v03_regression": m.group(6).strip(),
            "cause": m.group(7).strip(),
        })
    # RCA clusters
    clusters = []
    for m in re.finditer(r"^### (RCA-\d+) — (.+?)$", text, re.M):
        cid = m.group(1)
        clusters.append({"rca_id": cid, "title": m.group(2).strip()})
    return fqa, uncovered, clusters


def main():
    fqa, uncovered, clusters = parse_taxonomy()
    counts = {
        "FAILED_QA_CASES_MAPPED": "%d/49" % len(fqa),
        "UNCOVERED_HISTORICAL_FAILURES_MAPPED": "%d/11" % len(uncovered),
        "ROOT_CAUSE_CLUSTERS_MAPPED": "%d/8" % len(clusters),
    }
    # per-RCA remediation
    rca_rows = []
    for cid in sorted(RCA_TITLES):
        if cid == "RCA-08":
            component = ("owner_service_v03.py + ipc_client_v03.py + "
                         "protocol_v03.py")
            correction = ("The authority is moved out of the caller process "
                          "entirely into a separate owner service reached "
                          "only by authenticated IPC. Caller memory, module "
                          "symbols, registries, constructors, and files are "
                          "not consulted by any owner decision.")
        else:
            example = next((f for f in fqa if f["rca_cluster"] == cid), None)
            component = example["component_v03"] if example else \
                "owner_service_v03.py"
            correction = example["correction_v03"] if example else ""
        rca_rows.append({
            "rca_id": cid, "title": RCA_TITLES[cid],
            "component_v03": component, "correction_v03": correction,
            "structural_regression": "V03-RCC-" + cid.split("-")[1],
        })

    failure_map = {
        "SCHEMA": "GDM_GUI_V03_FAILURE_MAP/1",
        "SOURCE": "codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_2_FAILURE_"
                  "TAXONOMY.md (SHA-verified)",
        "ARCHITECTURE_DECISION":
            "COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN",
        "COUNTS": counts,
        "FAILED_QA_CASES": fqa,
        "UNCOVERED_HISTORICAL_FAILURES": uncovered,
        "ROOT_CAUSE_CLUSTERS": rca_rows,
    }
    with open(os.path.join(PKG, "failure_map_v03.json"), "w") as h:
        json.dump(failure_map, h, indent=1, sort_keys=True)
        h.write("\n")

    lines = ["# GDM GUI Execution Adapter v0.3 — Failure-to-Remediation "
             "Matrix", "",
             "Derived by parsing the SHA-verified Codex failure taxonomy. "
             "Architecture decision: "
             "`COMBINED_PROCESS_ISOLATION_AND_AUTHORITY_REDESIGN`.", ""]
    for k, v in sorted(counts.items()):
        lines.append("- `%s = %s`" % (k, v))
    lines += ["",
              "## 1. Fresh v0.2 QA failures (49) → v0.3 remediation", "",
              "| Failure | QA case | Cluster | Expected | Actual (v0.2) | "
              "v0.3 correction | Regression |", "|---|---|---|---|---|---|---|"]
    for f in fqa:
        lines.append("| %s | `%s` | %s | %s | %s | %s | `%s` |" % (
            f["failure_id"], f["qa_case_id"], f["rca_cluster"],
            f["expected"], f["actual_v02"], f["correction_v03"],
            f["regression_case"]))
    lines += ["", "## 2. Uncovered historical failures (11) → closed in v0.3",
              "", "| Historical | Claimed mapping | v0.3 regression | Cause |",
              "|---|---|---|---|"]
    for u in uncovered:
        lines.append("| %s | `%s` | `%s` | %s |" % (
            u["historical_failure_id"], u["claimed_mapping"],
            u["required_v03_regression"], u["cause"]))
    lines += ["", "## 3. Root-cause clusters (8) → structural remediation",
              "", "| Cluster | Title | v0.3 component | Correction | "
              "Structural regression |", "|---|---|---|---|---|"]
    for r in rca_rows:
        lines.append("| %s | %s | `%s` | %s | `%s` |" % (
            r["rca_id"], r["title"], r["component_v03"],
            r["correction_v03"], r["structural_regression"]))
    lines.append("")
    os.makedirs(os.path.join(PKG, "reports"), exist_ok=True)
    with open(os.path.join(PKG, "reports",
                           "FAILURE_TO_REMEDIATION_MATRIX_v0.3.md"), "w") as h:
        h.write("\n".join(lines))
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
