"""GDM v0.10 Builder test runner.

SECTION 1  PRESERVED    the complete v0.9 suite (CORE 108/108 and every
                        V04..V09 regression band), replayed from a TEMPORARY
                        COPY so the immutable v0.9 package is never written
                        to, imported from, or mutated.
SECTION 2  V0.10 FAILURE REGRESSION   one case per Codex v0.10 acceptance
                        criterion (handoff section 5).
SECTION 3  V0.10 BUILDER RED TEAM     isolation cases; each defeats every
                        other defence so exactly one check remains standing.
SECTION 4  BOUNDARY     the preserved-boundary assertions from handoff 5.6.

This is BUILDER EVIDENCE ONLY.
"""

import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
V09_IMPL = os.path.join(HERE, "..", "..",
                        "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9", "impl")

PRESERVED_KEYS = (
    "PRESERVED_SUITE (FULL_SUITE)", "FRESH_FAILED_CASES_RESOLVED",
    "V05_REGRESSION_TESTS", "V06_FAILURE_REGRESSION",
    "V07_FAILURE_REGRESSION", "V07_BUILDER_FRESH_ADVERSARIAL",
    "V08_FAILURE_REGRESSION", "V08_BUILDER_FRESH_ADVERSARIAL",
    "V09_FAILURE_REGRESSION", "V09_BUILDER_FRESH_ADVERSARIAL",
)


