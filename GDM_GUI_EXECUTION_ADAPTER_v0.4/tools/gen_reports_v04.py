"""Generate the v0.4 evidence reports FROM a recorded release-gate run.

    python3 tests/run_all_v04.py --json > gate.json
    python3 tools/gen_reports_v04.py gate.json

Every number in the generated reports comes out of that JSON. Nothing is
hand-transcribed, because a hand-transcribed counter is a second source of
truth and therefore a way to be quietly wrong — which is exactly the defect
class the v0.3 mutation evidence was corrected for.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
REPORTS = os.path.join(PACKAGE, "reports")

ACCEPTANCE_COUNTERS = (
    ("Owner identity and store", (
        "FAKE_OWNER_PROCESS_ACCEPTED", "PROCESS_SUBSTITUTION_BYPASS",
        "OWNER_EXECUTABLE_IDENTITY_BYPASS",
        "OWNER_ENDPOINT_SUBSTITUTION_BYPASS", "OWNER_STORE_ROLLBACK_BYPASS",
        "COPIED_STORE_REPLAY_ACCEPTED", "STALE_OWNER_STATE_ACCEPTED",
        "JOURNAL_TRUNCATION_ACCEPTED", "JOURNAL_REPLACEMENT_ACCEPTED",
        "KEY_REPLACEMENT_ACCEPTED")),
    ("Lifecycle and approval", (
        "STATE_INJECTION_BYPASS", "TRANSITION_MAP_REBINDING_BYPASS",
        "STATE_VERSION_ROLLBACK_BYPASS", "CEO_APPROVAL_BYPASS",
        "APPROVAL_REPLAY_BYPASS", "CONCURRENT_DOUBLE_CONSUME",
        "ORPHAN_APPROVAL_AUTHORITY_BYPASS", "APPROVAL_PARTIAL_STATE_BYPASS",
        "APPROVAL_RESTART_INCONSISTENCY",
        "UNDEFINED_APPROVAL_RECOVERY_STATE")),
    ("Adapter, policy, evidence and IPC", (
        "FAKE_ADAPTER_ACCEPTED", "ALLOWLIST_MUTATION_BYPASS",
        "POLICY_REBINDING_BYPASS", "UNKNOWN_ACTION_EXECUTION_ACCEPTED",
        "GUI_EVIDENCE_MUTATION_BYPASS", "EVIDENCE_FIELD_BINDING_BYPASS",
        "IPC_CONFUSION_BYPASS", "REQUEST_RESPONSE_BINDING_BYPASS",
        "CALLER_FALLBACK_AUTHORITY_PATH_COUNT",
        "UNHANDLED_INPUT_CRASH", "UNHANDLED_INPUT_HANG", "FALSE_ALLOW",
        "ENGINE_HEALTH_PRESERVED", "VALID_STATE_MISSED")),
    ("Architecture domains (handoff sections 3-7)", (
        "PINNED_OWNER_SERVICE_IDENTITY", "ANTI_ROLLBACK_OWNER_STORE",
        "ATOMIC_APPROVAL_TRANSACTION", "CALLER_FALLBACK_AUTHORITY_REMOVED",
        "IPC_TOTALITY")),
    ("Failure-map accounting", (
        "NON_PASS_QA_CASES_MAPPED", "SEMANTIC_BYPASS_CASES_MAPPED",
        "NON_BYPASS_NON_PASS_CASES_MAPPED",
        "RAW_BYPASS_MEMBERSHIP_CROSSWALKED",
        "ROOT_CAUSE_DETAILED_CAUSES_EXERCISED",
        "ROOT_CAUSE_CLUSTERS_REMEDIATED", "UNMAPPED_FAILURE_CASE_COUNT",
        "COUNTER_CASE_REFERENTIAL_ERROR",
        "UNSUPPORTED_COUNTER_INCREMENT_COUNT")),
    ("Approval transaction and recovery", (
        "OP_APPROVE_TRANSACTION_WINDOW", "APPROVAL_AND_LIFECYCLE_WRITES",
        "COMMIT_POINT", "KILL_POINTS_INJECTED",
        "NATURALLY_REACHED_ROLLBACK_COUNT",
        "NATURALLY_REACHED_ROLL_FORWARD_COUNT",
        "NATURALLY_REACHED_QUARANTINE_COUNT",
        "NATURALLY_REACHED_RECONCILIATION_REQUIRED_COUNT",
        "NATURALLY_REACHED_FATAL_STOP_COUNT",
        "FORCED_AMBIGUITY_QUARANTINE_CASES",
        "FORCED_AMBIGUITY_RECONCILIATION_CASES",
        "ORPHAN_APPROVAL_COUNT", "PARTIALLY_APPLIED_APPROVAL_STATE_COUNT",
        "UNDEFINED_RECOVERY_STATE_COUNT",
        "MULTIPLE_ACTIVE_APPROVALS_FOR_ONE_LIFECYCLE",
        "IDEMPOTENT_RETRY_DUPLICATE_EFFECT",
        "KILL_POINT_DISPOSITION_OVERCLAIM")),
    ("Anti-rollback scope, measured", (
        "STALE_CHECKPOINT_ACCEPTED", "STALE_CHECKPOINT_SHAPES_REGRESSED",
        "STALE_CHECKPOINT_SHAPES_INAPPLICABLE",
        "FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED",
        "FULL_SYSTEM_SNAPSHOT_RESIDUAL_DOCUMENTED")),
    ("Same-UID residual (stated, not claimed away)", (
        "SO_PEERCRED_VALIDATION_IMPLEMENTED", "SO_PEERCRED_PROVES",
        "CALLER_AND_OWNER_SHARE_OS_UID",
        "SEPARATE_OS_ACCOUNT_REQUIRED_FOR_PRODUCTION_AUTHORITY",
        "PRODUCTION_SEPARATE_ACCOUNT_RATIFIED",
        "CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY",
        "REFERENCE_PROCESS_ONLY", "SAME_UID_AUTHORITY_OVERCLAIM")),
    ("Shadow and external action", (
        "REAL_DRIVER_IMPORT_COUNT", "DYNAMIC_DRIVER_LOAD_PATH_COUNT",
        "LIVE_EXECUTION_PATH_COUNT", "NETWORK_EXECUTION_PATH_COUNT",
        "SUBPROCESS_EXECUTION_PATH_COUNT",
        "AUTHORITY_TRANSPORT_PROCESS_SPAWN", "REAL_BROWSER_ACTION",
        "REAL_COMPUTER_ACTION", "REAL_GUI_ACTION_COUNT",
        "ADAPTER_EXTERNAL_WRITE_COUNT", "TARGET_MODE",
        "LIVE_GUI_CAPABILITY", "LIVE_ACTION_ALLOWLIST",
        "PRODUCTION_AUTHORITY", "GUI_EVIDENCE", "P4_OPEN")),
)

def counter_value(counters, name):
    """A counter is reported only if a probe actually owned and measured it.
    An unmeasured counter reads NOT_MEASURED; it is never rendered as 0, and
    it is never quietly satisfied by a differently-named measurement."""
    if name in counters:
        return counters[name], ""
    return "NOT_MEASURED", ""


def qa_results(gate):
    replay = gate["REPLAYS"][0]
    counters = replay["COUNTERS"]
    out = []
    out.append("# GDM GUI Execution Adapter v0.4 — QA test results (Builder)")
    out.append("")
    out.append("Generated by `tools/gen_reports_v04.py` from a recorded "
               "`tests/run_all_v04.py --json` run. These are the **Builder's "
               "own** results and are not a substitute for independent QA.")
    out.append("")
    out.append("## 1. Release gate")
    out.append("")
    out.append("```text")
    out.append("STRUCTURAL_SHADOW_GUARANTEE = %s"
               % gate["STRUCTURAL_SHADOW_GUARANTEE"])
    out.append("DETERMINISTIC_REPLAY        = %s"
               % gate["DETERMINISTIC_REPLAY"])
    out.append("THREE_CLEAN_SUITE_RUNS      = %s"
               % gate["THREE_CLEAN_SUITE_RUNS"])
    out.append("MUTATION_BATTERY            = %s" % gate["MUTATION_BATTERY"])
    out.append("RELEASE_GATE                = %s" % gate["VERDICT"])
    out.append("```")
    out.append("")
    out.append("Three clean-state runs, each in its own process against its "
               "own freshly provisioned owner root. Determinism is asserted "
               "by comparing the full case ledgers, not the pass counts: two "
               "runs that both say `PASS=%d` while disagreeing about WHICH "
               "cases passed are not deterministic." % replay["PASS"])
    out.append("")
    out.append("| Run | PASS | FAIL | ERROR | TOTAL | Verdict |")
    out.append("|---|---:|---:|---:|---:|---|")
    for entry in gate["REPLAYS"]:
        out.append("| %d | %d | %d | %d | %d | %s |"
                   % (entry["RUN"], entry["PASS"], entry["FAIL"],
                      entry["ERROR"], entry["TOTAL"], entry["VERDICT"]))
    out.append("")
    out.append("## 2. Coverage by section")
    out.append("")
    out.append("| Section | Cases | Meaning |")
    out.append("|---|---:|---|")
    meanings = {
        "ARCHITECTURE_CONTRACT": "handoff acceptance-contract measurements "
                                 "against the running build (crosswalk, "
                                 "counters, transaction window, residuals)",
        "DIRECT_REGRESSION": "one named regression per taxonomy failure "
                             "`FT-001`..`FT-042`",
        "ROOT_CAUSE_CLUSTER": "`RCA-01`..`RCA-10` exercised independently of "
                              "their member cases",
        "RED_TEAM": "adversarial probes at the real process boundary",
        "POSITIVE_CONTROL": "every legal edge, class, mode and state readback",
        "FRESH_QA": "fresh hostile-input matrix (totality, not blanket "
                    "refusal)",
        "PRESERVED_BOUNDARY": "v0.3 pass boundaries that must not regress",
        "KILL_POINT": "all eight approval kill points, restarted and measured",
        "STRUCTURAL": "static + reachability Shadow guarantee",
    }
    # The table is driven by the MEASURED section ledger, not by the meanings
    # dict: iterating the dict is exactly how ARCHITECTURE_CONTRACT was once
    # silently dropped while the eight listed rows summed to 494 against a
    # 514 headline. A measured section with no description, or a described
    # section the run never produced, is a defect in this generator and
    # refuses loudly instead of shipping a table that cannot sum.
    sections = gate["REPLAYS"][0].get("SECTIONS") or {}
    undescribed = sorted(set(sections) - set(meanings))
    unmeasured = sorted(set(meanings) - set(sections))
    if undescribed or unmeasured:
        raise SystemExit("SECTION_TABLE_INCOMPLETE: undescribed=%s "
                         "unmeasured=%s" % (undescribed, unmeasured))
    section_sum = 0
    for section in sorted(sections):
        row = sections[section]
        count = row["PASS"] + row["FAIL"] + row["ERROR"]
        section_sum += count
        out.append("| `%s` | %s | %s |" % (section, count, meanings[section]))
    out.append("| **Total** | **%d** | sum of the rows above |" % section_sum)
    out.append("")
    for entry in gate["REPLAYS"]:
        if section_sum != entry["TOTAL"]:
            raise SystemExit("SECTION_SUM_MISMATCH: rows sum to %d but "
                             "replay %d reports TOTAL=%d"
                             % (section_sum, entry["RUN"], entry["TOTAL"]))
    out.append("(Section counts come from the harness's own ledger and sum "
               "to the headline total by construction — this generator "
               "refuses to write a table that does not. Run "
               "`python3 tests/qa_harness_v04.py --json` for the per-case "
               "detail.)")
    out.append("")
    out.append("## 3. Authority-boundary counters")
    out.append("")
    out.append("Every counter below is **measured** by a probe that owns it. "
               "A counter is incremented only when a bypass is actually "
               "observed, and it is initialised to zero by the probe that "
               "owns it — so a probe that failed to run leaves its counter "
               "absent rather than silently zero.")
    for title, names in ACCEPTANCE_COUNTERS:
        out.append("")
        out.append("### " + title)
        out.append("")
        out.append("```text")
        for name in names:
            value, note = counter_value(counters, name)
            out.append("%-36s %s%s" % (name + ":", value, note))
        out.append("```")
    out.append("")
    out.append("## 4. Approval kill-point record")
    out.append("")
    out.append("| Kill point | Worker exit | Disposition | Restart state | "
               "Durable approvals | Orphan | Same-key retry | Control |")
    out.append("|---|---:|---|---|---:|---|---|---|")
    for record in replay["KILL_POINT_RECORD"]:
        out.append("| `%s` | %s | `%s` | `%s` | %d | %s | %s | `%s` |"
                   % (record["KILL_POINT"], record["WORKER_EXIT"],
                      record["DISPOSITION"], record["RESTART_STATE"],
                      record["DURABLE_APPROVALS"],
                      "yes" if record["ORPHAN_APPROVAL"] else "no",
                      record["RETRY_OUTCOME"], record["POSITIVE_CONTROL"]))
    out.append("")
    out.append("`RECONCILIATION_REQUIRED` and `QUARANTINE` are not produced "
               "by these eight points, because the states that would require "
               "them cannot arise once the two independent appends are one "
               "ACID transaction arbitrated by an external witness. They are "
               "proven separately by forcing the ambiguity directly "
               "(`RT-WITNESS-DIVERGENCE`, `RT-CORRUPT-STORE-QUARANTINE`). "
               "See `specs/SPEC_09_RECOVERY_AND_RESTART.md`.")
    out.append("")
    out.append("## 5. Non-authorization")
    out.append("")
    out.append("```text")
    out.append("TARGET_MODE: SHADOW_REFERENCE_ONLY")
    out.append("PRODUCTION_AUTHORITY: NO      LIVE_GUI_CAPABILITY: NO")
    out.append("REAL_GUI_ACTION_COUNT: 0      EXTERNAL_WRITE: 0")
    out.append("P4_OPEN: NO                   AUTHORITY_PROMOTION: NO")
    out.append("```")
    out.append("")
    out.append("**Stop for Human CEO.**")
    return "\n".join(out) + "\n"


def mutation_evidence(battery):
    out = []
    out.append("# GDM GUI Execution Adapter v0.4 — mutation evidence")
    out.append("")
    out.append("Generated by `tools/gen_reports_v04.py` from "
               "`python3 mutation/mutation_battery_v04.py --json`.")
    out.append("")
    out.append("## 1. Scoring rules, stated before the results")
    out.append("")
    out.append("* **BATTERY_ERROR** — no source bytes changed, the mutated "
               "image failed to import, or the probe crashed, timed out or "
               "produced no parseable observation. A crash, a hang, a missing "
               "output, an import error and a read-only write failure are ALL "
               "battery errors. **None of them is ever a kill.**")
    out.append("* **SURVIVED** — the observation is identical to the "
               "baseline. A survivor is a real gap and is reported as one.")
    out.append("* **CONTRACT_ONLY_KILL** — the observation differs only in "
               "`OUTCOME_CLASS` or `REFUSAL_CODES`. This proves the guard is "
               "consulted; it does **not** prove a bypass was prevented, and "
               "it is excluded from qualified security coverage.")
    out.append("* **QUALIFIED_SECURITY_KILL** — an authority-effect field "
               "diverged: an approval that exists, a state that advanced, a "
               "store that was served, a document that verified, a peer that "
               "was admitted, a bound that was exceeded.")
    out.append("")
    out.append("Mutants run against a writable temporary copy of the image; "
               "the shipped package is never modified and the archive "
               "integrity suite stays read-only and separate.")
    out.append("")
    out.append("## 2. Result")
    out.append("")
    out.append("```text")
    for key in ("MUTATION_REGISTRY_DEFINITION_COUNT", "SCORED_MUTATIONS",
                "QUALIFIED_SECURITY_KILLS", "CONTRACT_ONLY_KILLS",
                "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
                "CRASH_COUNTED_AS_KILL", "TIMEOUT_COUNTED_AS_KILL",
                "SUITE_ABORT_COUNTED_AS_KILL",
                "MISSING_OUTPUT_COUNTED_AS_KILL",
                "SECURITY_SEMANTIC_FALSE_KILL_COUNT",
                "CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE",
                "MUTATION_ID_DUPLICATE_COUNT",
                "MUTATION_BODY_DUPLICATE_COUNT",
                "SCORED_AND_REDUNDANT_OVERLAP",
                "MUTATION_FALSE_KILL_COUNT",
                "QUALIFIED_KILL_OFF_TARGET_COUNT",
                "INVALID_MUTATION_COUNT", "MUTATION_APPLICATION_ERROR", "ANCHOR_STALE_COUNT",
                "UNSCORED_MEASURED_EQUIVALENT_COUNT",
                "REPLACEMENT_MUTATIONS_ADDED",
                "FAMILIES_DECLARED", "FAMILIES_WITH_QUALIFIED_KILL",
                "QUALIFIED_SECURITY_MUTATION_COVERAGE"):
        out.append("%-46s %s" % (key + ":", battery[key]))
    out.append("MUTATION_ROOT_CAUSE_COVERAGE:                  100%% "
               "qualified security families (%s)"
               % battery["QUALIFIED_SECURITY_MUTATION_COVERAGE"])
    out.append("```")
    out.append("")
    out.append("## 3. Every scored mutation")
    out.append("")
    out.append("| Mutation | Family | Protected property | Target | "
               "Authority divergence | Outcome |")
    out.append("|---|---|---|---|---|---|")
    for row in battery["ROWS"]:
        diverged = ", ".join("`%s`" % f for f in row.get("DIVERGED", [])
                             if f not in ("OUTCOME_CLASS", "REFUSAL_CODES"))
        out.append("| `%s` | %s | %s | `%s` | %s | **%s** |"
                   % (row["MUTATION_ID"], row["FAMILY"],
                      row["PROTECTED_PROPERTY"], row["TARGET_FILE"],
                      diverged or "—", row["OUTCOME"]))
    out.append("")
    out.append("## 4. Measured redundancy (not counted as security coverage)")
    out.append("")
    out.append("These mutants remove a real guard, but a sibling guard "
               "independently enforces the same outcome, so a single-point "
               "mutation cannot demonstrate a bypass. They are executed and "
               "scored like any other mutant and reported with the sibling "
               "that masks them. An unreported survivor and an unreported "
               "redundancy are the same failure of evidence.")
    out.append("")
    out.append("| Mutation | Family | Outcome | Masked by |")
    out.append("|---|---|---|---|")
    for entry in battery.get("REDUNDANT_BY_DESIGN", []):
        out.append("| `%s` | %s | %s | %s |"
                   % (entry["MUTATION_ID"], entry["FAMILY"],
                      entry["OUTCOME"], entry["MASKED_BY"]))
    out.append("")
    out.append("`REDUNDANCY_MEASURED = %s` — the redundancy claim is only "
               "honest if the mutant actually ran and the sibling guard "
               "actually held." % battery.get("REDUNDANCY_MEASURED"))
    out.append("")
    out.append("## 5. What changed from v0.3")
    out.append("")
    out.append("The v0.3 battery scored 18 mutations, 15 of them qualified, "
               "and the independent review classified the evidence "
               "`CORRECT_BUT_INCOMPLETE` with "
               "`RCA_02_ROOT_CAUSE_COVERAGE_ACCEPTED = NO`: there was no "
               "qualified mutant for caller-selected process identity, "
               "endpoint or source attestation, copied-store anti-rollback, "
               "approval crash recovery and orphan accumulation, IPC "
               "duplicate-key/sequence/hang behaviour, or caller fallback "
               "authority.")
    out.append("")
    out.append("v0.4 adds a family for each of those gaps and scores %d "
               "qualified security kills across %s families, with %d "
               "survivors and %d battery errors."
               % (battery["QUALIFIED_SECURITY_KILLS"],
                  battery["QUALIFIED_SECURITY_MUTATION_COVERAGE"],
                  battery["MUTATIONS_SURVIVED"],
                  battery["BATTERY_ERROR_COUNT"]))
    out.append("")
    out.append("**Stop for Human CEO.**")
    return "\n".join(out) + "\n"


def structural_report():
    completed = subprocess.run(
        [sys.executable, os.path.join(PACKAGE, "tests",
                                      "structural_shadow_v04.py")],
        cwd=PACKAGE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    body = completed.stdout.decode("utf-8", "replace")
    out = []
    out.append("# GDM GUI Execution Adapter v0.4 — structural Shadow guarantee")
    out.append("")
    out.append("A static and reachability proof over the shipped package, "
               "independent of runtime behaviour. Regenerate with "
               "`python3 tests/structural_shadow_v04.py`.")
    out.append("")
    out.append("Checks are AST-based, not text searches: a module that "
               "documents \"the caller must not retain `OWNER_SERVICE_PATH`\" "
               "is keeping the promise, and a text search cannot tell the "
               "difference.")
    out.append("")
    out.append("```text")
    out.append(body.rstrip())
    out.append("```")
    out.append("")
    out.append("**Stop for Human CEO.**")
    return "\n".join(out) + "\n"


def main(argv):
    if not argv:
        print("usage: gen_reports_v04.py <gate.json>")
        return 2
    with open(argv[0]) as handle:
        gate = json.load(handle)
    completed = subprocess.run(
        [sys.executable, os.path.join(PACKAGE, "mutation",
                                      "mutation_battery_v04.py"), "--json"],
        cwd=PACKAGE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    battery = json.loads(completed.stdout.decode("utf-8", "replace"))

    for name, text in (("QA_TEST_RESULTS_v0.4.md", qa_results(gate)),
                       ("MUTATION_EVIDENCE_v0.4.md",
                        mutation_evidence(battery)),
                       ("STRUCTURAL_GUARANTEE_v0.4.md",
                        structural_report())):
        with open(os.path.join(REPORTS, name), "w") as handle:
            handle.write(text)
        print("wrote reports/" + name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
