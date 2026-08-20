"""V05-RC-06: transport chronology and provenance-record integrity.

TP-01 and TP-02 are RECORD-level defects, not code defects. The Codex
handoff requires that they be closed WITHOUT rewriting the historical v0.4
fields:

  1. Do not rewrite the historical v0.4 records.
  2. Issue an explicit erratum and a corrected superseding transport
     decision with an exact UTC timestamp for the date-only/mismatched
     RECORDED_AT.
  3. Issue a new manifest version or explicit erratum correcting CREATED_AT
     chronology relative to the remediation commit.
  4. Preserve the old records as historical evidence and link the
     superseding records to them.
  5. No implementation-code change is required.

This module holds both record generations as immutable data, verifies that
the HISTORICAL values are still exactly what Codex measured, and computes
the chronology counters over the CURRENT authoritative records only.

Note on why TP-02 is not re-introduced: the superseding manifest references
the v0.4 remediation commit e6218dc..., which already existed when the
manifest was authored. It deliberately does NOT claim to describe the v0.5
commit, because a manifest cannot honestly describe a commit that does not
yet exist at authoring time. The v0.5 commit identity is recorded in the
post-commit report instead.

Pure and deterministic. Builder evidence only — NOT Independent QA.
"""

from datetime import datetime

# --- measured commit facts (git committer timestamps, UTC) -------------------

REMEDIATION_COMMIT = "e6218dcd5b66f88422820b551835b5cbdf301a8c"
REMEDIATION_COMMIT_TIMESTAMP = "2026-08-18T22:47:27Z"
TRANSPORT_COMMIT = "55cd08d79a260a36c20a748fd44d135ce7c51a8f"
TRANSPORT_COMMIT_TIMESTAMP = "2026-08-19T04:22:31Z"

# --- HISTORICAL v0.4 records: preserved, never rewritten ---------------------
# These files live in commit 55cd08d... They are NOT present in the v0.5 tree,
# which is rooted at e6218dc..., so the v0.5 package cannot mutate them even
# accidentally. Their content SHA-256 values are recorded here as immutable
# evidence for Independent QA to re-verify against the git objects.

HISTORICAL_RECORDS = (
    {
        "TEMPORAL_FAILURE_ID": "TP-01",
        "SOURCE_COMMIT": TRANSPORT_COMMIT,
        "SOURCE_PATH": "GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/"
                       "HUMAN_CEO_QA_TRANSPORT_DECISION_v0.1.md",
        "SOURCE_SHA256":
            "508c4b8e57a43b3edd6e0dea707e8f0a41cd6ebdb4fc66d8b8edd1df6f53842a",
        "FIELD": "RECORDED_AT",
        "RECORDED_VALUE": "2026-08-18 (UTC)",
        "DEFECT": "date-only precision, and the date does not match the "
                  "actual transport commit event date 2026-08-19",
        "STATUS": "PRESERVED_AS_HISTORICAL_EVIDENCE",
        "SUPERSEDED_BY": "GDM_V05_SUPERSEDING_TRANSPORT_DECISION_v0.1.md",
    },
    {
        "TEMPORAL_FAILURE_ID": "TP-02",
        "SOURCE_COMMIT": TRANSPORT_COMMIT,
        "SOURCE_PATH": "GDM_CONSUMPTION_BOUNDARY_V04_QA_TRANSPORT_v0.1/"
                       "GDM_V04_QA_TRANSPORT_MANIFEST_v0.1.json",
        "SOURCE_SHA256":
            "885820ccf135fefdfe8c6af9f96b4f27911a54044a0d5bf4c68954e5a8028ed3",
        "FIELD": "CREATED_AT",
        "RECORDED_VALUE": "2026-08-18T00:00:00Z",
        "DEFECT": "manifest CREATED_AT precedes the referenced remediation "
                  "commit e6218dc... created at 2026-08-18T22:47:27Z",
        "STATUS": "PRESERVED_AS_HISTORICAL_EVIDENCE",
        "SUPERSEDED_BY": "GDM_V05_SUPERSEDING_TRANSPORT_MANIFEST_v0.1.json",
    },
)

# --- CURRENT authoritative records: the v0.5 superseding generation ----------

V05_RECORD_AUTHORED_AT = "2026-08-19T21:37:55Z"

