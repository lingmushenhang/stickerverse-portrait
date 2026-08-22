"""Transactional-durability regressions for v0.11.

Closes QA-F05 and RC-04, and covers the failure matrix the Codex handoff
makes mandatory:

    after witness commit and before promotion;
    after promotion and before/within post-commit readback;
    after readback but before memory publication;
    process termination and restart at each durable state;
    corrupted or missing prepared candidates.

Two of these are named REGRESSIONS rather than tests, because they are the
exact v0.10.1 observations:

  V011-X-12  witness head committed, new bundle gone, memory old. v0.10.1
             called this a contained failure and cleaned up. The correct
             outcome is QUARANTINE -- the witness decision is durable and
             cannot be un-made by deleting a file.

  V011-X-13  active version and witness head both new, bundle digest
             corrupted, memory old. The shipped v0.10.1 fixture asserted only
             that active-version and witness-head were non-null, so it PASSED
             on a divergent state. Here the assertion is the full
             persisted/memory/witness fingerprint.

Every case ends by classifying the terminal state. `PARTIAL_STATE` is a
failure by definition, which is how FAILED_OPERATION_PARTIAL_STATE = 0 is
measured rather than asserted.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import env_v011 as ENV                    # noqa: E402
import evidence_writer_v011 as WRITER     # noqa: E402
import txn_journal_v011 as TXN            # noqa: E402

KILL_CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "kill_child_v011.py")


def case_valid_control():
    """Two clean appends chain correctly and remain consumable."""
    environment = ENV.Environment()
    try:
        first = environment.append(1)
        second = environment.append(2)
        consumable, findings = environment.writer.consumable_state()
        fingerprint = environment.writer.state_fingerprint()
        events = environment.writer.events
        readout = environment.readout()
        chained = (len(events) == 2
                   and events[1]["PREV_EVENT_DIGEST"]
                   == events[0]["EVENT_DIGEST"])
        detail = {"FIRST": first, "SECOND": second,
                  "CONSUMABLE": [consumable, findings],
                  "FINGERPRINT": fingerprint, "CHAINED": chained,
                  "DECISIONS_SPENT": readout["DECISIONS_SPENT"]}
        return (first[0] and second[0] and consumable
                and fingerprint["MEMORY"]["VERSION"] == 2
                and fingerprint["WITNESS"]["EVENT_COUNT"] == 2
                and fingerprint["WITNESS"]["GENERATION"] == 2
                and chained
                # each published event spends exactly one owner decision
                and readout["DECISIONS_SPENT"] == 2), detail
    finally:
        environment.close()


def _fault_case(trip_point):
    """Inject at one trip point; require a complete terminal state."""
    def run():
        environment = ENV.Environment()
        try:
            environment.append(1)
            prior = environment.writer.state_fingerprint()
            ok, findings, outcome = environment.append(
                2, fault=WRITER.FaultPlan(raise_at=trip_point))
            terminal = environment.writer.classify_terminal_state(prior)
            consumable, consume_findings = environment.writer.consumable_state()
            quarantined = environment.writer.quarantine_record() is not None
            detail = {"TRIP": trip_point, "OK": ok, "OUTCOME": outcome,
                      "FINDINGS": findings, "TERMINAL": terminal,
                      "CONSUMABLE": [consumable, consume_findings],
                      "QUARANTINED": quarantined}
            passed = terminal in ("EXACT_PRIOR_COMPLETE", "EXACT_NEW_COMPLETE",
                                  "EXPLICIT_QUARANTINE")
            if terminal != "EXPLICIT_QUARANTINE" and not consumable:
                passed = False
            # Pre-witness failures must roll back; post-witness must not.
            index = WRITER.TRIP_POINTS.index(trip_point)
            witness_index = WRITER.TRIP_POINTS.index("AFTER_WITNESS_COMMIT")
            if index < witness_index and outcome != "ROLLED_BACK":
                passed = False
            if index >= witness_index and outcome == "ROLLED_BACK":
                passed = False
            detail["PASSED"] = passed
            return passed, detail
        finally:
            environment.close()
    return run


def case_qa_f05_exact_reproduction():
    """QA-F05: witness committed, candidate destroyed, memory old."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        ok, findings, outcome = environment.append(
            2, fault=WRITER.FaultPlan(delete_at="AFTER_WITNESS_COMMIT",
                                      raise_at="AFTER_WITNESS_COMMIT"))
        terminal = environment.writer.classify_terminal_state(prior)
        quarantine = environment.writer.quarantine_record()
        consumable, consume_findings = environment.writer.consumable_state()
        journal_records, _journal_findings = environment.journal.records()
        txn_ids = sorted(set(record["TXN_ID"] for record in journal_records))
        states = [environment.journal.state_of(txn) for txn in txn_ids]
        detail = {"OK": ok, "OUTCOME": outcome, "FINDINGS": findings,
                  "TERMINAL": terminal,
                  "QUARANTINE_REASON": (quarantine or {}).get("REASON"),
                  "JOURNAL_STATES": states,
                  "CONSUMABLE": [consumable, consume_findings]}
        return (not ok
                and outcome == "QUARANTINED"
                and terminal == "EXPLICIT_QUARANTINE"
                and (quarantine or {}).get("REASON")
                == WRITER.ROLL_FORWARD_CANDIDATE_MISSING
                and TXN.ROLLED_BACK not in states
                and not consumable), detail
    finally:
        environment.close()


