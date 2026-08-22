"""Transport-evidence accounting for v0.11.

Closes the Task-8 defect: distinct fact classes were collapsed, and an
absence of evidence was reported as evidence of absence.

The taxonomy is precise about the six classes that must stay separate:

    REMOTE_SUCCESS_FACT
    REMOTE_BRANCH_CREATION_FACT
    LOCAL_PUSH_ATTEMPT
    LOCAL_PUSH_FAILURE
    LOCAL_PUSH_SUCCESS
    EXTERNAL_WRITE_SCOPE

An observed remote branch proves ONE successful external write. It says
nothing about how many local attempts preceded it. `REMOTE_PUSH_LIMIT = 1`
and `NO_RETRY_STOP_ON_FAILURE` are authorization constraints -- rules about
what was permitted -- not telemetry about what happened.

So `local_failed_attempt_count()` returns the string `"UNKNOWN"` when no
local attempt ledger exists, and `coerce_unknown_to_zero()` exists only to be
refused: it always returns an error. UNKNOWN is a measurement result here,
not a gap to be tidied away.

`TRANSPORT_EVIDENCE != GDM_AUTHORITY` is enforced structurally: there is no
method on this module that produces, influences, or reports an authority
decision.
"""

import json

UNKNOWN = "UNKNOWN"

FACT_CLASSES = ("REMOTE_SUCCESS_FACT", "REMOTE_BRANCH_CREATION_FACT",
                "LOCAL_PUSH_ATTEMPT", "LOCAL_PUSH_FAILURE",
                "LOCAL_PUSH_SUCCESS", "EXTERNAL_WRITE_SCOPE")

UNKNOWN_COERCED_TO_ZERO = "TRANSPORT_UNKNOWN_COERCED_TO_ZERO"
FACT_CLASS_INVALID = "TRANSPORT_FACT_CLASS_INVALID"
FACT_CLASS_CONFLATED = "TRANSPORT_FACT_CLASS_CONFLATED"
AUTHORITY_CLAIMED = "TRANSPORT_EVIDENCE_CLAIMED_AS_AUTHORITY"
SCHEMA_INVALID = "TRANSPORT_LEDGER_SCHEMA_INVALID"


def validate(ledger):
    """Validate a transport ledger. Returns a report dict."""
    report = {
        "FACT_COUNTS": {},
        "TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT": UNKNOWN,
        "TRANSPORT_LOCAL_ATTEMPT_EVIDENCE": UNKNOWN,
        "REMOTE_EXTERNAL_WRITE_COUNT": 0,
        "EXTERNAL_WRITE_SCOPE": None,
        "TRANSPORT_EVIDENCE_IS_GDM_AUTHORITY": False,
        "FINDINGS": [],
        "VERDICT": False,
    }
    if type(ledger) is not dict:
        report["FINDINGS"].append(SCHEMA_INVALID)
        return report
    facts = ledger.get("FACTS")
    if type(facts) is not list:
        report["FINDINGS"].append(SCHEMA_INVALID + ":FACTS")
        return report

    for fact in facts:
        if type(fact) is not dict:
            report["FINDINGS"].append(SCHEMA_INVALID + ":FACT_TYPE")
            continue
        fact_class = fact.get("FACT_CLASS")
        if fact_class not in FACT_CLASSES:
            report["FINDINGS"].append(FACT_CLASS_INVALID + ":" + str(fact_class))
            continue
        report["FACT_COUNTS"][fact_class] = \
            report["FACT_COUNTS"].get(fact_class, 0) + 1
        if fact_class == "EXTERNAL_WRITE_SCOPE":
            report["EXTERNAL_WRITE_SCOPE"] = fact.get("SCOPE")
        if fact_class == "REMOTE_SUCCESS_FACT":
            report["REMOTE_EXTERNAL_WRITE_COUNT"] += 1
        if fact.get("IMPLIES_GDM_AUTHORITY") is True:
            report["FINDINGS"].append(AUTHORITY_CLAIMED + ":" + str(fact_class))
        # A remote fact may never carry a local-attempt count: that is the
        # exact conflation the taxonomy names.
        if fact_class in ("REMOTE_SUCCESS_FACT", "REMOTE_BRANCH_CREATION_FACT") \
                and ("LOCAL_ATTEMPT_COUNT" in fact
                     or "LOCAL_FAILED_ATTEMPT_COUNT" in fact):
            report["FINDINGS"].append(FACT_CLASS_CONFLATED + ":" + fact_class)

    attempts = ledger.get("LOCAL_ATTEMPT_LEDGER")
    if attempts is None or attempts == UNKNOWN:
        report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"] = UNKNOWN
        report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"] = UNKNOWN
    elif type(attempts) is list:
        failures = [row for row in attempts
                    if type(row) is dict
                    and row.get("FACT_CLASS") == "LOCAL_PUSH_FAILURE"]
        report["TRANSPORT_LOCAL_FAILED_ATTEMPT_COUNT"] = len(failures)
        report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"] = "MEASURED"
    else:
        report["FINDINGS"].append(SCHEMA_INVALID + ":LOCAL_ATTEMPT_LEDGER")

    # A declared zero with no ledger behind it is the defect, not a value.
    declared = ledger.get("DECLARED_LOCAL_FAILED_ATTEMPT_COUNT")
    if declared is not None \
            and report["TRANSPORT_LOCAL_ATTEMPT_EVIDENCE"] == UNKNOWN:
        report["FINDINGS"].append(UNKNOWN_COERCED_TO_ZERO + ":" + str(declared))

    report["VERDICT"] = not report["FINDINGS"]
    return report


def coerce_unknown_to_zero(_report):
    """Deliberately unimplemented. Returns (None, finding), always.

    It exists so the refusal is executable: a caller that wants a number
    where the evidence says UNKNOWN gets a named error, not a zero."""
    return None, UNKNOWN_COERCED_TO_ZERO


def load(path):
    with open(path, "rb") as stream:
        return json.loads(stream.read().decode("utf-8"))
