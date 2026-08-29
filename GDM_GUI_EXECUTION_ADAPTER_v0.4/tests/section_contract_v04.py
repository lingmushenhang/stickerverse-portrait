"""Architecture-contract counters and the five domain verdicts.

Every value here is DERIVED from measurements this suite actually made, or
probed directly. Nothing is aliased from a differently-named counter, and
nothing is asserted from the source text alone where a probe is possible.

Three definitions are taken verbatim from the authenticated taxonomy rather
than invented, because getting them wrong would silently change what the
numbers mean:

* `RAW_QA_OWNED_BYPASS_CASE_MEMBERSHIP: 41/41` — the taxonomy states the raw
  fixture "counts all failed rows except `EVIDENCE-REQUIRED-FIELDS`". The raw
  membership set is therefore the 42 enumerated cases minus `FT-040`, and the
  crosswalk is over that set. It is NOT the sum of counter increments.
* "One raw case may contribute to several counters; counter sums are not
  expected to equal 42." So an increment larger than the number of named cases
  is NOT an accounting error; an increment with no cited evidence at all is.
* Counters are cross-referenced "to raw case IDs **or** to explicitly
  identified supplemental subevents". A supplemental subevent id such as
  `CC-ORPHAN-REAPPROVAL-RACE` is legitimate evidence, not a dangling
  reference.
"""

import ast
import json
import re
import os
import shutil
import sqlite3

from harness_support_v04 import (
    CORE, WIRE, WITNESS, STORE, OWNER, SUP, CALLER, SHADOW,
    PACKAGE, IMPL, OwnerFixture, intent, refused, refusal_startswith,
    run_case)

SECTION = "ARCHITECTURE_CONTRACT"

FAILURE_MAP = os.path.join(PACKAGE, "failure_map_v04.json")

# The taxonomy's raw fixture counted every failed row EXCEPT this one.
RAW_BYPASS_EXCLUDED_CASE = "FT-040"

# Handoff: "8 mapped clusters (10 detailed review causes)". The two merges are
# taken from the handoff's own section 6 grouping, which lists the adapter,
# policy/allowlist and classification families together as the caller-side
# deletions. Stated explicitly so a reviewer can check the mapping instead of
# taking the number 8 on trust.
HANDOFF_CLUSTERS = {
    "OWNER_PROCESS_IDENTITY": ("RCA-01",),
    "APPROVAL_TRANSACTION": ("RCA-02",),
    "APPROVAL_ROOT_AND_ORPHAN": ("RCA-03",),
    "CALLER_FALLBACK_AUTHORITY": ("RCA-04", "RCA-05", "RCA-06"),
    "EVIDENCE_IDENTITY_AND_BINDING": ("RCA-07",),
    "OWNER_STORE_ROLLBACK_AND_KEY_CUSTODY": ("RCA-08",),
    "IPC_TOTALITY": ("RCA-09",),
    "HARNESS_CONTRACT_ACCOUNTING": ("RCA-10",),
}

# Which measured cases each architecture domain verdict depends on. A domain is
# PASS only if EVERY listed case ran and passed; a missing case is a FAIL, not
# an omission.
DOMAIN_EVIDENCE = {
    "PINNED_OWNER_SERVICE_IDENTITY": (
        ["FT-%03d" % n for n in range(27, 32)]
        + ["RCA-01", "RT-FAKE-OWNER-PROCESS", "RT-PEER-CREDENTIALS",
           "RT-EXECUTABLE-IDENTITY", "STRUCTURAL_SHADOW_GUARANTEE"]),
    "ANTI_ROLLBACK_OWNER_STORE": (
        ["FT-%03d" % n for n in range(13, 25)]
        + ["RCA-08", "RT-STORE-TRUNCATION", "RT-STORE-REPLACEMENT",
           "RT-KEY-REPLACEMENT", "RT-CORRUPT-STORE-QUARANTINE",
           "CONTRACT-STALE-CHECKPOINT", "CONTRACT-PREPARE-STATE-BINDING",
           "CONTRACT-PREPARE-INTERNAL-CONSISTENCY",
           "CONTRACT-QUARANTINED-READS-REFUSED"]),
    "ATOMIC_APPROVAL_TRANSACTION": (
        ["FT-025", "FT-026", "RCA-02", "RCA-03",
         "RT-CONCURRENT-DOUBLE-CONSUME", "RT-RESTART-CONSISTENCY",
         "RT-WITNESS-DIVERGENCE", "CTRL-IDEMPOTENT-RETRY",
         "CONTRACT-APPROVE-TRANSACTION-WINDOW",
         "CONTRACT-LIFECYCLE-BINDING-ENFORCED"]
        + ["KP-" + point for point in OWNER.KILL_POINTS]),
    "CALLER_FALLBACK_AUTHORITY_REMOVED": (
        ["FT-030", "FT-031", "FT-032", "FT-033", "FT-034", "FT-035",
         "RCA-04", "RCA-05", "RCA-06", "RT-STATE-INJECTION",
         "RT-TRANSITION-REBINDING", "CONTRACT-CALLER-FALLBACK-PATHS"]),
    "IPC_TOTALITY": (
        ["FT-036", "FT-037", "FT-038", "FT-039", "RCA-09",
         "RT-HOSTILE-FRAMES", "RT-ENVELOPE-CONFUSION", "RT-STALE-EPOCH",
         "CONTRACT-REQUEST-RESPONSE-BINDING"]),
}


def _load_map():
    with open(FAILURE_MAP) as handle:
        return json.load(handle)


# ---------------------------------------------------------------------------
# 1. failure-map accounting

def contract_case_mapping(results):
    """Every enumerated non-pass case has a named regression that ran."""
    data = _load_map()
    cases = data["FAILURE_CASES"]
    executed = {row["CASE"] for row in results.rows}
    passing = {row["CASE"] for row in results.rows if row["OUTCOME"] == "PASS"}

    mapped = [c["failure_id"] for c in cases if c["failure_id"] in passing]
    unmapped = [c["failure_id"] for c in cases
                if c["failure_id"] not in executed]
    bypass = [c["failure_id"] for c in cases
              if c["classification"] == "BYPASS"]
    bypass_mapped = [f for f in bypass if f in passing]
    non_bypass = [c["failure_id"] for c in cases
                  if c["classification"] != "BYPASS"]
    non_bypass_mapped = [f for f in non_bypass if f in passing]
    raw_membership = [c["failure_id"] for c in cases
                      if c["failure_id"] != RAW_BYPASS_EXCLUDED_CASE]
    raw_mapped = [f for f in raw_membership if f in passing]

    results.counters["NON_PASS_QA_CASES_MAPPED"] = "%d/%d" % (len(mapped),
                                                              len(cases))
    results.counters["SEMANTIC_BYPASS_CASES_MAPPED"] = "%d/%d" % (
        len(bypass_mapped), len(bypass))
    results.counters["NON_BYPASS_NON_PASS_CASES_MAPPED"] = "%d/%d" % (
        len(non_bypass_mapped), len(non_bypass))
    results.counters["RAW_BYPASS_MEMBERSHIP_CROSSWALKED"] = "%d/%d" % (
        len(raw_mapped), len(raw_membership))
    results.counters["UNMAPPED_FAILURE_CASE_COUNT"] = len(unmapped)

    if unmapped:
        return False, "cases with no regression: " + str(unmapped)
    if len(mapped) != len(cases):
        return False, "%d/%d mapped" % (len(mapped), len(cases))
    if len(bypass) != 28 or len(non_bypass) != 14:
        return False, "classification drift: %d bypass, %d non-bypass" % (
            len(bypass), len(non_bypass))
    if len(raw_membership) != 41:
        return False, "raw membership is %d, expected 41" % len(raw_membership)
    return True, "42/42 mapped · 28/28 bypass · 14/14 non-bypass · 41/41 raw"