def case_qa_after_promote_corruption():
    """Taxonomy Failure B: full fingerprint check, not a presence check."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        ok, findings, outcome = environment.append(
            2, fault=WRITER.FaultPlan(corrupt_at="AFTER_PROMOTE"))
        fingerprint = environment.writer.state_fingerprint()
        weak_check = (fingerprint["PERSISTED"]["ACTIVE_VERSION"] is not None
                      and fingerprint["WITNESS"]["HEAD_DIGEST"] is not None)
        terminal = environment.writer.classify_terminal_state(prior)
        quarantine = environment.writer.quarantine_record()
        consumable, consume_findings = environment.writer.consumable_state()
        detail = {"OK": ok, "OUTCOME": outcome, "FINDINGS": findings,
                  "WEAK_V10_1_CHECK_WOULD_PASS": weak_check,
                  "TERMINAL": terminal,
                  "QUARANTINE_REASON": (quarantine or {}).get("REASON"),
                  "CONSUMABLE": [consumable, consume_findings]}
        return (not ok and outcome == "QUARANTINED"
                and weak_check                     # v0.10.1 would have passed
                and terminal == "EXPLICIT_QUARANTINE"
                and (quarantine or {}).get("REASON")
                == WRITER.ROLL_FORWARD_CANDIDATE_CORRUPT
                and not consumable), detail
    finally:
        environment.close()


def case_rollback_after_witness_forbidden():
    """The journal refuses the transition v0.10.1 performed."""
    journal = TXN.TransactionJournal(tempfile.mkdtemp(prefix="jrn-"))
    walk = [TXN.PRIOR_COMPLETE, TXN.STAGED, TXN.PREPARED, TXN.RESERVED,
            TXN.DURABLE_COMMITTED]
    for state in walk:
        journal.record("T", state)
    pre_witness_rollback = journal.record("T", TXN.ROLLED_BACK)
    for state in walk:
        journal.record("U", state)
    journal.record("U", TXN.WITNESS_COMMITTED)
    post_witness_rollback = journal.record("U", TXN.ROLLED_BACK)
    journal.record("U", TXN.PROMOTED)
    post_promote_rollback = journal.record("U", TXN.ROLLED_BACK)
    detail = {"PRE_WITNESS": pre_witness_rollback,
              "POST_WITNESS": post_witness_rollback,
              "POST_PROMOTE": post_promote_rollback}
    return (pre_witness_rollback[0]
            and not post_witness_rollback[0]
            and TXN.ROLLBACK_AFTER_WITNESS_FORBIDDEN in post_witness_rollback[1]
            and not post_promote_rollback[0]), detail


def _kill_case(trip_point, expected_outcome):
    """Kill the process at a durable state, then reconcile in a fresh one."""
    def run():
        root = tempfile.mkdtemp(prefix="gdm-kill-")
        try:
            completed = subprocess.run(
                [sys.executable, KILL_CHILD, root, "1", "2", trip_point],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600,
                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            killed = completed.returncode == 97
            environment = ENV.Environment(root=root)
            try:
                outcomes, findings = environment.writer.reconcile_on_restart()
                consumable, consume_findings = \
                    environment.writer.consumable_state()
                quarantine = environment.writer.quarantine_record()
                fingerprint = environment.writer.state_fingerprint()
                observed = [outcome for _txn, outcome in outcomes]
                detail = {"TRIP": trip_point, "KILLED": killed,
                          "OUTCOMES": observed, "FINDINGS": findings[:4],
                          "CONSUMABLE": [consumable, consume_findings],
                          "QUARANTINE": (quarantine or {}).get("REASON"),
                          "MEMORY_VERSION": fingerprint["MEMORY"]["VERSION"],
                          "WITNESS_COUNT": fingerprint["WITNESS"]["EVENT_COUNT"]}
                passed = (killed and observed == [expected_outcome]
                          and consumable
                          and fingerprint["MEMORY"]["VERSION"]
                          == fingerprint["PERSISTED"]["ACTIVE_VERSION"])
                return passed, detail
            finally:
                environment.close(remove=False)
        finally:
            shutil.rmtree(root, ignore_errors=True)
    return run


def case_restart_rebuilds_memory_from_durable_state():
    """Memory is a cache: a fresh process reconstructs it from disk."""
    root = tempfile.mkdtemp(prefix="gdm-reopen-")
    environment = ENV.Environment(root=root)
    try:
        environment.append(1)
        environment.append(2)
        before = environment.writer.state_fingerprint()
        writer = environment.reopen()
        empty_memory = writer.state_fingerprint()["MEMORY"]
        writer.reconcile_on_restart()
        after = writer.state_fingerprint()
        consumable, consume_findings = writer.consumable_state()
        detail = {"EMPTY_ON_OPEN": empty_memory,
                  "AFTER_RECONCILE": after["MEMORY"],
                  "BEFORE": before["MEMORY"],
                  "CONSUMABLE": [consumable, consume_findings]}
        return (empty_memory["VERSION"] == 0
                and after["MEMORY"] == before["MEMORY"]
                and consumable), detail
    finally:
        environment.close()


def case_mixed_state_is_never_consumable():
    """A tampered active pointer makes the state unconsumable, not usable."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        environment.append(2)
        clean, _findings = environment.writer.consumable_state()
        active_path = os.path.join(environment.store_root, "active.json")
        with open(active_path, "rb") as stream:
            record = json.loads(stream.read().decode("utf-8"))
        record["ACTIVE_VERSION"] = 1
        with open(active_path, "wb") as stream:
            stream.write(json.dumps(record).encode("utf-8"))
        consumable, findings = environment.writer.consumable_state()
        detail = {"CLEAN": clean, "TAMPERED": [consumable, findings]}
        return (clean and not consumable
                and WRITER.RECONCILIATION_REQUIRED in findings), detail
    finally:
        environment.close()


