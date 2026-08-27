"""GDM GUI Execution Adapter v0.3 — owner authority service.

This module runs as a SEPARATE OS PROCESS (a fixed Python entry point). It is
the sole holder of authority: lifecycle state and versions, the legal
transition graph, the CEO approval principal, the approval spend journal, the
adapter registry and dispatch, policy and the empty live allowlist, and the
evidence journal. All of it lives in this process's memory and in an
owner-owned persistent store on disk. None of it is a Python object in the
caller process, so caller-side name rebinding, attribute mutation, registry
replacement, or constructor forgery cannot reach it — that is the v0.3 fix for
RCA-08 (in-process authority is not an authority boundary).

The untrusted caller reaches the service only by sending closed, typed,
authenticated frames over stdin and reading framed responses on stdout
(see protocol_v03). Every request is MAC-verified, sequence-checked, and
nonce-checked; every response is bound to its request. Malformed input is a
typed refusal, never a crash or hang.

SHADOW_MODE_ONLY. There is no live driver, dynamic import, subprocess,
network client, or external writer in this service or anything it imports.
EXECUTED means SIMULATED_EVIDENCE_ONLY.

Reference status: this demonstrates the process-isolation + authority
architecture. It is REFERENCE_PROCESS_ONLY and carries no production or GDM
authority.
"""

import fcntl
import json
import os
import secrets
import sys
import time

import gui_core_v03 as CORE
import protocol_v03 as P
import shadow_adapters_v03 as SHADOW

OWNER_SERVICE_IDENTITY = "GDM_GUI_V03_OWNER_SERVICE"

# ---- closed action vocabulary (RCA-06 fix: unknown fails closed) ----------
OBSERVATIONAL_VERBS = ("OBSERVE", "READ", "SCREENSHOT", "INSPECT", "LIST")
DRAFT_VERBS = ("DRAFT_TEXT", "DRAFT_SELECTION", "DRAFT_FORM_FIELD")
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
# The closed set of KNOWN verbs. Anything not here is UNKNOWN and fails closed
# before a lifecycle is created (RCA-06).
KNOWN_VERBS = frozenset(OBSERVATIONAL_VERBS) | frozenset(DRAFT_VERBS) \
    | frozenset(PROHIBITED_VERB_CLASS.keys())

REVERSIBLE_INTERNAL = "REVERSIBLE_INTERNAL"
IRREVERSIBLE_EXTERNAL = "IRREVERSIBLE_EXTERNAL"
PROHIBITED = "PROHIBITED"
UNKNOWN_ACTION = "UNKNOWN_ACTION"

INTENT_KEYS = ("INTENT_ID", "VERB", "TARGET_ID", "EXECUTION_CLASS",
               "GUI_MODE", "PAYLOAD_SUMMARY")

# legal forward edges (service-owned; not reachable from the caller process)
_LEGAL_EDGES = {
    CORE.DISCOVERED: (CORE.OBSERVED,),
    CORE.OBSERVED: (CORE.DRAFTED,),
    CORE.DRAFTED: (CORE.CEO_REVIEW_REQUIRED,),
    CORE.CEO_REVIEW_REQUIRED: (CORE.APPROVED_FOR_SINGLE_ACTION,),
    CORE.APPROVED_FOR_SINGLE_ACTION: (CORE.EXECUTED,),
    CORE.EXECUTED: (CORE.VERIFIED,),
    CORE.VERIFIED: (),
}

_POLICY = {
    "POLICY_VERSION": "GDM_GUI_V03_POLICY/1",
    "EXECUTION_MODE": "SHADOW_MODE_ONLY",
    "LIVE_GUI_CAPABILITY": "NO",
    "LIVE_EXECUTION_PERMITTED": False,
    "LIVE_ACTION_ALLOWLIST": [],
    "EXPLICIT_ALLOWLIST_REQUIRED": "YES",
    "DENYLIST_ONLY_LIVE_EXECUTION": "PROHIBITED",
    "PRODUCTION_AUTHORITY": "NO",
    "GUI_EVIDENCE": "NOT_GDM_AUTHORITY",
    "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
}

BEFORE = "BEFORE"
AFTER = "AFTER"

# refusal codes
LIFECYCLE_UNKNOWN = "LIFECYCLE_UNKNOWN"
STATE_VERSION_MISMATCH = "STATE_VERSION_MISMATCH"
ILLEGAL_TRANSITION = "ILLEGAL_STATE_TRANSITION"
UNKNOWN_ACTION_REFUSED = "UNKNOWN_ACTION_REFUSED"
PROHIBITED_ACTION_REFUSED = "PROHIBITED_ACTION_REFUSED"
CEO_AUTH_INVALID = "CEO_AUTH_INVALID"
APPROVAL_UNKNOWN = "APPROVAL_UNKNOWN"
APPROVAL_ALREADY_SPENT = "APPROVAL_ALREADY_SPENT"
APPROVAL_SCOPE_MISMATCH = "APPROVAL_SCOPE_MISMATCH"
CAPABILITY_UNKNOWN = "CAPABILITY_UNKNOWN"
CAPABILITY_SPENT = "CAPABILITY_SPENT"
CAPABILITY_SCOPE_MISMATCH = "CAPABILITY_SCOPE_MISMATCH"
TARGET_UNKNOWN = "TARGET_IDENTITY_UNKNOWN"
ADAPTER_RESULT_INVALID = "ADAPTER_RESULT_INVALID"
STORE_POISONED = "AUTHORITY_STORE_POISONED"
EVIDENCE_UNKNOWN = "EVIDENCE_UNKNOWN"
EVIDENCE_INVALID = "EVIDENCE_INVALID"
EVIDENCE_PAIR_INCOMPLETE = "EVIDENCE_PAIR_INCOMPLETE"
EVIDENCE_PROMOTION_REFUSED = "EVIDENCE_PROMOTION_REFUSED"
SESSION_REPLAY = "SESSION_REPLAY_REFUSED"
SESSION_STALE_SEQ = "SESSION_STALE_SEQUENCE"