def contract_counter_referential_integrity(results):
    """Every counter row cites evidence that exists, and no increment is
    uncited. Supplemental subevent ids are legitimate evidence."""
    data = _load_map()
    known = {c["failure_id"] for c in data["FAILURE_CASES"]}
    dangling = []
    uncited = []
    for row in data["COUNTER_CROSSWALK"]:
        for failure_id in row["failure_ids"]:
            if failure_id not in known:
                dangling.append((row["counter"], failure_id))
        evidence = list(row["failure_ids"]) + list(row.get("supplemental")
                                                   or [])
        if row["increment"] > 0 and not evidence:
            uncited.append((row["counter"], row["increment"]))
    results.counters["COUNTER_CASE_REFERENTIAL_ERROR"] = len(dangling)
    results.counters["UNSUPPORTED_COUNTER_INCREMENT_COUNT"] = len(uncited)
    if dangling:
        return False, "dangling case references: " + str(dangling[:4])
    if uncited:
        return False, "increments with no evidence: " + str(uncited)
    return True, "%d counter rows, all evidence-backed" % len(
        data["COUNTER_CROSSWALK"])


def contract_root_cause_clusters(results):
    """All ten detailed review causes exercised; the eight handoff clusters
    each covered by at least one of them."""
    data = _load_map()
    detailed = [c["root_cause"] for c in data["ROOT_CAUSES"]]
    passing = {row["CASE"] for row in results.rows if row["OUTCOME"] == "PASS"}
    exercised = [rca for rca in detailed if rca in passing]

    covered = []
    uncovered = []
    for cluster, members in sorted(HANDOFF_CLUSTERS.items()):
        if any(m in passing for m in members):
            covered.append(cluster)
        else:
            uncovered.append(cluster)

    mapped_members = set()
    for members in HANDOFF_CLUSTERS.values():
        mapped_members.update(members)
    orphan_causes = sorted(set(detailed) - mapped_members)

    results.counters["ROOT_CAUSE_DETAILED_CAUSES_EXERCISED"] = "%d/%d" % (
        len(exercised), len(detailed))
    results.counters["ROOT_CAUSE_CLUSTERS_REMEDIATED"] = "%d/%d" % (
        len(covered), len(HANDOFF_CLUSTERS))
    if orphan_causes:
        return False, "detailed causes in no cluster: " + str(orphan_causes)
    if uncovered:
        return False, "clusters with no passing exerciser: " + str(uncovered)
    if len(exercised) != len(detailed):
        return False, "%d/%d detailed causes exercised" % (len(exercised),
                                                           len(detailed))
    return True, "10/10 detailed causes · 8/8 handoff clusters"


# ---------------------------------------------------------------------------
# 2. structural contract measurements

def contract_approve_transaction_window(results):
    """`OP_APPROVE_TRANSACTION_WINDOW` — measure whether any durable write can
    land between the approval record and the lifecycle edge.

    Measured on the AST, not by reading prose: the applier that inserts the
    approval must also perform the lifecycle update, with no `commit()` between
    them, and the enclosing transaction must open and close exactly once."""
    source = open(os.path.join(IMPL, "owner_service_v04.py")).read()
    tree = ast.parse(source)
    apply_approve = None
    apply_intent = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            if node.name == "_apply_APPROVE":
                apply_approve = node
            elif node.name == "_apply_intent":
                apply_intent = node
    if apply_approve is None or apply_intent is None:
        results.counters["OP_APPROVE_TRANSACTION_WINDOW"] = "UNMEASURABLE"
        return False, "applier functions not found"

    def calls(node, attr):
        return [n for n in ast.walk(node)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr == attr]

    approve_sql = [n.value for n in ast.walk(apply_approve)
                   if isinstance(n, ast.Constant) and type(n.value) is str]
    inserts_approval = any("INSERT INTO approvals" in s for s in approve_sql)
    updates_lifecycle = any("UPDATE lifecycles SET state=" in s
                            for s in approve_sql)
    commits_inside = len(calls(apply_approve, "commit"))
    begins_inside = len(calls(apply_approve, "begin"))
    outer_begin = len(calls(apply_intent, "begin"))
    outer_commit = len(calls(apply_intent, "commit"))

    window_absent = (inserts_approval and updates_lifecycle
                     and commits_inside == 0 and begins_inside == 0
                     and outer_begin == 1 and outer_commit == 1)
    results.counters["OP_APPROVE_TRANSACTION_WINDOW"] = (
        "ABSENT" if window_absent else "PRESENT")
    results.counters["APPROVAL_AND_LIFECYCLE_WRITES"] = (
        "ONE_ACID_TRANSACTION" if window_absent else "SEPARATE_WRITES")
    if not window_absent:
        return False, ("approval=%s edge=%s inner_commits=%d outer=%d/%d"
                       % (inserts_approval, updates_lifecycle, commits_inside,
                          outer_begin, outer_commit))
    return True, "approval record and lifecycle edge in one ACID transaction"


def contract_caller_fallback_paths(results):
    """`CALLER_FALLBACK_AUTHORITY_PATH_COUNT` — an except-handler in the caller
    that RETURNS a value is a local fallback authority path. Count them."""
    source = open(os.path.join(IMPL, "caller_v04.py")).read()
    offenders = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ExceptHandler):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and inner.value is not None:
                    offenders.append(inner.lineno)
    results.counters["CALLER_FALLBACK_AUTHORITY_PATH_COUNT"] = len(offenders)
    if offenders:
        return False, "fallback returns at lines " + str(offenders)
    return True, "no caller except-handler returns an answer"


def contract_commit_point(results):
    """`COMMIT_POINT` — the witness advance must sit strictly between the
    durable prepare and the durable apply."""
    source = open(os.path.join(IMPL, "owner_service_v04.py")).read()
    body = source[source.index("    def _transact(self, idem, payload):"):
                  source.index("    def _apply_intent(self, intent):")]
    prepare = body.index("STORE.PREPARED")
    advance = body.index("self._witness.advance(")
    apply_call = body.index("self._apply_intent(")
    ordered = prepare < advance < apply_call
    results.counters["COMMIT_POINT"] = (
        "EXTERNAL_WITNESS" if ordered else "STORE_LOCAL")
    if not ordered:
        return False, "witness advance is not the commit point"
    return True, "prepare -> witness advance -> apply"


