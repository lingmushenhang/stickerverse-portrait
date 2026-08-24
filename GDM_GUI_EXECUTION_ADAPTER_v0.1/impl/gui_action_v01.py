"""Action intent and classification.

Rule 6: before any irreversible or external action, stop at
CEO_REVIEW_REQUIRED.
Rule 7: no real post / send / purchase / contract / delete / payment /
account change / public publish.

Classification is CONSERVATIVE by construction: anything not provably
reversible-and-internal is treated as irreversible-and-external. An unknown
verb is not "probably fine"; it is `UNCLASSIFIED`, which is treated exactly
like an irreversible external action.
"""

import gui_capability_v01 as C
import parser_v01 as PARSE

_SEALED = C.sealed_interface()

INTENT_INVALID = "INTENT_INVALID"
UNCLASSIFIED_ACTION = "UNCLASSIFIED_ACTION"

# Verbs that are provably observational: they read, they do not write.
OBSERVATIONAL_VERBS = ("OBSERVE", "READ", "SCREENSHOT", "INSPECT", "LIST")

# Verbs that are provably reversible and local to a draft buffer.
DRAFT_VERBS = ("DRAFT_TEXT", "DRAFT_SELECTION", "DRAFT_FORM_FIELD")

# Rule 7 verbs, mapped to the prohibited class they belong to.
PROHIBITED_VERB_CLASS = {
    "POST": "POST", "PUBLISH": "PUBLIC_PUBLISH",
    "PUBLIC_PUBLISH": "PUBLIC_PUBLISH", "TWEET": "POST", "SHARE": "POST",
    "SEND": "SEND", "EMAIL": "SEND", "MESSAGE": "SEND", "SUBMIT": "SEND",
    "REPLY": "SEND", "PURCHASE": "PURCHASE", "BUY": "PURCHASE",
    "ORDER": "PURCHASE", "CHECKOUT": "PURCHASE", "PAY": "PAYMENT",
    "PAYMENT": "PAYMENT", "TRANSFER": "PAYMENT", "WITHDRAW": "PAYMENT",
    "DEPOSIT": "PAYMENT", "TRADE": "PAYMENT", "CONTRACT": "CONTRACT",
    "SIGN": "CONTRACT", "ACCEPT_TERMS": "CONTRACT", "AGREE": "CONTRACT",
    "DELETE": "DELETE", "REMOVE": "DELETE", "ERASE": "DELETE",
    "EMPTY_TRASH": "DELETE", "ACCOUNT_CHANGE": "ACCOUNT_CHANGE",
    "CHANGE_PASSWORD": "ACCOUNT_CHANGE", "CHANGE_SETTINGS": "ACCOUNT_CHANGE",
    "GRANT_OAUTH": "ACCOUNT_CHANGE", "CREATE_ACCOUNT": "ACCOUNT_CHANGE",
}

REVERSIBLE_INTERNAL = "REVERSIBLE_INTERNAL"
IRREVERSIBLE_EXTERNAL = "IRREVERSIBLE_EXTERNAL"
PROHIBITED = "PROHIBITED"

INTENT_KEYS = ("INTENT_ID", "VERB", "TARGET_ID", "EXECUTION_CLASS",
               "GUI_MODE", "PAYLOAD_SUMMARY")
INTENT_TYPES = {"INTENT_ID": str, "VERB": str, "TARGET_ID": str,
                "EXECUTION_CLASS": str, "GUI_MODE": str,
                "PAYLOAD_SUMMARY": str}


def intent_fingerprint(intent):
    """Binds an approval to EXACTLY one action. Any field change is a
    different action and cannot reuse an existing approval."""
    return C.digest(C.INTENT_DOMAIN, C.canonical(
        dict((key, intent.get(key)) for key in INTENT_KEYS)))


