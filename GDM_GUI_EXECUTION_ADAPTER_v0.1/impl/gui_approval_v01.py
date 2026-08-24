"""Single-use CEO approval tokens.

Rule 1: APPROVED_FOR_SINGLE_ACTION must be single-use.
Rule 2: no approval token may be replayed.

Three independent defences, because each alone has a known bypass:

  1. the token is an OWNER-MINTED sealed record -- a caller-constructed
     look-alike is refused (the v0.10 F16 lesson);
  2. the token is bound to EXACTLY ONE intent fingerprint, target, execution
     class and GUI mode -- it cannot be carried to a different action;
  3. spend is recorded DURABLY by the owner, keyed by approval identity, so a
     replay is refused even by a fresh adapter instance in a new process
     (the v0.10 cross-epoch lesson).
"""

import gui_action_v01 as ACT
import gui_capability_v01 as C
import parser_v01 as PARSE

_SEALED = C.sealed_interface()

APPROVAL_INVALID = "APPROVAL_TOKEN_INVALID"
APPROVAL_ALREADY_SPENT = "APPROVAL_TOKEN_ALREADY_SPENT"
APPROVAL_SCOPE_MISMATCH = "APPROVAL_SCOPE_MISMATCH"
APPROVAL_NOT_OWNER_ISSUED = "APPROVAL_NOT_OWNER_ISSUED"

APPROVAL_KEYS = ("APPROVAL_ID", "APPROVAL_NONCE", "INTENT_FINGERPRINT",
                 "TARGET_ID", "EXECUTION_CLASS", "GUI_MODE",
                 "ACTION_CLASSIFICATION", "APPROVED_BY", "APPROVED_AT",
                 "SINGLE_USE", "ROOT_KEY_ID", "SCHEMA")
APPROVAL_TYPES = {"APPROVAL_ID": str, "APPROVAL_NONCE": str,
                  "INTENT_FINGERPRINT": str, "TARGET_ID": str,
                  "EXECUTION_CLASS": str, "GUI_MODE": str,
                  "ACTION_CLASSIFICATION": str, "APPROVED_BY": str,
                  "APPROVED_AT": str, "SINGLE_USE": bool}


def spend_key(approval_body):
    return C.digest("GDM-GUI-V01-SPEND", approval_body.get("APPROVAL_ID"),
                    approval_body.get("APPROVAL_NONCE"))


def issue_approval(authority, intent, classification, approved_by,
                   approved_at, approval_id, approval_nonce):
    """Only the Human CEO path mints this. Returns (record, findings).

    A PROHIBITED action can be approved for the RECORD -- so the decision is
    visible and auditable -- but `consume` will still refuse to let it
    execute live. Approval is not permission to break rule 7."""
    normalised, findings = ACT.validate_intent(intent)
    if findings:
        return None, findings
    record = authority.mint(C.APPROVAL_DOMAIN, {
        "APPROVAL_ID": approval_id,
        "APPROVAL_NONCE": approval_nonce,
        "INTENT_FINGERPRINT": ACT.intent_fingerprint(normalised),
        "TARGET_ID": normalised["TARGET_ID"],
        "EXECUTION_CLASS": normalised["EXECUTION_CLASS"],
        "GUI_MODE": normalised["GUI_MODE"],
        "ACTION_CLASSIFICATION": classification,
        "APPROVED_BY": approved_by,
        "APPROVED_AT": approved_at,
        "SINGLE_USE": True,
    })
    return record, []


def verify_approval(token, capability, authority, intent, classification):
    """Total. Returns (body, findings). Does NOT spend."""
    try:
        if not _SEALED.intact():
            return None, [C.BOUNDARY_TAMPERED]
        if not _SEALED.minted_capability(capability):
            return None, [C.CAPABILITY_NOT_OWNER_MINTED]
        if not _SEALED.minted_record(token):
            return None, [APPROVAL_NOT_OWNER_ISSUED]
        ok, reason = capability.verify(token, C.APPROVAL_DOMAIN)
        if not ok:
            return None, [APPROVAL_INVALID + ":" + str(reason)]
        body = token.body()
        shape = PARSE.exact_keys(body, APPROVAL_KEYS)
        if shape:
            return None, [APPROVAL_INVALID + ":SHAPE"]
        typed = PARSE.exact_types(body, APPROVAL_TYPES)
        if typed:
            return None, [APPROVAL_INVALID + ":" + typed[0]]
        if body["SINGLE_USE"] is not True:
            return None, [APPROVAL_INVALID + ":NOT_SINGLE_USE"]
        normalised, findings = ACT.validate_intent(intent)
        if findings:
            return None, findings
        # every scope field compared INDEPENDENTLY so the exact mismatch is
        # visible to a reviewer
        for field, expected in (
                ("INTENT_FINGERPRINT", ACT.intent_fingerprint(normalised)),
                ("TARGET_ID", normalised["TARGET_ID"]),
                ("EXECUTION_CLASS", normalised["EXECUTION_CLASS"]),
                ("GUI_MODE", normalised["GUI_MODE"]),
                ("ACTION_CLASSIFICATION", classification)):
            if body.get(field) != expected:
                return None, [APPROVAL_SCOPE_MISMATCH + ":" + field]
        if authority.is_spent(spend_key(body)):
            return None, [APPROVAL_ALREADY_SPENT]
        return body, []
    except Exception:
        return None, [APPROVAL_INVALID + ":CONTAINED"]


def consume(token, capability, authority, intent, classification):
    """Verify AND spend, atomically from the caller's point of view.

    Returns (body, findings). After a successful consume the same token is
    permanently spent -- including for a different adapter instance in a
    different process, because the spend record is durable and owner-held."""
    body, findings = verify_approval(token, capability, authority, intent,
                                     classification)
    if findings:
        return None, findings
    if ACT.live_execution_forbidden(classification):
        # rule 7: approval does not authorise a prohibited class
        return None, [C.PROHIBITED_ACTION_CLASS + ":" +
                      str(body.get("ACTION_CLASSIFICATION"))]
    try:
        authority.record_spend(spend_key(body))
    except Exception:
        return None, [APPROVAL_INVALID + ":SPEND_FAILED"]
    return body, []
