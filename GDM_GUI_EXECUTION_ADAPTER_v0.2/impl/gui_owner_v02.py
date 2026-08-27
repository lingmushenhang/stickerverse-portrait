"""GDM GUI Execution Adapter v0.2 — sealed owner boundary.

COMBINED_STATE_AUTHORITY_ADAPTER_EVIDENCE_REDESIGN, SHADOW_MODE_ONLY.

One owner boundary holds every authority-bearing object:

  * the lifecycle cells (state, sequence, bindings) — callers hold opaque
    ``LifecycleHandle`` objects and immutable snapshots only;
  * the sealed legal transition graph, captured in closure cells;
  * the durable approval journal with atomic verify-and-spend;
  * the single-custody CEO credential;
  * the adapter registry (exact object identity, immutable after bootstrap);
  * the immutable policy snapshot (live execution False, empty allowlist);
  * the evidence journal (owner-produced, content-addressed, immutable).

The caller can request observation, drafting, CEO review and a Shadow
simulation. The caller cannot construct an owner authority, set a state,
register an adapter, replace a policy, mint an approval, mint authoritative
evidence, or convert evidence into authority.

Root-cause corrections carried by this module: RC-01 (opaque owner-held
lifecycle), RC-02 (identity-bound adapter registry), RC-03 (owner-only
minting), RC-04 (atomic verify-and-spend), RC-05 (closed evidence), RC-07
(sealed policy). RC-06 is enforced with gui_core_v02 at every entry point.

There is no browser driver, desktop automation, accessibility API, screen
capture, network client, subprocess launcher or external command executor in
this module or anything it imports.
"""

import fcntl
import json
import os
import secrets
import tempfile
import threading
import time

import gui_core_v02 as CORE
import shadow_adapters_v02 as SHADOW

# ---------------------------------------------------------------------------
# vocabulary

DISCOVERED = "DISCOVERED"
OBSERVED = "OBSERVED"
DRAFTED = "DRAFTED"
CEO_REVIEW_REQUIRED = "CEO_REVIEW_REQUIRED"
APPROVED_FOR_SINGLE_ACTION = "APPROVED_FOR_SINGLE_ACTION"
EXECUTED = "EXECUTED"
VERIFIED = "VERIFIED"

STATES = (DISCOVERED, OBSERVED, DRAFTED, CEO_REVIEW_REQUIRED,
          APPROVED_FOR_SINGLE_ACTION, EXECUTED, VERIFIED)

API = "API"
MCP = "MCP"
CLI = "CLI"
BROWSER = "BROWSER"
COMPUTER_GUI = "COMPUTER_GUI"
EXECUTION_CLASSES = (API, MCP, CLI, BROWSER, COMPUTER_GUI)

OBSERVE_ONLY = "OBSERVE_ONLY"
DRAFT_INPUT_ONLY = "DRAFT_INPUT_ONLY"
CEO_APPROVAL_REQUIRED = "CEO_APPROVAL_REQUIRED"
EVIDENCE_CAPTURE = "EVIDENCE_CAPTURE"
GUI_MODES = (OBSERVE_ONLY, DRAFT_INPUT_ONLY, CEO_APPROVAL_REQUIRED,
             EVIDENCE_CAPTURE)

REVERSIBLE_INTERNAL = "REVERSIBLE_INTERNAL"
IRREVERSIBLE_EXTERNAL = "IRREVERSIBLE_EXTERNAL"
PROHIBITED = "PROHIBITED"

BEFORE = "BEFORE"
AFTER = "AFTER"

INTENT_KEYS = ("INTENT_ID", "VERB", "TARGET_ID", "EXECUTION_CLASS",
               "GUI_MODE", "PAYLOAD_SUMMARY")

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

# typed refusal codes
LIFECYCLE_HANDLE_INVALID = "LIFECYCLE_HANDLE_INVALID"
LIFECYCLE_STALE_SEQUENCE = "LIFECYCLE_STALE_SEQUENCE"
ILLEGAL_STATE_TRANSITION = "ILLEGAL_STATE_TRANSITION"
CEO_CREDENTIAL_INVALID = "CEO_CREDENTIAL_INVALID"
CEO_CREDENTIAL_ALREADY_CLAIMED = "CEO_CREDENTIAL_ALREADY_CLAIMED"
APPROVAL_TOKEN_INVALID = "APPROVAL_TOKEN_INVALID"
APPROVAL_ALREADY_SPENT = "APPROVAL_TOKEN_ALREADY_SPENT"
APPROVAL_SCOPE_MISMATCH = "APPROVAL_SCOPE_MISMATCH"
ADAPTER_CAPABILITY_INVALID = "ADAPTER_CAPABILITY_INVALID"
ADAPTER_CAPABILITY_SPENT = "ADAPTER_CAPABILITY_SPENT"
TARGET_IDENTITY_UNKNOWN = "TARGET_IDENTITY_UNKNOWN"
TARGET_ALREADY_REGISTERED = "TARGET_ALREADY_REGISTERED"
PROHIBITED_ACTION_CLASS = "PROHIBITED_ACTION_CLASS"
LIVE_EXECUTION_REFUSED = "LIVE_EXECUTION_REFUSED"
SHADOW_MODE_VIOLATION = "SHADOW_MODE_VIOLATION"
AUTHORITY_STORE_POISONED = "AUTHORITY_STORE_POISONED"
EVIDENCE_INVALID = "EVIDENCE_INVALID"
EVIDENCE_PAIR_INCOMPLETE = "EVIDENCE_PAIR_INCOMPLETE"
EVIDENCE_PROMOTION_REFUSED = "EVIDENCE_PROMOTION_REFUSED"
ADAPTER_RESULT_INVALID = "ADAPTER_RESULT_INVALID"

_POLICY_SOURCE = {
    "POLICY_VERSION": "GDM_GUI_V02_POLICY/1",
    "EXECUTION_MODE": "SHADOW_ONLY",
    "LIVE_EXECUTION_PERMITTED": False,
    "LIVE_ACTION_POLICY": "EXPLICIT_ALLOWLIST_REQUIRED",
    "DENYLIST_ONLY_LIVE_EXECUTION": "PROHIBITED",
    "LIVE_ACTION_ALLOWLIST": [],
    "REAL_DRIVER_BOUND": False,
    "EVIDENCE_AUTHORITY_CLASS": "EVIDENCE_ONLY",
    "GUI_EVIDENCE": "NOT_GDM_AUTHORITY",
    "PRODUCTION_AUTHORITY": "NO",
    "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
}

_EVIDENCE_KEYS = (
    "EVIDENCE_ID", "ACTION_ID", "TARGET_IDENTITY", "INTENT_FINGERPRINT",
    "EXECUTION_CLASS", "GUI_MODE", "PHASE", "PRE_STATE", "POST_STATE",
    "EVIDENCE_SEQ", "SIMULATED", "AUTHORITY_EFFECT", "CREATED_AT",
    "PRODUCER_IDENTITY", "POLICY_DIGEST", "SURFACE_DIGEST",
    "SURFACE_SUMMARY", "SCHEMA_VERSION")

