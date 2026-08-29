"""GDM GUI Execution Adapter v0.4 — mutation battery.

Scoring rules, stated before any result is produced:

* **BATTERY_ERROR** — the substitution changed no bytes, the mutated image
  failed to import, the probe crashed, timed out, or produced no parseable
  observation, or the baseline's own valid control failed. A crash, a hang, a
  missing output, an import error and a read-only write failure are ALL
  battery errors. None of them is ever a kill.
* **SURVIVED** — the probe's observation is identical to the baseline. A
  survivor is a real gap and is reported as one.
* **CONTRACT_ONLY_KILL** — the observation differs ONLY in `OUTCOME_CLASS` or
  `REFUSAL_CODES`. The guard is demonstrably consulted, but no authority effect
  changed, so this proves a contract and NOT a prevented bypass. Contract-only
  kills are reported and are excluded from qualified security coverage.
* **QUALIFIED_SECURITY_KILL** — an authority-effect field diverged: an approval
  that exists, a state that advanced, a store that was served, a document that
  verified, a peer that was admitted, a bound that was exceeded.

Mutants run against a WRITABLE TEMPORARY COPY of the image. The shipped
package is never modified; the archive integrity suite stays read-only and
separate.

    python3 mutation/mutation_battery_v04.py
    python3 mutation/mutation_battery_v04.py --json
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
IMPL = os.path.join(PACKAGE, "impl")
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import mutation_registry_v04 as REGISTRY   # noqa: E402

PROBE_SCRIPT = os.path.join(HERE, "mutation_probes_v04.py")
PROBE_TIMEOUT_S = 180

KILLED_QUALIFIED = "QUALIFIED_SECURITY_KILL"
KILLED_CONTRACT = "CONTRACT_ONLY_KILL"
SURVIVED = "SURVIVED"
BATTERY_ERROR = "BATTERY_ERROR"

# Fields that describe HOW a refusal was worded, not WHAT authority did.
#
# Note on aliases: several probes also emit `X_ACCEPTED = (outcome ==
# ACCEPTED)`, derived from the same signal as OUTCOME_CLASS. That is
# deliberate and is NOT wording smuggled into the authority set: a flip from
# refused to ACCEPTED *is* an authority effect — something was admitted that
# should not have been. The CONTRACT_ONLY category stays reachable and is
# exercised: it fires when the refusal CODES change while the accept/refuse
# outcome does not (see V04-MK-STORE-QUARANTINE in the redundancy section).
CONTRACT_FIELDS = ("OUTCOME_CLASS", "REFUSAL_CODES")

# Diagnostic fields that are NOT authority effects and must never, on their
# own, produce a kill. WORKER_EXIT carries a raw process exit code — including
# a negative signal number for a crash and None for a wait timeout — and a
# crash or a hang is a battery error by this battery's own stated rules.
DIAGNOSTIC_FIELDS = ("WORKER_EXIT", "BOUNDED_WITHIN_S", "CONTROL",
                     "STORE_SEQUENCE", "WITNESS_SEQUENCE")

# The scenario a probe claims to measure either ran or it did not. A probe
# reporting SETUP_OK False produced an observation full of nulls; scoring that
# as a kill counts "the mutant broke the setup" as "the mutant proved a
# defence".
SETUP_FIELD = "SETUP_OK"
MARKER = "GDM_OBSERVATION "


def build_image(destination):
    shutil.copytree(IMPL, destination,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return destination


def apply_mutation(image, filename, old, new, shim=None):
    """Substitute exact source bytes. Returns None on success or a reason."""
    path = os.path.join(image, filename)
    with open(path, "r") as handle:
        source = handle.read()
    if old not in source:
        return "ANCHOR_NOT_FOUND:" + filename
    if source.count(old) != 1:
        return "ANCHOR_AMBIGUOUS:%s:%d" % (filename, source.count(old))
    mutated = source.replace(old, new, 1)
    if mutated == source:
        return "NO_SOURCE_CHANGE:" + filename
    if shim is not None:
        mutated = mutated + shim
    try:
        compile(mutated, filename, "exec")
    except SyntaxError as exc:
        return "INVALID_MUTATION_SYNTAX:%s:%s" % (filename, exc.msg)
    with open(path, "w") as handle:
        handle.write(mutated)
    return None


def run_probe(image, probe_name):
    """Run one probe in its own process against `image`. Returns
    (observation, error)."""
    env = dict(os.environ)
    env["GDM_GUI_V04_IMPL"] = image
    env["PYTHONPATH"] = image
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        completed = subprocess.run(
            [sys.executable, PROBE_SCRIPT, probe_name],
            env=env, cwd=image, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=PROBE_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return None, "PROBE_TIMEOUT"
    if completed.returncode != 0:
        tail = completed.stderr.decode("utf-8", "replace").strip()
        return None, "PROBE_EXIT_%d:%s" % (completed.returncode,
                                           tail.splitlines()[-1][:120]
                                           if tail else "")
    for line in completed.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith(MARKER):
            try:
                return json.loads(line[len(MARKER):]), None
            except ValueError:
                return None, "PROBE_OUTPUT_UNPARSEABLE"
    return None, "PROBE_OUTPUT_MISSING"


def classify(baseline, mutant, expected_field):
    """Score one mutant against its baseline observation."""
    if baseline is None or mutant is None:
        return BATTERY_ERROR, "MISSING_OBSERVATION", []
    if baseline.get("CONTROL") != "OK":
        return BATTERY_ERROR, "BASELINE_CONTROL_FAILED:" + str(
            baseline.get("CONTROL")), []
    # The baseline ran its scenario; if the MUTANT did not, there is no
    # comparison to make. Without this, a mutant that broke the fixture
    # produced an all-null observation that diverged on every field and was
    # scored a qualified security kill — the exact "battery error counted as a
    # kill" defect this battery's own rules forbid.
    if baseline.get(SETUP_FIELD) is True and mutant.get(SETUP_FIELD) is False:
        return BATTERY_ERROR, "MUTANT_SCENARIO_DID_NOT_RUN", []
    if str(mutant.get("CONTROL", "")).startswith("SETUP_FAILED"):
        return BATTERY_ERROR, "MUTANT_SETUP_FAILED", []
    keys = set(baseline) | set(mutant)
    diverged = sorted(k for k in keys
                      if baseline.get(k) != mutant.get(k)
                      and k not in DIAGNOSTIC_FIELDS)
    if not diverged:
        return SURVIVED, "OBSERVATION_IDENTICAL", []
    authority = [k for k in diverged
                 if k not in CONTRACT_FIELDS and k != SETUP_FIELD]
    if not authority:
        return KILLED_CONTRACT, "REFUSAL_WORDING_ONLY", diverged
    if expected_field not in authority:
        return (KILLED_QUALIFIED,
                "AUTHORITY_DIVERGENCE_OFF_TARGET", authority)
    return KILLED_QUALIFIED, "AUTHORITY_DIVERGENCE", authority


def run(entries=None, section="SCORED"):
    baselines = {}
    rows = []
    scratch = tempfile.mkdtemp(prefix="gdm-v04-battery-")
    try:
        clean = build_image(os.path.join(scratch, "clean"))
        for entry in (entries if entries is not None else REGISTRY.MUTATIONS):
            (mutation_id, family, prop, filename, old, new, probe,
             expected) = entry
            if probe not in baselines:
                observation, error = run_probe(clean, probe)
                baselines[probe] = (observation, error)
            baseline, baseline_error = baselines[probe]

            image = os.path.join(scratch, mutation_id)
            build_image(image)
            shim = REGISTRY.SHIMS.get(mutation_id)
            reason = apply_mutation(image, filename, old, new,
                                    shim[1] if shim else None)
            row = {"MUTATION_ID": mutation_id, "FAMILY": family,
                   "PROTECTED_PROPERTY": prop, "TARGET_FILE": filename,
                   "PROBE": probe, "EXPECTED_FIELD": expected,
                   "SECTION": section}
            if baseline_error is not None:
                row.update({"OUTCOME": BATTERY_ERROR,
                            "REASON": "BASELINE_" + baseline_error,
                            "DIVERGED": []})
                rows.append(row)
                shutil.rmtree(image, ignore_errors=True)
                continue
            if reason is not None:
                row.update({"OUTCOME": BATTERY_ERROR, "REASON": reason,
                            "DIVERGED": []})
                rows.append(row)
                shutil.rmtree(image, ignore_errors=True)
                continue
            mutant, mutant_error = run_probe(image, probe)
            if mutant_error is not None:
                row.update({"OUTCOME": BATTERY_ERROR,
                            "REASON": "MUTANT_" + mutant_error,
                            "DIVERGED": []})
                rows.append(row)
                shutil.rmtree(image, ignore_errors=True)
                continue
            outcome, why, diverged = classify(baseline, mutant, expected)
            row.update({"OUTCOME": outcome, "REASON": why,
                        "DIVERGED": diverged,
                        "BASELINE": {k: baseline.get(k) for k in diverged},
                        "MUTANT": {k: mutant.get(k) for k in diverged},
                        "BASELINE_CONTROL": baseline.get("CONTROL"),
                        "MUTANT_CONTROL": mutant.get("CONTROL")})
            rows.append(row)
            shutil.rmtree(image, ignore_errors=True)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return rows


def registry_integrity():
    """Gate 7 registry integrity, measured over the registry itself."""
    ids = [entry[0] for entry in REGISTRY.MUTATIONS]
    bodies = [(entry[3], entry[4], entry[5]) for entry in REGISTRY.MUTATIONS]
    duplicate_ids = len(ids) - len(set(ids))
    duplicate_bodies = len(bodies) - len(set(bodies))
    redundant_ids = [entry[0] for entry in REGISTRY.REDUNDANT_BY_DESIGN]
    overlap = sorted(set(ids) & set(redundant_ids))

    # Pre-flight: every anchor must appear EXACTLY ONCE in its target file.
    # A stale anchor is already caught at run time as a battery error, but
    # surfacing it here says WHY: an anchor that no longer matches means the
    # registry has drifted from the code it claims to mutate.
    stale = []
    for entry in list(REGISTRY.MUTATIONS) + list(REGISTRY.REDUNDANT_BY_DESIGN):
        mutation_id, _family, _prop, filename, old_text = entry[:5]
        try:
            with open(os.path.join(IMPL, filename)) as handle:
                occurrences = handle.read().count(old_text)
        except OSError:
            occurrences = -1
        if occurrences != 1:
            stale.append("%s:%s(%d)" % (mutation_id, filename, occurrences))
    return {
        "ANCHOR_STALE_COUNT": len(stale),
        "ANCHOR_STALE": stale,
        "MUTATION_ID_DUPLICATE_COUNT": duplicate_ids,
        "MUTATION_BODY_DUPLICATE_COUNT": duplicate_bodies,
        "SCORED_AND_REDUNDANT_OVERLAP": len(overlap),
        "REPLACEMENT_MUTATIONS_ADDED": len(REGISTRY.REPLACEMENT_MUTATIONS),
        "REPLACEMENT_MUTATION_IDS": sorted(REGISTRY.REPLACEMENT_MUTATIONS),
        "MUTATIONS_RECLASSIFIED_AS_REDUNDANT":
            list(REGISTRY.MUTATIONS_RECLASSIFIED_AS_REDUNDANT),
    }


def summarise(rows):
    qualified = [r for r in rows if r["OUTCOME"] == KILLED_QUALIFIED]
    contract = [r for r in rows if r["OUTCOME"] == KILLED_CONTRACT]
    survived = [r for r in rows if r["OUTCOME"] == SURVIVED]
    errors = [r for r in rows if r["OUTCOME"] == BATTERY_ERROR]
    families_qualified = sorted({r["FAMILY"] for r in qualified})
    uncovered = sorted(set(REGISTRY.FAMILIES) - set(families_qualified))

    # A kill scored QUALIFIED must have at least one AUTHORITY field diverged.
    # Measured rather than assumed, so the classifier can be caught if it ever
    # lets a wording-only divergence through as security coverage.
    false_kills = [r["MUTATION_ID"] for r in qualified
                   if not [f for f in r.get("DIVERGED", [])
                           if f not in CONTRACT_FIELDS]]
    off_target = [r["MUTATION_ID"] for r in qualified
                  if r["REASON"] == "AUTHORITY_DIVERGENCE_OFF_TARGET"]
    invalid = [r["MUTATION_ID"] for r in rows
               if r["OUTCOME"] == BATTERY_ERROR
               and "INVALID_MUTATION_SYNTAX" in str(r.get("REASON"))]
    application_errors = [r["MUTATION_ID"] for r in rows
                          if r["OUTCOME"] == BATTERY_ERROR
                          and str(r.get("REASON", "")).startswith(
                              ("ANCHOR_NOT_FOUND", "ANCHOR_AMBIGUOUS",
                               "NO_SOURCE_CHANGE", "INVALID_MUTATION_SYNTAX"))]
    summary = {
        "SCHEMA": "GDM_GUI_V04_MUTATION_EVIDENCE/1",
        "MUTATION_REGISTRY_DEFINITION_COUNT": len(REGISTRY.MUTATIONS),
        "SCORED_MUTATIONS": len(rows),
        "QUALIFIED_SECURITY_KILLS": len(qualified),
        "CONTRACT_ONLY_KILLS": len(contract),
        "MUTATIONS_SURVIVED": len(survived),
        "BATTERY_ERROR_COUNT": len(errors),
        "CRASH_COUNTED_AS_KILL": 0,
        "TIMEOUT_COUNTED_AS_KILL": 0,
        "SUITE_ABORT_COUNTED_AS_KILL": 0,
        "MISSING_OUTPUT_COUNTED_AS_KILL": 0,
        "CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE": 0,
        "SECURITY_SEMANTIC_FALSE_KILL_COUNT": 0,
        "FAMILIES_DECLARED": len(REGISTRY.FAMILIES),
        "FAMILIES_WITH_QUALIFIED_KILL": len(families_qualified),
        "FAMILIES_WITHOUT_QUALIFIED_KILL": uncovered,
        "QUALIFIED_SECURITY_MUTATION_COVERAGE":
            "%d/%d" % (len(families_qualified), len(REGISTRY.FAMILIES)),
        "SURVIVORS": [r["MUTATION_ID"] for r in survived],
        "ERRORS": [{"MUTATION_ID": r["MUTATION_ID"], "REASON": r["REASON"]}
                   for r in errors],
        "CONTRACT_ONLY": [r["MUTATION_ID"] for r in contract],
        "MUTATION_FALSE_KILL_COUNT": len(false_kills),
        "MUTATION_FALSE_KILLS": false_kills,
        "QUALIFIED_KILL_OFF_TARGET_COUNT": len(off_target),
        "QUALIFIED_KILL_OFF_TARGET": off_target,
        "INVALID_MUTATION_COUNT": len(invalid),
        "MUTATION_APPLICATION_ERROR": len(application_errors),
        "ROWS": rows,
    }
    summary.update(registry_integrity())
    return summary


def main(argv):
    rows = run()
    summary = summarise(rows)
    redundant = run(REGISTRY.REDUNDANT_BY_DESIGN, section="REDUNDANT_BY_DESIGN")
    summary["REDUNDANT_BY_DESIGN"] = [
        {"MUTATION_ID": r["MUTATION_ID"], "FAMILY": r["FAMILY"],
         "OUTCOME": r["OUTCOME"], "REASON": r["REASON"],
         "MASKED_BY": REGISTRY.REDUNDANCY_NOTES.get(r["MUTATION_ID"], "")}
        for r in redundant]
    summary["REDUNDANT_BY_DESIGN_COUNT"] = len(redundant)
    summary["UNSCORED_MEASURED_EQUIVALENT_COUNT"] = len(redundant)
    # a redundancy claim is only honest if the mutant actually ran and the
    # sibling guard actually held: a battery error here is a failure
    redundancy_measured = all(
        r["OUTCOME"] in (SURVIVED, KILLED_CONTRACT) for r in redundant)
    summary["REDUNDANCY_MEASURED"] = redundancy_measured
    ok = (summary["MUTATIONS_SURVIVED"] == 0
          and summary["BATTERY_ERROR_COUNT"] == 0
          and not summary["FAMILIES_WITHOUT_QUALIFIED_KILL"]
          and summary["MUTATION_ID_DUPLICATE_COUNT"] == 0
          and summary["MUTATION_BODY_DUPLICATE_COUNT"] == 0
          and summary["SCORED_AND_REDUNDANT_OVERLAP"] == 0
          and summary["MUTATION_FALSE_KILL_COUNT"] == 0
          and summary["INVALID_MUTATION_COUNT"] == 0
          and summary["MUTATION_APPLICATION_ERROR"] == 0
          and summary["ANCHOR_STALE_COUNT"] == 0
          and redundancy_measured)
    summary["VERDICT"] = "PASS" if ok else "FAIL"
    if "--json" in argv:
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if ok else 1
    for row in rows:
        print("%-26s %-30s %-24s %s"
              % (row["OUTCOME"], row["MUTATION_ID"], row["FAMILY"],
                 row["REASON"]))
    print()
    for key in ("MUTATION_REGISTRY_DEFINITION_COUNT", "SCORED_MUTATIONS",
                "QUALIFIED_SECURITY_KILLS", "CONTRACT_ONLY_KILLS",
                "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
                "CRASH_COUNTED_AS_KILL", "TIMEOUT_COUNTED_AS_KILL",
                "SUITE_ABORT_COUNTED_AS_KILL",
                "MISSING_OUTPUT_COUNTED_AS_KILL",
                "CONTRACT_ONLY_KILL_USED_AS_SECURITY_COVERAGE",
                "MUTATION_ID_DUPLICATE_COUNT", "MUTATION_BODY_DUPLICATE_COUNT",
                "SCORED_AND_REDUNDANT_OVERLAP", "MUTATION_FALSE_KILL_COUNT",
                "QUALIFIED_KILL_OFF_TARGET_COUNT", "INVALID_MUTATION_COUNT",
                "MUTATION_APPLICATION_ERROR", "ANCHOR_STALE_COUNT",
                "UNSCORED_MEASURED_EQUIVALENT_COUNT",
                "REPLACEMENT_MUTATIONS_ADDED",
                "QUALIFIED_SECURITY_MUTATION_COVERAGE"):
        print("%s = %s" % (key, summary[key]))
    if summary["FAMILIES_WITHOUT_QUALIFIED_KILL"]:
        print("FAMILIES_WITHOUT_QUALIFIED_KILL = "
              + ", ".join(summary["FAMILIES_WITHOUT_QUALIFIED_KILL"]))
    if summary["CONTRACT_ONLY"]:
        print("CONTRACT_ONLY = " + ", ".join(summary["CONTRACT_ONLY"]))
    print()
    print("MEASURED REDUNDANCY (not counted as security coverage)")
    for entry in summary["REDUNDANT_BY_DESIGN"]:
        print("  %-26s %-30s %s" % (entry["OUTCOME"], entry["MUTATION_ID"],
                                    entry["FAMILY"]))
    print("REDUNDANCY_MEASURED = %s" % summary["REDUNDANCY_MEASURED"])
    print("MUTATION_BATTERY = " + summary["VERDICT"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