def run_preserved():
    """Replay the v0.9 suite from a temp copy. Returns (rows, ok, note)."""
    source = os.path.normpath(V09_IMPL)
    if not os.path.isdir(source):
        return [], False, "v0.9 impl not found at %s" % source
    work = tempfile.mkdtemp(prefix="v10_preserved_")
    try:
        target = os.path.join(work, "impl")
        shutil.copytree(source, target)
        result = subprocess.run([sys.executable, "run_tests_v09.py"],
                                cwd=target, capture_output=True, text=True,
                                timeout=1800)
        output = result.stdout or ""
        # the v0.9 runner prints each metric twice (section + summary);
        # keep the last occurrence so each key appears exactly once
        collected = {}
        for line in output.splitlines():
            for key in PRESERVED_KEYS:
                if line.startswith(key):
                    collected[key] = line.split(":", 1)[1].strip()
        rows = [(key, collected[key]) for key in PRESERVED_KEYS
                if key in collected]
        passed = ("BUILDER_RESULT: PASS" in output)
        crash_zero = ("UNHANDLED_INPUT_CRASH          : 0" in output)
        return rows, (passed and crash_zero and len(rows) == len(
            PRESERVED_KEYS)), ""
    except subprocess.TimeoutExpired:
        return [], False, "preserved suite timed out"
    except Exception as exc:
        return [], False, "%s: %s" % (type(exc).__name__, exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def verify_prior_packages_untouched(root=None, packages=None):
    """v0.1..v0.10 must be byte-identical. v0.10.1 correction for F31/F02.

    The v0.10 guard counted ": OK" lines and reported "%d/%d OK, %d FAILED".
    If `shasum` was missing, or the ledger unreadable, it produced
    "0/0 OK, 0 FAILED" -- which SATISFIED the caller's `"0 FAILED" in value`
    test. A completely unrun check reported as a pass: a silent false green.
    It also could not detect a file ADDED to a prior package, because
    `shasum -c` only checks the paths the ledger lists.

    v0.10.1: every failure mode is an explicit non-PASS verdict, the checker
    binary is probed first, and the ledger's path set is compared against the
    directory's actual path set so ADDED files are detected."""
    if root is None:
        # GDM_V101_REPO_ROOT lets the guard be exercised when impl/ has been
        # relocated (the mutation probe runs from a temp copy). It changes
        # WHERE the check looks, never WHAT it asserts.
        root = os.environ.get("GDM_V101_REPO_ROOT") or os.path.normpath(
            os.path.join(HERE, "..", ".."))
    default_packages = [
        ("v0.1", "GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1"),
        ("v0.2", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2"),
        ("v0.3", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3"),
        ("v0.4", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4"),
        ("v0.5", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5"),
        ("v0.6", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6"),
        ("v0.7", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.7"),
        ("v0.8", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8"),
        ("v0.9", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9"),
        ("v0.10", "GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10"),
    ]
    if packages is None:
        packages = default_packages
    rows = []
    # F02: probe the external checker ONCE, explicitly, instead of letting a
    # missing binary abort the run with a traceback.
    try:
        probe = subprocess.run(["shasum", "--version"], capture_output=True,
                               text=True)
        checker = (probe.returncode == 0)
    except Exception:
        checker = False
    if not checker:
        return [(label, "CHECKER_UNAVAILABLE", False) for label, _ in packages]

    for label, name in packages:
        directory = os.path.join(root, name)
        if not os.path.isdir(directory):
            rows.append((label, "PACKAGE_MISSING", False))
            continue
        ledgers = [entry for entry in sorted(os.listdir(directory))
                   if entry.endswith(".txt") and "SHA256SUMS" in entry]
        if len(ledgers) != 1:
            rows.append((label, "LEDGER_NOT_RESOLVABLE:%d" % len(ledgers),
                         False))
            continue
        ledger = ledgers[0]
        try:
            result = subprocess.run(["shasum", "-a", "256", "-c", ledger],
                                    cwd=directory, capture_output=True,
                                    text=True)
        except Exception as exc:
            rows.append((label, "CHECK_FAILED:%s" % type(exc).__name__,
                         False))
            continue
        lines = [line for line in (result.stdout or "").splitlines()
                 if line.strip()]
        ok = sum(1 for line in lines if line.endswith(": OK"))
        bad = sum(1 for line in lines if line.endswith("FAILED"))
        if ok == 0:
            # an empty or unparsable result is NOT a pass
            rows.append((label, "NO_VERIFIED_LINES", False))
            continue
        # ADDED-file detection: the ledger path set must equal the actual
        # path set minus the ledger itself
        listed = set()
        try:
            with open(os.path.join(directory, ledger)) as handle:
                for line in handle:
                    line = line.rstrip("\n")
                    if len(line) > 66:
                        listed.add(line[66:])
        except Exception:
            rows.append((label, "LEDGER_UNREADABLE", False))
            continue
        actual = set()
        for dirpath, dirnames, filenames in os.walk(directory):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for filename in filenames:
                if filename.endswith(".pyc"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, filename),
                                      directory)
                if rel != ledger:
                    actual.add(rel)
        added = sorted(actual - listed)
        removed = sorted(listed - actual)
        if bad or added or removed:
            rows.append((label, "%d OK, %d FAILED, %d ADDED, %d MISSING"
                         % (ok, bad, len(added), len(removed)), False))
            continue
        rows.append((label, "%d/%d OK, 0 FAILED, 0 ADDED" % (ok, ok), True))
    return rows


def immutability_verdict(rows):
    """The verdict rule, extracted so it can be tested directly.

    v0.10 computed this inline as `all("0 FAILED" in value for ...)` -- a
    SUBSTRING search over a human-readable string. A row like
    "PACKAGE_MISSING" contains no "FAILED", so a missing package passed
    (finding F31). The rule is now an explicit boolean conjunction."""
    return bool(rows) and all(passed for _, _, passed in rows)


def crash_probe():
    """INDEPENDENT totality measurement (v0.10.1 correction for F33).

    v0.10 derived UNHANDLED_INPUT_CRASH from the failing rows of the case
    list, so in any run where every case passed the counter was structurally
    0 -- it could not have reported anything else, yet four documents cited
    it as if it were an independent totality measurement. Here hostile input
    is fed directly to every boundary function and ESCAPING EXCEPTIONS are
    counted. Returns (escapes, probes_run)."""
    import bundle_store_v101 as BS
    import evidence_core_v101 as CORE
    import lifecycle_v101 as LC
    import owner_capability_v101 as OC
    import parser_v101 as PARSE
    import policy_v101 as POL
    import snapshot_v101 as SNAP
    import witness_v101 as WIT

    hostile = [None, 0, 1, -1, 1.5, True, "", "x", b"", b"\xff", [], [1],
               {}, {"a": 1}, (), object(), float("nan")]
    escapes = []
    probes = 0

    def attempt(label, call):
        nonlocal_probes = None
        try:
            call()
            return 0
        except Exception as exc:
            escapes.append((label, type(exc).__name__))
            return 0

    for value in hostile:
        for label, call in (
                ("parse_bytes", lambda v=value: PARSE.parse_bytes(v)),
                ("read_object", lambda v=value: PARSE.read_object(v)),
                ("read_records", lambda v=value: PARSE.read_records(v)),
                ("exact_keys", lambda v=value: PARSE.exact_keys(v, ("a",))),
                ("exact_types", lambda v=value: PARSE.exact_types(v,
                                                                  {"a": str})),
                ("parse_utc", lambda v=value: POL.parse_canonical_utc(v)),
                ("open_policy", lambda v=value: POL.open_policy(v, v)),
                ("sealed_blockers", lambda: POL.sealed_custody_blockers()),
                ("verify_witness", lambda v=value: WIT.verify_witness(
                    v, v, v, v, v, v, v)),
                ("snap_resolve", lambda v=value: SNAP.resolve(v)),
                ("snap_projection", lambda v=value: SNAP.projection(v)),
                ("snap_digest", lambda v=value: SNAP.snapshot_digest(v)),
                ("reconcile", lambda v=value: LC.reconcile(v, v)),
                ("accounting", lambda v=value: LC.accounting(v)),
                ("validate_events", lambda v=value: LC.validate_events(v)),
                ("event_digest", lambda v=value: CORE.event_digest(
                    v if type(v) is dict else {})),
                ("branch_of", lambda v=value: CORE.branch_of(v)),
                ("deep_freeze", lambda v=value: OC.deep_freeze(v)),
                ("thaw", lambda v=value: OC.thaw(v)),
                ("verify_decision", lambda v=value: CORE.verify_decision(
                    v, v, v, v, v, v, v, v)),
        ):
            probes += 1
            attempt(label, call)

    work = tempfile.mkdtemp(prefix="v101_crash_")
    try:
        store = BS.BundleStore(os.path.join(work, "s"))
        for value in hostile:
            for label, call in (
                    ("bundle_digest", lambda v=value: store.bundle_digest(v)),
                    ("read_bundle", lambda v=value: store.read_bundle(v)),
                    ("version_dir", lambda v=value: store.version_dir(v)),
                    ("discard_version",
                     lambda v=value: store.discard_version(v)),
                    ("stage", lambda v=value: store.stage(v, v)),
                    ("prepare", lambda v=value: store.prepare(v)),
                    ("promote", lambda v=value: store.promote(v)),
                    ("readback", lambda v=value: store.readback_matches(v, v)),
                    ("durable_commit",
                     lambda v=value: store.durable_commit(v)),
            ):
                probes += 1
                attempt(label, call)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return escapes, probes


def main():
    sys.path.insert(0, HERE)
    import v101_blocker_regression_cases as BLOCKERS
    import v101_failure_regression_cases as FAILURES
    import v101_red_team_cases as REDTEAM
    import evidence_core_v101 as CORE
    import fixtures_v101 as F
    import lifecycle_v101 as LC
    import owner_capability_v101 as OC
    import policy_v101 as POL

    print("=" * 78)
    print("GDM CONSUMPTION BOUNDARY v0.10 - BUILDER TEST RUN")
    print("=" * 78)
    print("")

    print("SECTION 1 - PRESERVED SUITE (v0.9 replayed from a temp copy;")
    print("            the v0.9 package is never written to or imported)")
    print("-" * 78)
    preserved_rows, preserved_ok, note = run_preserved()
    for key, value in preserved_rows:
        label = "V04_FRESH_FAILURE_BAND" \
            if key == "FRESH_FAILED_CASES_RESOLVED" else key
        print("  %-32s : %s" % (label, value))
    if note:
        print("  NOTE: %s" % note)
    print("  PRESERVED_RESULT                 : %s"
          % ("PASS" if preserved_ok else "FAIL"))
    print("")

    print("SECTION 2 - V0.10 FAILURE REGRESSION (Codex handoff section 5)")
    print("-" * 78)
    failure_rows = FAILURES.run_all()
    for case_id, passed, detail in failure_rows:
        print("  %-14s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:96]))
    failure_pass = sum(1 for _, passed, _ in failure_rows if passed)
    print("  V10_FAILURE_REGRESSION           : %d/%d"
          % (failure_pass, len(failure_rows)))
    print("")

    print("SECTION 3 - V0.10 BUILDER RED TEAM (isolation cases)")
    print("-" * 78)
    red_rows = REDTEAM.run_all()
    for case_id, passed, detail in red_rows:
        print("  %-14s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:96]))
    red_pass = sum(1 for _, passed, _ in red_rows if passed)
    print("  V10_BUILDER_RED_TEAM             : %d/%d"
          % (red_pass, len(red_rows)))
    print("")

    print("SECTION 3B - V0.10.1 BLOCKER REGRESSION (audit closure)")
    print("-" * 78)
    blocker_rows = BLOCKERS.run_all()
    for case_id, passed, detail in blocker_rows:
        print("  %-14s %-4s %s" % (case_id, "PASS" if passed else "FAIL",
                                   detail[:96]))
    blocker_pass = sum(1 for _, passed, _ in blocker_rows if passed)
    print("  V101_BLOCKER_REGRESSION          : %d/%d"
          % (blocker_pass, len(blocker_rows)))
    print("")

    all_rows = failure_rows + red_rows + blocker_rows

    print("SECTION 4 - PRESERVED BOUNDARIES (handoff section 5.6)")
    print("-" * 78)
    boundary = []
    with F.Sandbox() as root:
        env = F.environment(root)
        env.append(env.decision())
        report, handle = env.verify()
        lifecycle = LC.reconcile(handle)
        boundary.append(("TRANSPORT_TO_AUTHORITY_BYPASS",
                         0 if report["AUTHORITY_EFFECT"] == "NONE"
                         and lifecycle["AUTHORITY_EFFECT"] == "NONE" else 1))
        boundary.append(("LIVE_GDM_AUTHORITY_BINDING",
                         report["LIVE_GDM_AUTHORITY_BINDING"]))
        boundary.append(("ROOT_AUTHORITY_PROVENANCE_GAP",
                         report["ROOT_AUTHORITY_PROVENANCE_GAP"]))
        boundary.append(("P4", report["P4"]))
        boundary.append(("WITNESS_PRODUCTION_AUTHORITY",
                         report["WITNESS_PRODUCTION_AUTHORITY"]))
        boundary.append(("KEY_CUSTODY_MODEL",
                         POL.open_policy(env.policy(),
                                         env.capability)[0].custody_model))
        boundary.append(("ACCEPTANCE_REACHABLE",
                         "NO" if report["acceptable"] is False else "YES"))
        # same-epoch replay still blocked
        decision = env.decision("D-RE", "N-RE")
        env.append(decision, event_id="EV-RE1", request_id="RQ-RE1")
        replay_ok, replay_findings = env.append(decision, event_id="EV-RE2",
                                                request_id="RQ-RE2")
        boundary.append(("SAME_EPOCH_REPLAY_BLOCKED",
                         "YES" if replay_ok is False else "NO"))
        # persisted event-byte mutation still detected
        version = env.store.active_version()
        path = os.path.join(env.store.version_dir(version), "events.json")
        with open(path, "rb") as source:
            raw = source.read()
        with open(path, "wb") as sink:
            sink.write(raw.replace(b"PUSH_SUCCESS", b"PUSH_TAMPERED", 1))
        tampered_report, tampered_handle = env.verify()
        boundary.append(("PERSISTED_BYTE_MUTATION_DETECTED",
                         "YES" if tampered_handle is None else "NO"))
    for key, value in boundary:
        print("  %-34s : %s" % (key, value))
    # INDEPENDENT measurement, plus the case-level uncaught tally (F33)
    escapes, probes = crash_probe()
    uncaught_rows = sum(1 for _, passed, detail in all_rows
                        if not passed and "UNCAUGHT" in detail)
    crash_count = len(escapes) + uncaught_rows
    print("  %-34s : %d  (boundary probes run: %d, case-level uncaught: %d)"
          % ("UNHANDLED_INPUT_CRASH", crash_count, probes, uncaught_rows))
    for label, kind in escapes[:8]:
        print("      ESCAPED %s -> %s" % (label, kind))
    print("")

    print("SECTION 5 - PRIOR PACKAGE IMMUTABILITY (v0.1 .. v0.10)")
    print("-" * 78)
    immutability = verify_prior_packages_untouched()
    for label, value, passed in immutability:
        print("  %-6s : %-44s %s" % (label, value,
                                     "PASS" if passed else "FAIL"))
    # explicit boolean verdicts, never a substring search (F31)
    immutable_ok = immutability_verdict(immutability)
    print("  PRIOR_PACKAGES_UNMODIFIED        : %s"
          % ("YES" if immutable_ok else "NO"))
    print("")

    boundary_ok = (dict(boundary).get("TRANSPORT_TO_AUTHORITY_BYPASS") == 0
                   and dict(boundary).get("LIVE_GDM_AUTHORITY_BINDING")
                   == "BLOCKED"
                   and dict(boundary).get("ROOT_AUTHORITY_PROVENANCE_GAP")
                   == "YES"
                   and dict(boundary).get("P4") == "FROZEN"
                   and dict(boundary).get("ACCEPTANCE_REACHABLE") == "NO"
                   and dict(boundary).get("SAME_EPOCH_REPLAY_BLOCKED") == "YES"
                   and dict(boundary).get("PERSISTED_BYTE_MUTATION_DETECTED")
                   == "YES"
                   and crash_count == 0)

    print("=" * 78)
    print("SUMMARY")
    print("=" * 78)
    print("")
    print("PRESERVED_SUITE (v0.9 replay)    : %s"
          % ("PASS" if preserved_ok else "FAIL"))
    for key, value in preserved_rows:
        label = "V04_FRESH_FAILURE_BAND" \
            if key == "FRESH_FAILED_CASES_RESOLVED" else key
        print("  %-30s : %s" % (label, value))
    print("V10_FAILURE_REGRESSION           : %d/%d"
          % (failure_pass, len(failure_rows)))
    print("V10_BUILDER_RED_TEAM             : %d/%d"
          % (red_pass, len(red_rows)))
    print("V101_BLOCKER_REGRESSION          : %d/%d"
          % (blocker_pass, len(blocker_rows)))
    print("UNHANDLED_INPUT_CRASH            : %d" % crash_count)
    print("FAIL / SKIP / ERROR              : %d / 0 / 0"
          % (len(all_rows) - failure_pass - red_pass - blocker_pass))
    print("PRESERVED_BOUNDARIES             : %s"
          % ("HELD" if boundary_ok else "VIOLATED"))
    print("PRIOR_PACKAGES_UNMODIFIED        : %s"
          % ("YES" if immutable_ok else "NO"))
    print("")

    everything = (preserved_ok
                  and failure_pass == len(failure_rows)
                  and red_pass == len(red_rows)
                  and blocker_pass == len(blocker_rows)
                  and crash_count == 0
                  and boundary_ok and immutable_ok)
    print("BUILDER_RESULT: %s" % ("PASS" if everything else "FAIL"))
    print("")
    print("This is BUILDER EVIDENCE ONLY. A green Builder suite is not")
    print("Independent QA, not authority promotion, not provenance closure,")
    print("and not authorization to merge, push, open P4, or bind live GDM")
    print("authority. Acceptance remains BLOCKED while key custody is")
    print("NOT_RATIFIED, and the witness provider is FIXTURE_LOCAL_ONLY.")
    print("INDEPENDENT_QA_REQUIRED")
    return 0 if everything else 1


if __name__ == "__main__":
    raise SystemExit(main())
