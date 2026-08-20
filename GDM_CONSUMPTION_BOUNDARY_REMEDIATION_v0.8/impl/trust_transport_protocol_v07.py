"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.8 TRUST CORE.

This module is the v0.7 transport trust core, carried UNMODIFIED into the
v0.8 package solely so the preserved v0.6/v0.7 regression suites keep
running against their original target. It is NOT the v0.8 evidence model:
the Codex v0.8 handoff (V08-LEDGER-001, V08-BIND-001, V08-REPLAY-001)
measured that this design accepts a fully-rewritten artifact and an
unbound success. The v0.8 trust core is ledger_v08.py, a new namespace.
Do not extend this module.
"""

"""GDM v0.7 joint trust-state / transport protocol (RC-05).

The v0.6 QA finding behind RC-05: the engine and the transport could each
report locally plausible facts with no single owner-held protocol requiring
exact target binding, pre-existing authority, durable evidence, and
fail-closed reconciliation. This module IS that protocol.

`reconcile()` is the one entry point. It takes transport evidence (a ledger,
optionally its persisted artifact and a claimed summary) and produces a joint
report. Its authority surface is deliberately degenerate:

    AUTHORITY_EFFECT is the constant "NONE".
    LIVE_GDM_AUTHORITY_BINDING is the constant "BLOCKED".

There is no input - no green ledger, no persisted artifact, no reconciled
summary, no observation - that changes either constant. Transport evidence
may support or contradict an authority decision made elsewhere by the owner;
it cannot create, extend, replay, or promote one here.

Pure and deterministic.
"""

from transport_events_v07 import TransportEventLedger, TransportLedgerError

AUTHORITY_EFFECT = "NONE"
LIVE_GDM_AUTHORITY_BINDING = "BLOCKED"


def reconcile(ledger, persisted_dir=None, summary=None):
    """Fail-closed joint reconciliation of transport evidence.

    Returns a report dict. `acceptable` is True only when every check ran
    and none produced a finding. Nothing in the report is an authority
    decision; AUTHORITY_EFFECT is always NONE.
    """
    report = {
        "AUTHORITY_EFFECT": AUTHORITY_EFFECT,
        "LIVE_GDM_AUTHORITY_BINDING": LIVE_GDM_AUTHORITY_BINDING,
        "findings": [],
        "counters": {},
        "accounting": {},
        "persisted": False,
        "readback_ok": False,
        "acceptable": False,
    }
    if not isinstance(ledger, TransportEventLedger):
        report["findings"].append("NOT_A_TRANSPORT_LEDGER")
        return report

    validation = ledger.validate()
    report["findings"].extend(validation["findings"])
    report["counters"] = validation["counters"]
    report["accounting"] = ledger.accounting()
    if not ledger.reconciles():
        report["findings"].append("ATTEMPT_OUTCOME_ARITHMETIC_MISMATCH")

    if summary is not None:
        report["findings"].extend(ledger.summary_reconciles(summary))
        report["counters"] = ledger.read_counters()

    if persisted_dir is not None:
        ok, mismatches = ledger.readback_verify(persisted_dir)
        report["persisted"] = True
        report["readback_ok"] = ok
        if not ok:
            report["findings"].extend(mismatches)
    # Durable evidence rule: a ledger that was never persisted is UNKNOWN
    # history, not clean history. It cannot be "acceptable".
    else:
        report["findings"].append("TRANSPORT_LEDGER_NOT_PERSISTED")

    report["acceptable"] = not report["findings"]
    return report