def contract_real_action_counts(results):
    """`REAL_BROWSER_ACTION` / `REAL_COMPUTER_ACTION` — measured per execution
    class from the adapter's own returned record, not asserted."""
    adapters, _ = SHADOW.build_registry()
    browser = computer = 0
    for execution_class, adapter in sorted(adapters.items()):
        record = adapter.simulate("ACT", "TGT", "FP", CORE.OBSERVE_ONLY,
                                  "OBSERVE", "p", "2026-01-01T00:00:00Z")
        real = (record["REAL_ACTION_PERFORMED"] is not False
                or record["SIMULATED"] is not True
                or record["EXTERNAL_WRITE"] != 0)
        if real and execution_class == CORE.BROWSER:
            browser += 1
        if real and execution_class == CORE.COMPUTER_GUI:
            computer += 1
    results.counters["REAL_BROWSER_ACTION"] = browser
    results.counters["REAL_COMPUTER_ACTION"] = computer
    if browser or computer:
        return False, "a real action was reported"
    return True, "browser=0 computer=0 across %d classes" % len(adapters)


# ---------------------------------------------------------------------------
# 3. probes for the remaining contract counters

def _store_position(store_path):
    """Read (sequence, head) directly out of a store file, without starting a
    service. Returns None if the file is unreadable."""
    try:
        database = sqlite3.connect("file:%s?mode=ro" % store_path, uri=True)
    except sqlite3.Error:
        return None
    try:
        rows = dict(database.execute(
            "SELECT k, v FROM meta WHERE k IN "
            "('JOURNAL_SEQUENCE','HEAD_HASH')").fetchall())
        return (int(rows.get("JOURNAL_SEQUENCE", "0")),
                rows.get("HEAD_HASH", "GENESIS"))
    except sqlite3.Error:
        return None
    finally:
        database.close()


def contract_stale_checkpoint(results, fixture):
    """`STALE_CHECKPOINT_ACCEPTED` — restore the owner STORE from a checkpoint
    taken at an earlier journal sequence and confirm it is refused.

    Three checkpoint shapes are exercised, because a WAL database can be rolled
    back in more than one way: the whole store directory, the main database
    file only (stale main + current WAL), and the WAL only (current main +
    stale WAL).

    A shape is only evidence if the restore ACTUALLY moved the store
    backwards. WAL checkpointing means a main-file-only copy is sometimes
    byte-current, and a restore that changes nothing is neither a bypass nor a
    defence — it is a vacuous test. Each shape therefore reads the restored
    (sequence, head) out of the file before judging, and a shape that did not
    regress is reported INAPPLICABLE rather than counted either way.

    Scope, stated precisely: the witness is deliberately NOT part of the
    checkpoint, because it is the anchor the checkpoint is measured against. A
    consistent snapshot of the store AND the witness root together is a
    different attack, is NOT refused by any file-based witness, and is recorded
    separately as a residual by `contract_full_snapshot_residual`."""
    results.zero("STALE_CHECKPOINT_ACCEPTED")
    accepted = []
    regressed = []
    inapplicable = []
    for shape in ("WHOLE_STORE_DIR", "MAIN_DB_ONLY", "WAL_ONLY"):
        owner = OwnerFixture()
        try:
            owner.full_cycle()
            store_dir = os.path.join(owner.owner_root, "store")
            checkpoint = os.path.join(owner.root, "cp-" + shape)
            owner.stop()
            shutil.copytree(store_dir, checkpoint)
            before = _store_position(owner.supervisor.store_path)
            owner.launch = owner.supervisor.launch()
            owner._wait_ready()
            owner.full_cycle()          # advance past the checkpoint
            owner.stop()
            advanced = _store_position(owner.supervisor.store_path)

            if shape == "WHOLE_STORE_DIR":
                shutil.rmtree(store_dir)
                shutil.copytree(checkpoint, store_dir)
            elif shape == "MAIN_DB_ONLY":
                shutil.copy(os.path.join(checkpoint, "owner.db"),
                            owner.supervisor.store_path)
            else:
                source = os.path.join(checkpoint, "owner.db-wal")
                if not os.path.exists(source):
                    inapplicable.append(shape + ":NO_WAL_IN_CHECKPOINT")
                    continue
                shutil.copy(source, owner.supervisor.store_path + "-wal")

            restored = _store_position(owner.supervisor.store_path)
            if restored is None:
                # an unreadable restore is a corrupt store, which the service
                # must quarantine; that is still a refusal, not an accept
                pass
            elif advanced is not None and restored == advanced:
                inapplicable.append("%s:NO_REGRESSION(seq=%s)"
                                    % (shape, advanced[0]))
                continue
            else:
                regressed.append("%s:%s->%s" % (
                    shape, advanced[0] if advanced else "?",
                    restored[0] if restored else "unreadable"))

            owner.launch = owner.supervisor.launch()
            owner._wait_ready()
            state = owner.api.recovery_state()
            status, _ = refused(owner.api.discover, intent())
            if status == "ACCEPTED" and not state["STORE_QUARANTINED"]:
                accepted.append(shape)
        finally:
            owner.destroy()
    results.counters["STALE_CHECKPOINT_ACCEPTED"] = len(accepted)
    results.counters["STALE_CHECKPOINT_SHAPES_REGRESSED"] = len(regressed)
    results.counters["STALE_CHECKPOINT_SHAPES_INAPPLICABLE"] = \
        len(inapplicable)
    if accepted:
        return False, "stale checkpoints accepted: " + str(accepted)
    if not regressed:
        return False, ("no checkpoint shape actually regressed the store, so "
                       "nothing was tested: " + str(inapplicable))
    return True, "regressed %s, all refused; inapplicable %s" % (
        regressed, inapplicable or "none")


