"""GUI evidence capture.

Rule 4: GUI evidence is evidence ONLY, never canonical GDM authority.
Rule 8: record before/after evidence for every simulated GUI action.

Every evidence record carries its own non-authority declaration, and the
promotion path is not merely absent -- it is present and it REFUSES, so an
attempt to promote evidence to authority produces a typed finding instead of
silently doing nothing.
"""

import gui_capability_v01 as C
import parser_v01 as PARSE

_SEALED = C.sealed_interface()

EVIDENCE_INVALID = "EVIDENCE_INVALID"
EVIDENCE_PAIR_INCOMPLETE = "EVIDENCE_PAIR_INCOMPLETE"
EVIDENCE_PROMOTION_REFUSED = "EVIDENCE_PROMOTION_REFUSED"

EVIDENCE_KEYS = ("EVIDENCE_ID", "INTENT_ID", "TARGET_ID", "EXECUTION_CLASS",
                 "GUI_MODE", "PHASE", "CAPTURED_AT", "SURFACE_DIGEST",
                 "SURFACE_SUMMARY", "SIMULATED", "AUTHORITY_EFFECT",
                 "EVIDENCE_CLASS", "CANONICAL_GDM_AUTHORITY",
                 "ROOT_KEY_ID", "SCHEMA")

BEFORE = "BEFORE"
AFTER = "AFTER"


def surface_digest(surface_summary):
    return C.digest(C.EVIDENCE_DOMAIN, surface_summary)


def capture(authority, intent_id, target_id, execution_class, gui_mode,
            phase, captured_at, surface_summary):
    """Mint one evidence record. Always SIMULATED, always non-authority."""
    if phase not in (BEFORE, AFTER):
        return None, [EVIDENCE_INVALID + ":PHASE"]
    if type(surface_summary) is not str:
        return None, [EVIDENCE_INVALID + ":SURFACE_SUMMARY"]
    record = authority.mint(C.EVIDENCE_DOMAIN, {
        "EVIDENCE_ID": C.digest("GDM-GUI-V01-EVID", intent_id, phase,
                                captured_at)[:32],
        "INTENT_ID": intent_id,
        "TARGET_ID": target_id,
        "EXECUTION_CLASS": execution_class,
        "GUI_MODE": gui_mode,
        "PHASE": phase,
        "CAPTURED_AT": captured_at,
        "SURFACE_DIGEST": surface_digest(surface_summary),
        "SURFACE_SUMMARY": surface_summary,
        # these four are the whole point of rule 4 and are non-negotiable
        "SIMULATED": True,
        "AUTHORITY_EFFECT": "NONE",
        "EVIDENCE_CLASS": "GUI_OBSERVATION_EVIDENCE_ONLY",
        "CANONICAL_GDM_AUTHORITY": "NO",
    })
    return record, []


def verify_evidence(record, capability):
    """Total. Returns (body, findings)."""
    try:
        if not _SEALED.minted_capability(capability):
            return None, [C.CAPABILITY_NOT_OWNER_MINTED]
        if not _SEALED.minted_record(record):
            return None, [EVIDENCE_INVALID + ":NOT_OWNER_MINTED"]
        ok, reason = capability.verify(record, C.EVIDENCE_DOMAIN)
        if not ok:
            return None, [EVIDENCE_INVALID + ":" + str(reason)]
        body = record.body()
        shape = PARSE.exact_keys(body, EVIDENCE_KEYS)
        if shape:
            return None, [EVIDENCE_INVALID + ":SHAPE"]
        if body.get("SIMULATED") is not True:
            return None, [EVIDENCE_INVALID + ":NOT_SIMULATED"]
        if body.get("AUTHORITY_EFFECT") != "NONE" \
                or body.get("CANONICAL_GDM_AUTHORITY") != "NO":
            return None, [EVIDENCE_INVALID + ":AUTHORITY_CLAIM"]
        if body.get("SURFACE_DIGEST") != surface_digest(
                body.get("SURFACE_SUMMARY")):
            return None, [EVIDENCE_INVALID + ":SURFACE_DIGEST"]
        return body, []
    except Exception:
        return None, [EVIDENCE_INVALID + ":CONTAINED"]


def verify_pair(before_record, after_record, capability, intent_id):
    """Rule 8. A simulated action is only evidenced if BOTH halves exist,
    verify, belong to the SAME intent, and are ordered BEFORE then AFTER."""
    try:
        before, findings = verify_evidence(before_record, capability)
        if findings:
            return None, [EVIDENCE_PAIR_INCOMPLETE + ":BEFORE:" + findings[0]]
        after, findings = verify_evidence(after_record, capability)
        if findings:
            return None, [EVIDENCE_PAIR_INCOMPLETE + ":AFTER:" + findings[0]]
        if before["PHASE"] != BEFORE or after["PHASE"] != AFTER:
            return None, [EVIDENCE_PAIR_INCOMPLETE + ":PHASE_ORDER"]
        for field in ("INTENT_ID", "TARGET_ID", "EXECUTION_CLASS"):
            if before[field] != after[field]:
                return None, [EVIDENCE_PAIR_INCOMPLETE + ":" + field]
        if before["INTENT_ID"] != intent_id:
            return None, [EVIDENCE_PAIR_INCOMPLETE + ":INTENT_MISMATCH"]
        return {"BEFORE": before, "AFTER": after,
                "SURFACE_CHANGED": before["SURFACE_DIGEST"]
                                   != after["SURFACE_DIGEST"],
                "AUTHORITY_EFFECT": "NONE",
                "CANONICAL_GDM_AUTHORITY": "NO"}, []
    except Exception:
        return None, [EVIDENCE_PAIR_INCOMPLETE + ":CONTAINED"]


def promote_to_authority(evidence_record):
    """Rule 4, made explicit and executable.

    This function exists so that "evidence is never authority" is a REFUSAL
    a test can observe, not an absence a reader has to take on trust. There is
    no argument, no flag and no capability that makes it return anything else.
    """
    return None, [EVIDENCE_PROMOTION_REFUSED,
                  "GUI_EVIDENCE_IS_NOT_CANONICAL_GDM_AUTHORITY"]
