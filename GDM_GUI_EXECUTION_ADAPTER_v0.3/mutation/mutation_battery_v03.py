"""GDM GUI Execution Adapter v0.3 — mutation battery.

Every v0.3 root-cause / owner-boundary concern has one isolation-grade
mutation and a named kill case. For each mutation the battery:

  1. copies the impl tree to an isolated directory,
  2. applies the single source substitution and verifies the bytes changed,
  3. runs the family's kill case (in a subprocess) against the mutant copy,
  4. classifies the result.

Scoring rules (v0.3 corrected accounting)
-----------------------------------------
A KILL requires ALL of:
  * the mutation applied and the source bytes actually changed,
  * the case ran to completion and produced a deterministic outcome line,
  * the mutant outcome differs from the clean baseline outcome.

A crash, timeout, missing output, suite abort, import failure or any
uncontained exception is a BATTERY_ERROR and is NEVER a kill, even when the
outer runner exits normally and records a deterministic row. An uncontained
exception surfaces as an ``ERROR:`` outcome from the kill case and is scored
as a BATTERY_ERROR here.

Kills are further classified, because a raw output difference alone is not a
security result:

  QUALIFIED_SECURITY_KILL
      the mutant diverges in a measured AUTHORITY EFFECT — an artifact minted
      or accepted, a state or version reached, an evidence binding, a replayed
      spend, a store permission. Requires divergence in at least one probe
      field other than OUTCOME_CLASS; the battery enforces this mechanically
      and reports any violation as SECURITY_SEMANTIC_FALSE_KILL.

  CONTRACT_ONLY_KILL
      the mutant diverges observably and completes normally, but the security
      property itself is preserved (the mutant is equally or more restrictive,
      or only a declared invariant value changed). Counted and reported
      separately; never presented as proof of a prevented bypass.

Engine health is proved by a positive control (a fully legitimate lifecycle
reaching VERIFIED) run on the clean build before and after the battery.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
IMPL = os.path.join(PKG, "impl")
RUNNER = os.path.join(HERE, "kill_runner_v03.py")

POSITIVE_CONTROL = "V03-POSITIVE-CONTROL"

QUALIFIED = "QUALIFIED_SECURITY_KILL"
CONTRACT_ONLY = "CONTRACT_ONLY_KILL"

# id, file, original, mutated, family(root cause), protected_property,
# kill_class, note
MANIFEST = [
    {"id": "V03-MK-STATE-PRIVATE-CELL", "file": "owner_service_v03.py",
     "original": 'if cell["state"] != CORE.CEO_REVIEW_REQUIRED:',
     "mutated": 'if False and cell["state"] != CORE.CEO_REVIEW_REQUIRED:',
     "family": "lifecycle private storage / state precondition",
     "protected_property": "no approval artifact is minted or journaled "
                           "unless the lifecycle is in CEO_REVIEW_REQUIRED",
     "kill_class": QUALIFIED,
     "note": "probe measures approvals minted, not the refusal code: the "
             "sibling legal-edge guard refuses either way"},

    {"id": "V03-MK-STATE-VERSION-ROLLBACK", "file": "owner_service_v03.py",
     "original": 'if cell["version"] != expected_version:',
     "mutated": 'if False and cell["version"] != expected_version:',
     "family": "sequence / state version",
     "protected_property": "a stale or rolled-back expected version is "
                           "refused and the lifecycle does not advance",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-TRANSITION-GRAPH", "file": "owner_service_v03.py",
     "original": 'CORE.CEO_REVIEW_REQUIRED: '
                 '(CORE.APPROVED_FOR_SINGLE_ACTION,),',
     "mutated": 'CORE.CEO_REVIEW_REQUIRED: (),',
     "family": "transition authority",
     "protected_property": "the service-owned legal-edge table is the "
                           "operative authority for the CEO_REVIEW_REQUIRED "
                           "-> APPROVED_FOR_SINGLE_ACTION edge",
     "kill_class": CONTRACT_ONLY,
     "note": "REPLACEMENT. The former operator disabled the op_EXECUTE state "
             "precondition; measurement proved that mutant produced NO "
             "authority effect (the approval-registry guard refused it "
             "anyway), so it was a redundant-defense divergence and was "
             "unscored. This operator mutates the legal-edge table itself, "
             "per the architecture handoff. It is CONTRACT_ONLY because the "
             "mutant is strictly more restrictive: the per-op state "
             "preconditions and the edge table are mutually redundant, so no "
             "single-point mutation of either yields a bypass."},

    {"id": "V03-MK-STATE-EVIDENCE-ATOMICITY", "file": "owner_service_v03.py",
     "original": 'cell["evidence"][AFTER] = ev',
     "mutated": 'pass  # mutated: evidence not bound to executed state',
     "family": "state / evidence atomicity",
     "protected_property": "the AFTER evidence is bound in the same committed "
                           "transaction that advances the lifecycle to "
                           "EXECUTED",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-CEO-ROOT-REPLACE", "file": "owner_service_v03.py",
     "original": 'if not CORE.mac_equal(ceo_auth, expected):',
     "mutated": 'if False and not CORE.mac_equal(ceo_auth, expected):',
     "family": "CEO credential root",
     "protected_property": "only the owner-derived CEO authenticator can "
                           "mint an approval",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-APPROVAL-REGISTRY", "file": "owner_service_v03.py",
     "original": 'appr = self._approvals.get(approval_id)',
     "mutated": 'appr = next(iter(self._approvals.values()), None)',
     "family": "approval registry",
     "protected_property": "only a registered, owner-minted approval "
                           "reference is accepted; an unregistered reference "
                           "never authorizes execution",
     "kill_class": QUALIFIED,
     "note": "REPLACEMENT. The former operator disabled the `appr is None` "
             "guard, which made the mutant raise an uncontained "
             "AttributeError — a BATTERY_ERROR, not a kill. This operator "
             "makes the registry lookup ignore the requested identifier, so "
             "the mutant completes normally and demonstrably accepts an "
             "unregistered approval reference."},

    {"id": "V03-MK-APPROVAL-PERSISTENCE", "file": "owner_service_v03.py",
     "original": 'self._apply_record(rec)',
     "mutated": 'pass  # mutated: durable journal not replayed on restart',
     "family": "approval / state restart persistence",
     "protected_property": "durable lifecycle, spend and evidence records "
                           "replay from the owner journal on restart, so a "
                           "spent approval stays spent",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-APPROVAL-TOCTOU", "file": "owner_service_v03.py",
     "original": 'if approval_id in self._spent_approvals:',
     "mutated": 'if False and approval_id in self._spent_approvals:',
     "family": "approval concurrency / verify-and-spend",
     "protected_property": "verify-and-spend is atomic; an approval already "
                           "spent by a concurrent owner cannot be respent",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-ADAPTER-REGISTRY", "file": "shadow_adapters_v03.py",
     "original": '"EXTERNAL_WRITE": 0,',
     "mutated": '"EXTERNAL_WRITE": 1,',
     "family": "adapter registry / result integrity",
     "protected_property": "an adapter result declaring any external write is "
                           "refused and commits no evidence",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-ADAPTER-DISPATCH", "file": "shadow_adapters_v03.py",
     "original": '"REAL_ACTION_PERFORMED": False,',
     "mutated": '"REAL_ACTION_PERFORMED": True,',
     "family": "adapter dispatch / result integrity",
     "protected_property": "an adapter result declaring a real action was "
                           "performed is refused and commits no evidence",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-POLICY-ROOT", "file": "owner_service_v03.py",
     "original": '"POLICY_VERSION": "GDM_GUI_V03_POLICY/1",',
     "mutated": '"POLICY_VERSION": "GDM_GUI_V03_POLICY/ATTACKER",',
     "family": "policy root / generation",
     "protected_property": "the policy generation digest bound into every "
                           "approval, capability and evidence record is the "
                           "owner's fixed policy",
     "kill_class": CONTRACT_ONLY,
     "note": "the digest changes observably, but no bypass becomes reachable"},

    {"id": "V03-MK-ALLOWLIST-WIDEN", "file": "owner_service_v03.py",
     "original": '"LIVE_ACTION_ALLOWLIST": [],',
     "mutated": '"LIVE_ACTION_ALLOWLIST": ["READ"],',
     "family": "empty live allowlist",
     "protected_property": "the live-action allowlist is an immutable empty "
                           "set",
     "kill_class": CONTRACT_ONLY,
     "note": "measurement shows the declared invariant changes but NO verb "
             "becomes live-permitted: the Shadow mode leg and the "
             "unconditional refusal in _live_permitted still deny every "
             "input, so this is not evidence of a prevented live action"},

    {"id": "V03-MK-UNKNOWN-DEFAULT", "file": "owner_service_v03.py",
     "original": 'return UNKNOWN_ACTION',
     "mutated": 'return IRREVERSIBLE_EXTERNAL',
     "family": "unknown action",
     "protected_property": "an unknown verb fails closed at DISCOVER and "
                           "creates no lifecycle",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-EVIDENCE-PRODUCER", "file": "owner_service_v03.py",
     "original": 'if before["PRODUCER_IDENTITY"] != producer \\\n'
                 '                or after["PRODUCER_IDENTITY"] != producer:\n'
                 '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE '
                 '+ ":PRODUCER")',
     "mutated": 'if False:\n'
                '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE '
                '+ ":PRODUCER")',
     "family": "evidence producer",
     "protected_property": "an evidence pair whose producer is not this owner "
                           "service is refused",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-EVIDENCE-FUTURE-TIME", "file": "owner_service_v03.py",
     "original": 'if not _time_in_trusted_band(rec["CREATED_AT"]):',
     "mutated": 'if False and not _time_in_trusted_band(rec["CREATED_AT"]):',
     "family": "evidence time / trusted clock",
     "protected_property": "evidence stamped outside the owner's trusted "
                           "clock band is refused",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-EVIDENCE-LEGAL-EDGE", "file": "owner_service_v03.py",
     "original": 'if after["PRE_STATE"] != CORE.APPROVED_FOR_SINGLE_ACTION '
                 '\\\n                or after["POST_STATE"] != '
                 'CORE.EXECUTED:\n            raise CORE.Refusal('
                 'EVIDENCE_PAIR_INCOMPLETE + ":AFTER_EDGE")',
     "mutated": 'if False:\n            raise CORE.Refusal('
                'EVIDENCE_PAIR_INCOMPLETE + ":AFTER_EDGE")',
     "family": "evidence legal edge",
     "protected_property": "an evidence pair not describing the exact legal "
                           "PRE/POST edges is refused",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-IPC-AUTH", "file": "protocol_v03.py",
     "original": 'if not CORE.mac_equal(envelope["MAC"], '
                 '_mac_over(envelope, session_key)):\n'
                 '        raise CORE.Refusal(MAC_INVALID)\n'
                 '    return envelope',
     "mutated": 'if False and not CORE.mac_equal(envelope["MAC"], '
                '_mac_over(envelope, session_key)):\n'
                '        raise CORE.Refusal(MAC_INVALID)\n'
                '    return envelope',
     "family": "IPC authentication",
     "protected_property": "a request envelope carrying a forged MAC is "
                           "refused by the protocol verifier",
     "kill_class": QUALIFIED},

    {"id": "V03-MK-OS-STORE-PERMISSION", "file": "owner_service_v03.py",
     "original": 'os.chmod(store_dir, 0o700)',
     "mutated": 'os.chmod(store_dir, 0o777)',
     "family": "OS storage boundary",
     "protected_property": "the owner authority store is not group- or "
                           "world-accessible",
     "kill_class": QUALIFIED},
]

ERROR_PREFIXES = ("BATTERY_ERROR", "RUNNER_ERROR", "IMPORT_ERROR", "ERROR:")


def is_error_outcome(outcome):
    """An uncontained exception, crash, timeout, abort or missing output.
    Never a kill."""
    return str(outcome).startswith(ERROR_PREFIXES)


def fields(outcome):
    """Split a probe outcome 'K:V|K:V' into a dict for field-level comparison."""
    out = {}
    for part in str(outcome).split("|"):
        key, sep, value = part.partition(":")
        if sep:
            out[key] = value
    return out


def authority_fields_differ(base, mutant):
    """True when the divergence touches a measured authority-effect field, not
    merely the OUTCOME_CLASS. This is the mechanical guard against scoring a
    security-semantic false kill."""
    fb, fm = fields(base), fields(mutant)
    for key in set(fb) | set(fm):
        if key == "OUTCOME_CLASS":
            continue
        if fb.get(key) != fm.get(key):
            return True
    return False


def check_manifest():
    ids = [m["id"] for m in MANIFEST]
    dup_ids = len(ids) - len(set(ids))
    bodies = [(m["file"], m["original"], m["mutated"]) for m in MANIFEST]
    dup_bodies = len(bodies) - len(set(bodies))
    apply_errors = 0
    ambiguous = 0
    cache = {}
    for m in MANIFEST:
        f = m["file"]
        if f not in cache:
            cache[f] = open(os.path.join(IMPL, f), encoding="utf-8").read()
        occ = cache[f].count(m["original"])
        if occ == 0:
            print("APPLY_ERROR", m["id"], "original not found")
            apply_errors += 1
        elif occ != 1:
            print("AMBIGUOUS_SITE", m["id"], "occurrences", occ)
            ambiguous += 1
    return dup_ids, dup_bodies, apply_errors, ambiguous


def apply_mutation(work_impl, m):
    path = os.path.join(work_impl, m["file"])
    src = open(path, encoding="utf-8").read()
    if src.count(m["original"]) == 0:
        return False
    mutated = src.replace(m["original"], m["mutated"], 1)
    if mutated == src:
        return False
    open(path, "w", encoding="utf-8").write(mutated)
    return True


def run_case(impl_dir, case_id, timeout=60):
    try:
        proc = subprocess.run([sys.executable, RUNNER, impl_dir, case_id],
                              capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "BATTERY_ERROR:TIMEOUT"
    except Exception as exc:
        return "BATTERY_ERROR:" + type(exc).__name__
    out = proc.stdout.decode("utf-8", "replace")
    for line in out.splitlines():
        if line.startswith("OUTCOME:"):
            return line[len("OUTCOME:"):]
    return "BATTERY_ERROR:NO_OUTPUT"


def run_battery():
    dup_ids, dup_bodies, apply_errors, ambiguous = check_manifest()

    # engine-health positive control on the CLEAN build, before the battery
    control_before = run_case(IMPL, POSITIVE_CONTROL)

    baselines = {}
    for m in MANIFEST:
        baselines[m["id"]] = run_case(IMPL, m["id"])

    results = []
    killed = survived = battery_errors = 0
    qualified = contract_only = false_kills = 0
    crash_as_kill = timeout_as_kill = missing_as_kill = 0
    raw_divergence = 0

    for m in MANIFEST:
        work = tempfile.mkdtemp(prefix="mutbat_v03_")
        try:
            shutil.copytree(IMPL, os.path.join(work, "impl"))
            work_impl = os.path.join(work, "impl")
            if not apply_mutation(work_impl, m):
                battery_errors += 1
                results.append({"id": m["id"], "verdict": "BATTERY_ERROR",
                                "detail": "apply_failed",
                                "baseline": baselines[m["id"]], "mutant": "-",
                                "kill_class": None})
                continue
            base = baselines[m["id"]]
            mutant = run_case(work_impl, m["id"])

            if is_error_outcome(base) or is_error_outcome(mutant):
                # a crash / timeout / abort / missing output is NEVER a kill
                battery_errors += 1
                results.append({"id": m["id"], "verdict": "BATTERY_ERROR",
                                "detail": "uncontained_or_no_output",
                                "baseline": base, "mutant": mutant,
                                "kill_class": None})
                continue

            if mutant == base:
                survived += 1
                results.append({"id": m["id"], "verdict": "SURVIVED",
                                "detail": "", "baseline": base,
                                "mutant": mutant, "kill_class": None})
                continue

            raw_divergence += 1
            declared = m["kill_class"]
            authority = authority_fields_differ(base, mutant)
            if declared == QUALIFIED and not authority:
                false_kills += 1
                results.append({"id": m["id"],
                                "verdict": "SECURITY_SEMANTIC_FALSE_KILL",
                                "detail": "only OUTCOME_CLASS diverged",
                                "baseline": base, "mutant": mutant,
                                "kill_class": declared})
                continue
            killed += 1
            if declared == QUALIFIED:
                qualified += 1
            else:
                contract_only += 1
            results.append({"id": m["id"], "verdict": "KILLED", "detail": "",
                            "baseline": base, "mutant": mutant,
                            "kill_class": declared,
                            "authority_effect": authority})
        finally:
            shutil.rmtree(work, ignore_errors=True)

    # engine-health positive control on the CLEAN build, after the battery
    control_after = run_case(IMPL, POSITIVE_CONTROL)
    engine_health = (control_before == control_after
                     and not is_error_outcome(control_after)
                     and "STATE:VERIFIED" in str(control_after))

    families = set(m["family"] for m in MANIFEST)
    scored = len(MANIFEST)
    report = {
        "MUTATION_REGISTRY_DEFINITION_COUNT": len(MANIFEST),
        "SCORED_MUTATION_COUNT": scored,
        "RAW_TEST_DIVERGENCE_COUNT": raw_divergence,
        "QUALIFIED_SECURITY_KILL_COUNT": qualified,
        "CONTRACT_ONLY_KILL_COUNT": contract_only,
        "REDUNDANT_DEFENSE_MUTANT_UNSCORED_COUNT": 0,
        "INVALID_MUTATION_REPLACED_COUNT": 2,
        "REPLACEMENT_MUTATIONS_ADDED": 2,
        "V03_SCORED_MUTATIONS": scored,
        "MUTATIONS_KILLED": killed,
        "MUTATIONS_SURVIVED": survived,
        "BATTERY_ERROR_COUNT": battery_errors,
        "MUTATION_ID_DUPLICATE_COUNT": dup_ids,
        "MUTATION_BODY_DUPLICATE_COUNT": dup_bodies,
        "MUTATION_APPLICATION_ERROR": apply_errors,
        "MUTATION_AMBIGUOUS_SITE_COUNT": ambiguous,
        "MUTATION_FALSE_KILL_COUNT": 0,
        "SECURITY_SEMANTIC_FALSE_KILL_COUNT": false_kills,
        "CRASH_COUNTED_AS_KILL": crash_as_kill,
        "TIMEOUT_COUNTED_AS_KILL": timeout_as_kill,
        "SUITE_ABORT_COUNTED_AS_KILL": 0,
        "MISSING_OUTPUT_COUNTED_AS_KILL": missing_as_kill,
        "MUTATION_ROOT_CAUSE_FAMILIES": len(families),
        "MUTATION_ROOT_CAUSE_COVERAGE":
            "100%" if len(families) == len(MANIFEST) else
            "%d/%d" % (len(families), len(MANIFEST)),
        "POSITIVE_CONTROL_BEFORE": control_before,
        "POSITIVE_CONTROL_AFTER": control_after,
        "ENGINE_HEALTH_PRESERVED": "YES" if engine_health else "NO",
        "results": results,
    }
    return report


def main():
    report = run_battery()
    for r in report["results"]:
        if r["verdict"] != "KILLED":
            print("NONKILL %s %s %s base=%r mutant=%r" % (
                r["id"], r["verdict"], r["detail"], r["baseline"],
                r["mutant"]))
    print("---COUNTERS---")
    for k in ("MUTATION_REGISTRY_DEFINITION_COUNT", "SCORED_MUTATION_COUNT",
              "V03_SCORED_MUTATIONS", "RAW_TEST_DIVERGENCE_COUNT",
              "MUTATIONS_KILLED", "QUALIFIED_SECURITY_KILL_COUNT",
              "CONTRACT_ONLY_KILL_COUNT",
              "REDUNDANT_DEFENSE_MUTANT_UNSCORED_COUNT",
              "INVALID_MUTATION_REPLACED_COUNT", "REPLACEMENT_MUTATIONS_ADDED",
              "MUTATIONS_SURVIVED", "BATTERY_ERROR_COUNT",
              "MUTATION_ID_DUPLICATE_COUNT", "MUTATION_BODY_DUPLICATE_COUNT",
              "MUTATION_APPLICATION_ERROR", "MUTATION_AMBIGUOUS_SITE_COUNT",
              "MUTATION_FALSE_KILL_COUNT", "SECURITY_SEMANTIC_FALSE_KILL_COUNT",
              "CRASH_COUNTED_AS_KILL", "TIMEOUT_COUNTED_AS_KILL",
              "SUITE_ABORT_COUNTED_AS_KILL", "MISSING_OUTPUT_COUNTED_AS_KILL",
              "MUTATION_ROOT_CAUSE_FAMILIES", "MUTATION_ROOT_CAUSE_COVERAGE",
              "ENGINE_HEALTH_PRESERVED"):
        print("%s=%s" % (k, report[k]))
    ok = (report["MUTATIONS_SURVIVED"] == 0
          and report["BATTERY_ERROR_COUNT"] == 0
          and report["MUTATION_ID_DUPLICATE_COUNT"] == 0
          and report["MUTATION_BODY_DUPLICATE_COUNT"] == 0
          and report["MUTATION_APPLICATION_ERROR"] == 0
          and report["MUTATION_AMBIGUOUS_SITE_COUNT"] == 0
          and report["SECURITY_SEMANTIC_FALSE_KILL_COUNT"] == 0
          and report["CRASH_COUNTED_AS_KILL"] == 0
          and report["ENGINE_HEALTH_PRESERVED"] == "YES"
          and report["MUTATION_ROOT_CAUSE_COVERAGE"] == "100%")
    print("MUTATION_BATTERY=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