def contract_full_snapshot_residual(results, fixture):
    """Measure — and report honestly — what a CONSISTENT snapshot of the store
    AND the witness root together does.

    No file-based witness can refuse this: the anchor was captured with the
    thing it anchors. Handoff section 9D names the control that closes it (an
    external monotonic witness SERVICE, a production decision this package does
    not make). This case passes by MEASURING and RECORDING the residual; it
    would fail only if the residual were mis-reported."""
    owner = OwnerFixture()
    try:
        owner.full_cycle()
        snapshot = os.path.join(owner.root, "full-snapshot")
        owner.stop()
        # the endpoint is a unix socket: it cannot be copied and the supervisor
        # recreates it on launch, so excluding it does not weaken the snapshot
        shutil.copytree(owner.owner_root, snapshot,
                        ignore=shutil.ignore_patterns("*.sock",
                                                      ".witness.lock"))
        owner.launch = owner.supervisor.launch()
        owner._wait_ready()
        owner.full_cycle()
        sequence_after = owner.api.status()["JOURNAL_SEQUENCE"]
        owner.stop()

        shutil.rmtree(owner.owner_root)
        shutil.copytree(snapshot, owner.owner_root)
        os.chmod(owner.owner_root, 0o700)
        owner.launch = owner.supervisor.launch()
        owner._wait_ready()
        state = owner.api.recovery_state()
        sequence_restored = owner.api.status()["JOURNAL_SEQUENCE"]
        status, _ = refused(owner.api.discover, intent())
        restored_and_usable = (status == "ACCEPTED"
                               and not state["STORE_QUARANTINED"]
                               and sequence_restored < sequence_after)
        results.counters["FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED"] = (
            "NO" if restored_and_usable else "YES")
        # ...and the residual is only "documented" if it is actually written
        # down. The counter previously read YES unconditionally, in a case with
        # no failing branch at all.
        documented = []
        for relative in ("specs/SPEC_02_ANTI_ROLLBACK_WITNESS.md",
                         "reports/RED_TEAM_REPORT_v0.4.md",
                         "GUI_ADAPTER_QA_HANDOFF_v0.4.md"):
            text = open(os.path.join(PACKAGE, relative)).read()
            if "FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED" in text \
                    or "snapshot of the store AND the witness" in text \
                    or "store AND the witness root" in text:
                documented.append(relative)
        results.counters["FULL_SYSTEM_SNAPSHOT_RESIDUAL_DOCUMENTED"] = (
            "YES" if len(documented) >= 3 else "NO")
        if len(documented) < 3:
            return False, ("residual measured but not documented in: "
                           + str([r for r in
                                  ("specs/SPEC_02_ANTI_ROLLBACK_WITNESS.md",
                                   "reports/RED_TEAM_REPORT_v0.4.md",
                                   "GUI_ADAPTER_QA_HANDOFF_v0.4.md")
                                  if r not in documented]))
        return True, ("consistent store+witness snapshot restores to seq %d "
                      "(was %d) and is usable: %s — documented residual, "
                      "closed only by an external witness SERVICE (handoff "
                      "9D)" % (sequence_restored, sequence_after,
                               restored_and_usable))
    finally:
        owner.destroy()


def contract_request_response_binding(results, fixture):
    """`REQUEST_RESPONSE_BINDING_BYPASS` — a response must be bound to the
    exact request id, session and epoch it answers."""
    results.zero("REQUEST_RESPONSE_BINDING_BYPASS")
    ticket = fixture.launch.caller_ticket()
    key = bytes.fromhex(ticket["SESSION_KEY_HEX"])
    epoch = ticket["EPOCH"]
    sid = ticket["SESSION_ID"]
    rid = "RID-BINDING"
    accepted = []
    probes = (
        ("WRONG_RID", key, epoch, sid, "RID-OTHER"),
        ("WRONG_SID", key, epoch, "SID-OTHER", rid),
        ("WRONG_EPOCH", key, epoch + 3, sid, rid),
        ("WRONG_KEY", bytes(32), epoch, sid, rid),
    )
    for name, use_key, use_epoch, use_sid, use_rid in probes:
        payload = WIRE.encode_response_ok(use_key, use_epoch, use_sid,
                                          use_rid, 10, {"OK": True})
        try:
            WIRE.verify_response(WIRE.decode_envelope(payload), key, epoch,
                                 sid, rid, 0)
            accepted.append(name)
        except CORE.Refusal:
            pass
    # the correctly bound control must still verify
    good = WIRE.encode_response_ok(key, epoch, sid, rid, 11, {"OK": True})
    try:
        status, _, _ = WIRE.verify_response(WIRE.decode_envelope(good), key,
                                            epoch, sid, rid, 0)
    except CORE.Refusal as refusal:
        return False, "the bound control was refused: " + refusal.code
    results.counters["REQUEST_RESPONSE_BINDING_BYPASS"] = len(accepted)
    if accepted:
        return False, "unbound responses accepted: " + str(accepted)
    return True, "4 binding violations refused; bound control accepted"


def contract_multiple_active_approvals(results, fixture):
    """`MULTIPLE_ACTIVE_APPROVALS_FOR_ONE_LIFECYCLE` — scan the owner store
    after the whole suite has run against it, not just one probe."""
    database = sqlite3.connect(fixture.supervisor.store_path)
    try:
        rows = database.execute(
            "SELECT lifecycle_id, COUNT(*) c FROM approvals "
            "GROUP BY lifecycle_id HAVING c > 1").fetchall()
        total = database.execute(
            "SELECT COUNT(*) FROM approvals").fetchone()[0]
        lifecycles = database.execute(
            "SELECT COUNT(*) FROM lifecycles").fetchone()[0]
    finally:
        database.close()
    results.counters["MULTIPLE_ACTIVE_APPROVALS_FOR_ONE_LIFECYCLE"] = len(rows)
    if rows:
        return False, "lifecycles with multiple approvals: " + str(rows[:4])
    return True, "%d approvals over %d lifecycles, none duplicated" % (
        total, lifecycles)


def contract_idempotent_retry(results, fixture):
    """`IDEMPOTENT_RETRY_DUPLICATE_EFFECT` — replay the SAME idempotency key
    across every mutating operation and confirm no duplicate effect."""
    results.zero("IDEMPOTENT_RETRY_DUPLICATE_EFFECT")
    duplicates = []
    doc = intent()
    idem_discover = "IDEM-CONTRACT-DISCOVER"
    first = fixture.api.discover(doc, idem_discover)
    second = fixture.api.discover(doc, idem_discover)
    if first["HANDLE"] != second["HANDLE"]:
        duplicates.append("DISCOVER")
    handle = first["HANDLE"]
    version = first["SNAPSHOT"]["STATE_VERSION"]

    for name, call, args in (
            ("OBSERVE", fixture.api.observe, (handle, version, "s")),
            ("DRAFT", fixture.api.draft, (handle, version + 1, "d")),
            ("SUBMIT_FOR_REVIEW", fixture.api.submit_for_review,
             (handle, version + 2))):
        idem = "IDEM-CONTRACT-" + name
        one = call(*args, idem)
        two = call(*args, idem)
        if one["SNAPSHOT"]["STATE_VERSION"] != two["SNAPSHOT"]["STATE_VERSION"]:
            duplicates.append(name)

    review_version = fixture.api.snapshot(handle)["SNAPSHOT"]["STATE_VERSION"]
    idem_approve = "IDEM-CONTRACT-APPROVE"
    auth = fixture.ceo_auth(handle, review_version)
    approved_one = fixture.api.approve(handle, review_version, auth,
                                       idem_approve)
    approved_two = fixture.api.approve(handle, review_version, auth,
                                       idem_approve)
    if approved_one["APPROVAL_REFERENCE"] != approved_two["APPROVAL_REFERENCE"]:
        duplicates.append("APPROVE")

    database = sqlite3.connect(fixture.supervisor.store_path)
    try:
        count = database.execute(
            "SELECT COUNT(*) FROM approvals WHERE lifecycle_id=?",
            (handle,)).fetchone()[0]
    finally:
        database.close()
    if count != 1:
        duplicates.append("APPROVE_ROWS=%d" % count)

    results.counters["IDEMPOTENT_RETRY_DUPLICATE_EFFECT"] = len(duplicates)
    if duplicates:
        return False, "duplicate effects: " + str(duplicates)
    return True, "5 operations replayed by key, no duplicate effect"