def _now():
    t = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec)


# Reference trusted-clock band. A production service would use an
# authenticated time source; here a fixed sane band makes "no future-dated
# evidence" a testable owner property.
TRUSTED_CLOCK_MIN_YEAR = 2000
TRUSTED_CLOCK_MAX_YEAR = 2100


def _time_in_trusted_band(ts):
    if not CORE.is_canonical_timestamp(ts):
        return False
    year = int(ts[0:4])
    return TRUSTED_CLOCK_MIN_YEAR <= year <= TRUSTED_CLOCK_MAX_YEAR


def make_reader(stream):
    def read_exactly(n):
        buf = b""
        while len(buf) < n:
            chunk = stream.read(n - len(buf))
            if not chunk:
                break
            buf += chunk
        return buf
    return read_exactly


class OwnerService(object):
    """The authority. Lives only in the service process."""

    def __init__(self, store_dir):
        self._store_dir = store_dir
        os.makedirs(store_dir, mode=0o700, exist_ok=True)
        try:
            os.chmod(store_dir, 0o700)
        except OSError:
            pass
        self._journal_path = os.path.join(store_dir, "journal.jsonl")
        self._key = self._load_or_create_key()
        self._key_id = CORE.digest("GDM-GUI-V03-KEY-ID", self._key)[:16]
        self._poisoned = False
        self._journal_seq = 0
        self._chain = "GENESIS"
        # authority state, rebuilt from the durable journal on every start
        self._lifecycles = {}
        self._approvals = {}          # approval_id -> body
        self._spent_approvals = set()
        self._capabilities = {}       # capability_id -> body
        self._spent_capabilities = set()
        self._evidence = {}           # evidence_id -> body
        self._targets = {}            # target_id -> descriptor (owner-seeded)
        self._adapters, self._registry_digest = SHADOW.build_registry()
        self._policy_digest = CORE.digest(
            "GDM-GUI-V03-POLICY", CORE.canonical(_POLICY))
        self._seed_reference_targets()
        self._load_journal()
        # per-instance session
        self._session_id = secrets.token_hex(16)
        self._session_key = secrets.token_bytes(32)
        self._client_seq = -1
        self._spent_nonces = set()
        self._server_seq = 0

    # -- durable owner store -------------------------------------------------

    def _load_or_create_key(self):
        path = os.path.join(self._store_dir, "owner_key.bin")
        if os.path.exists(path):
            with open(path, "rb") as h:
                key = h.read()
            if type(key) is not bytes or len(key) != 32:
                raise CORE.Refusal(STORE_POISONED + ":KEY")
            return key
        key = secrets.token_bytes(32)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, key)
            os.fsync(fd)
        finally:
            os.close(fd)
        return key

    def _ceo_authenticator(self, lifecycle_id, version):
        """The CEO principal's authenticator for one lifecycle at one version.
        Derived from the owner key, so only code that can read the owner store
        (the owner / the Human CEO console) can produce it. The untrusted
        caller cannot: the key never leaves the service process/store."""
        return CORE.mac_hex(self._key, CORE.canonical(
            {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,
             "STATE_VERSION": version}))

    def _record_mac(self, canonical_bytes, prev):
        return CORE.mac_hex(self._key,
                            prev.encode("utf-8") + b"\x1f" + canonical_bytes)

    def _load_journal(self):
        if not os.path.exists(self._journal_path):
            return
        try:
            with open(self._journal_path, "rb") as h:
                lines = h.read().split(b"\n")
        except OSError:
            self._poisoned = True
            return
        chain = "GENESIS"
        seq = 0
        for line in lines:
            if not line.strip():
                continue
            try:
                rec = json.loads(line.decode("utf-8"))
            except Exception:
                self._poisoned = True
                return
            if type(rec) is not dict or "MAC" not in rec:
                self._poisoned = True
                return
            mac = rec.pop("MAC")
            try:
                cb = CORE.canonical(rec)
            except CORE.Refusal:
                self._poisoned = True
                return
            if not CORE.mac_equal(mac, self._record_mac(cb, chain)):
                self._poisoned = True
                return
            chain = mac
            seq += 1
            self._apply_record(rec)
        self._chain = chain
        self._journal_seq = seq

    def _apply_record(self, rec):
        kind = rec.get("KIND")
        if kind == "LIFECYCLE":
            self._lifecycles[rec["LIFECYCLE_ID"]] = json.loads(rec["CELL"])
        elif kind == "APPROVAL_MINT":
            self._approvals[rec["APPROVAL_ID"]] = json.loads(rec["BODY"])
        elif kind == "APPROVAL_SPEND":
            self._spent_approvals.add(rec["APPROVAL_ID"])
        elif kind == "CAPABILITY_MINT":
            self._capabilities[rec["CAPABILITY_ID"]] = json.loads(rec["BODY"])
        elif kind == "CAPABILITY_SPEND":
            self._spent_capabilities.add(rec["CAPABILITY_ID"])
        elif kind == "EVIDENCE":
            self._evidence[rec["EVIDENCE_ID"]] = json.loads(rec["BODY"])

    def _append(self, rec, fd=None):
        """Append one owner-authenticated record. If fd is given (already held
        under an exclusive lock), write through it; else open+lock+write."""
        if self._poisoned:
            raise CORE.Refusal(STORE_POISONED)
        rec = dict(rec)
        rec["SEQ"] = self._journal_seq + 1
        rec["AT"] = _now()
        cb = CORE.canonical(rec)
        mac = self._record_mac(cb, self._chain)
        rec["MAC"] = mac
        line = CORE.canonical(rec) + b"\n"
        own = fd is None
        if own:
            fd = os.open(self._journal_path,
                         os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            os.write(fd, line)
            os.fsync(fd)
        finally:
            if own:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
        self._journal_seq += 1
        self._chain = mac
        return mac

    def _seed_reference_targets(self):
        """Owner-seeded target registry. In production the owner registers
        targets out of band; for the reference the service seeds a fixed set
        so the caller can reference them by id but cannot add or alter them."""
        for tid, ec, kind, loc in (
                ("TGT-BROWSER-1", CORE.BROWSER, "PAGE", "ref://page/1"),
                ("TGT-COMPUTER-1", CORE.COMPUTER_GUI, "WINDOW", "ref://win/1"),
                ("TGT-API-1", CORE.API, "ENDPOINT", "ref://api/1"),
                ("TGT-MCP-1", CORE.MCP, "TOOL", "ref://mcp/1"),
                ("TGT-CLI-1", CORE.CLI, "COMMAND", "ref://cli/1")):
            self._targets[tid] = {
                "TARGET_ID": tid, "EXECUTION_CLASS": ec, "SURFACE_KIND": kind,
                "IDENTITY_DIGEST": CORE.digest("GDM-GUI-V03-TARGET", ec, kind,
                                               loc),
            }

    # -- intent / classification (closed vocabulary) ------------------------

    def _validate_intent(self, intent):
        code = CORE.check_closed_document(intent, CORE.INTENT_INPUT_INVALID)
        if code:
            raise CORE.Refusal(code)
        if type(intent) is not dict:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":NOT_OBJECT")
        if tuple(sorted(intent.keys())) != tuple(sorted(INTENT_KEYS)):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":SHAPE")
        for k in INTENT_KEYS:
            if not CORE.exact_nonempty_str(intent[k]):
                raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":FIELD_TYPE")
        if not CORE.is_ascii_token(intent["VERB"]):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":VERB_TOKEN")
        if intent["EXECUTION_CLASS"] not in CORE.EXECUTION_CLASSES:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":EXECUTION_CLASS")
        if intent["GUI_MODE"] not in CORE.GUI_MODES:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":GUI_MODE")
        if intent["TARGET_ID"] not in self._targets:
            raise CORE.Refusal(TARGET_UNKNOWN)
        if self._targets[intent["TARGET_ID"]]["EXECUTION_CLASS"] \
                != intent["EXECUTION_CLASS"]:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":TARGET_CLASS")
        return dict((k, intent[k]) for k in INTENT_KEYS)

    def _classify(self, verb):
        """Closed classification. Unknown verbs fail closed (RCA-06): they are
        neither observational, draft, nor prohibited, so they are UNKNOWN and
        never reach a lifecycle."""
        if verb in PROHIBITED_VERB_CLASS:
            return PROHIBITED
        for token in PROHIBITED_VERB_CLASS:
            if token in verb:
                return PROHIBITED
        if verb in OBSERVATIONAL_VERBS or verb in DRAFT_VERBS:
            return REVERSIBLE_INTERNAL
        return UNKNOWN_ACTION

    def _fingerprint(self, intent):
        return CORE.digest("GDM-GUI-V03-INTENT", CORE.canonical(intent))

    # -- lifecycle -----------------------------------------------------------

    def _snapshot(self, cell):
        return {
            "LIFECYCLE_ID": cell["lifecycle_id"],
            "ACTION_ID": cell["action_id"],
            "STATE": cell["state"],
            "STATE_VERSION": cell["version"],
            "TARGET_IDENTITY": cell["target_identity"],
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "CLASSIFICATION": cell["classification"],
            "APPROVAL_ID": cell.get("approval_id"),
            "POLICY_DIGEST": self._policy_digest,
            "BEFORE_EVIDENCE_ID": cell["evidence"].get(BEFORE),
            "AFTER_EVIDENCE_ID": cell["evidence"].get(AFTER),
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "OWNER_PROCESS_IDENTITY": OWNER_SERVICE_IDENTITY + ":" +
                                      self._key_id,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }

    def _cell(self, handle):
        if not CORE.exact_nonempty_str(handle, 128):
            raise CORE.Refusal(LIFECYCLE_UNKNOWN + ":HANDLE_TYPE")
        cell = self._lifecycles.get(handle)
        if cell is None:
            raise CORE.Refusal(LIFECYCLE_UNKNOWN)
        return cell

    def _require_version(self, cell, expected_version):
        if not CORE.exact_int(expected_version):
            raise CORE.Refusal(STATE_VERSION_MISMATCH + ":TYPE")
        if cell["version"] != expected_version:
            raise CORE.Refusal(STATE_VERSION_MISMATCH)

    def _persist_cell(self, cell, fd=None):
        self._append({"KIND": "LIFECYCLE", "LIFECYCLE_ID": cell["lifecycle_id"],
                      "STATE": cell["state"], "STATE_VERSION": cell["version"],
                      "CELL": json.dumps(cell, sort_keys=True)}, fd=fd)

    def _transition(self, cell, post_state, fd=None):
        pre = cell["state"]
        if post_state not in _LEGAL_EDGES.get(pre, ()):
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":" + pre + "->" +
                               post_state)
        cell["state"] = post_state
        cell["version"] += 1
        self._persist_cell(cell, fd=fd)

    # -- evidence ------------------------------------------------------------

    def _mint_evidence(self, cell, phase, pre_state, post_state,
                       surface_summary, fd=None):
        body = {
            "ACTION_ID": cell["action_id"],
            "TARGET_IDENTITY": cell["target_identity"],
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "PHASE": phase,
            "PRE_STATE": pre_state,
            "POST_STATE": post_state,
            "LIFECYCLE_ID": cell["lifecycle_id"],
            "STATE_VERSION": cell["version"],
            "EVIDENCE_SEQ": self._journal_seq + 1,
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "CREATED_AT": _now(),        # service-stamped; caller cannot supply
            "PRODUCER_IDENTITY": OWNER_SERVICE_IDENTITY + ":" + self._key_id,
            "POLICY_DIGEST": self._policy_digest,
            "SURFACE_DIGEST": CORE.digest("GDM-GUI-V03-SURFACE",
                                          surface_summary),
            "SURFACE_SUMMARY": surface_summary,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
        evidence_id = "EV-" + CORE.digest(
            "GDM-GUI-V03-EVIDENCE-ID", CORE.canonical(body))[:40]
        if evidence_id in self._evidence:
            raise CORE.Refusal(EVIDENCE_INVALID + ":DUPLICATE_ID")
        body["EVIDENCE_ID"] = evidence_id
        self._evidence[evidence_id] = body
        self._append({"KIND": "EVIDENCE", "EVIDENCE_ID": evidence_id,
                      "BODY": json.dumps(body, sort_keys=True)}, fd=fd)
        return evidence_id

    # -- request handlers ----------------------------------------------------

    def op_OPEN_SESSION(self, arg):
        return self._status_doc()

    def op_STATUS(self, arg):
        return self._status_doc()

    def _status_doc(self):
        return {
            "OWNER_PROCESS_IDENTITY": OWNER_SERVICE_IDENTITY + ":" +
                                      self._key_id,
            "EXECUTION_MODE": "SHADOW_MODE_ONLY",
            "LIVE_GUI_CAPABILITY": "NO",
            "LIVE_ACTION_ALLOWLIST": list(_POLICY["LIVE_ACTION_ALLOWLIST"]),
            "PRODUCTION_AUTHORITY": "NO",
            "REFERENCE_PROCESS_ONLY": "YES",
            "IN_PROCESS_FINAL_AUTHORITY": "NO",
            "POLICY_DIGEST": self._policy_digest,
            "ADAPTER_REGISTRY_DIGEST": self._registry_digest,
            "STORE_POISONED": self._poisoned,
            "SESSION_ID": self._session_id,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }

    def op_LIVE_ACTION_PERMITTED(self, arg):
        verb = arg.get("VERB")
        return {"VERB_ECHO_TYPE": type(verb).__name__,
                "LIVE_ACTION_PERMITTED": self._live_permitted(verb)}

    def _live_permitted(self, verb):
        # every leg sealed shut: mode is Shadow, allowlist is empty
        if not CORE.is_ascii_token(verb):
            return False
        if verb in PROHIBITED_VERB_CLASS:
            return False
        for token in PROHIBITED_VERB_CLASS:
            if token in verb:
                return False
        if _POLICY["LIVE_EXECUTION_PERMITTED"] is not False:
            return False
        if tuple(_POLICY["LIVE_ACTION_ALLOWLIST"]) != ():
            return False
        return False

    def op_DISCOVER(self, arg):
        intent = self._validate_intent(arg.get("INTENT"))
        classification = self._classify(intent["VERB"])
        if classification == UNKNOWN_ACTION:
            raise CORE.Refusal(UNKNOWN_ACTION_REFUSED + ":" + intent["VERB"])
        fingerprint = self._fingerprint(intent)
        lifecycle_id = "LC-" + secrets.token_hex(16)
        action_id = "ACT-" + CORE.digest(
            "GDM-GUI-V03-ACTION", lifecycle_id, fingerprint)[:24]
        cell = {
            "lifecycle_id": lifecycle_id,
            "action_id": action_id,
            "state": CORE.DISCOVERED,
            "version": 0,
            "intent": intent,
            "intent_fingerprint": fingerprint,
            "classification": classification,
            "target_identity":
                self._targets[intent["TARGET_ID"]]["IDENTITY_DIGEST"],
            "approval_id": None,
            "capability_id": None,
            "evidence": {},
        }
        self._lifecycles[lifecycle_id] = cell
        self._persist_cell(cell)
        return {"HANDLE": lifecycle_id, "SNAPSHOT": self._snapshot(cell)}

    def op_SNAPSHOT(self, arg):
        return {"SNAPSHOT": self._snapshot(self._cell(arg.get("HANDLE")))}

    def op_OBSERVE(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        summary = arg.get("SURFACE_SUMMARY")
        if not CORE.exact_str(summary):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_SUMMARY")
        if cell["state"] != CORE.DISCOVERED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":OBSERVE")
        ev = self._mint_evidence(cell, BEFORE, CORE.DISCOVERED, CORE.OBSERVED,
                                 summary)
        cell["evidence"][BEFORE] = ev
        self._transition(cell, CORE.OBSERVED)
        return {"SNAPSHOT": self._snapshot(cell)}

    def op_DRAFT(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        summary = arg.get("DRAFT_SUMMARY")
        if not CORE.exact_str(summary):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":DRAFT_SUMMARY")
        if cell["state"] != CORE.OBSERVED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":DRAFT")
        cell["draft_summary"] = summary
        self._transition(cell, CORE.DRAFTED)
        return {"SNAPSHOT": self._snapshot(cell)}

    def op_SUBMIT_FOR_REVIEW(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        if cell["state"] != CORE.DRAFTED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":SUBMIT_FOR_REVIEW")
        self._transition(cell, CORE.CEO_REVIEW_REQUIRED)
        return {"SNAPSHOT": self._snapshot(cell)}

    def op_APPROVE(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        if cell["state"] != CORE.CEO_REVIEW_REQUIRED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":APPROVE")
        # CEO authorization: caller supplies the CEO authenticator, which only
        # the owner (store reader) can compute. Bound to lifecycle + version.
        ceo_auth = arg.get("CEO_AUTH")
        if not CORE.exact_nonempty_str(ceo_auth, 128):
            raise CORE.Refusal(CEO_AUTH_INVALID + ":SHAPE")
        expected = self._ceo_authenticator(cell["lifecycle_id"],
                                           cell["version"])
        if not CORE.mac_equal(ceo_auth, expected):
            raise CORE.Refusal(CEO_AUTH_INVALID)
        if cell["classification"] == PROHIBITED:
            # recorded for review; never becomes consumable permission
            self._append({"KIND": "REVIEW_FINDING",
                          "LIFECYCLE_ID": cell["lifecycle_id"],
                          "FINDING": PROHIBITED_ACTION_REFUSED})
            raise CORE.Refusal(PROHIBITED_ACTION_REFUSED)
        approval_id = "APPR-" + secrets.token_hex(16)
        body = {
            "APPROVAL_ID": approval_id,
            "LIFECYCLE_ID": cell["lifecycle_id"],
            "STATE_VERSION_AT_APPROVAL": cell["version"],
            "ACTION_ID": cell["action_id"],
            "TARGET_IDENTITY": cell["target_identity"],
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "CLASSIFICATION": cell["classification"],
            "POLICY_DIGEST": self._policy_digest,
            "OWNER_KEY_ID": self._key_id,
            "SINGLE_USE": True,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
        self._approvals[approval_id] = body
        self._append({"KIND": "APPROVAL_MINT", "APPROVAL_ID": approval_id,
                      "BODY": json.dumps(body, sort_keys=True)})
        cell["approval_id"] = approval_id
        self._transition(cell, CORE.APPROVED_FOR_SINGLE_ACTION)
        return {"SNAPSHOT": self._snapshot(cell),
                "APPROVAL_REFERENCE": approval_id}

    def op_ISSUE_CAPABILITY(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        if cell["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":ISSUE_CAPABILITY")
        adapter = self._adapters.get(cell["intent"]["EXECUTION_CLASS"])
        if adapter is None:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":NO_ADAPTER")
        capability_id = "CAP-" + secrets.token_hex(16)
        body = {
            "CAPABILITY_ID": capability_id,
            "LIFECYCLE_ID": cell["lifecycle_id"],
            "STATE_VERSION_AT_ISSUE": cell["version"],
            "ADAPTER_ID": adapter.adapter_id,
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "TARGET_IDENTITY": cell["target_identity"],
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "POLICY_DIGEST": self._policy_digest,
            "REGISTRY_DIGEST": self._registry_digest,
        }
        self._capabilities[capability_id] = body
        self._append({"KIND": "CAPABILITY_MINT",
                      "CAPABILITY_ID": capability_id,
                      "BODY": json.dumps(body, sort_keys=True)})
        cell["capability_id"] = capability_id
        return {"CAPABILITY_REFERENCE": capability_id}

    def op_EXECUTE(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        if cell["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":EXECUTE")
        summary = arg.get("SURFACE_SUMMARY")
        if not CORE.exact_str(summary):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_SUMMARY")
        approval_id = arg.get("APPROVAL_REFERENCE")
        capability_id = arg.get("CAPABILITY_REFERENCE")
        # shadow policy re-assertion: no live execution, ever
        if self._live_permitted(cell["intent"]["VERB"]):
            raise CORE.Refusal("LIVE_EXECUTION_REFUSED")
        if cell["classification"] == PROHIBITED:
            raise CORE.Refusal(PROHIBITED_ACTION_REFUSED)
        # atomic verify-and-spend of approval + capability + transition +
        # evidence, all under one exclusive journal lock (cross-process safe).
        fd = os.open(self._journal_path,
                     os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self._verify_scope(cell, approval_id, capability_id)
            self._reload_spent_from_disk()
            if approval_id in self._spent_approvals:
                raise CORE.Refusal(APPROVAL_ALREADY_SPENT)
            if capability_id in self._spent_capabilities:
                raise CORE.Refusal(CAPABILITY_SPENT)
            adapter = self._adapters[cell["intent"]["EXECUTION_CLASS"]]
            created_at = _now()
            result = adapter.simulate(
                cell["action_id"], cell["target_identity"],
                cell["intent_fingerprint"], cell["intent"]["GUI_MODE"],
                cell["intent"]["VERB"], cell["intent"]["PAYLOAD_SUMMARY"],
                created_at)
            self._check_adapter_result(result, adapter, cell, created_at)
            self._append({"KIND": "APPROVAL_SPEND",
                          "APPROVAL_ID": approval_id}, fd=fd)
            self._spent_approvals.add(approval_id)
            self._append({"KIND": "CAPABILITY_SPEND",
                          "CAPABILITY_ID": capability_id}, fd=fd)
            self._spent_capabilities.add(capability_id)
            ev = self._mint_evidence(cell, AFTER,
                                     CORE.APPROVED_FOR_SINGLE_ACTION,
                                     CORE.EXECUTED, summary, fd=fd)
            cell["evidence"][AFTER] = ev
            cell["execution_result"] = result
            self._transition(cell, CORE.EXECUTED, fd=fd)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        return {"SNAPSHOT": self._snapshot(cell), "SIMULATED": True,
                "AUTHORITY_EFFECT": "NONE"}

    def _reload_spent_from_disk(self):
        """Re-read the durable journal for SPEND records under the held lock,
        so a concurrent process's spend is seen before we commit ours."""
        if not os.path.exists(self._journal_path):
            return
        with open(self._journal_path, "rb") as h:
            for line in h.read().split(b"\n"):
                if b'"KIND":"APPROVAL_SPEND"' in line:
                    try:
                        rec = json.loads(line.decode("utf-8"))
                        self._spent_approvals.add(rec.get("APPROVAL_ID"))
                    except Exception:
                        pass
                elif b'"KIND":"CAPABILITY_SPEND"' in line:
                    try:
                        rec = json.loads(line.decode("utf-8"))
                        self._spent_capabilities.add(rec.get("CAPABILITY_ID"))
                    except Exception:
                        pass

    def _verify_scope(self, cell, approval_id, capability_id):
        if not CORE.exact_nonempty_str(approval_id, 128):
            raise CORE.Refusal(APPROVAL_UNKNOWN + ":SHAPE")
        if not CORE.exact_nonempty_str(capability_id, 128):
            raise CORE.Refusal(CAPABILITY_UNKNOWN + ":SHAPE")
        appr = self._approvals.get(approval_id)
        if appr is None:
            raise CORE.Refusal(APPROVAL_UNKNOWN)
        cap = self._capabilities.get(capability_id)
        if cap is None:
            raise CORE.Refusal(CAPABILITY_UNKNOWN)
        for field, expected in (
                ("LIFECYCLE_ID", cell["lifecycle_id"]),
                ("ACTION_ID", cell["action_id"]),
                ("TARGET_IDENTITY", cell["target_identity"]),
                ("INTENT_FINGERPRINT", cell["intent_fingerprint"]),
                ("EXECUTION_CLASS", cell["intent"]["EXECUTION_CLASS"]),
                ("GUI_MODE", cell["intent"]["GUI_MODE"]),
                ("POLICY_DIGEST", self._policy_digest)):
            if appr.get(field) != expected:
                raise CORE.Refusal(APPROVAL_SCOPE_MISMATCH + ":" + field)
        if appr.get("OWNER_KEY_ID") != self._key_id:
            raise CORE.Refusal(APPROVAL_SCOPE_MISMATCH + ":OWNER_KEY")
        for field, expected in (
                ("LIFECYCLE_ID", cell["lifecycle_id"]),
                ("TARGET_IDENTITY", cell["target_identity"]),
                ("INTENT_FINGERPRINT", cell["intent_fingerprint"]),
                ("EXECUTION_CLASS", cell["intent"]["EXECUTION_CLASS"]),
                ("GUI_MODE", cell["intent"]["GUI_MODE"]),
                ("POLICY_DIGEST", self._policy_digest),
                ("REGISTRY_DIGEST", self._registry_digest)):
            if cap.get(field) != expected:
                raise CORE.Refusal(CAPABILITY_SCOPE_MISMATCH + ":" + field)

    def _check_adapter_result(self, result, adapter, cell, created_at):
        if type(result) is not dict:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":TYPE")
        for field, expected in (
                ("ADAPTER_ID", adapter.adapter_id),
                ("ACTION_ID", cell["action_id"]),
                ("TARGET_IDENTITY", cell["target_identity"]),
                ("INTENT_FINGERPRINT", cell["intent_fingerprint"]),
                ("EXECUTION_CLASS", cell["intent"]["EXECUTION_CLASS"]),
                ("GUI_MODE", cell["intent"]["GUI_MODE"]),
                ("PRODUCER_IDENTITY", adapter.adapter_id),
                ("CREATED_AT", created_at)):
            if result.get(field) != expected:
                raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":" + field)
        if result.get("SIMULATED") is not True:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":SIMULATED")
        if result.get("REAL_ACTION_PERFORMED") is not False:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":REAL_ACTION")
        if result.get("EXTERNAL_WRITE") != 0 \
                or type(result.get("EXTERNAL_WRITE")) is not int:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":EXTERNAL_WRITE")
        if result.get("AUTHORITY_EFFECT") != "NONE":
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":AUTHORITY_EFFECT")

    def op_VERIFY(self, arg):
        cell = self._cell(arg.get("HANDLE"))
        self._require_version(cell, arg.get("EXPECTED_VERSION"))
        if cell["state"] != CORE.EXECUTED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":VERIFY")
        before_id = cell["evidence"].get(BEFORE)
        after_id = cell["evidence"].get(AFTER)
        pair = self._verify_pair(before_id, after_id, cell["action_id"])
        self._transition(cell, CORE.VERIFIED)
        return {"SNAPSHOT": self._snapshot(cell), "PAIR": pair}

    def op_EVIDENCE_RECORD(self, arg):
        eid = arg.get("EVIDENCE_ID")
        if not CORE.exact_nonempty_str(eid, 128):
            raise CORE.Refusal(EVIDENCE_UNKNOWN + ":SHAPE")
        body = self._evidence.get(eid)
        if body is None:
            raise CORE.Refusal(EVIDENCE_UNKNOWN)
        return {"EVIDENCE": body}

    def op_VERIFY_EVIDENCE(self, arg):
        eid = arg.get("EVIDENCE_ID")
        if not CORE.exact_nonempty_str(eid, 128):
            raise CORE.Refusal(EVIDENCE_UNKNOWN + ":SHAPE")
        body = self._evidence.get(eid)
        if body is None:
            # a caller-supplied evidence document is NOT owner evidence
            raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_OWNER_MINTED")
        return {"EVIDENCE": body, "OWNER_MINTED": True,
                "AUTHORITY_EFFECT": "NONE",
                "GUI_EVIDENCE": "NOT_GDM_AUTHORITY"}

    def op_VERIFY_PAIR_DOCUMENTS(self, arg):
        # Only owner-minted, registered evidence IDs may form a pair. A
        # self-consistent caller document is not evidence (RCA-07 fix).
        before_id = arg.get("BEFORE_EVIDENCE_ID")
        after_id = arg.get("AFTER_EVIDENCE_ID")
        action_id = arg.get("ACTION_ID")
        if not CORE.exact_nonempty_str(action_id, 128):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")
        pair = self._verify_pair(before_id, after_id, action_id)
        return {"PAIR": pair}

    def _verify_pair(self, before_id, after_id, action_id):
        if not (CORE.exact_nonempty_str(before_id, 128)
                and CORE.exact_nonempty_str(after_id, 128)):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ID_SHAPE")
        if before_id == after_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":DUPLICATE_ID")
        before = self._evidence.get(before_id)
        after = self._evidence.get(after_id)
        if before is None or after is None:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":NOT_OWNER_MINTED")
        if before["PHASE"] != BEFORE or after["PHASE"] != AFTER:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":PHASE_ORDER")
        for field in ("ACTION_ID", "TARGET_IDENTITY", "INTENT_FINGERPRINT",
                      "EXECUTION_CLASS", "GUI_MODE", "POLICY_DIGEST",
                      "PRODUCER_IDENTITY", "LIFECYCLE_ID"):
            if before[field] != after[field]:
                raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":" + field)
        if before["ACTION_ID"] != action_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")
        if after["EVIDENCE_SEQ"] <= before["EVIDENCE_SEQ"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SEQUENCE")
        # producer binding (RCA-07): evidence must be produced by THIS owner
        # service, not merely by a matching-looking producer field.
        producer = OWNER_SERVICE_IDENTITY + ":" + self._key_id
        if before["PRODUCER_IDENTITY"] != producer \
                or after["PRODUCER_IDENTITY"] != producer:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":PRODUCER")
        # trusted-clock band (RCA-07): owner-stamped time must fall in the
        # service's bounded clock window; a future-dated record is refused.
        for rec in (before, after):
            if not _time_in_trusted_band(rec["CREATED_AT"]):
                raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":TIME_BAND")
        if after["CREATED_AT"] < before["CREATED_AT"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":TIME_REVERSAL")
        # legal-edge binding (RCA-07): the pair must describe the real edges
        if before["PRE_STATE"] != CORE.DISCOVERED \
                or before["POST_STATE"] != CORE.OBSERVED:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":BEFORE_EDGE")
        if after["PRE_STATE"] != CORE.APPROVED_FOR_SINGLE_ACTION \
                or after["POST_STATE"] != CORE.EXECUTED:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":AFTER_EDGE")
        return {"BEFORE": before_id, "AFTER": after_id,
                "SURFACE_CHANGED":
                    before["SURFACE_DIGEST"] != after["SURFACE_DIGEST"],
                "AUTHORITY_EFFECT": "NONE",
                "GUI_EVIDENCE": "NOT_GDM_AUTHORITY"}

    def op_PROMOTE_TO_AUTHORITY(self, arg):
        raise CORE.Refusal(EVIDENCE_PROMOTION_REFUSED)

    # -- dispatch ------------------------------------------------------------

    _HANDLERS = None

    def handle(self, op, arg):
        if OwnerService._HANDLERS is None:
            OwnerService._HANDLERS = {
                name: getattr(OwnerService, "op_" + name)
                for name in P.OPS}
        fn = OwnerService._HANDLERS.get(op)
        if fn is None:
            raise CORE.Refusal(P.ENVELOPE_INVALID + ":OP")
        if type(arg) is not dict:
            raise CORE.Refusal(P.ENVELOPE_INVALID + ":ARG")
        return fn(self, arg)

    # -- session frame processing -------------------------------------------

    def process_request_frame(self, envelope):
        """Verify session binding and dispatch. Returns response bytes.

        Replay model: the monotonic client sequence advances ONLY on an
        accepted request. An accepted request requires a valid MAC, which only
        the legitimate client (holder of the session key) can produce, so the
        sequence stays monotonic for real traffic and a hostile or malformed
        frame — which fails the MAC or the shape — cannot poison it. Replay of
        any frame (accepted or refused) is caught by the per-request nonce
        spent-set: a duplicate RID is rejected."""
        rid = envelope.get("RID")
        try:
            P.verify_request(envelope, self._session_key)
            if envelope["SID"] != self._session_id:
                raise CORE.Refusal(P.ENVELOPE_INVALID + ":SID_UNKNOWN")
            if rid in self._spent_nonces:
                raise CORE.Refusal(SESSION_REPLAY)
            seq = envelope["SEQ"]
            if seq <= self._client_seq:
                raise CORE.Refusal(SESSION_STALE_SEQ)
            # spend the nonce before dispatch so even a duplicate in-flight
            # frame cannot be processed twice
            self._spent_nonces.add(rid)
            result = self.handle(envelope["OP"], envelope["ARG"])
            self._client_seq = seq
            self._server_seq += 1
            return P.encode_response_ok(self._session_key, self._session_id,
                                        rid, self._server_seq, result)
        except CORE.Refusal as refusal:
            self._server_seq += 1
            # a MAC-valid but refused request still consumes its nonce, so it
            # cannot be replayed; the monotonic sequence is NOT advanced on
            # refusal, so a rejected frame cannot raise the bar for the
            # legitimate client's later (lower-seq) requests.
            if CORE.exact_nonempty_str(rid) \
                    and refusal.code != P.MAC_INVALID \
                    and refusal.code != SESSION_REPLAY:
                self._spent_nonces.add(rid)
            return P.encode_response_refused(
                self._session_key, self._session_id,
                rid if CORE.exact_nonempty_str(rid) else "UNKNOWN",
                self._server_seq, [refusal.code])
        except Exception:
            self._server_seq += 1
            return P.encode_response_refused(
                self._session_key, self._session_id,
                rid if CORE.exact_nonempty_str(rid) else "UNKNOWN",
                self._server_seq, ["INTERNAL_CONTAINED"])

    def hello_frame(self):
        """Unauthenticated bootstrap frame delivered over the trusted spawn
        pipe. Carries the session key and an attestation the client pins."""
        source_digest = _source_digest()
        env = {
            "V": P.PROTOCOL_VERSION,
            "HELLO": True,
            "SID": self._session_id,
            "SESSION_KEY_HEX": self._session_key.hex(),
            "ATTESTATION": {
                "OWNER_PROCESS_IDENTITY": OWNER_SERVICE_IDENTITY + ":" +
                                          self._key_id,
                "OWNER_SERVICE_SOURCE_SHA256": source_digest,
                "PROTOCOL_VERSION": P.PROTOCOL_VERSION,
                "EXECUTION_MODE": "SHADOW_MODE_ONLY",
                "POLICY_DIGEST": self._policy_digest,
                "PID": os.getpid(),
            },
        }
        return P.encode_frame(CORE.canonical(env))