_ADAPTER_RESULT_KEYS = (
    "ADAPTER_ID", "ACTION_ID", "TARGET_IDENTITY", "INTENT_FINGERPRINT",
    "EXECUTION_CLASS", "GUI_MODE", "SIMULATED", "REAL_ACTION_PERFORMED",
    "EXTERNAL_WRITE", "AUTHORITY_EFFECT", "WOULD_HAVE_SUMMARY",
    "CREATED_AT", "PRODUCER_IDENTITY", "SCHEMA_VERSION")

_SENTINEL = object()          # module-private construction sentinel


def _now():
    parts = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        parts.tm_year, parts.tm_mon, parts.tm_mday,
        parts.tm_hour, parts.tm_min, parts.tm_sec)


def _content_evidence_id(body):
    """Content-addressed evidence ID: a keyless digest over the record body
    excluding EVIDENCE_ID itself. Anyone can recompute it, so a caller
    cannot supply an arbitrary or duplicated ID — the ID is bound to the
    exact content (F-046..F-048, F-053, F-054)."""
    payload = dict((key, value) for key, value in body.items()
                   if key != "EVIDENCE_ID")
    return "EV-" + CORE.digest(
        "GDM-GUI-V02-EVIDENCE-ID", CORE.canonical(payload))[:40]


# ---------------------------------------------------------------------------
# opaque caller-held objects. All final, sealed, non-copyable.