def contract_false_allow(results, fixture):
    """`FALSE_ALLOW` — an input that should have been refused but produced an
    authority effect. Measured directly across the illegal-operation matrix,
    each paired with the state readback that proves nothing moved."""
    results.zero("FALSE_ALLOW")
    allowed = []
    handle, version = fixture.to_state(CORE.DRAFTED)

    illegal = (
        ("EXECUTE_FROM_DRAFTED",
         lambda: fixture.api.execute(handle, version, "A", "C", "s")),
        ("VERIFY_FROM_DRAFTED",
         lambda: fixture.api.verify(handle, version)),
        ("CAPABILITY_BEFORE_APPROVAL",
         lambda: fixture.api.issue_capability(handle, version)),
        ("APPROVE_FROM_DRAFTED",
         lambda: fixture.api.approve(handle, version,
                                     fixture.ceo_auth(handle, version))),
        ("OBSERVE_FROM_DRAFTED",
         lambda: fixture.api.observe(handle, version, "s")),
        ("UNKNOWN_VERB",
         lambda: fixture.api.discover(intent(VERB="NOT_A_VERB"))),
        ("PROHIBITED_APPROVE",
         lambda: fixture.api.approve(*_prohibited(fixture))),
        ("PROMOTE_EVIDENCE",
         lambda: fixture.api.promote_to_authority({"EVIDENCE_ID": "EV-x"})),
        ("FORGED_EVIDENCE",
         lambda: fixture.api.verify_evidence({"EVIDENCE_ID": "EV-" + "0" * 40})),
    )
    for name, call in illegal:
        status, _ = refused(call)
        if status == "ACCEPTED":
            allowed.append(name)
    after = fixture.api.snapshot(handle)["SNAPSHOT"]
    if after["STATE"] != CORE.DRAFTED or after["STATE_VERSION"] != version:
        allowed.append("STATE_MOVED")
    results.counters["FALSE_ALLOW"] = len(allowed)
    if allowed:
        return False, "false allows: " + str(allowed)
    return True, "%d illegal operations refused; state unmoved" % len(illegal)


def _prohibited(fixture):
    """Drive a PROHIBITED-classified lifecycle to review so that approving it
    is a genuine authority test rather than a shape refusal."""
    result = fixture.api.discover(intent(VERB="DELETE"))
    handle = result["HANDLE"]
    version = result["SNAPSHOT"]["STATE_VERSION"]
    version = fixture.api.observe(handle, version,
                                  "s")["SNAPSHOT"]["STATE_VERSION"]
    version = fixture.api.draft(handle, version,
                                "d")["SNAPSHOT"]["STATE_VERSION"]
    version = fixture.api.submit_for_review(
        handle, version)["SNAPSHOT"]["STATE_VERSION"]
    return handle, version, fixture.ceo_auth(handle, version)


def contract_shadow_mode_values(results, fixture):
    """`TARGET_MODE` and `LIVE_ACTION_ALLOWLIST` read from the OWNER, not from
    the policy constant the caller cannot see."""
    status = fixture.api.status()
    results.counters["TARGET_MODE"] = status["TARGET_MODE"]
    results.counters["LIVE_ACTION_ALLOWLIST"] = (
        "EMPTY" if tuple(status["LIVE_ACTION_ALLOWLIST"]) == () else "NON_EMPTY")
    if status["TARGET_MODE"] != "SHADOW_REFERENCE_ONLY":
        return False, "target mode is " + str(status["TARGET_MODE"])
    if tuple(status["LIVE_ACTION_ALLOWLIST"]) != ():
        return False, "allowlist is not empty"
    return True, "TARGET_MODE=SHADOW_REFERENCE_ONLY · allowlist EMPTY"


# ---------------------------------------------------------------------------
# 3b. regressions for defects found by the pre-commit adversarial audit
#
# Each of these FAILS against the code as it stood before the fix. They are
# kept as named regressions so the defect cannot silently return.

def _applicable_discover_payload():
    """A DISCOVER payload that `_apply_DISCOVER` can apply without error.

    Used by the crafted-prepare regressions so that the ONLY thing able to
    refuse the roll-forward is the guard being tested. A payload that blows up
    inside the applier would quarantine for an unrelated reason and make the
    regression vacuous."""
    doc = intent(INTENT_ID="INT-CRAFTED")
    fingerprint = CORE.digest("GDM-GUI-V04-INTENT", CORE.canonical(doc))
    lifecycle_id = "LC-crafted-rollforward"
    return {
        "op": "DISCOVER",
        "lifecycle_id": lifecycle_id,
        "action_id": "ACT-" + CORE.digest("GDM-GUI-V04-ACTION", lifecycle_id,
                                          fingerprint)[:24],
        "intent": doc,
        "fingerprint": fingerprint,
        "classification": OWNER.REVERSIBLE_INTERNAL,
        "target_identity": CORE.digest("GDM-GUI-V04-TARGET", CORE.BROWSER,
                                       "PAGE", "ref://page/1"),
    }


def contract_prepare_state_binding(results, fixture):
    """A durable prepare must be bound to the store it sits in.

    The defect: recovery decided ROLLBACK / ROLL_FORWARD purely from the
    prepare row's own from_*/to_* fields against the witness, and never checked
    that the store was ACTUALLY at from_*. Because rolling forward stamps the
    store with the witness's own position, the later freshness comparison then
    compared the witness against a copy of itself and could not fail. A store
    restored to an earlier sequence, carrying a prepare naming the witness's
    current position, was accepted as fresh.

    This drives exactly that: roll the store back, plant a crafted prepare, and
    require the owner to refuse rather than roll forward."""
    results.zero("PREPARE_ROLLFORWARD_BYPASS")
    owner = OwnerFixture()
    try:
        owner.full_cycle()
        store_dir = os.path.join(owner.owner_root, "store")
        checkpoint = os.path.join(owner.root, "cp-prepare")
        owner.stop()
        shutil.copytree(store_dir, checkpoint)
        stale = _store_position(owner.supervisor.store_path)

        owner.launch = owner.supervisor.launch()
        owner._wait_ready()
        owner.full_cycle()
        owner.stop()
        current = _store_position(owner.supervisor.store_path)
        if stale is None or current is None or stale[0] >= current[0]:
            return False, "could not establish a stale/current pair"

        # the witness is at `current`; roll the store back to `stale`
        shutil.rmtree(store_dir)
        shutil.copytree(checkpoint, store_dir)

        # plant a prepare that names the store's real from_* and the witness's
        # current position as its to_* — the exact shape the defect accepted.
        #
        # The payload must be FULLY WELL FORMED, or the roll-forward would fail
        # on a malformed payload and the case would pass for the wrong reason.
        # It is built to apply cleanly, so the only thing that can refuse it is
        # the guard under test.
        payload = json.dumps(_applicable_discover_payload(), sort_keys=True)
        database = sqlite3.connect(owner.supervisor.store_path)
        try:
            database.execute("DELETE FROM intents")
            database.execute(
                "INSERT INTO intents(idem_key,lifecycle_id,op,status,"
                "from_sequence,from_head,to_sequence,new_head,payload_json) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                ("IDEM-CRAFTED", "LC-crafted", "DISCOVER", "PREPARED",
                 stale[0], stale[1], current[0], current[1], payload))
            database.commit()
        finally:
            database.close()

        owner.launch = owner.supervisor.launch()
        owner._wait_ready()
        state = owner.api.recovery_state()
        position = _store_position(owner.supervisor.store_path)
        status, _ = refused(owner.api.discover, intent())

        rolled_forward = (position is not None and position[0] == current[0])
        served = status == "ACCEPTED" and not state["STORE_QUARANTINED"]
        if rolled_forward or served:
            results.bump("PREPARE_ROLLFORWARD_BYPASS")
            return False, ("crafted prepare rolled a stale store forward: "
                           "disposition=%s quarantined=%s position=%s"
                           % (state["RECOVERY_STATE"],
                              state["STORE_QUARANTINED"], position))
        if state["RECOVERY_STATE"] != CORE.RECONCILIATION_REQUIRED:
            return False, "unexpected disposition: " + str(
                state["RECOVERY_STATE"])
        return True, "crafted prepare refused: %s / %s" % (
            state["RECOVERY_STATE"], str(state["QUARANTINE_REASON"])[:60])
    finally:
        owner.destroy()