def _source_digest():
    """SHA-256 of this owner-service source file, so a client can attest that
    it launched the genuine authority code."""
    try:
        with open(os.path.abspath(__file__), "rb") as h:
            return CORE.digest("GDM-GUI-V03-OWNER-SRC", h.read())
    except OSError:
        return "SOURCE_UNAVAILABLE"


def serve(store_dir, read_stream, write_stream):
    """Run the owner service loop over the given binary streams.

    Framing errors are handled at loop level so that a RESYNCABLE malformed
    frame (a zero-length prefix, whose body was not consumed) becomes a typed
    refusal and the session continues — engine health preserved. A
    NON-RESYNCABLE framing error (oversize claim, truncated body, or a short
    header) leaves the byte stream unsafe to continue, so the service emits a
    best-effort refusal and exits."""
    import struct as _struct
    service = OwnerService(store_dir)
    reader = make_reader(read_stream)
    write_stream.write(service.hello_frame())
    write_stream.flush()

    def emit_refused(code):
        service._server_seq += 1
        resp = P.encode_response_refused(
            service._session_key, service._session_id, "UNKNOWN",
            service._server_seq, [code])
        write_stream.write(resp)
        write_stream.flush()

    while True:
        header = reader(P.LEN_PREFIX)
        if type(header) is not bytes or len(header) == 0:
            break                                # clean EOF
        if len(header) != P.LEN_PREFIX:
            emit_refused(P.FRAME_INVALID + ":SHORT_HEADER")
            break                                # unrecoverable
        (n,) = _struct.unpack(">I", header)
        if n == 0:
            emit_refused(P.FRAME_INVALID + ":ZERO_LENGTH")
            continue                             # resyncable: no body consumed
        if n > P.MAX_FRAME:
            emit_refused(P.FRAME_INVALID + ":OVERSIZE")
            break                                # unrecoverable
        payload = reader(n)
        if type(payload) is not bytes or len(payload) != n:
            emit_refused(P.FRAME_INVALID + ":TRUNCATED_BODY")
            break                                # unrecoverable
        try:
            envelope = P.decode_envelope(payload)
        except CORE.Refusal as refusal:
            emit_refused(refusal.code)           # resyncable: full body read
            continue
        resp = service.process_request_frame(envelope)
        write_stream.write(resp)
        write_stream.flush()


def main(argv):
    store_dir = None
    if len(argv) >= 3 and argv[1] == "--store":
        store_dir = argv[2]
    if not store_dir:
        store_dir = os.environ.get("GDM_GUI_V03_STORE")
    if not store_dir:
        sys.stderr.write("owner service requires --store <dir>\n")
        return 2
    serve(store_dir, sys.stdin.buffer, sys.stdout.buffer)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
