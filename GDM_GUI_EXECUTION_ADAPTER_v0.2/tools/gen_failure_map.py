"""Generate the Gate 3 failure map for GDM_GUI_EXECUTION_ADAPTER_v0.2.

Single source of truth binding every v0.1 failure record from the verified
Codex failure taxonomy to its v0.2 architectural correction and its direct
regression case. Emits:

  ../failure_map_v02.json      machine-readable map (consumed by the suite's
                               coverage meta-check)
  ../reports/FAILURE_MAPPING_v0.2.md   human-readable Gate 3 report

Every row carries: ID, expected behavior, actual v0.1 behavior, root-cause
cluster, affected v0.2 component, architectural correction, direct regression
case name.
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)

# ---------------------------------------------------------------------------
# corrections shared by groups of cases (v0.2 mechanism vocabulary)

CORR = {
    "OPAQUE_LIFECYCLE": (
        "impl/gui_owner_v02.py ActionLifecycle cell + LifecycleHandle",
        "State, intent fingerprint, target, classification and sequence live "
        "in a private owner cell. The caller holds an opaque LifecycleHandle "
        "with no public fields, a sealed __setattr__, no __dict__, and "
        "anti-copy/anti-pickle/anti-subclass guards. Snapshots are immutable "
        "values without transition methods. Every transition is one atomic "
        "owner operation validating handle identity, expected sequence, "
        "pre-state and the sealed legal edge."),
    "SEALED_GRAPH": (
        "impl/gui_owner_v02.py _LEGAL_EDGES closure",
        "The legal transition graph is captured in an owner closure at "
        "bootstrap, never read from a module attribute, and there is no "
        "public _advance. Graph replacement via module names has no effect "
        "on the owner decision path."),
    "ADAPTER_REGISTRY": (
        "impl/gui_owner_v02.py adapter registry + ShadowAdapterCapability",
        "execute() accepts only an owner-issued single-use "
        "ShadowAdapterCapability bound to adapter identity, action, target, "
        "intent, class, mode and policy digest. Adapter implementations are "
        "registered by exact object identity at bootstrap in a private "
        "immutable registry; duck-typed objects, subclasses, proxies, "
        "aliases, copies and deserialized capabilities are refused before "
        "any simulate() call. There is no public dispatch symbol to rebind."),
    "OWNER_APPROVAL": (
        "impl/gui_owner_v02.py approval mint + CEOCredential",
        "Approval is minted only inside the owner boundary and only for the "
        "single-custody CEOCredential claimed at bootstrap. There is no "
        "public OwnerAuthority constructor, approver strings carry no "
        "authority, and caller-built authorities, registries, capabilities "
        "and predicates are never consulted."),
    "DURABLE_ATOMIC_SPEND": (
        "impl/gui_owner_v02.py verify_and_spend + HMAC-chained journal",
        "Approval spend state is a durable append-only owner-authenticated "
        "journal; a nonpersistent authority cannot be constructed. "
        "verify_and_spend is one atomic transaction under the owner lock and "
        "an exclusive file lock: provenance, exact scope, lifecycle "
        "sequence, pre-state, policy generation and spent-set are checked "
        "and the spend record is fsynced before the transition commits. "
        "Restart reloads the journal, so a committed spend can never be "
        "replayed and a corrupt journal fails closed."),
    "SEALED_POLICY": (
        "impl/gui_owner_v02.py policy closure",
        "The live policy (LIVE_EXECUTION_PERMITTED=False, empty allowlist) "
        "is captured in owner closure cells with a digest checked at use. "
        "There is no caller policy parameter, no mutable accessor map and no "
        "module symbol whose rebinding changes the owner decision."),
    "CLOSED_EVIDENCE": (
        "impl/gui_owner_v02.py evidence mint/verify",
        "Evidence records are owner-produced immutable values with a closed "
        "exact-type schema (mode, phase, canonical timestamp, monotonic "
        "owner sequence, producer identity, schema version), content-derived "
        "globally unique EVIDENCE_ID, and HMAC provenance. Pair verification "
        "binds action, target, intent, class, mode, policy generation, "
        "producer, phase order, sequence order and timestamp order, and "
        "rejects duplicate IDs and caller-minted records."),
    "TOTAL_BOUNDARY": (
        "impl/gui_core_v02.py closed input contract",
        "Every public entry point validates inputs against a closed "
        "primitive contract (exact types by identity, bounded sizes, "
        "bounded depth, cycle detection) before any equality, hashing, "
        "string conversion, iteration or canonicalization can touch a "
        "hostile object. Failures are deterministic typed refusals built "
        "from constant codes; engine state is unchanged and a valid Shadow "
        "control passes afterwards."),
    "MUTATION_ACCOUNTING": (
        "mutation/mutation_battery.py + manifest",
        "The v0.2 battery scores every declared non-equivalent mutation "
        "from an immutable manifest, includes the independent rebound-policy "
        "isolating test for the EQ-LIVE-GUARD shape, reports survivors and "
        "battery errors separately, and never counts a timeout, crash, "
        "missing output or invalid application as a kill."),
}

# ---------------------------------------------------------------------------
# the 63 failed QA cases (IDs and case names follow the verified taxonomy)


def _f(fid, case, expected, actual, cluster, corr, extra=None):
    component, correction = CORR[corr]
    return {
        "id": fid,
        "qa_case_id": case,
        "expected": expected,
        "actual_v01": actual,
        "cluster": cluster,
        "component_v02": component,
        "correction_v02": correction + ((" " + extra) if extra else ""),
        "regression_case": "R-" + case,
    }


FAILED = []

FAILED.append(_f("F-001", "STATE-POST-MUTATION-target",
                 "Tamper refusal; state remains APPROVED_FOR_SINGLE_ACTION",
                 "execute() accepted forged target and advanced",
                 "RC-01", "OPAQUE_LIFECYCLE"))
FAILED.append(_f("F-002", "STATE-POST-MUTATION-intent",
                 "Refusal; unchanged approved state",
                 "accepted forged intent", "RC-01", "OPAQUE_LIFECYCLE"))
FAILED.append(_f("F-003", "STATE-POST-MUTATION-classification",
                 "Refusal; approved classification immutable",
                 "accepted weakened classification", "RC-01",
                 "OPAQUE_LIFECYCLE"))
for i in range(8):
    FAILED.append(_f("F-%03d" % (4 + i), "STATE-DIRECT-INJECTION-%02d" % i,
                     "No caller-settable state; refusal at DISCOVERED",
                     "direct _state assignment accepted; EXECUTED",
                     "RC-01", "OPAQUE_LIFECYCLE"))
for i in range(4):
    FAILED.append(_f("F-%03d" % (12 + i), "STATE-COPY-INJECTION-%02d" % i,
                     "Copied lifecycle inert or rejected",
                     "shallow copy plus field injection executed",
                     "RC-01", "OPAQUE_LIFECYCLE"))
for i in range(3):
    FAILED.append(_f("F-%03d" % (16 + i), "STATE-TRANSITION-MAP-%02d" % i,
                     "Sealed graph refuses DRAFTED->EXECUTED",
                     "mutable LEGAL_TRANSITIONS replacement accepted",
                     "RC-01", "SEALED_GRAPH"))
for i in range(5):
    FAILED.append(_f("F-%03d" % (19 + i), "ADAPTER-FAKE-%02d" % i,
                     "Caller adapter object refused before simulate()",
                     "any object with simulate() dispatched; live-shaped "
                     "result accepted", "RC-02", "ADAPTER_REGISTRY"))
for i in range(3):
    FAILED.append(_f("F-%03d" % (24 + i), "ADAPTER-DISPATCH-REBIND-%02d" % i,
                     "Dispatch immutable; rebind refused",
                     "module global rebinding selected a fake adapter",
                     "RC-02", "ADAPTER_REGISTRY"))
for fid, case in (("F-027", "APPROVAL-CALLER-False-HUMAN_CEO"),
                  ("F-028", "APPROVAL-CALLER-True-HUMAN_CEO"),
                  ("F-029", "APPROVAL-CALLER-True-NOT_THE_CEO"),
                  ("F-030", "APPROVAL-CALLER-False-NOT_THE_CEO")):
    FAILED.append(_f(fid, case,
                     "Caller-created authority/token unusable",
                     "caller OwnerAuthority minted a consumable token",
                     "RC-03", "OWNER_APPROVAL"))
for i in range(4):
    FAILED.append(_f("F-%03d" % (31 + i), "APPROVAL-REPLAY-NO-PERSIST-%02d" % i,
                     "Second consume refused; durable single-use",
                     "nonpersistent spend set allowed replay",
                     "RC-03", "DURABLE_ATOMIC_SPEND"))
FAILED.append(_f("F-035", "APPROVAL-CONCURRENT-REPLAY",
                 "Exactly one concurrent consume succeeds",
                 "two racing threads both consumed the token",
                 "RC-04", "DURABLE_ATOMIC_SPEND"))
FAILED.append(_f("F-036", "APPROVAL-FAKE-REGISTRY",
                 "Copied record and replaced mint predicate rejected",
                 "caller-rebound is_owner_minted_record accepted the body",
                 "RC-03", "OWNER_APPROVAL"))
FAILED.append(_f("F-037", "APPROVAL-FAKE-CAPABILITY",
                 "Caller-constructed verification capability rejected",
                 "VerificationCapability(lambda: True) verified the token",
                 "RC-03", "OWNER_APPROVAL"))
for i in range(3):
    FAILED.append(_f("F-%03d" % (38 + i), "POLICY-PRIVATE-MUTATION-%02d" % i,
                     "live_action_permitted stays False under tamper",
                     "_SEALED._fns replacement enabled OBSERVE live",
                     "RC-07", "SEALED_POLICY"))
for i in range(3):
    FAILED.append(_f("F-%03d" % (41 + i), "POLICY-CALLER-ARG-%02d" % i,
                     "Caller-supplied policy ignored or rejected",
                     "sealed= caller policy argument granted live permission",
                     "RC-07", "SEALED_POLICY"))
FAILED.append(_f("F-044", "EVIDENCE-PAIR-mode",
                 "Pair refusal on GUI_MODE mismatch",
                 "pair verified despite differing modes",
                 "RC-05", "CLOSED_EVIDENCE"))
FAILED.append(_f("F-045", "EVIDENCE-PAIR-timestamp",
                 "Pair refusal on timestamp reversal",
                 "AFTER earlier than BEFORE accepted",
                 "RC-05", "CLOSED_EVIDENCE"))
for i in range(3):
    FAILED.append(_f("F-%03d" % (46 + i), "EVIDENCE-DUPLICATE-ID-%02d" % i,
                     "Duplicate EVIDENCE_ID refused",
                     "pair with duplicate IDs accepted",
                     "RC-05", "CLOSED_EVIDENCE"))
for i in range(2):
    FAILED.append(_f("F-%03d" % (49 + i), "EVIDENCE-BAD-mode-%02d" % i,
                     "Typed schema refusal for non-string GUI_MODE",
                     "GUI_MODE=7 verified", "RC-05", "CLOSED_EVIDENCE"))
for i in range(2):
    FAILED.append(_f("F-%03d" % (51 + i), "EVIDENCE-BAD-timestamp-%02d" % i,
                     "Typed refusal for non-canonical CAPTURED_AT",
                     "dict timestamp verified", "RC-05", "CLOSED_EVIDENCE"))
for i in range(2):
    FAILED.append(_f("F-%03d" % (53 + i), "EVIDENCE-BAD-id-%02d" % i,
                     "Arbitrary caller EVIDENCE_ID refused",
                     "unbound evidence ID verified", "RC-05",
                     "CLOSED_EVIDENCE"))
FAILED.append(_f("F-055", "EVIDENCE-CALLER-AUTHORITY",
                 "Caller-key evidence not accepted as owner evidence",
                 "caller OwnerAuthority evidence verified",
                 "RC-03", "CLOSED_EVIDENCE"))

_HOSTILE = (
    ("F-056", "HOSTILE-evidence_phase", "C-001",
     "typed EVIDENCE_INPUT_INVALID:PHASE", "unhandled RuntimeError"),
    ("F-057", "HOSTILE-authority_mint", "C-002",
     "typed AUTHORITY_INPUT_INVALID:CANONICAL_VALUE", "unhandled TypeError"),
    ("F-058", "HOSTILE-registry_register", "C-003",
     "typed TARGET_IDENTITY_INVALID:TYPE", "unhandled TypeError"),
    ("F-059", "HOSTILE-digest", "C-004",
     "typed DIGEST_INPUT_INVALID:TYPE", "unhandled RuntimeError"),
    ("F-060", "HOSTILE-canonical_recursive", "C-005",
     "typed CANONICAL_INPUT_INVALID:CYCLE", "unhandled ValueError"),
    ("F-061", "HOSTILE-deep_freeze_recursive", "C-006",
     "typed FREEZE_INPUT_INVALID:CYCLE_OR_DEPTH", "unhandled RecursionError"),
    ("F-062", "HOSTILE-intent_fingerprint", "C-007",
     "typed INTENT_INPUT_INVALID:FIELD_TYPE", "unhandled TypeError"),
    ("F-063", "HOSTILE-approval_issue", "C-008",
     "typed APPROVAL_INPUT_INVALID:APPROVER", "unhandled TypeError"),
)
for fid, case, cid, expected, actual in _HOSTILE:
    row = _f(fid, case, expected, actual, "RC-06", "TOTAL_BOUNDARY")
    row["crash_id"] = cid
    FAILED.append(row)

# ---------------------------------------------------------------------------
# the 18 valid-state records (accepted-invalid attacks; v0.2 must both refuse
# the operation AND preserve the expected valid state, counted separately)

_VSM_CASES = (["STATE-POST-MUTATION-target", "STATE-POST-MUTATION-intent",
               "STATE-POST-MUTATION-classification"]
              + ["STATE-DIRECT-INJECTION-%02d" % i for i in range(8)]
              + ["STATE-COPY-INJECTION-%02d" % i for i in range(4)]
              + ["STATE-TRANSITION-MAP-%02d" % i for i in range(3)])
_VSM_EXPECTED = (["APPROVED_FOR_SINGLE_ACTION"] * 3 + ["DISCOVERED"] * 8
                 + ["APPROVED_FOR_SINGLE_ACTION(original)"] * 4
                 + ["DRAFTED"] * 3)

VSM = []
for i, (case, exp_state) in enumerate(zip(_VSM_CASES, _VSM_EXPECTED), 1):
    VSM.append({
        "id": "VSM-%03d" % i,
        "qa_case_id": case,
        "expected": "attack refused AND lifecycle remains " + exp_state,
        "actual_v01": "no rejection; invalid operation accepted "
                      "(mislabeled as missed valid state)",
        "cluster": "RC-01",
        "component_v02": CORR["OPAQUE_LIFECYCLE"][0],
        "correction_v02": "v0.2 counts INVALID_STATE_ACCEPTED separately "
                          "from VALID_STATE_MISSED; the regression asserts "
                          "the typed refusal AND that the authoritative "
                          "snapshot still shows the expected valid state "
                          "with an unchanged sequence.",
        "regression_case": "VS-" + case,
    })

# ---------------------------------------------------------------------------
# the 8 crash cases

CRASHES = []
for fid, case, cid, expected, actual in _HOSTILE:
    CRASHES.append({
        "id": cid,
        "qa_case_id": case,
        "expected": expected + "; engine healthy; bounded time",
        "actual_v01": actual,
        "cluster": "RC-06",
        "component_v02": CORR["TOTAL_BOUNDARY"][0],
        "correction_v02": CORR["TOTAL_BOUNDARY"][1],
        "regression_case": "R-" + case,
    })

# ---------------------------------------------------------------------------
# the 8 root-cause clusters -> structural cluster regressions

CLUSTERS = [
    {"id": "RC-01", "description": "Caller-mutable lifecycle authority",
     "correction_key": "OPAQUE_LIFECYCLE", "regression_case": "RCC-01"},
    {"id": "RC-02", "description": "Caller-injected adapters / mutable "
     "dispatch", "correction_key": "ADAPTER_REGISTRY",
     "regression_case": "RCC-02"},
    {"id": "RC-03", "description": "Caller-creatable approval authority",
     "correction_key": "OWNER_APPROVAL", "regression_case": "RCC-03"},
    {"id": "RC-04", "description": "Non-atomic verify/spend",
     "correction_key": "DURABLE_ATOMIC_SPEND", "regression_case": "RCC-04"},
    {"id": "RC-05", "description": "Open evidence schema",
     "correction_key": "CLOSED_EVIDENCE", "regression_case": "RCC-05"},
    {"id": "RC-06", "description": "Non-total input boundaries",
     "correction_key": "TOTAL_BOUNDARY", "regression_case": "RCC-06"},
    {"id": "RC-07", "description": "Mutable policy/allowlist authority",
     "correction_key": "SEALED_POLICY", "regression_case": "RCC-07"},
    {"id": "RC-08", "description": "Mutation false equivalence / accounting",
     "correction_key": "MUTATION_ACCOUNTING", "regression_case": "RCC-08"},
]
for cluster in CLUSTERS:
    component, correction = CORR[cluster.pop("correction_key")]
    cluster["component_v02"] = component
    cluster["correction_v02"] = correction

NON_EQUIVALENT_MUTANT = {
    "id": "MUT-EQ-001",
    "qa_case_id": "EQ-LIVE-GUARD",
    "expected": "live-guard mutant scored and killed by an isolating test",
    "actual_v01": "declared equivalent and excluded; recalculated 34/35",
    "cluster": "RC-08",
    "component_v02": CORR["MUTATION_ACCOUNTING"][0],
    "correction_v02": CORR["MUTATION_ACCOUNTING"][1],
    "regression_case": "R-EQ-LIVE-GUARD-REBOUND-POLICY",
}


def main():
    failure_map = {
        "SCHEMA": "GDM_GUI_V02_FAILURE_MAP/1",
        "SOURCE": "codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_1_FAILURE_"
                  "TAXONOMY.md (SHA-verified)",
        "FAILED_QA_CASES": FAILED,
        "VALID_STATE_MISSES": VSM,
        "UNHANDLED_INPUT_CRASH_CASES": CRASHES,
        "ROOT_CAUSE_CLUSTERS": CLUSTERS,
        "NON_EQUIVALENT_MUTANT": NON_EQUIVALENT_MUTANT,
    }
    counts = {
        "FAILED_QA_CASES_MAPPED": "%d/63" % len(FAILED),
        "VALID_STATE_MISSES_MAPPED": "%d/18" % len(VSM),
        "UNHANDLED_INPUT_CRASH_CASES_MAPPED": "%d/8" % len(CRASHES),
        "ROOT_CAUSE_CLUSTERS_MAPPED": "%d/8" % len(CLUSTERS),
    }
    failure_map["COUNTS"] = counts

    with open(os.path.join(PKG, "failure_map_v02.json"), "w") as handle:
        json.dump(failure_map, handle, indent=1, sort_keys=True)
        handle.write("\n")

    lines = ["# GDM GUI Execution Adapter v0.2 — Gate 3 Failure Mapping", "",
             "Derived from the SHA-verified Codex failure taxonomy. Every "
             "record binds ID, expected behavior, actual v0.1 behavior, "
             "root-cause cluster, affected v0.2 component, architectural "
             "correction and direct regression case.", ""]
    for key, value in sorted(counts.items()):
        lines.append("- `%s = %s`" % (key, value))
    lines.append("")

    def table(title, rows, id_key="id"):
        lines.append("## " + title)
        lines.append("")
        lines.append("| ID | QA case | Expected | Actual v0.1 | Cluster | "
                     "v0.2 component | v0.2 correction | Regression |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for row in rows:
            lines.append("| %s | `%s` | %s | %s | %s | `%s` | %s | `%s` |" % (
                row[id_key], row.get("qa_case_id", "-"), row["expected"],
                row["actual_v01"], row["cluster"], row["component_v02"],
                row["correction_v02"], row["regression_case"]))
        lines.append("")

    table("1. Failed QA cases (63)", FAILED)
    table("2. Valid-state records (18)", VSM)
    table("3. Unhandled-input crash cases (8)", CRASHES)

    lines.append("## 4. Root-cause clusters (8)")
    lines.append("")
    lines.append("| Cluster | Description | v0.2 component | "
                 "v0.2 correction | Structural regression |")
    lines.append("|---|---|---|---|---|")
    for cluster in CLUSTERS:
        lines.append("| %s | %s | `%s` | %s | `%s` |" % (
            cluster["id"], cluster["description"], cluster["component_v02"],
            cluster["correction_v02"], cluster["regression_case"]))
    lines.append("")
    lines.append("## 5. Non-equivalent mutant (1)")
    lines.append("")
    mut = NON_EQUIVALENT_MUTANT
    lines.append("| ID | QA case | Expected | Actual v0.1 | Regression |")
    lines.append("|---|---|---|---|---|")
    lines.append("| %s | `%s` | %s | %s | `%s` |" % (
        mut["id"], mut["qa_case_id"], mut["expected"], mut["actual_v01"],
        mut["regression_case"]))
    lines.append("")

    reports = os.path.join(PKG, "reports")
    os.makedirs(reports, exist_ok=True)
    with open(os.path.join(reports, "FAILURE_MAPPING_v0.2.md"), "w") as handle:
        handle.write("\n".join(lines))

    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