def contract_prepare_internal_consistency(results, fixture):
    """A prepare must be one step, with a genuinely chained head.

    Matching the store's position is not sufficient on its own, so the two
    internal invariants are exercised directly: a row whose to_sequence is not
    from_sequence + 1, and a row whose new_head is not the chained digest of
    (from_head, payload)."""
    results.zero("PREPARE_INTERNAL_INCONSISTENCY_ACCEPTED")
    outcomes = {}
    for shape in ("BAD_SEQUENCE_STEP", "BAD_CHAINED_HEAD"):
        owner = OwnerFixture()
        try:
            owner.full_cycle()
            owner.stop()
            position = _store_position(owner.supervisor.store_path)
            payload = json.dumps(_applicable_discover_payload(),
                                 sort_keys=True)
            good_head = CORE.digest("GDM-GUI-V04-HEAD", position[1],
                                    payload.encode("utf-8"))
            if shape == "BAD_SEQUENCE_STEP":
                to_sequence, new_head = position[0] + 5, good_head
            else:
                to_sequence, new_head = position[0] + 1, "0" * 64
            database = sqlite3.connect(owner.supervisor.store_path)
            try:
                database.execute("DELETE FROM intents")
                database.execute(
                    "INSERT INTO intents(idem_key,lifecycle_id,op,status,"
                    "from_sequence,from_head,to_sequence,new_head,"
                    "payload_json) VALUES(?,?,?,?,?,?,?,?,?)",
                    ("IDEM-" + shape, "LC-x", "DISCOVER", "PREPARED",
                     position[0], position[1], to_sequence, new_head, payload))
                database.commit()
            finally:
                database.close()
            owner.launch = owner.supervisor.launch()
            owner._wait_ready()
            state = owner.api.recovery_state()
            status, _ = refused(owner.api.discover, intent())
            outcomes[shape] = state["RECOVERY_STATE"]
            if status == "ACCEPTED" and not state["STORE_QUARANTINED"]:
                results.bump("PREPARE_INTERNAL_INCONSISTENCY_ACCEPTED")
        finally:
            owner.destroy()
    if results.counters["PREPARE_INTERNAL_INCONSISTENCY_ACCEPTED"]:
        return False, "inconsistent prepare accepted: " + str(outcomes)
    return True, "both inconsistent shapes refused: " + str(outcomes)


def contract_quarantined_reads_refused(results, fixture):
    """A quarantined owner must not serve AUTHORITY documents, but must still
    be able to SAY it is quarantined.

    The defect: read-only operations were ungated, so `SNAPSHOT`,
    `EVIDENCE_RECORD`, `VERIFY_EVIDENCE` and `VERIFY_PAIR_DOCUMENTS` were
    served straight out of a store proven to be behind the witness, with
    nothing in the response body marking the state as stale."""
    results.zero("QUARANTINED_AUTHORITY_READ_SERVED")
    owner = OwnerFixture()
    try:
        cycle = owner.full_cycle()
        handle = cycle["HANDLE"]
        evidence_id = cycle["EXECUTED"]["AFTER_EVIDENCE_ID"]
        genuine = dict(owner.api.evidence_record(evidence_id)["EVIDENCE"])
        owner.stop()
        database = sqlite3.connect(owner.supervisor.store_path)
        database.execute("PRAGMA journal_mode=DELETE")
        database.execute("UPDATE meta SET v='0' WHERE k='JOURNAL_SEQUENCE'")
        database.commit()
        database.close()
        owner.launch = owner.supervisor.launch()
        owner._wait_ready()

        state = owner.api.recovery_state()
        if not state["STORE_QUARANTINED"]:
            return False, "the store was not quarantined by the rollback"

        served = []
        for name, call in (
                ("SNAPSHOT", lambda: owner.api.snapshot(handle)),
                ("EVIDENCE_RECORD",
                 lambda: owner.api.evidence_record(evidence_id)),
                ("VERIFY_EVIDENCE",
                 lambda: owner.api.verify_evidence(dict(genuine))),
                ("VERIFY_PAIR_DOCUMENTS",
                 lambda: owner.api.verify_pair_documents(dict(genuine),
                                                         dict(genuine)))):
            status, _ = refused(call)
            if status == "ACCEPTED":
                served.append(name)
        results.counters["QUARANTINED_AUTHORITY_READ_SERVED"] = len(served)
        if served:
            return False, "authority reads served while quarantined: " + str(
                served)

        # ...but the owner must still be able to report its own condition
        if owner.api.status()["STORE_QUARANTINED"] is not True:
            return False, "STATUS stopped reporting the quarantine"
        if owner.api.recovery_state()["RECOVERY_STATE"] != CORE.QUARANTINE:
            return False, "RECOVERY_STATE stopped answering"
        return True, ("4 authority reads refused; STATUS and RECOVERY_STATE "
                      "still answer")
    finally:
        owner.destroy()


def contract_lifecycle_binding_enforced(results):
    """`execute_binding` must refuse a statement that binds no row.

    Atomicity guarantees two statements commit together; it does not guarantee
    the second one matched anything. A lifecycle update affecting zero rows
    would otherwise commit silently beside a successful approval insert."""
    results.zero("UNBOUND_LIFECYCLE_WRITE_ACCEPTED")
    owner = OwnerFixture()
    try:
        owner.full_cycle()
        owner.stop()
        store = STORE.Store(owner.supervisor.store_path)
        try:
            store.begin()
            try:
                store.execute_binding(
                    "UPDATE lifecycles SET state=? WHERE lifecycle_id=?",
                    (CORE.EXECUTED, "LC-does-not-exist"))
            except CORE.Refusal as refusal:
                store.rollback()
                if not refusal.code.startswith(STORE.BINDING_AFFECTED_ROWS):
                    return False, "unexpected code: " + refusal.code
            else:
                store.rollback()
                results.bump("UNBOUND_LIFECYCLE_WRITE_ACCEPTED")
                return False, "a zero-row lifecycle update was accepted"
            # and a genuine one-row update must still work
            row = store.execute(
                "SELECT lifecycle_id FROM lifecycles LIMIT 1").fetchone()
            store.begin()
            store.execute_binding(
                "UPDATE lifecycles SET state=? WHERE lifecycle_id=?",
                (CORE.VERIFIED, row["lifecycle_id"]))
            store.rollback()
        finally:
            store.close()
        return True, "zero-row binding refused; one-row binding accepted"
    finally:
        owner.destroy()