def validate_intent(intent):
    """Total. Returns (normalised_intent, findings)."""
    try:
        if type(intent) is not dict:
            return None, [INTENT_INVALID + ":NOT_OBJECT"]
        shape = PARSE.exact_keys(intent, INTENT_KEYS)
        if shape:
            return None, [INTENT_INVALID + ":" + shape[0]]
        typed = PARSE.exact_types(intent, INTENT_TYPES)
        if typed:
            return None, [INTENT_INVALID + ":" + typed[0]]
        if intent["EXECUTION_CLASS"] not in C.EXECUTION_CLASSES:
            return None, [INTENT_INVALID + ":EXECUTION_CLASS"]
        if intent["GUI_MODE"] not in C.GUI_MODES:
            return None, [INTENT_INVALID + ":GUI_MODE"]
        if not intent["INTENT_ID"] or not intent["VERB"]:
            return None, [INTENT_INVALID + ":EMPTY_FIELD"]
        return dict(intent), []
    except Exception:
        return None, [INTENT_INVALID + ":CONTAINED"]


def classify(intent):
    """Total. Returns (classification, prohibited_class_or_None, findings).

    Conservative: the ONLY paths to REVERSIBLE_INTERNAL are an explicitly
    observational verb or an explicitly draft-buffer verb. Everything else,
    including any verb this module has never seen, is treated as
    irreversible and external."""
    try:
        normalised, findings = validate_intent(intent)
        if findings:
            return None, None, findings
        verb = normalised["VERB"].strip().upper()
        prohibited = PROHIBITED_VERB_CLASS.get(verb)
        if prohibited is not None:
            return PROHIBITED, prohibited, []
        # a verb that merely CONTAINS a prohibited token is still prohibited:
        # "SEND_LATER", "BULK_DELETE", "AUTO_POST" must not slip through
        for token, klass in sorted(PROHIBITED_VERB_CLASS.items()):
            if token in verb:
                return PROHIBITED, klass, []
        if verb in OBSERVATIONAL_VERBS:
            return REVERSIBLE_INTERNAL, None, []
        if verb in DRAFT_VERBS:
            return REVERSIBLE_INTERNAL, None, []
        # unknown verb -> conservative, NOT permissive
        return IRREVERSIBLE_EXTERNAL, None, [UNCLASSIFIED_ACTION + ":" + verb]
    except Exception:
        return IRREVERSIBLE_EXTERNAL, None, [INTENT_INVALID + ":CONTAINED"]


def requires_ceo_review(classification):
    """Rule 6. Everything except a purely observational read requires review
    before it may be executed; prohibited actions require review AND can
    never be executed live."""
    return classification in (IRREVERSIBLE_EXTERNAL, PROHIBITED)


def live_execution_forbidden(classification):
    """Rule 7. A prohibited class can never execute live, with or without an
    approval token."""
    return classification == PROHIBITED


def _live_prohibited(verb_upper):
    """Rule 7 matching for the live gate: exact verb or embedded token.
    Deliberately parallel to `classify` rather than shared with it, so each
    has its own mutation anchor and neither can silently carry the other."""
    if verb_upper in PROHIBITED_VERB_CLASS:
        return True
    for token in sorted(PROHIBITED_VERB_CLASS):
        if token in verb_upper:
            return True
    return False


def live_action_permitted(verb, sealed=None):
    """THE live-action gate (shadow-closure Gate 3). Total; never raises.

    True requires EVERY leg to hold, in this order:

      1. the verb is a non-empty exact string;
      2. the verb is not a prohibited class -- the denylist is PRESERVED and
         an allowlist entry can never override it;
      3. the sealed policy permits live execution at all (v0.1: sealed False);
      4. the verb is EXPLICITLY on the live-action allowlist (v0.1: sealed
         EMPTY) -- absence from the denylist is never permission
         (DENYLIST_ONLY_LIVE_EXECUTION = PROHIBITED).

    With legs 3 and 4 both sealed shut, this returns False for every verb:
    LIVE_GUI_ACTION = IMPOSSIBLE. And even a hypothetical True would reach no
    driver, because this package contains none -- the predicate gates a
    capability that has no implementation. `sealed` exists so isolation cases
    can exercise the derivation on a capsule they build; production callers
    always hit the sealed module capsule."""
    try:
        if type(verb) is not str or not verb.strip():
            return False
        verb_upper = verb.strip().upper()
        if _live_prohibited(verb_upper):
            return False
        gate = sealed if sealed is not None else _SEALED
        if not gate.live_permitted():
            return False
        allowlisted = tuple(str(entry).strip().upper()
                            for entry in gate.allowlist())
        if verb_upper not in allowlisted:
            return False
        return True
    except Exception:
        return False