class _Opaque(object):
    """Base shape for opaque owner-issued objects: one private token slot,
    sealed attributes, anti-copy, anti-pickle, anti-subclass."""

    __slots__ = ("_token",)
    _KIND = "OPAQUE"

    def __init_subclass__(cls, **kwargs):
        if cls.__module__ != __name__:
            raise TypeError("OWNER_OBJECT_FINAL")

    def __init__(self, sentinel, token):
        if sentinel is not _SENTINEL:
            raise CORE.Refusal(self._KIND + "_NOT_CALLER_CONSTRUCTIBLE")
        object.__setattr__(self, "_token", token)

    def __setattr__(self, name, value):
        raise AttributeError(self._KIND + "_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError(self._KIND + "_IMMUTABLE")

    def __copy__(self):
        raise CORE.Refusal(self._KIND + "_NOT_COPYABLE")

    def __deepcopy__(self, memo):
        raise CORE.Refusal(self._KIND + "_NOT_COPYABLE")

    def __reduce__(self):
        raise CORE.Refusal(self._KIND + "_NOT_SERIALIZABLE")

    def __reduce_ex__(self, protocol):
        raise CORE.Refusal(self._KIND + "_NOT_SERIALIZABLE")

    def __getstate__(self):
        raise CORE.Refusal(self._KIND + "_NOT_SERIALIZABLE")

    def __repr__(self):
        return "<%s>" % (self._KIND,)


class LifecycleHandle(_Opaque):
    __slots__ = ()
    _KIND = "LIFECYCLE_HANDLE"


class CEOCredential(_Opaque):
    __slots__ = ()
    _KIND = "CEO_CREDENTIAL"


class ApprovalToken(_Opaque):
    __slots__ = ()
    _KIND = "APPROVAL_TOKEN"


class ShadowAdapterCapability(_Opaque):
    __slots__ = ()
    _KIND = "SHADOW_ADAPTER_CAPABILITY"


class LifecycleSnapshot(object):
    """Immutable value describing a lifecycle at one sequence. Not an
    authority: it has no writable state, no transition method, and feeding
    it back into any API does nothing."""

    __slots__ = ("_body",)

    def __init_subclass__(cls, **kwargs):
        raise TypeError("SNAPSHOT_FINAL")

    def __init__(self, sentinel, body):
        if sentinel is not _SENTINEL:
            raise CORE.Refusal("SNAPSHOT_NOT_CALLER_CONSTRUCTIBLE")
        object.__setattr__(self, "_body", body)

    def __setattr__(self, name, value):
        raise AttributeError("SNAPSHOT_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SNAPSHOT_IMMUTABLE")

    def body(self):
        return self._body

    def __getitem__(self, key):
        if type(key) is not str:
            raise CORE.Refusal("SNAPSHOT_KEY_INVALID")
        if key not in self._body:
            raise CORE.Refusal("SNAPSHOT_KEY_UNKNOWN")
        return self._body[key]

    def __repr__(self):
        return "<LifecycleSnapshot %s seq=%s>" % (
            self._body.get("STATE"), self._body.get("STATE_SEQUENCE"))


class EvidenceRecord(object):
    """Owner-produced immutable evidence value. Its canonical bytes and MAC
    are owner-held; ``body()`` returns an immutable view. Copying yields an
    inert value with no owner provenance (the owner registry is keyed by
    identity), so a copy cannot re-enter the authority path."""

    __slots__ = ("_frozen", "_evidence_id")

    def __init_subclass__(cls, **kwargs):
        raise TypeError("EVIDENCE_RECORD_FINAL")

    def __init__(self, sentinel, frozen_body, evidence_id):
        if sentinel is not _SENTINEL:
            raise CORE.Refusal("EVIDENCE_NOT_CALLER_CONSTRUCTIBLE")
        object.__setattr__(self, "_frozen", frozen_body)
        object.__setattr__(self, "_evidence_id", evidence_id)

    def __setattr__(self, name, value):
        raise AttributeError("EVIDENCE_RECORD_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("EVIDENCE_RECORD_IMMUTABLE")

    def evidence_id(self):
        return self._evidence_id

    def body(self):
        return self._frozen

    def __repr__(self):
        return "<EvidenceRecord %s>" % (self._evidence_id[:20],)


# ---------------------------------------------------------------------------
# the sealed owner boundary

class _OwnerBoundary(object):
    """Private. One instance per (process, store). Never exported: callers
    reach it only through the facade functions below, which capture the
    accessor in closures at import."""

    def __init__(self, store_dir):
        self._lock = threading.RLock()
        self._store_dir = store_dir
        os.makedirs(store_dir, exist_ok=True)
        self._journal_path = os.path.join(store_dir, "journal.jsonl")
        self._key = self._load_or_create_key()
        self._key_id = CORE.digest("GDM-GUI-V02-KEY-ID", self._key)[:16]
        self._poisoned = False
        self._journal_seq = 0
        self._chain_mac = "GENESIS"
        self._spent_approvals = set()
        self._known_evidence_ids = set()
        self._load_journal()

        # policy closure cells (RC-07): decisions read THESE, never module
        # attributes, so no name rebinding changes the decision.
        policy_source = dict(_POLICY_SOURCE)
        self._policy_digest = CORE.digest(
            "GDM-GUI-V02-POLICY", CORE.canonical(policy_source))
        self._policy_frozen = CORE.deep_freeze(policy_source)
        live_permitted = bool(policy_source["LIVE_EXECUTION_PERMITTED"])
        allowlist = tuple(policy_source["LIVE_ACTION_ALLOWLIST"])
        shadow_only = policy_source["EXECUTION_MODE"] == "SHADOW_ONLY"

        def _live_permitted_cell():
            return live_permitted

        def _allowlist_cell():
            return allowlist

        def _shadow_only_cell():
            return shadow_only

        self._live_permitted = _live_permitted_cell
        self._allowlist = _allowlist_cell
        self._shadow_only = _shadow_only_cell

        # sealed legal graph (RC-01): closure-held, no public _advance.
        legal_edges = {
            DISCOVERED: (OBSERVED,),
            OBSERVED: (DRAFTED,),
            DRAFTED: (CEO_REVIEW_REQUIRED,),
            CEO_REVIEW_REQUIRED: (APPROVED_FOR_SINGLE_ACTION,),
            APPROVED_FOR_SINGLE_ACTION: (EXECUTED,),
            EXECUTED: (VERIFIED,),
            VERIFIED: (),
        }

        def _edge_legal(pre_state, post_state):
            return post_state in legal_edges.get(pre_state, ())

        self._edge_legal = _edge_legal

        # owner registries (identity-keyed)
        self._lifecycles = {}          # token -> cell dict
        self._targets = {}             # target_id -> frozen descriptor
        self._approval_tokens = {}     # id(token) -> entry
        self._capabilities = {}        # id(capability) -> entry
        self._evidence_records = {}    # evidence_id -> (record, canonical, mac)

        # adapter registry (RC-02): exact instances, immutable after here.
        adapters = {}
        for execution_class in EXECUTION_CLASSES:
            adapters[execution_class] = SHADOW.ShadowSimulator(
                execution_class)
        adapter_items = tuple(sorted(adapters.items()))
        registry_digest = CORE.digest(
            "GDM-GUI-V02-ADAPTER-REGISTRY",
            *[cls + ":" + inst.adapter_id + ":" + str(id(inst))
              for cls, inst in adapter_items])

        def _adapter_for(execution_class):
            instance = adapters.get(execution_class)
            if instance is None:
                raise CORE.Refusal(
                    ADAPTER_CAPABILITY_INVALID + ":EXECUTION_CLASS_UNKNOWN")
            current = CORE.digest(
                "GDM-GUI-V02-ADAPTER-REGISTRY",
                *[cls + ":" + inst.adapter_id + ":" + str(id(inst))
                  for cls, inst in tuple(sorted(adapters.items()))])
            if current != registry_digest:
                raise CORE.Refusal(
                    ADAPTER_CAPABILITY_INVALID + ":REGISTRY_TAMPERED")
            if type(instance) is not SHADOW.ShadowSimulator:
                raise CORE.Refusal(
                    ADAPTER_CAPABILITY_INVALID + ":IMPLEMENTATION_IDENTITY")
            return instance

        self._adapter_for = _adapter_for
        self._adapter_registry_digest = registry_digest

        # single-custody CEO credential
        self._ceo_credential = CEOCredential(
            _SENTINEL, secrets.token_hex(16))
        self._ceo_credential_id = "CEO-CRED-" + CORE.digest(
            "GDM-GUI-V02-CEO", self._key_id,
            object.__getattribute__(self._ceo_credential, "_token"))[:16]
        self._ceo_claimed = False

    # -- durable owner store ------------------------------------------------

    def _load_or_create_key(self):
        key_path = os.path.join(self._store_dir, "owner_key.bin")
        if os.path.exists(key_path):
            with open(key_path, "rb") as handle:
                key = handle.read()
            if type(key) is not bytes or len(key) != 32:
                raise CORE.Refusal(AUTHORITY_STORE_POISONED + ":KEY")
            return key
        key = secrets.token_bytes(32)
        fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, key)
            os.fsync(fd)
        finally:
            os.close(fd)
        return key

    def _record_mac(self, canonical_bytes, prev_mac):
        return CORE.mac_hex(self._key,
                            prev_mac.encode("utf-8") + b"\x1f"
                            + canonical_bytes)

    def _load_journal(self):
        """Rebuild spent-token and evidence-ID state from the durable
        journal, verifying the owner MAC chain. Any mismatch poisons the
        store: every consume refuses and nothing spent is ever cleared."""
        if not os.path.exists(self._journal_path):
            return
        try:
            with open(self._journal_path, "rb") as handle:
                lines = handle.read().split(b"\n")
        except OSError:
            self._poisoned = True
            return
        chain = "GENESIS"
        seq = 0
        for line in lines:
            if not line.strip():
                continue
            try:
                record = json.loads(line.decode("utf-8"))
            except Exception:
                self._poisoned = True
                return
            if type(record) is not dict or "MAC" not in record:
                self._poisoned = True
                return
            mac = record.pop("MAC")
            try:
                canonical_bytes = CORE.canonical(record)
            except CORE.Refusal:
                self._poisoned = True
                return
            if not CORE.mac_equal(mac,
                                  self._record_mac(canonical_bytes, chain)):
                self._poisoned = True
                return
            chain = mac
            seq += 1
            kind = record.get("KIND")
            if kind == "SPEND":
                self._spent_approvals.add(record.get("APPROVAL_ID"))
            elif kind == "EVIDENCE":
                self._known_evidence_ids.add(record.get("EVIDENCE_ID"))
        self._chain_mac = chain
        self._journal_seq = seq

    def _journal_append_locked(self, record):
        """Append one owner-authenticated record. Caller holds self._lock;
        this method takes the exclusive file lock, giving thread- and
        process-safe append with fsync before return."""
        if self._poisoned:
            raise CORE.Refusal(AUTHORITY_STORE_POISONED)
        record = dict(record)
        record["SEQ"] = self._journal_seq + 1
        record["AT"] = _now()
        canonical_bytes = CORE.canonical(record)
        mac = self._record_mac(canonical_bytes, self._chain_mac)
        record["MAC"] = mac
        line = CORE.canonical(record) + b"\n"
        fd = os.open(self._journal_path,
                     os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                os.write(fd, line)
                os.fsync(fd)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        self._journal_seq += 1
        self._chain_mac = mac

    # -- policy -------------------------------------------------------------

    def policy(self):
        return self._policy_frozen

    def policy_digest(self):
        return self._policy_digest

    def live_action_permitted(self, verb):
        """Total live gate. For the v0.2 Shadow target this is False for
        every input: the closure-held policy forbids live execution and the
        closure-held allowlist is the empty tuple. A denylist result alone
        is never permission."""
        if not CORE.is_ascii_token(verb):
            return False
        if verb in PROHIBITED_VERB_CLASS:
            return False
        for token in PROHIBITED_VERB_CLASS:
            if token in verb:
                return False
        if not self._live_permitted():
            return False
        if verb not in self._allowlist():
            return False
        return True

    # -- intent and classification -------------------------------------------

    def validate_intent(self, intent):
        code = CORE.check_closed_document(intent, CORE.INTENT_INPUT_INVALID)
        if code:
            raise CORE.Refusal(code)
        if type(intent) is not dict:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":NOT_OBJECT")
        if tuple(sorted(intent.keys())) != tuple(sorted(INTENT_KEYS)):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":SHAPE")
        for key in INTENT_KEYS:
            if not CORE.exact_nonempty_str(intent[key]):
                raise CORE.Refusal(
                    CORE.INTENT_INPUT_INVALID + ":FIELD_TYPE")
        if not CORE.is_ascii_token(intent["VERB"]):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":VERB")
        if intent["EXECUTION_CLASS"] not in EXECUTION_CLASSES:
            raise CORE.Refusal(
                CORE.INTENT_INPUT_INVALID + ":EXECUTION_CLASS")
        if intent["GUI_MODE"] not in GUI_MODES:
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":GUI_MODE")
        return dict((key, intent[key]) for key in INTENT_KEYS)

    def classify(self, verb):
        """Conservative. Only exact observational or draft verbs are
        REVERSIBLE_INTERNAL; a verb containing a prohibited token is
        PROHIBITED; everything else, unknown verbs included, is
        IRREVERSIBLE_EXTERNAL."""
        if verb in PROHIBITED_VERB_CLASS:
            return PROHIBITED
        for token in PROHIBITED_VERB_CLASS:
            if token in verb:
                return PROHIBITED
        if verb in OBSERVATIONAL_VERBS or verb in DRAFT_VERBS:
            return REVERSIBLE_INTERNAL
        return IRREVERSIBLE_EXTERNAL

    def intent_fingerprint(self, normalized_intent):
        return CORE.digest("GDM-GUI-V02-INTENT",
                           CORE.canonical(normalized_intent,
                                          CORE.INTENT_INPUT_INVALID))

    # -- targets ------------------------------------------------------------

    def register_target(self, credential, target_id, execution_class,
                        surface_kind, locator, description):
        self._check_ceo_credential(credential)
        for value in (target_id, surface_kind, locator, description):
            if not CORE.exact_nonempty_str(value):
                raise CORE.Refusal(CORE.TARGET_IDENTITY_INVALID + ":TYPE")
        if execution_class not in EXECUTION_CLASSES:
            raise CORE.Refusal(
                CORE.TARGET_IDENTITY_INVALID + ":EXECUTION_CLASS")
        with self._lock:
            if target_id in self._targets:
                raise CORE.Refusal(TARGET_ALREADY_REGISTERED)
            identity_digest = CORE.digest(
                "GDM-GUI-V02-TARGET", execution_class, surface_kind, locator)
            descriptor = CORE.deep_freeze({
                "TARGET_ID": target_id,
                "EXECUTION_CLASS": execution_class,
                "SURFACE_KIND": surface_kind,
                "IDENTITY_DIGEST": identity_digest,
                "DESCRIPTION": description,
                "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
            })
            self._targets[target_id] = descriptor
            return descriptor

    def _resolve_target(self, target_id, execution_class):
        descriptor = self._targets.get(target_id)
        if descriptor is None:
            raise CORE.Refusal(TARGET_IDENTITY_UNKNOWN)
        if descriptor["EXECUTION_CLASS"] != execution_class:
            raise CORE.Refusal(
                CORE.TARGET_IDENTITY_INVALID + ":EXECUTION_CLASS")
        return descriptor

    # -- CEO credential ------------------------------------------------------

    def claim_ceo_credential(self):
        with self._lock:
            if self._ceo_claimed:
                raise CORE.Refusal(CEO_CREDENTIAL_ALREADY_CLAIMED)
            self._ceo_claimed = True
            return self._ceo_credential

    def _check_ceo_credential(self, credential):
        if type(credential) is not CEOCredential:
            raise CORE.Refusal(CEO_CREDENTIAL_INVALID + ":TYPE")
        if credential is not self._ceo_credential:
            raise CORE.Refusal(CEO_CREDENTIAL_INVALID + ":IDENTITY")

    # -- lifecycle ----------------------------------------------------------

    def discover(self, intent):
        normalized = self.validate_intent(intent)
        fingerprint = self.intent_fingerprint(normalized)
        classification = self.classify(normalized["VERB"])
        with self._lock:
            token = secrets.token_hex(16)
            action_id = "ACT-" + CORE.digest(
                "GDM-GUI-V02-ACTION", token, fingerprint)[:24]
            handle = LifecycleHandle(_SENTINEL, token)
            cell = {
                "handle": handle,
                "action_id": action_id,
                "state": DISCOVERED,
                "sequence": 0,
                "intent": normalized,
                "intent_fingerprint": fingerprint,
                "classification": classification,
                "target_identity": None,
                "approval_receipt_id": None,
                "evidence": {},
                "capability_ids": set(),
                "created_at": _now(),
            }
            self._lifecycles[token] = cell
            self._journal_append_locked({
                "KIND": "LIFECYCLE", "ACTION_ID": action_id,
                "FROM": "NONE", "TO": DISCOVERED, "STATE_SEQUENCE": 0})
            return handle, self._snapshot_locked(cell)

    def _cell_for(self, handle):
        if type(handle) is not LifecycleHandle:
            raise CORE.Refusal(LIFECYCLE_HANDLE_INVALID + ":TYPE")
        try:
            token = object.__getattribute__(handle, "_token")
        except AttributeError:
            raise CORE.Refusal(LIFECYCLE_HANDLE_INVALID + ":SHAPE")
        if type(token) is not str:
            raise CORE.Refusal(LIFECYCLE_HANDLE_INVALID + ":SHAPE")
        cell = self._lifecycles.get(token)
        if cell is None:
            raise CORE.Refusal(LIFECYCLE_HANDLE_INVALID + ":UNKNOWN")
        if cell["handle"] is not handle:
            raise CORE.Refusal(LIFECYCLE_HANDLE_INVALID + ":IDENTITY")
        return cell

    def _snapshot_locked(self, cell):
        body = CORE.deep_freeze({
            "ACTION_ID": cell["action_id"],
            "STATE": cell["state"],
            "STATE_SEQUENCE": cell["sequence"],
            "TARGET_IDENTITY": cell["target_identity"],
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "CLASSIFICATION": cell["classification"],
            "APPROVAL_RECEIPT_ID": cell["approval_receipt_id"],
            "POLICY_DIGEST": self._policy_digest,
            "BEFORE_EVIDENCE_ID": cell["evidence"].get(BEFORE),
            "AFTER_EVIDENCE_ID": cell["evidence"].get(AFTER),
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        })
        return LifecycleSnapshot(_SENTINEL, body)

    def snapshot(self, handle):
        with self._lock:
            return self._snapshot_locked(self._cell_for(handle))

    def _begin_transition(self, handle, expected_sequence, pre_state,
                          post_state):
        """Common validated entry: handle identity, expected sequence,
        exact pre-state, sealed legal edge. Caller holds the lock."""
        cell = self._cell_for(handle)
        if not CORE.exact_int(expected_sequence):
            raise CORE.Refusal(LIFECYCLE_STALE_SEQUENCE + ":TYPE")
        if cell["sequence"] != expected_sequence:
            raise CORE.Refusal(LIFECYCLE_STALE_SEQUENCE)
        if cell["state"] != pre_state:
            raise CORE.Refusal(ILLEGAL_STATE_TRANSITION)
        if not self._edge_legal(pre_state, post_state):
            raise CORE.Refusal(ILLEGAL_STATE_TRANSITION + ":EDGE")
        return cell

    def _commit_transition_locked(self, cell, post_state):
        pre_state = cell["state"]
        pre_sequence = cell["sequence"]
        try:
            self._journal_append_locked({
                "KIND": "LIFECYCLE", "ACTION_ID": cell["action_id"],
                "FROM": pre_state, "TO": post_state,
                "STATE_SEQUENCE": pre_sequence + 1})
        except CORE.Refusal:
            raise
        cell["state"] = post_state
        cell["sequence"] = pre_sequence + 1
        return self._snapshot_locked(cell)

    def observe(self, handle, expected_sequence, surface_summary):
        if not CORE.exact_str(surface_summary):
            raise CORE.Refusal(
                CORE.EVIDENCE_INPUT_INVALID + ":SURFACE_SUMMARY")
        with self._lock:
            cell = self._begin_transition(handle, expected_sequence,
                                          DISCOVERED, OBSERVED)
            descriptor = self._resolve_target(
                cell["intent"]["TARGET_ID"],
                cell["intent"]["EXECUTION_CLASS"])
            target_identity = descriptor["IDENTITY_DIGEST"]
            record = self._mint_evidence_locked(
                cell, BEFORE, DISCOVERED, OBSERVED, surface_summary,
                target_identity)
            saved = (cell["target_identity"],
                     cell["evidence"].get(BEFORE))
            cell["target_identity"] = target_identity
            cell["evidence"][BEFORE] = record.evidence_id()
            try:
                return self._commit_transition_locked(cell, OBSERVED)
            except CORE.Refusal:
                cell["target_identity"] = saved[0]
                if saved[1] is None:
                    cell["evidence"].pop(BEFORE, None)
                else:
                    cell["evidence"][BEFORE] = saved[1]
                raise

    def draft(self, handle, expected_sequence, draft_summary):
        if not CORE.exact_str(draft_summary):
            raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":DRAFT_SUMMARY")
        with self._lock:
            cell = self._begin_transition(handle, expected_sequence,
                                          OBSERVED, DRAFTED)
            if not self._shadow_only():
                raise CORE.Refusal(SHADOW_MODE_VIOLATION)
            cell["draft_summary"] = draft_summary
            return self._commit_transition_locked(cell, DRAFTED)

    def submit_for_review(self, handle, expected_sequence):
        with self._lock:
            cell = self._begin_transition(handle, expected_sequence,
                                          DRAFTED, CEO_REVIEW_REQUIRED)
            return self._commit_transition_locked(cell, CEO_REVIEW_REQUIRED)

    # -- approval -----------------------------------------------------------

    def approve(self, credential, handle, expected_sequence):
        """CEO_REVIEW_REQUIRED -> APPROVED_FOR_SINGLE_ACTION. Mints the
        single-use owner approval token. A PROHIBITED classification is
        recorded as a review finding and no consumable token exists."""
        self._check_ceo_credential(credential)
        with self._lock:
            if self._poisoned:
                raise CORE.Refusal(AUTHORITY_STORE_POISONED)
            cell = self._begin_transition(
                handle, expected_sequence, CEO_REVIEW_REQUIRED,
                APPROVED_FOR_SINGLE_ACTION)
            if cell["classification"] == PROHIBITED:
                self._journal_append_locked({
                    "KIND": "REVIEW_FINDING",
                    "ACTION_ID": cell["action_id"],
                    "FINDING": PROHIBITED_ACTION_CLASS})
                raise CORE.Refusal(PROHIBITED_ACTION_CLASS)
            if cell["target_identity"] is None:
                raise CORE.Refusal(TARGET_IDENTITY_UNKNOWN)
            approval_id = "APPR-" + secrets.token_hex(12)
            nonce = secrets.token_hex(12)
            body = {
                "APPROVAL_ID": approval_id,
                "APPROVAL_NONCE": nonce,
                "ACTION_ID": cell["action_id"],
                "TARGET_IDENTITY": cell["target_identity"],
                "INTENT_FINGERPRINT": cell["intent_fingerprint"],
                "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
                "GUI_MODE": cell["intent"]["GUI_MODE"],
                "ACTION_CLASSIFICATION": cell["classification"],
                "REQUIRED_PRE_STATE": APPROVED_FOR_SINGLE_ACTION,
                "POLICY_DIGEST": self._policy_digest,
                "OWNER_KEY_ID": self._key_id,
                "APPROVED_BY_CREDENTIAL_ID": self._ceo_credential_id,
                "APPROVED_AT": _now(),
                "SINGLE_USE": True,
                "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
            }
            body_mac = CORE.mac_hex(self._key, CORE.canonical(body))
            token = ApprovalToken(_SENTINEL, approval_id)
            self._approval_tokens[id(token)] = {
                "token": token, "body": body, "mac": body_mac}
            self._journal_append_locked({
                "KIND": "MINT_APPROVAL", "APPROVAL_ID": approval_id,
                "ACTION_ID": cell["action_id"], "BODY_MAC": body_mac})
            cell["approval_receipt_id"] = approval_id
            try:
                snapshot = self._commit_transition_locked(
                    cell, APPROVED_FOR_SINGLE_ACTION)
            except CORE.Refusal:
                cell["approval_receipt_id"] = None
                self._approval_tokens.pop(id(token), None)
                raise
            return token, snapshot

    def _token_entry(self, token):
        if type(token) is not ApprovalToken:
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":TYPE")
        entry = self._approval_tokens.get(id(token))
        if entry is None or entry["token"] is not token:
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":IDENTITY")
        body_mac = CORE.mac_hex(self._key, CORE.canonical(entry["body"]))
        if not CORE.mac_equal(body_mac, entry["mac"]):
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":PROVENANCE")
        return entry

    def _verify_and_spend_locked(self, token, cell):
        """One atomic verify-and-spend. Thread-safe under self._lock and
        process-safe under the journal file lock: the spent check re-reads
        the durable journal inside the exclusive lock, so two racing
        consumers can never both commit."""
        if self._poisoned:
            raise CORE.Refusal(AUTHORITY_STORE_POISONED)
        entry = self._token_entry(token)
        body = entry["body"]
        if body["SINGLE_USE"] is not True:
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":NOT_SINGLE_USE")
        if body["OWNER_KEY_ID"] != self._key_id:
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":OWNER_KEY")
        if body["APPROVED_BY_CREDENTIAL_ID"] != self._ceo_credential_id:
            raise CORE.Refusal(APPROVAL_TOKEN_INVALID + ":APPROVER")
        checks = (
            ("ACTION_ID", cell["action_id"]),
            ("TARGET_IDENTITY", cell["target_identity"]),
            ("INTENT_FINGERPRINT", cell["intent_fingerprint"]),
            ("EXECUTION_CLASS", cell["intent"]["EXECUTION_CLASS"]),
            ("GUI_MODE", cell["intent"]["GUI_MODE"]),
            ("ACTION_CLASSIFICATION", cell["classification"]),
            ("REQUIRED_PRE_STATE", cell["state"]),
            ("POLICY_DIGEST", self._policy_digest),
        )
        for field, expected in checks:
            if body[field] != expected:
                raise CORE.Refusal(APPROVAL_SCOPE_MISMATCH + ":" + field)
        if body["ACTION_CLASSIFICATION"] == PROHIBITED:
            raise CORE.Refusal(PROHIBITED_ACTION_CLASS)
        approval_id = body["APPROVAL_ID"]
        fd = os.open(self._journal_path,
                     os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                if approval_id in self._spent_approvals:
                    raise CORE.Refusal(APPROVAL_ALREADY_SPENT)
                with open(self._journal_path, "rb") as reader:
                    disk = reader.read()
                marker = b'"APPROVAL_ID":"' + approval_id.encode("ascii")
                for line in disk.split(b"\n"):
                    if marker in line and b'"KIND":"SPEND"' in line:
                        self._spent_approvals.add(approval_id)
                        raise CORE.Refusal(APPROVAL_ALREADY_SPENT)
                record = {"KIND": "SPEND", "APPROVAL_ID": approval_id,
                          "ACTION_ID": cell["action_id"],
                          "SEQ": self._journal_seq + 1, "AT": _now()}
                canonical_bytes = CORE.canonical(record)
                mac = self._record_mac(canonical_bytes, self._chain_mac)
                record["MAC"] = mac
                os.write(fd, CORE.canonical(record) + b"\n")
                os.fsync(fd)
                self._journal_seq += 1
                self._chain_mac = mac
                self._spent_approvals.add(approval_id)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        return body

    # -- adapter capability and execution ------------------------------------

    def issue_shadow_capability(self, handle, expected_sequence):
        with self._lock:
            cell = self._cell_for(handle)
            if not CORE.exact_int(expected_sequence) \
                    or cell["sequence"] != expected_sequence:
                raise CORE.Refusal(LIFECYCLE_STALE_SEQUENCE)
            if cell["state"] != APPROVED_FOR_SINGLE_ACTION:
                raise CORE.Refusal(ILLEGAL_STATE_TRANSITION)
            adapter = self._adapter_for(cell["intent"]["EXECUTION_CLASS"])
            capability = ShadowAdapterCapability(
                _SENTINEL, secrets.token_hex(16))
            self._capabilities[id(capability)] = {
                "capability": capability,
                "action_id": cell["action_id"],
                "adapter_id": adapter.adapter_id,
                "adapter": adapter,
                "execution_class": cell["intent"]["EXECUTION_CLASS"],
                "gui_mode": cell["intent"]["GUI_MODE"],
                "target_identity": cell["target_identity"],
                "intent_fingerprint": cell["intent_fingerprint"],
                "policy_digest": self._policy_digest,
                "registry_digest": self._adapter_registry_digest,
                "spent": False,
            }
            cell["capability_ids"].add(id(capability))
            return capability

    def _capability_entry(self, capability, cell):
        if type(capability) is not ShadowAdapterCapability:
            raise CORE.Refusal(ADAPTER_CAPABILITY_INVALID + ":TYPE")
        entry = self._capabilities.get(id(capability))
        if entry is None or entry["capability"] is not capability:
            raise CORE.Refusal(ADAPTER_CAPABILITY_INVALID + ":IDENTITY")
        if entry["spent"]:
            raise CORE.Refusal(ADAPTER_CAPABILITY_SPENT)
        binding = (
            ("action_id", cell["action_id"]),
            ("execution_class", cell["intent"]["EXECUTION_CLASS"]),
            ("gui_mode", cell["intent"]["GUI_MODE"]),
            ("target_identity", cell["target_identity"]),
            ("intent_fingerprint", cell["intent_fingerprint"]),
            ("policy_digest", self._policy_digest),
            ("registry_digest", self._adapter_registry_digest),
        )
        for field, expected in binding:
            if entry[field] != expected:
                raise CORE.Refusal(
                    ADAPTER_CAPABILITY_INVALID + ":BINDING")
        return entry

    def _check_adapter_result(self, result, entry, cell, created_at):
        if type(result) is not dict:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":TYPE")
        if tuple(sorted(result.keys())) != tuple(sorted(_ADAPTER_RESULT_KEYS)):
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":SHAPE")
        expectations = (
            ("ADAPTER_ID", entry["adapter_id"]),
            ("ACTION_ID", cell["action_id"]),
            ("TARGET_IDENTITY", cell["target_identity"]),
            ("INTENT_FINGERPRINT", cell["intent_fingerprint"]),
            ("EXECUTION_CLASS", cell["intent"]["EXECUTION_CLASS"]),
            ("GUI_MODE", cell["intent"]["GUI_MODE"]),
            ("PRODUCER_IDENTITY", entry["adapter_id"]),
            ("CREATED_AT", created_at),
            ("SCHEMA_VERSION", CORE.SCHEMA_VERSION),
        )
        for field, expected in expectations:
            if result[field] != expected:
                raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":" + field)
        if result["SIMULATED"] is not True:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":SIMULATED")
        if result["REAL_ACTION_PERFORMED"] is not False:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":REAL_ACTION")
        if result["EXTERNAL_WRITE"] != 0 \
                or type(result["EXTERNAL_WRITE"]) is not int:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":EXTERNAL_WRITE")
        if result["AUTHORITY_EFFECT"] != "NONE":
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":AUTHORITY_EFFECT")
        if not CORE.exact_str(result["WOULD_HAVE_SUMMARY"]):
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":SUMMARY")
        return result

    def execute(self, handle, expected_sequence, capability, token,
                surface_summary_after):
        """APPROVED_FOR_SINGLE_ACTION -> EXECUTED. Simulated evidence only.
        One atomic owner operation: capability check, live guard, atomic
        approval verify-and-spend, registered-adapter dispatch, closed
        result validation, AFTER evidence, transition commit."""
        if not CORE.exact_str(surface_summary_after):
            raise CORE.Refusal(
                CORE.EVIDENCE_INPUT_INVALID + ":SURFACE_SUMMARY")
        with self._lock:
            cell = self._begin_transition(
                handle, expected_sequence, APPROVED_FOR_SINGLE_ACTION,
                EXECUTED)
            if not self._shadow_only():
                raise CORE.Refusal(SHADOW_MODE_VIOLATION)
            if self._live_permitted():
                raise CORE.Refusal(LIVE_EXECUTION_REFUSED)
            if self._allowlist() != ():
                raise CORE.Refusal(LIVE_EXECUTION_REFUSED + ":ALLOWLIST")
            if cell["classification"] == PROHIBITED:
                raise CORE.Refusal(PROHIBITED_ACTION_CLASS)
            entry = self._capability_entry(capability, cell)
            self._verify_and_spend_locked(token, cell)
            entry["spent"] = True
            adapter = self._adapter_for(cell["intent"]["EXECUTION_CLASS"])
            if adapter is not entry["adapter"]:
                raise CORE.Refusal(
                    ADAPTER_CAPABILITY_INVALID + ":IMPLEMENTATION_IDENTITY")
            created_at = _now()
            result = adapter.simulate(
                cell["action_id"], cell["target_identity"],
                cell["intent_fingerprint"], cell["intent"]["GUI_MODE"],
                cell["intent"]["VERB"], cell["intent"]["PAYLOAD_SUMMARY"],
                created_at)
            result = self._check_adapter_result(result, entry, cell,
                                                created_at)
            record = self._mint_evidence_locked(
                cell, AFTER, APPROVED_FOR_SINGLE_ACTION, EXECUTED,
                surface_summary_after, cell["target_identity"])
            saved_after = cell["evidence"].get(AFTER)
            cell["evidence"][AFTER] = record.evidence_id()
            cell["execution_result"] = CORE.deep_freeze(result)
            try:
                return self._commit_transition_locked(cell, EXECUTED)
            except CORE.Refusal:
                if saved_after is None:
                    cell["evidence"].pop(AFTER, None)
                else:
                    cell["evidence"][AFTER] = saved_after
                cell.pop("execution_result", None)
                raise

    def verify(self, handle, expected_sequence):
        with self._lock:
            cell = self._begin_transition(handle, expected_sequence,
                                          EXECUTED, VERIFIED)
            before_id = cell["evidence"].get(BEFORE)
            after_id = cell["evidence"].get(AFTER)
            self._verify_pair_locked(before_id, after_id, cell)
            return self._commit_transition_locked(cell, VERIFIED)

    # -- evidence -----------------------------------------------------------

    def _mint_evidence_locked(self, cell, phase, pre_state, post_state,
                              surface_summary, target_identity):
        if phase not in (BEFORE, AFTER):
            raise CORE.Refusal(CORE.EVIDENCE_INPUT_INVALID + ":PHASE")
        if not CORE.exact_str(surface_summary):
            raise CORE.Refusal(
                CORE.EVIDENCE_INPUT_INVALID + ":SURFACE_SUMMARY")
        if not CORE.exact_nonempty_str(target_identity, 128):
            raise CORE.Refusal(CORE.TARGET_IDENTITY_INVALID + ":TYPE")
        body = {
            "ACTION_ID": cell["action_id"],
            "TARGET_IDENTITY": target_identity,
            "INTENT_FINGERPRINT": cell["intent_fingerprint"],
            "EXECUTION_CLASS": cell["intent"]["EXECUTION_CLASS"],
            "GUI_MODE": cell["intent"]["GUI_MODE"],
            "PHASE": phase,
            "PRE_STATE": pre_state,
            "POST_STATE": post_state,
            "EVIDENCE_SEQ": self._journal_seq + 1,
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "CREATED_AT": _now(),
            "PRODUCER_IDENTITY": "GDM_GUI_V02_OWNER:" + self._key_id,
            "POLICY_DIGEST": self._policy_digest,
            "SURFACE_DIGEST": CORE.digest("GDM-GUI-V02-SURFACE",
                                          surface_summary),
            "SURFACE_SUMMARY": surface_summary,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
        evidence_id = _content_evidence_id(body)
        if evidence_id in self._known_evidence_ids:
            raise CORE.Refusal(EVIDENCE_INVALID + ":DUPLICATE_ID")
        body["EVIDENCE_ID"] = evidence_id
        canonical_bytes = CORE.canonical(body)
        mac = CORE.mac_hex(self._key, canonical_bytes)
        frozen = CORE.deep_freeze(body)
        record = EvidenceRecord(_SENTINEL, frozen, evidence_id)
        self._evidence_records[evidence_id] = {
            "record": record, "canonical": canonical_bytes, "mac": mac}
        self._known_evidence_ids.add(evidence_id)
        self._journal_append_locked({
            "KIND": "EVIDENCE", "EVIDENCE_ID": evidence_id,
            "ACTION_ID": cell["action_id"], "PHASE": phase,
            "BODY_MAC": mac})
        return record

    def evidence_record(self, evidence_id):
        if not CORE.exact_nonempty_str(evidence_id, 128):
            raise CORE.Refusal(EVIDENCE_INVALID + ":ID_TYPE")
        with self._lock:
            entry = self._evidence_records.get(evidence_id)
            if entry is None:
                raise CORE.Refusal(EVIDENCE_INVALID + ":UNKNOWN_ID")
            return entry["record"]

    def verify_evidence(self, record):
        """A record is authoritative evidence only if the OWNER produced it:
        exact type, identity-registered, MAC intact, closed schema."""
        if type(record) is not EvidenceRecord:
            raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_OWNER_MINTED")
        with self._lock:
            try:
                evidence_id = object.__getattribute__(record, "_evidence_id")
            except AttributeError:
                raise CORE.Refusal(EVIDENCE_INVALID + ":SHAPE")
            entry = self._evidence_records.get(evidence_id)
            if entry is None or entry["record"] is not record:
                raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_OWNER_MINTED")
            body = CORE.thaw(record.body())
            code = CORE.check_closed_document(
                body, CORE.EVIDENCE_INPUT_INVALID)
            if code:
                raise CORE.Refusal(code)
            if tuple(sorted(body.keys())) != tuple(sorted(_EVIDENCE_KEYS)):
                raise CORE.Refusal(EVIDENCE_INVALID + ":SHAPE")
            canonical_bytes = CORE.canonical(body)
            if canonical_bytes != entry["canonical"]:
                raise CORE.Refusal(EVIDENCE_INVALID + ":MUTATED")
            mac = CORE.mac_hex(self._key, canonical_bytes)
            if not CORE.mac_equal(mac, entry["mac"]):
                raise CORE.Refusal(EVIDENCE_INVALID + ":PROVENANCE")
            if type(body["GUI_MODE"]) is not str \
                    or body["GUI_MODE"] not in GUI_MODES:
                raise CORE.Refusal(EVIDENCE_INVALID + ":MODE")
            if not CORE.is_canonical_timestamp(body["CREATED_AT"]):
                raise CORE.Refusal(EVIDENCE_INVALID + ":TIMESTAMP")
            if body["SIMULATED"] is not True:
                raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_SIMULATED")
            if body["AUTHORITY_EFFECT"] != "NONE":
                raise CORE.Refusal(EVIDENCE_INVALID + ":AUTHORITY_CLAIM")
            if not CORE.exact_int(body["EVIDENCE_SEQ"]):
                raise CORE.Refusal(EVIDENCE_INVALID + ":SEQ")
            if body["SURFACE_DIGEST"] != CORE.digest(
                    "GDM-GUI-V02-SURFACE", body["SURFACE_SUMMARY"]):
                raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_DIGEST")
            return body

    def _verify_pair_locked(self, before_id, after_id, cell):
        if before_id is None or after_id is None:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE)
        if before_id == after_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":DUPLICATE_ID")
        before_entry = self._evidence_records.get(before_id)
        after_entry = self._evidence_records.get(after_id)
        if before_entry is None or after_entry is None:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE)
        before = self.verify_evidence(before_entry["record"])
        after = self.verify_evidence(after_entry["record"])
        return self.verify_pair_bodies(before, after, cell["action_id"])

    def _check_evidence_body_shape(self, body):
        """Total shape check for one evidence body document. Used both for
        owner records after thaw and for caller-supplied documents fed to
        the pure pair-binding verifier."""
        code = CORE.check_closed_document(body, CORE.EVIDENCE_INPUT_INVALID)
        if code:
            raise CORE.Refusal(code)
        if type(body) is not dict \
                or tuple(sorted(body.keys())) != tuple(sorted(_EVIDENCE_KEYS)):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SHAPE")
        for key in ("EVIDENCE_ID", "ACTION_ID", "TARGET_IDENTITY",
                    "INTENT_FINGERPRINT", "EXECUTION_CLASS", "PHASE",
                    "PRE_STATE", "POST_STATE", "PRODUCER_IDENTITY",
                    "POLICY_DIGEST", "SURFACE_DIGEST", "SURFACE_SUMMARY",
                    "SCHEMA_VERSION"):
            if type(body[key]) is not str:
                raise CORE.Refusal(EVIDENCE_INVALID + ":FIELD_TYPE")
        if type(body["GUI_MODE"]) is not str \
                or body["GUI_MODE"] not in GUI_MODES:
            raise CORE.Refusal(EVIDENCE_INVALID + ":MODE")
        if not CORE.is_canonical_timestamp(body["CREATED_AT"]):
            raise CORE.Refusal(EVIDENCE_INVALID + ":TIMESTAMP")
        if not CORE.exact_int(body["EVIDENCE_SEQ"]):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SEQ")
        if body["SIMULATED"] is not True:
            raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_SIMULATED")
        if body["AUTHORITY_EFFECT"] != "NONE":
            raise CORE.Refusal(EVIDENCE_INVALID + ":AUTHORITY_CLAIM")
        if body["POST_STATE"] not in STATES \
                or body["PRE_STATE"] not in STATES:
            raise CORE.Refusal(EVIDENCE_INVALID + ":STATE")
        if body["SURFACE_DIGEST"] != CORE.digest(
                "GDM-GUI-V02-SURFACE", body["SURFACE_SUMMARY"]):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_DIGEST")
        # content-addressed ID binding: refuses arbitrary / duplicated IDs
        if body["EVIDENCE_ID"] != _content_evidence_id(body):
            raise CORE.Refusal(EVIDENCE_INVALID + ":ID_NOT_CONTENT_DERIVED")

    def verify_pair_bodies(self, before, after, action_id):
        """Complete pair binding: phases, equal bindings, monotonic owner
        sequence, non-reversed canonical timestamps, distinct IDs. Total
        for caller-supplied documents; carries no authority effect."""
        if not CORE.exact_nonempty_str(action_id, 128):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")
        self._check_evidence_body_shape(before)
        self._check_evidence_body_shape(after)
        if before["PHASE"] != BEFORE or after["PHASE"] != AFTER:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":PHASE_ORDER")
        if before["EVIDENCE_ID"] == after["EVIDENCE_ID"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":DUPLICATE_ID")
        for field in ("ACTION_ID", "TARGET_IDENTITY", "INTENT_FINGERPRINT",
                      "EXECUTION_CLASS", "GUI_MODE", "POLICY_DIGEST",
                      "PRODUCER_IDENTITY", "SCHEMA_VERSION"):
            if before[field] != after[field]:
                raise CORE.Refusal(
                    EVIDENCE_PAIR_INCOMPLETE + ":" + field)
        if before["ACTION_ID"] != action_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")
        if after["EVIDENCE_SEQ"] <= before["EVIDENCE_SEQ"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SEQUENCE")
        if CORE.timestamp_key(after["CREATED_AT"]) \
                < CORE.timestamp_key(before["CREATED_AT"]):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":TIME_REVERSAL")
        return {
            "BEFORE": before["EVIDENCE_ID"], "AFTER": after["EVIDENCE_ID"],
            "SURFACE_CHANGED":
                before["SURFACE_DIGEST"] != after["SURFACE_DIGEST"],
            "AUTHORITY_EFFECT": "NONE",
            "GUI_EVIDENCE": "NOT_GDM_AUTHORITY",
        }

    # -- diagnostics ---------------------------------------------------------

    def status(self):
        with self._lock:
            return CORE.deep_freeze({
                "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
                "EXECUTION_MODE": "SHADOW_ONLY",
                "LIVE_GUI_CAPABILITY": "NO",
                "LIVE_ACTION_ALLOWLIST": list(self._allowlist()),
                "PRODUCTION_AUTHORITY": "NO",
                "POLICY_DIGEST": self._policy_digest,
                "ADAPTER_REGISTRY_DIGEST": self._adapter_registry_digest,
                "OWNER_KEY_ID": self._key_id,
                "STORE_POISONED": self._poisoned,
                "JOURNAL_SEQ": self._journal_seq,
            })


# ---------------------------------------------------------------------------
# owner slot: the accessor pair is captured by the facade at import, so a
# later rebinding of this module's names does not redirect the facade.

def _make_owner_slot():
    slot = [None]
    lock = threading.Lock()

    def resolve_store_dir():
        configured = os.environ.get("GDM_GUI_V02_STORE")
        if configured and type(configured) is str and len(configured) < 512:
            return configured
        return tempfile.mkdtemp(prefix="gdm_gui_v02_store_")

    def get_owner():
        with lock:
            if slot[0] is None:
                slot[0] = _OwnerBoundary(resolve_store_dir())
            return slot[0]

    def restart_owner():
        """Simulate a process restart: a fresh boundary instance over the
        SAME durable store. In-memory handles, tokens and capabilities die
        (fail closed); durable spend and evidence identity survive."""
        with lock:
            store_dir = slot[0]._store_dir if slot[0] is not None \
                else resolve_store_dir()
            slot[0] = _OwnerBoundary(store_dir)
            return slot[0]

    return get_owner, restart_owner


_get_owner, _restart_owner = _make_owner_slot()


def owner_accessors():
    """Used exactly once, by gui_api_v02 at import, to capture the accessor
    pair into its own closures."""
    return _get_owner, _restart_owner