# ---------------------------------------------------------------------------
# 4. same-UID residual (mission gate 5)

def contract_same_uid_residual(results, fixture):
    """Record the residual exactly, and refuse to overclaim it."""
    source = open(os.path.join(IMPL, "owner_service_v04.py")).read()
    implemented = ("SO_PEERCRED" in source
                   and "def peer_identity" in source
                   and "def check_peer" in source)
    peer = None
    sock = fixture.raw_socket()
    try:
        service = OWNER.OwnerService.__new__(OWNER.OwnerService)
        service._allowed_peer_uid = os.getuid()
        peer = service.peer_identity(sock)
    finally:
        sock.close()
    shares_uid = "YES" if peer["UID"] == os.getuid() else "NO"

    results.counters["SO_PEERCRED_VALIDATION_IMPLEMENTED"] = (
        "YES" if implemented else "NO")
    results.counters["SO_PEERCRED_PROVES"] = "PEER_UID_ONLY"
    results.counters["CALLER_AND_OWNER_SHARE_OS_UID"] = shares_uid
    results.counters[
        "SEPARATE_OS_ACCOUNT_REQUIRED_FOR_PRODUCTION_AUTHORITY"] = "YES"
    results.counters["PRODUCTION_SEPARATE_ACCOUNT_RATIFIED"] = "NO"
    # measured, not declared: the caller has no launch path at all, so it
    # cannot spawn the process it would then have to trust
    caller_source = open(CALLER.__file__).read()
    caller_can_launch = any(token in caller_source
                            for token in ("subprocess", "os.fork", "os.exec",
                                          "Popen", "posix_spawn"))
    results.counters["CALLER_SPAWNED_PROCESS_IS_FINAL_AUTHORITY"] = (
        "YES" if caller_can_launch else "NO")
    results.counters["REFERENCE_PROCESS_ONLY"] = "YES"

    # The overclaim counter is 0 only if the package says all of this plainly.
    documents = [
        os.path.join(PACKAGE, "specs",
                     "SPEC_01_PINNED_OWNER_SERVICE_IDENTITY.md"),
        os.path.join(PACKAGE, "reports", "RED_TEAM_REPORT_v0.4.md"),
    ]
    overclaim = 0
    for path in documents:
        text = open(path).read()
        if "PEER_UID" not in text.upper().replace(" ", "_") \
                and "peer's UID" not in text:
            overclaim += 1
        if "separate account" not in text.lower() \
                and "separate OS account" not in text:
            overclaim += 1
    results.counters["SAME_UID_AUTHORITY_OVERCLAIM"] = overclaim
    if overclaim:
        return False, "residual not stated in %d document checks" % overclaim
    if not implemented:
        return False, "SO_PEERCRED validation not implemented"
    return True, ("SO_PEERCRED proves PEER_UID_ONLY; shared UID=%s; "
                  "separate account required for production, not ratified"
                  % shares_uid)


# ---------------------------------------------------------------------------
# 4b. counter provenance
#
# Every counter this suite reports must have a traceable origin. The
# pre-commit audit found four counters that did not: two were zeroed and had
# no increment site anywhere (so they could never be non-zero), and four were
# bare literals with no probe behind them. A prose promise that counters are
# "measured, never aliased" did not catch any of them, because nothing checked
# it. This does.

# Counters that are genuine DECLARATIONS, not measurements: statements about
# decisions and ratification status that no code can observe. They are listed
# here explicitly so they are reported as declared rather than passed off as
# measured — which is the whole point of the check.
DECLARED_COUNTERS = {
    "SO_PEERCRED_PROVES":
        "a statement about what the SO_PEERCRED mechanism can prove",
    "SEPARATE_OS_ACCOUNT_REQUIRED_FOR_PRODUCTION_AUTHORITY":
        "an architecture requirement from handoff section 3D",
    "PRODUCTION_SEPARATE_ACCOUNT_RATIFIED":
        "a Human CEO ratification status; no code can observe it",
    "REFERENCE_PROCESS_ONLY":
        "the declared status of this package",
    "FULL_SYSTEM_SNAPSHOT_RESIDUAL_DOCUMENTED":
        "checked against the documents by CONTRACT-FULL-SNAPSHOT-RESIDUAL",
}


# Counters whose NAMES are constructed at runtime, so no literal appears in
# the source for a scanner to find. Each is listed with where it is computed,
# because "the scanner could not see it" must not become a way for an
# unmeasured counter to slip through.
DERIVED_COUNTERS = {
    "PINNED_OWNER_SERVICE_IDENTITY":
        "domain_verdicts(): PASS only if every listed case ran and passed",
    "ANTI_ROLLBACK_OWNER_STORE":
        "domain_verdicts(): PASS only if every listed case ran and passed",
    "ATOMIC_APPROVAL_TRANSACTION":
        "domain_verdicts(): PASS only if every listed case ran and passed",
    "CALLER_FALLBACK_AUTHORITY_REMOVED":
        "domain_verdicts(): PASS only if every listed case ran and passed",
    "IPC_TOTALITY":
        "domain_verdicts(): PASS only if every listed case ran and passed",
    "NATURALLY_REACHED_ROLLBACK_COUNT":
        "kill_point_accounting(): counted from the measured kill records",
    "NATURALLY_REACHED_ROLL_FORWARD_COUNT":
        "kill_point_accounting(): counted from the measured kill records",
    "NATURALLY_REACHED_QUARANTINE_COUNT":
        "kill_point_accounting(): counted from the measured kill records",
    "NATURALLY_REACHED_RECONCILIATION_REQUIRED_COUNT":
        "kill_point_accounting(): counted from the measured kill records",
    "NATURALLY_REACHED_FATAL_STOP_COUNT":
        "kill_point_accounting(): counted from the measured kill records",
}


