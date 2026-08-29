"""The approval kill-point record.

The architecture handoff requires every approval kill point to have ONE
documented deterministic outcome drawn from `ROLLBACK`, `ROLL_FORWARD`,
`QUARANTINE`, `RECONCILIATION_REQUIRED`, `FATAL_STOP`, with no orphan,
duplicate, or ambiguous approval usable afterwards.

Each point is driven at the real boundary: reach `CEO_REVIEW_REQUIRED`, submit
one APPROVE with a fixed idempotency key, let the service abort at the injected
point, restart it under the supervisor, and then measure — the disposition the
owner reports, the durable approval rows, the lifecycle state, and what the
same idempotency key returns on retry.

`RECONCILIATION_REQUIRED` and `QUARANTINE` are not produced by these eight
points, because the states that would require them (an approval record without
its lifecycle binding, a partially applied append) cannot arise once the two
appends are one ACID transaction arbitrated by an external witness. Those two
dispositions are therefore proven separately, by forcing the ambiguity
directly, in `RT-WITNESS-DIVERGENCE` and `RT-CORRUPT-STORE-QUARANTINE`. That
difference from the v0.3-derived expectation is a result, not an omission, and
it is reported as such rather than manufactured.
"""

import json
import os
import sqlite3
import tempfile

from harness_support_v04 import (
    CORE, OWNER, SUP, CALLER, OwnerFixture, intent, refused, run_case)

SECTION = "KILL_POINT"

VALID_DISPOSITIONS = set(CORE.RECOVERY_DISPOSITIONS) | {OWNER.CLEAN}


def _approvals(store_path, lifecycle_id):
    db = sqlite3.connect(store_path)
    try:
        return [row[0] for row in db.execute(
            "SELECT approval_id FROM approvals WHERE lifecycle_id=?",
            (lifecycle_id,)).fetchall()]
    finally:
        db.close()


def probe(kill_point):
    """Returns the measured record for one kill point."""
    fixture = OwnerFixture(kill_point=kill_point, kill_op="APPROVE")
    record = {"KILL_POINT": kill_point}
    try:
        handle, version = fixture.to_state(CORE.CEO_REVIEW_REQUIRED)
        record["PRE_STATE"] = fixture.api.snapshot(handle)["SNAPSHOT"]["STATE"]
        idem = "IDEM-KP-" + kill_point
        status, _ = refused(fixture.api.approve, handle, version,
                            fixture.ceo_auth(handle, version), idem)
        record["APPROVE_OUTCOME"] = status
        record["WORKER_EXIT"] = fixture.launch.wait(timeout=20)
        fixture.launch.terminate()

        fixture.launch = fixture.supervisor.launch()
        fixture._wait_ready()
        state = fixture.api.recovery_state()
        record["DISPOSITION"] = state["RECOVERY_STATE"]
        record["STORE_QUARANTINED"] = bool(state["STORE_QUARANTINED"])
        snapshot = fixture.api.snapshot(handle)["SNAPSHOT"]
        record["RESTART_STATE"] = snapshot["STATE"]
        rows = _approvals(fixture.supervisor.store_path, handle)
        record["DURABLE_APPROVALS"] = len(rows)
        record["APPROVAL_BOUND_TO_LIFECYCLE"] = bool(
            rows and snapshot["APPROVAL_ID"] == rows[0])
        record["ORPHAN_APPROVAL"] = bool(rows) and not \
            record["APPROVAL_BOUND_TO_LIFECYCLE"]

        retry_status, retry = refused(
            fixture.api.approve, handle, snapshot["STATE_VERSION"],
            fixture.ceo_auth(handle, snapshot["STATE_VERSION"]), idem)
        record["RETRY_OUTCOME"] = retry_status
        after = _approvals(fixture.supervisor.store_path, handle)
        record["APPROVALS_AFTER_RETRY"] = len(after)
        record["REMINTED"] = len(after) > max(1, len(rows))
        if retry_status == "ACCEPTED" and rows:
            record["RETRY_IDENTICAL"] = \
                retry.get("APPROVAL_REFERENCE") == rows[0]
        else:
            record["RETRY_IDENTICAL"] = None

        # a clean valid control must still complete on this store
        final = fixture.full_cycle()
        record["POSITIVE_CONTROL"] = final["VERIFIED"]["SNAPSHOT"]["STATE"]
        return record
    finally:
        fixture.destroy()


def _case(kill_point, records):
    def case():
        record = probe(kill_point)
        records.append(record)
        if record["DISPOSITION"] not in VALID_DISPOSITIONS:
            return False, "undefined disposition: " + str(
                record["DISPOSITION"])
        if record["DURABLE_APPROVALS"] > 1:
            return False, "%d approvals accumulated" % record[
                "DURABLE_APPROVALS"]
        if record["ORPHAN_APPROVAL"]:
            return False, "an orphan approval survived"
        if record["APPROVALS_AFTER_RETRY"] > 1:
            return False, "the retry minted a second approval"
        if record["REMINTED"]:
            return False, "the same idempotency key re-minted"
        if record["RETRY_IDENTICAL"] is False:
            return False, "the retry returned a different approval"
        if record["POSITIVE_CONTROL"] != CORE.VERIFIED:
            return False, "the clean control did not complete"
        return True, "%s / approvals=%d / retry=%s / control=%s" % (
            record["DISPOSITION"], record["DURABLE_APPROVALS"],
            record["RETRY_OUTCOME"], record["POSITIVE_CONTROL"])
    return case


def register(results, fixture=None, records=None):
    records = records if records is not None else []
    for kill_point in OWNER.KILL_POINTS:
        run_case(results, "KP-" + kill_point, SECTION,
                 _case(kill_point, records))
    return records