def case_corrupted_prepared_candidate():
    """A corrupted prepare record never becomes a silent success."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        prepared_path = os.path.join(environment.store_root, "prepared.json")
        with open(prepared_path, "wb") as stream:
            stream.write(b"{not json")
        consumable, findings = environment.writer.consumable_state()
        os.unlink(prepared_path)
        recovered, _f = environment.writer.consumable_state()
        ok, _findings, outcome = environment.append(2)
        terminal = environment.writer.classify_terminal_state(prior)
        detail = {"WITH_RESIDUE": [consumable, findings],
                  "AFTER_CLEAR": recovered,
                  "RETRY": [ok, outcome], "TERMINAL": terminal}
        return (not consumable
                and WRITER.RECONCILIATION_REQUIRED in findings
                and recovered and ok and outcome == "PUBLISHED"), detail
    finally:
        environment.close()


def case_quarantine_survives_restart():
    """Quarantine is durable and keeps stopping consumption after a restart."""
    root = tempfile.mkdtemp(prefix="gdm-quar-")
    environment = ENV.Environment(root=root)
    try:
        environment.append(1)
        environment.append(2, fault=WRITER.FaultPlan(
            corrupt_at="AFTER_PROMOTE"))
        first = environment.writer.quarantine_record()
        writer = environment.reopen()
        consumable, findings = writer.consumable_state()
        second = writer.quarantine_record()
        detail = {"FIRST": (first or {}).get("REASON"),
                  "AFTER_RESTART": (second or {}).get("REASON"),
                  "CONSUMABLE": [consumable, findings]}
        return (first is not None and second is not None
                and first["REASON"] == second["REASON"]
                and not consumable
                and WRITER.CONSUMPTION_STOPPED in findings), detail
    finally:
        environment.close()


def case_retry_after_rollback():
    """A rolled-back transaction can be retried cleanly."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        failed = environment.append(
            2, fault=WRITER.FaultPlan(raise_at="AFTER_PREPARE"))
        mid = environment.writer.classify_terminal_state(prior)
        retried = environment.append(2)
        consumable, findings = environment.writer.consumable_state()
        fingerprint = environment.writer.state_fingerprint()
        detail = {"FAILED": failed, "MID_TERMINAL": mid, "RETRY": retried,
                  "CONSUMABLE": [consumable, findings],
                  "VERSION": fingerprint["MEMORY"]["VERSION"]}
        return (not failed[0] and mid == "EXACT_PRIOR_COMPLETE"
                and retried[0] and retried[2] == "PUBLISHED"
                and consumable
                and fingerprint["MEMORY"]["VERSION"] == 2), detail
    finally:
        environment.close()