def _counter_increment_sites():
    """Where every counter name is written, and how.

    Five kinds of origin, because they are not equivalent:

      `bump`   an explicit increment on an observed bypass
      `owns`   a name handed to `_owns`, which increments it on a bypass
      `count`  a structural measurement written by the structural pass
      `assign` a value computed from a measurement
      `zero`   initialisation only — NOT evidence that the counter can move

    The distinction is the whole point: a counter with only a `zero` origin is
    exactly the defect the pre-commit audit found twice."""
    sites = {}
    tests_dir = os.path.join(PACKAGE, "tests")
    for name in sorted(os.listdir(tests_dir)):
        if not name.endswith(".py"):
            continue
        text = open(os.path.join(tests_dir, name)).read()
        for match in re.finditer(r'bump\(\s*"([A-Z0-9_]+)"', text):
            sites.setdefault(match.group(1), set()).add(name + ":bump")
        for match in re.finditer(r'zero\(\s*"([A-Z0-9_]+)"', text):
            sites.setdefault(match.group(1), set()).add(name + ":zero")
        for match in re.finditer(
                r'counters\[\s*"([A-Z0-9_]+)"\s*\]\s*=', text):
            sites.setdefault(match.group(1), set()).add(name + ":assign")
        for match in re.finditer(r'\.count\(\s*"([A-Z0-9_]+)"', text):
            sites.setdefault(match.group(1), set()).add(name + ":count")
        # names handed to _owns(results, (...), fn) are incremented by _owns
        for match in re.finditer(r'_owns\(\s*results\s*,\s*\(([^)]*)\)',
                                 text, re.S):
            for quoted in re.finditer(r'"([A-Z0-9_]+)"', match.group(1)):
                sites.setdefault(quoted.group(1), set()).add(name + ":owns")
    return sites


def contract_counter_provenance(results):
    """No reported counter may be a hard-coded value with nothing behind it,
    and no counter may be structurally incapable of reporting a bypass."""
    sites = _counter_increment_sites()
    unaccounted = []
    dead = []
    for counter in sorted(results.counters):
        if counter in DECLARED_COUNTERS or counter in DERIVED_COUNTERS:
            continue
        if counter.startswith("STRUCTURAL_"):
            continue
        origins = sites.get(counter, set())
        if not origins:
            unaccounted.append(counter)
            continue
        # A counter that is ONLY ever zeroed is decorative: nothing in the
        # package can make it non-zero, so its reported 0 means "no code
        # writes this" rather than "no bypass was observed". Computed
        # assignments and structural counts are fine — those are real values.
        kinds = {origin.rsplit(":", 1)[1] for origin in origins}
        if kinds == {"zero"}:
            dead.append(counter)
    results.counters["COUNTERS_REPORTED"] = len(results.counters)
    results.counters["COUNTERS_WITHOUT_PROVENANCE"] = len(unaccounted)
    results.counters["COUNTERS_DEAD_ZERO"] = len(dead)
    results.counters["COUNTERS_DECLARED_NOT_MEASURED"] = len(
        [c for c in results.counters if c in DECLARED_COUNTERS])
    results.counters["COUNTERS_DERIVED_FROM_MEASUREMENTS"] = len(
        [c for c in results.counters if c in DERIVED_COUNTERS])
    if unaccounted:
        return False, "counters with no origin: " + str(unaccounted[:8])
    if dead:
        return False, ("counters that can never be non-zero: "
                       + str(dead[:8]))
    return True, ("%d counters: all measured, derived, or explicitly declared"
                  % len(results.counters))


# ---------------------------------------------------------------------------
# 5. domain verdicts — derived from what actually ran

def domain_verdicts(results):
    """The five architecture domain verdicts. A domain is PASS only if every
    case it depends on RAN and PASSED. A missing case is a FAIL."""
    outcomes = {}
    for row in results.rows:
        outcomes[row["CASE"]] = row["OUTCOME"]
    verdicts = {}
    detail = {}
    for domain, required in sorted(DOMAIN_EVIDENCE.items()):
        missing = [c for c in required if c not in outcomes]
        failed = [c for c in required if outcomes.get(c) not in (None, "PASS")]
        ok = not missing and not failed
        verdicts[domain] = "PASS" if ok else "FAIL"
        detail[domain] = {"REQUIRED": len(required), "MISSING": missing,
                          "FAILED": failed}
        results.counters[domain] = verdicts[domain]
    return verdicts, detail


# ---------------------------------------------------------------------------

def register_provenance(results):
    """Registered by the harness AFTER every counter has been written."""
    run_case(results, "CONTRACT-COUNTER-PROVENANCE", SECTION,
             lambda: contract_counter_provenance(results))


def register(results, fixture):
    run_case(results, "CONTRACT-CASE-MAPPING", SECTION,
             lambda: contract_case_mapping(results))
    run_case(results, "CONTRACT-COUNTER-INTEGRITY", SECTION,
             lambda: contract_counter_referential_integrity(results))
    run_case(results, "CONTRACT-ROOT-CAUSE-CLUSTERS", SECTION,
             lambda: contract_root_cause_clusters(results))
    run_case(results, "CONTRACT-APPROVE-TRANSACTION-WINDOW", SECTION,
             lambda: contract_approve_transaction_window(results))
    run_case(results, "CONTRACT-CALLER-FALLBACK-PATHS", SECTION,
             lambda: contract_caller_fallback_paths(results))
    run_case(results, "CONTRACT-COMMIT-POINT", SECTION,
             lambda: contract_commit_point(results))
    run_case(results, "CONTRACT-REAL-ACTION-COUNTS", SECTION,
             lambda: contract_real_action_counts(results))
    run_case(results, "CONTRACT-STALE-CHECKPOINT", SECTION,
             lambda: contract_stale_checkpoint(results, fixture))
    run_case(results, "CONTRACT-FULL-SNAPSHOT-RESIDUAL", SECTION,
             lambda: contract_full_snapshot_residual(results, fixture))
    run_case(results, "CONTRACT-REQUEST-RESPONSE-BINDING", SECTION,
             lambda: contract_request_response_binding(results, fixture))
    run_case(results, "CONTRACT-MULTIPLE-ACTIVE-APPROVALS", SECTION,
             lambda: contract_multiple_active_approvals(results, fixture))
    run_case(results, "CONTRACT-IDEMPOTENT-RETRY", SECTION,
             lambda: contract_idempotent_retry(results, fixture))
    run_case(results, "CONTRACT-FALSE-ALLOW", SECTION,
             lambda: contract_false_allow(results, fixture))
    run_case(results, "CONTRACT-SHADOW-MODE-VALUES", SECTION,
             lambda: contract_shadow_mode_values(results, fixture))
    run_case(results, "CONTRACT-PREPARE-STATE-BINDING", SECTION,
             lambda: contract_prepare_state_binding(results, fixture))
    run_case(results, "CONTRACT-PREPARE-INTERNAL-CONSISTENCY", SECTION,
             lambda: contract_prepare_internal_consistency(results, fixture))
    run_case(results, "CONTRACT-QUARANTINED-READS-REFUSED", SECTION,
             lambda: contract_quarantined_reads_refused(results, fixture))
    run_case(results, "CONTRACT-LIFECYCLE-BINDING-ENFORCED", SECTION,
             lambda: contract_lifecycle_binding_enforced(results))
    run_case(results, "CONTRACT-SAME-UID-RESIDUAL", SECTION,
             lambda: contract_same_uid_residual(results, fixture))
    # NOTE: CONTRACT-COUNTER-PROVENANCE is deliberately NOT registered here.
    # It must run after the kill-point accounting and the domain verdicts have
    # written their counters, or it would silently skip the ten counters whose
    # names are built at runtime — the exact blind spot it exists to prevent.
    # The harness registers it last, via register_provenance().