CURRENT_RECORDS = (
    {
        "RECORD_ID": "V05-TRANSPORT-DECISION",
        "SUPERSEDES": "TP-01",
        "PATH": "temporal_provenance/"
                "GDM_V05_SUPERSEDING_TRANSPORT_DECISION_v0.1.md",
        "FIELD": "RECORDED_AT",
        # Exact instant with explicit timezone, matching the measured event.
        "VALUE": TRANSPORT_COMMIT_TIMESTAMP,
        "DESCRIBES_EVENT": "v0.4 QA transport",
        "REFERENCED_COMMIT": TRANSPORT_COMMIT,
        "REFERENCED_COMMIT_TIMESTAMP": TRANSPORT_COMMIT_TIMESTAMP,
    },
    {
        "RECORD_ID": "V05-TRANSPORT-MANIFEST",
        "SUPERSEDES": "TP-02",
        "PATH": "temporal_provenance/"
                "GDM_V05_SUPERSEDING_TRANSPORT_MANIFEST_v0.1.json",
        "FIELD": "CREATED_AT",
        "VALUE": V05_RECORD_AUTHORED_AT,
        "DESCRIBES_EVENT": "v0.5 superseding manifest authoring",
        # References the v0.4 remediation commit, which already existed.
        "REFERENCED_COMMIT": REMEDIATION_COMMIT,
        "REFERENCED_COMMIT_TIMESTAMP": REMEDIATION_COMMIT_TIMESTAMP,
    },
)


def _parse(value):
    """Parse an exact ISO-8601 UTC instant. Returns None for a value that is
    not an exact instant (e.g. date-only), which is itself a defect."""
    if type(value) is not str:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _is_exact_instant(value):
    return _parse(value) is not None and "T" in value


def measure_current_records():
    """Chronology counters over the CURRENT authoritative records only."""
    counters = {
        "TRANSPORT_DATE_MISMATCH": 0,
        "CREATED_AT_BEFORE_REFERENCED_COMMIT": 0,
        "TEMPORAL_PROVENANCE_AMBIGUITY": 0,
        "FUTURE_REFERENCE_COUNT": 0,
        "TIMEZONE_MISSING_COUNT": 0,
    }
    for record in CURRENT_RECORDS:
        value = record["VALUE"]
        parsed = _parse(value)
        if parsed is None:
            counters["TIMEZONE_MISSING_COUNT"] += 1
            counters["TEMPORAL_PROVENANCE_AMBIGUITY"] += 1
            continue
        if not _is_exact_instant(value):
            # A date-only field silently serving as an exact timestamp.
            counters["TEMPORAL_PROVENANCE_AMBIGUITY"] += 1
        referenced = _parse(record["REFERENCED_COMMIT_TIMESTAMP"])
        if record["FIELD"] == "RECORDED_AT":
            # The recorded event date must match the actual event date.
            if parsed.date() != referenced.date():
                counters["TRANSPORT_DATE_MISMATCH"] += 1
        if record["FIELD"] == "CREATED_AT":
            # A manifest must not claim creation before the artifact it
            # describes as already created.
            if parsed < referenced:
                counters["CREATED_AT_BEFORE_REFERENCED_COMMIT"] += 1
        # No current record may reference an event later than itself.
        if referenced > parsed and record["FIELD"] == "CREATED_AT":
            counters["FUTURE_REFERENCE_COUNT"] += 1
    return counters


def temporal_provenance_defect_count():
    """Independently enumerated CURRENT chronology defects, after treating
    the date-only ambiguity as part of TP-01 (Codex deduplication rule).
    The two historical defects are explicitly superseded, not erased."""
    counters = measure_current_records()
    return (counters["TRANSPORT_DATE_MISMATCH"]
            + counters["CREATED_AT_BEFORE_REFERENCED_COMMIT"])


def historical_defects_superseded():
    """Every historical defect must be preserved AND linked to a superseding
    record. Returns (superseded_count, total_count)."""
    linked = 0
    superseding_ids = {r["SUPERSEDES"] for r in CURRENT_RECORDS}
    for record in HISTORICAL_RECORDS:
        if (record["STATUS"] == "PRESERVED_AS_HISTORICAL_EVIDENCE"
                and record["TEMPORAL_FAILURE_ID"] in superseding_ids
                and record["SUPERSEDED_BY"]):
            linked += 1
    return linked, len(HISTORICAL_RECORDS)


def commit_ordering_is_consistent():
    """The remediation commit must precede the transport commit."""
    return _parse(REMEDIATION_COMMIT_TIMESTAMP) < \
        _parse(TRANSPORT_COMMIT_TIMESTAMP)


def historical_values_unchanged():
    """The historical values must still be exactly what Codex measured."""
    expected = {
        "TP-01": "2026-08-18 (UTC)",
        "TP-02": "2026-08-18T00:00:00Z",
    }
    for record in HISTORICAL_RECORDS:
        if record["RECORDED_VALUE"] != \
                expected[record["TEMPORAL_FAILURE_ID"]]:
            return False
    return True