def case_duplicate_event_refused():
    """Duplicate event or request IDs are refused with an exact prior state."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        prior = environment.writer.state_fingerprint()
        # Each probe breaks exactly ONE uniqueness rule, so a weakened check
        # on either cannot hide behind the other.
        duplicate_event = environment.append(1, request_id="RQ-FRESH")
        duplicate_request = environment.append(2, event_id="EV-9999",
                                               request_id="RQ-0001")
        terminal = environment.writer.classify_terminal_state(prior)
        detail = {"DUP_EVENT": duplicate_event[:2],
                  "DUP_REQUEST": duplicate_request[:2], "TERMINAL": terminal}
        return (not duplicate_event[0] and not duplicate_request[0]
                and terminal == "EXACT_PRIOR_COMPLETE"), detail
    finally:
        environment.close()


def case_witness_leg_divergence_detected():
    """Only the witness leg diverges, and the state is still refused.

    Constructed by rolling the persisted pointer AND memory back to the prior
    generation together, so persisted and memory agree with each other and
    disagree only with the trust root's committed head. The v0.10.1 presence
    check would see an active version and a head and call it consistent."""
    environment = ENV.Environment()
    try:
        environment.append(1)
        first_digest = environment.store.bundle_digest(1)
        environment.append(2)
        clean, _findings = environment.writer.consumable_state()
        active_path = os.path.join(environment.store_root, "active.json")
        with open(active_path, "wb") as stream:
            stream.write(json.dumps({"ACTIVE_VERSION": 1,
                                     "BUNDLE_DIGEST": first_digest}
                                    ).encode("utf-8"))
        rebuilt, _rebuild_findings = environment.writer._rebuild_memory(1)
        environment.writer._publish(rebuilt, 1, first_digest)
        fingerprint = environment.writer.state_fingerprint()
        legs_agree = (fingerprint["PERSISTED"]["RECOMPUTED_DIGEST"]
                      == fingerprint["PERSISTED"]["ACTIVE_RECORDED_DIGEST"]
                      == fingerprint["MEMORY"]["PUBLISHED_DIGEST"])
        consumable, findings = environment.writer.consumable_state()
        detail = {"CLEAN": clean, "PERSISTED_AND_MEMORY_AGREE": legs_agree,
                  "WITNESS_HEAD": fingerprint["WITNESS"]["HEAD_DIGEST"][:12],
                  "PERSISTED": fingerprint["PERSISTED"]["RECOMPUTED_DIGEST"][:12],
                  "CONSUMABLE": [consumable, findings]}
        return (clean and legs_agree and not consumable
                and any(finding.startswith(
                    WRITER.PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":WITNESS")
                    for finding in findings)), detail
    finally:
        environment.close()


CASES = [
    ("V011-X-01", "valid_control", case_valid_control),
]
for _index, _point in enumerate(WRITER.TRIP_POINTS):
    CASES.append(("V011-X-%02d" % (_index + 2), "fault_" + _point.lower(),
                  _fault_case(_point)))
CASES.extend([
    ("V011-X-12", "qa_f05_exact_reproduction", case_qa_f05_exact_reproduction),
    ("V011-X-13", "qa_after_promote_corruption",
     case_qa_after_promote_corruption),
    ("V011-X-14", "rollback_after_witness_forbidden",
     case_rollback_after_witness_forbidden),
    ("V011-X-15", "kill_after_stage",
     _kill_case("AFTER_STAGE", "ROLLED_BACK")),
    ("V011-X-16", "kill_after_prepare",
     _kill_case("AFTER_PREPARE", "ROLLED_BACK")),
    ("V011-X-17", "kill_after_durable_commit",
     _kill_case("AFTER_DURABLE_COMMIT", "ROLLED_BACK")),
    ("V011-X-18", "kill_after_witness_commit",
     _kill_case("AFTER_WITNESS_COMMIT", "ROLLED_FORWARD")),
    ("V011-X-19", "kill_after_promote",
     _kill_case("AFTER_PROMOTE", "ROLLED_FORWARD")),
    ("V011-X-20", "kill_after_post_readback",
     _kill_case("AFTER_POST_READBACK", "ROLLED_FORWARD")),
    ("V011-X-21", "kill_before_publish",
     _kill_case("BEFORE_PUBLISH", "ROLLED_FORWARD")),
    ("V011-X-22", "restart_rebuilds_memory_from_durable_state",
     case_restart_rebuilds_memory_from_durable_state),
    ("V011-X-23", "mixed_state_is_never_consumable",
     case_mixed_state_is_never_consumable),
    ("V011-X-24", "corrupted_prepared_candidate",
     case_corrupted_prepared_candidate),
    ("V011-X-25", "quarantine_survives_restart", case_quarantine_survives_restart),
    ("V011-X-26", "retry_after_rollback", case_retry_after_rollback),
    ("V011-X-27", "duplicate_event_refused", case_duplicate_event_refused),
    ("V011-X-28", "witness_leg_divergence_detected",
     case_witness_leg_divergence_detected),
])
