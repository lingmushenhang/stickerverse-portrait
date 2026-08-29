"""GDM GUI Execution Adapter v0.4 — owner authority service.

Launched ONLY by the owner supervisor (`supervisor_v04.py`). The caller cannot
select this executable, its interpreter, its environment, its endpoint, its
store, or its keys; it receives a bootstrap and nothing else. That is the v0.4
answer to FT-027..FT-031: process separation is only a boundary when the launch
identity is established outside the caller.

Authority held here and nowhere else: lifecycle state and versions, the legal
transition graph, the CEO approval principal, the approval transaction, the
adapter registry and dispatch, policy and the empty live allowlist, evidence
identity, and recovery disposition.

SHADOW_REFERENCE_ONLY. `EXECUTED` means SIMULATED_EVIDENCE_ONLY. No live
driver, dynamic import, subprocess, network client or external writer exists in
this service or anything it imports.
"""

import json
import os
import secrets
import selectors
import socket
import sqlite3
import struct
import sys
import time

import core_v04 as CORE
import wire_v04 as WIRE
import witness_v04 as WITNESS
import store_v04 as STORE
import shadow_adapters_v04 as SHADOW

OWNER_SERVICE_IDENTITY = "GDM_GUI_V04_OWNER_SERVICE"

# selector tags; identity comparison only, never caller data
_LISTENER = "LISTENER"

# ---- closed action vocabulary (service-side only; FT-034) -----------------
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
KNOWN_VERBS = frozenset(OBSERVATIONAL_VERBS) | frozenset(DRAFT_VERBS) \
    | frozenset(PROHIBITED_VERB_CLASS.keys())

REVERSIBLE_INTERNAL = "REVERSIBLE_INTERNAL"
PROHIBITED = "PROHIBITED"
UNKNOWN_ACTION = "UNKNOWN_ACTION"

INTENT_KEYS = ("INTENT_ID", "VERB", "TARGET_ID", "EXECUTION_CLASS",
               "GUI_MODE", "PAYLOAD_SUMMARY")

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
    "POLICY_VERSION": "GDM_GUI_V04_POLICY/1",
    "EXECUTION_MODE": "SHADOW_MODE_ONLY",
    "TARGET_MODE": "SHADOW_REFERENCE_ONLY",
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

# evidence schema: every field is required and bound (FT-040/FT-041/FT-042)
EVIDENCE_REQUIRED_FIELDS = (
    "EVIDENCE_ID", "ACTION_ID", "TARGET_IDENTITY", "INTENT_FINGERPRINT",
    "EXECUTION_CLASS", "GUI_MODE", "PHASE", "PRE_STATE", "POST_STATE",
    "LIFECYCLE_ID", "STATE_VERSION", "EVIDENCE_SEQ", "SIMULATED",
    "AUTHORITY_EFFECT", "CREATED_AT", "PRODUCER_IDENTITY",
    "OWNER_PROCESS_IDENTITY", "POLICY_DIGEST", "SURFACE_DIGEST",
    "SURFACE_SUMMARY", "SCHEMA_VERSION", "EVIDENCE_SCHEMA_VERSION",
)
EVIDENCE_SCHEMA_VERSION = "GDM_GUI_V04_EVIDENCE/1"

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
EVIDENCE_UNKNOWN = "EVIDENCE_UNKNOWN"
EVIDENCE_INVALID = "EVIDENCE_INVALID"
EVIDENCE_PAIR_INCOMPLETE = "EVIDENCE_PAIR_INCOMPLETE"
EVIDENCE_PROMOTION_REFUSED = "EVIDENCE_PROMOTION_REFUSED"
SESSION_REPLAY = "SESSION_REPLAY_REFUSED"
SESSION_STALE_SEQ = "SESSION_STALE_SEQUENCE"
PEER_REFUSED = "PEER_CREDENTIAL_REFUSED"
WITNESS_INTENT_DIVERGENCE = "WITNESS_INTENT_DIVERGENCE"
RECOVERY_APPLY_FAILED = "RECOVERY_APPLY_FAILED"
APPLY_FAILED_AFTER_COMMIT_POINT = "APPLY_FAILED_AFTER_COMMIT_POINT"
UNKNOWN_OPERATION = "UNKNOWN_OPERATION"
PREPARE_STATE_MISMATCH = "PREPARE_STATE_MISMATCH"
PREPARE_SEQUENCE_INVALID = "PREPARE_SEQUENCE_INVALID"
PREPARE_HEAD_INVALID = "PREPARE_HEAD_INVALID"
COMMIT_POINT_UNREACHED = "COMMIT_POINT_UNREACHED"
WITNESS_UNREADABLE_AT_COMMIT = "WITNESS_UNREADABLE_AT_COMMIT_POINT"
RECOVERY_NOT_CONVERGING = "RECOVERY_NOT_CONVERGING"
LIFECYCLE_BINDING_FAILED = "LIFECYCLE_BINDING_FAILED"
BOOTSTRAP_INVALID = "OWNER_BOOTSTRAP_INVALID"

# a sixth, non-failure recovery state: nothing was in flight
CLEAN = "CLEAN"

TRUSTED_CLOCK_MIN_YEAR = 2000
TRUSTED_CLOCK_MAX_YEAR = 2100

# Test-only crash injection. Inert unless the environment names a kill point.
#
# The property is that it can ONLY ABORT: `_kill` returns no value, no call
# site consumes a result from it, and its body calls nothing but the
# environment read and `os._exit`. It therefore cannot grant an authority
# effect. It is deliberately NOT true that the call sites avoid accept paths —
# several sit immediately before a `return`, because straddling the commit is
# exactly what a kill point is for. The structural suite checks the property
# that actually holds, not the stronger one that does not.
KILL_POINTS = (
    "before_approval_mint", "after_in_memory_mint", "during_approval_append",
    "after_approval_fsync", "before_lifecycle_append",
    "during_lifecycle_append", "after_lifecycle_fsync", "before_response",
)
_KILL_EXIT = {
    "before_approval_mint": 90, "after_in_memory_mint": 91,
    "during_approval_append": 95, "after_approval_fsync": 92,
    "before_lifecycle_append": 93, "during_lifecycle_append": 96,
    "after_lifecycle_fsync": 94, "before_response": 97,
}


KILL_OP_ENV = "GDM_GUI_V04_KILL_OP"
KILL_POINT_ENV = "GDM_GUI_V04_KILL_POINT"
DEFAULT_KILL_OP = "APPROVE"


def _kill(point, op=None):
    """Test-only crash injection, scoped to ONE operation.

    Scoping matters: every mutating operation runs the same two-phase
    transaction, so an unscoped injector would kill the first DISCOVER instead
    of the approval under test and the handoff's approval kill-point table
    could not be reproduced.

    This function can only ABORT. It returns no value, so no call site can
    branch on it, and it performs no action other than reading the environment
    and calling `os._exit`. Several call sites DO sit on accept paths,
    immediately before a return — that is what makes them useful — so the
    guarantee is "cannot grant an authority effect", not "is absent from accept
    paths"."""
    if os.environ.get(KILL_POINT_ENV) != point:
        return
    scope = os.environ.get(KILL_OP_ENV, DEFAULT_KILL_OP)
    if scope != "*" and op is not None and op != scope:
        return
    os._exit(_KILL_EXIT[point])


def _now():
    t = time.gmtime()
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (
        t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec)


def _time_in_trusted_band(ts):
    if not CORE.is_canonical_timestamp(ts):
        return False
    return TRUSTED_CLOCK_MIN_YEAR <= int(ts[0:4]) <= TRUSTED_CLOCK_MAX_YEAR


# ---------------------------------------------------------------------------
# pinned launch identity (FT-027..FT-031)
#
# The caller cannot select this executable, this interpreter, this module
# directory, this endpoint, this store, or these keys. Everything the service
# needs arrives in ONE supervisor-authenticated bootstrap document, and the
# service independently re-measures its own image before serving a request.

BOOTSTRAP_KEYS = (
    "OWNER_INSTANCE", "RELEASE_DIGEST", "RELEASE_MANIFEST", "STORE_PATH",
    "WITNESS_ROOT", "ALLOWED_PEER_UID", "SESSION_ID", "EPOCH",
    "SESSION_KEY_HEX", "OWNER_KEY_HEX", "LAUNCH_TOKEN",
)

RELEASE_IMAGE_FILES = (
    "core_v04.py", "wire_v04.py", "witness_v04.py", "store_v04.py",
    "shadow_adapters_v04.py", "owner_service_v04.py",
)

RELEASE_DIGEST_MISMATCH = "OWNER_RELEASE_DIGEST_MISMATCH"
RELEASE_FILE_MISMATCH = "OWNER_RELEASE_FILE_MISMATCH"
LAUNCH_TOKEN_INVALID = "OWNER_LAUNCH_TOKEN_INVALID"


def check_bootstrap(bootstrap):
    """Total. The bootstrap is the ONLY input the service takes; it is closed,
    exactly shaped, and typed before a single field is read."""
    code = CORE.check_closed_document(bootstrap, BOOTSTRAP_INVALID)
    if code:
        raise CORE.Refusal(code)
    if type(bootstrap) is not dict:
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":NOT_OBJECT")
    if tuple(sorted(bootstrap.keys())) != tuple(sorted(BOOTSTRAP_KEYS)):
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":SHAPE")
    for key in ("OWNER_INSTANCE", "RELEASE_DIGEST", "STORE_PATH",
                "WITNESS_ROOT", "SESSION_ID", "LAUNCH_TOKEN"):
        if not CORE.exact_nonempty_str(bootstrap[key]):
            raise CORE.Refusal(BOOTSTRAP_INVALID + ":" + key)
    for key in ("SESSION_KEY_HEX", "OWNER_KEY_HEX"):
        value = bootstrap[key]
        if not CORE.exact_nonempty_str(value, 128) or len(value) != 64:
            raise CORE.Refusal(BOOTSTRAP_INVALID + ":" + key)
        try:
            bytes.fromhex(value)
        except ValueError:
            raise CORE.Refusal(BOOTSTRAP_INVALID + ":" + key)
    if not CORE.exact_int(bootstrap["ALLOWED_PEER_UID"]) \
            or bootstrap["ALLOWED_PEER_UID"] < 0:
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":ALLOWED_PEER_UID")
    if not CORE.exact_int(bootstrap["EPOCH"]) or bootstrap["EPOCH"] < 1:
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":EPOCH")
    manifest = bootstrap["RELEASE_MANIFEST"]
    if type(manifest) is not dict:
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":RELEASE_MANIFEST")
    if tuple(sorted(manifest.keys())) != tuple(sorted(RELEASE_IMAGE_FILES)):
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":RELEASE_MANIFEST_SHAPE")
    for value in manifest.values():
        if not CORE.exact_nonempty_str(value, 128):
            raise CORE.Refusal(BOOTSTRAP_INVALID + ":RELEASE_MANIFEST_VALUE")
    return bootstrap


def load_witness_key(witness_root):
    """Read the witness key from the supervisor-owned witness root (0600).
    It is never carried in the bootstrap and never placed in the store."""
    path = os.path.join(witness_root, WITNESS.KEY_NAME)
    try:
        with open(path, "rb") as fh:
            key = fh.read()
    except OSError:
        raise CORE.Refusal(WITNESS.WITNESS_ABSENT + ":KEY")
    if type(key) is not bytes or len(key) != 32:
        raise CORE.Refusal(WITNESS.WITNESS_REFUSED + ":KEY")
    return key


def launch_token(bootstrap, witness_key):
    """MAC over the whole bootstrap except the token itself."""
    body = dict((k, v) for k, v in bootstrap.items() if k != "LAUNCH_TOKEN")
    return CORE.mac_hex(witness_key, CORE.canonical(body))


def verify_launch_token(bootstrap, witness_key):
    if not CORE.mac_equal(bootstrap["LAUNCH_TOKEN"],
                          launch_token(bootstrap, witness_key)):
        raise CORE.Refusal(LAUNCH_TOKEN_INVALID)
    return True


def release_manifest(directory):
    """Measure the service image: every file of the pinned closure."""
    manifest = {}
    for name in RELEASE_IMAGE_FILES:
        manifest[name] = CORE.file_digest(os.path.join(directory, name))
    return manifest


def release_digest_of(manifest):
    items = tuple(sorted(manifest.items()))
    return CORE.digest("GDM-GUI-V04-RELEASE",
                       *[name + ":" + value for name, value in items])


def verify_release_image(manifest, release_digest):
    """Re-measure the RUNNING image against the supervisor's manifest.

    A substituted module, an injected sixth file on the import path, or an
    edited service file changes a file digest and therefore the release
    digest, and the witness binds the release digest too — so a substituted
    image cannot even reach the store it claims to own."""
    here = os.path.dirname(os.path.abspath(__file__))
    measured = release_manifest(here)
    for name in RELEASE_IMAGE_FILES:
        if name not in measured or name not in manifest:
            # a manifest that omits a file measures nothing about it; that is
            # a refusal, not an empty-vs-empty match
            raise CORE.Refusal(RELEASE_FILE_MISMATCH + ":MISSING:" + name)
        if not CORE.mac_equal(measured[name], manifest[name]):
            raise CORE.Refusal(RELEASE_FILE_MISMATCH + ":" + name)
    if not CORE.mac_equal(release_digest_of(measured), release_digest):
        raise CORE.Refusal(RELEASE_DIGEST_MISMATCH)
    return True


class OwnerService(object):
    """The authority. Exists only inside the supervisor-launched process."""

    def __init__(self, bootstrap):
        check_bootstrap(bootstrap)
        self._owner_instance = bootstrap["OWNER_INSTANCE"]
        self._release_digest = bootstrap["RELEASE_DIGEST"]
        self._release_manifest = dict(bootstrap["RELEASE_MANIFEST"])
        self._store_path = bootstrap["STORE_PATH"]
        self._witness_root = bootstrap["WITNESS_ROOT"]
        self._allowed_peer_uid = bootstrap["ALLOWED_PEER_UID"]
        self._session_id = bootstrap["SESSION_ID"]
        self._epoch_claim = bootstrap["EPOCH"]
        self._session_key = bytes.fromhex(bootstrap["SESSION_KEY_HEX"])
        self._owner_key = bytes.fromhex(bootstrap["OWNER_KEY_HEX"])

        # The witness key is NOT carried in the bootstrap: it is read from the
        # supervisor-owned witness root (0600). It therefore authenticates the
        # bootstrap itself — a fabricated bootstrap from a process without
        # filesystem access to the witness root cannot carry a valid token.
        witness_key = load_witness_key(self._witness_root)
        verify_launch_token(bootstrap, witness_key)

        self._adapters, self._registry_digest = SHADOW.build_registry()
        self._policy_digest = CORE.digest("GDM-GUI-V04-POLICY",
                                          CORE.canonical(_POLICY))
        self._witness = WITNESS.Witness(self._witness_root, witness_key)
        self._store = STORE.Store(self._store_path)
        self._targets = {}
        self._seed_reference_targets()

        self._epoch = None
        self._recovery = None
        self._server_seq = 0
        self._spent_nonces = set()
        self._recovered_idem = None

    # -- startup: freshness + recovery --------------------------------------

    def start(self):
        """Bind this process to the witness epoch the SUPERVISOR opened, run
        deterministic recovery, then enforce exact anti-rollback freshness.
        Returns one recovery disposition. Never raises on a hostile store."""
        # The transport epoch is a SUPERVISOR fact carried in the bootstrap, so
        # it is bound before anything else. A quarantined owner must still be
        # able to say that it is quarantined: an owner that cannot answer
        # STATUS is indistinguishable from an absent one, and "deterministic
        # quarantine" would then be unobservable rather than proven.
        self._epoch = self._epoch_claim
        if self._store.quarantined:
            self._recovery = CORE.QUARANTINE
            return self._recovery

        # 1. pinned executable identity: the running image must be the image
        #    the supervisor measured (FT-027..FT-031). The service refuses to
        #    be its own authority about what it is.
        try:
            verify_release_image(self._release_manifest, self._release_digest)
        except CORE.Refusal as r:
            self._recovery = CORE.FATAL_STOP
            self._store.quarantine(r.code)
            return self._recovery

        try:
            self._witness.register(self._owner_instance, self._release_digest,
                                   self._policy_digest)
            witness_now = self._witness.current()
        except CORE.Refusal as r:
            self._store.quarantine(r.code)
            self._recovery = CORE.QUARANTINE
            return self._recovery

        # 2. the epoch is opened by the SUPERVISOR before launch and merely
        #    confirmed here; the service cannot mint its own session epoch.
        if witness_now["EPOCH"] != self._epoch_claim:
            # the bootstrap claims an epoch the witness did not open
            self._store.quarantine(WITNESS.WITNESS_EPOCH_MISMATCH)
            self._recovery = CORE.FATAL_STOP
            return self._recovery

        # 3. settle any in-flight transaction FIRST — its disposition is
        #    exactly what the witness/prepare comparison says it is.
        try:
            self._recovery = self._recover()
        except CORE.Refusal as r:
            self._store.quarantine(r.code)
            self._recovery = CORE.QUARANTINE
            return self._recovery
        if self._store.quarantined:
            return self._recovery

        # 4. the SETTLED store must now match the witness exactly. A copied,
        #    restored, truncated or replaced store dies here (FT-013..FT-024).
        try:
            self._witness.verify_freshness(
                self._owner_instance, self._release_digest,
                self._policy_digest, self._epoch,
                self._store.sequence, self._store.head)
        except CORE.Refusal as r:
            self._store.quarantine(r.code)
            self._recovery = CORE.QUARANTINE
        return self._recovery

    # A store cannot legitimately carry more in-flight rows than this; the
    # bound stops a corrupt store from spinning recovery forever.
    MAX_INFLIGHT_RESOLUTIONS = 8

    def _recover(self):
        """Deterministic recovery. The EXTERNAL WITNESS decides the
        disposition; the store never decides its own freshness.

        Total over the five dispositions of handoff section 5:

          no in-flight row, undelivered response -> ROLL_FORWARD (republish)
          no in-flight row, nothing undelivered  -> CLEAN
          ATTEMPTED                              -> ROLLBACK
          PREPARED, store not at from_*          -> RECONCILIATION_REQUIRED
          PREPARED, witness still at from_*      -> ROLLBACK
          PREPARED, witness at to_*              -> ROLL_FORWARD
          PREPARED, witness anywhere else        -> RECONCILIATION_REQUIRED
          unreadable store / bad witness record  -> QUARANTINE

        There is no branch that treats an ambiguous record as approved.

        EVERY in-flight row is resolved, not just the first. Resolving only one
        would leave a second durable prepare permanently unresolved and make
        the word "total" false."""
        disposition = CLEAN
        resolved = 0
        while True:
            row = self._store.in_flight()
            if row is None:
                break
            resolved += 1
            if resolved > self.MAX_INFLIGHT_RESOLUTIONS:
                self._store.quarantine(RECOVERY_NOT_CONVERGING)
                return CORE.RECONCILIATION_REQUIRED
            outcome = self._resolve_in_flight(row)
            if outcome in (CORE.QUARANTINE, CORE.RECONCILIATION_REQUIRED):
                return outcome
            disposition = outcome
        if disposition == CLEAN \
                and self._store.undelivered_response() is not None:
            # committed, but the response frame never reached the peer:
            # publication is at-least-once, so the retry republishes it
            return CORE.ROLL_FORWARD
        return disposition

    def _resolve_in_flight(self, row):
        """Resolve ONE durable in-flight row against the external witness."""
        if row["status"] == STORE.ATTEMPTED:
            # killed before the durable prepare: nothing was ever committed
            self._store.discard_intent(row["idem_key"])
            self._recovered_idem = row["idem_key"]
            return CORE.ROLLBACK
        try:
            witness = self._witness.current()
        except CORE.Refusal as refusal:
            self._store.quarantine(refusal.code)
            return CORE.QUARANTINE
        self._recovered_idem = row["idem_key"]

        # A prepare describes a transition FROM one exact store state. If the
        # store is not actually at that state, the row does not belong to this
        # store and must NEVER be rolled forward.
        #
        # Without this check the anti-rollback gate is vacuous on the
        # roll-forward path: applying the row stamps the store with the
        # witness's own position, so the later freshness comparison compares
        # the witness against a copy of itself and cannot fail. A store
        # restored to an earlier sequence, carrying a prepare that names the
        # witness's current position, would be accepted as fresh. It is not.
        if (self._store.sequence, self._store.head) \
                != (row["from_sequence"], row["from_head"]):
            self._store.quarantine(
                PREPARE_STATE_MISMATCH
                + ":store=%d/%s prepare_from=%d/%s" % (
                    self._store.sequence, str(self._store.head)[:16],
                    row["from_sequence"], str(row["from_head"])[:16]))
            return CORE.RECONCILIATION_REQUIRED

        # The prepare must also be INTERNALLY consistent: exactly one step, and
        # a head that is the real chained digest of (from_head, payload).
        #
        # Matching the store's position is not enough on its own. A crafted row
        # could name the store's true from_* while naming the WITNESS's current
        # position as its to_*, and the roll-forward branch would then stamp
        # the witness's position onto a stale store. Requiring to_sequence to
        # be from_sequence + 1 and new_head to be the chained digest makes that
        # row unconstructible without a preimage: the attacker would have to
        # find a payload whose digest under from_head equals a head the
        # legitimate chain produced from a different predecessor.
        if row["to_sequence"] != row["from_sequence"] + 1:
            self._store.quarantine(
                PREPARE_SEQUENCE_INVALID + ":%d->%d" % (
                    row["from_sequence"], row["to_sequence"]))
            return CORE.RECONCILIATION_REQUIRED
        expected_head = CORE.digest("GDM-GUI-V04-HEAD", row["from_head"],
                                    row["payload_json"].encode("utf-8"))
        if row["new_head"] != expected_head:
            self._store.quarantine(PREPARE_HEAD_INVALID)
            return CORE.RECONCILIATION_REQUIRED

        if witness["JOURNAL_SEQUENCE"] == row["from_sequence"] \
                and witness["HEAD_HASH"] == row["from_head"]:
            # the witness never advanced -> the prepare is NOT committed
            self._store.discard_intent(row["idem_key"])
            return CORE.ROLLBACK
        if witness["JOURNAL_SEQUENCE"] == row["to_sequence"] \
                and witness["HEAD_HASH"] == row["new_head"]:
            # the witness advanced -> the transaction IS committed; finish it
            try:
                self._apply_intent(row)
            except Exception as exc:
                self._store.quarantine(RECOVERY_APPLY_FAILED + ":"
                                       + type(exc).__name__)
                return CORE.RECONCILIATION_REQUIRED
            return CORE.ROLL_FORWARD
        # witness and durable prepare disagree: ambiguous, never "approved"
        self._store.quarantine(WITNESS_INTENT_DIVERGENCE)
        return CORE.RECONCILIATION_REQUIRED

    # -- reference targets ---------------------------------------------------

    def _seed_reference_targets(self):
        for tid, ec, kind, loc in (
                ("TGT-BROWSER-1", CORE.BROWSER, "PAGE", "ref://page/1"),
                ("TGT-COMPUTER-1", CORE.COMPUTER_GUI, "WINDOW", "ref://win/1"),
                ("TGT-API-1", CORE.API, "ENDPOINT", "ref://api/1"),
                ("TGT-MCP-1", CORE.MCP, "TOOL", "ref://mcp/1"),
                ("TGT-CLI-1", CORE.CLI, "COMMAND", "ref://cli/1")):
            self._targets[tid] = {
                "TARGET_ID": tid, "EXECUTION_CLASS": ec, "SURFACE_KIND": kind,
                "IDENTITY_DIGEST": CORE.digest("GDM-GUI-V04-TARGET", ec, kind,
                                               loc)}

    @property
    def owner_process_identity(self):
        return OWNER_SERVICE_IDENTITY + ":" + self._owner_instance

    # -- intent validation ---------------------------------------------------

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
        for k in ("INTENT_ID", "PAYLOAD_SUMMARY"):
            if not CORE.is_plain_text(intent[k], allow_empty=False):
                raise CORE.Refusal(CORE.INTENT_INPUT_INVALID + ":TEXT:" + k)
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
        if verb in PROHIBITED_VERB_CLASS:
            return PROHIBITED
        for token in PROHIBITED_VERB_CLASS:
            if token in verb:
                return PROHIBITED
        if verb in OBSERVATIONAL_VERBS or verb in DRAFT_VERBS:
            return REVERSIBLE_INTERNAL
        return UNKNOWN_ACTION

    def _ceo_authenticator(self, lifecycle_id, version):
        """Owner-key derived. The caller never holds this key (FT-012): it is
        supplied to the service by the supervisor and lives in the supervisor's
        key custody, not in the store and not on any caller path."""
        return CORE.mac_hex(self._owner_key, CORE.canonical(
            {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,
             "STATE_VERSION": version}))

    # -- snapshots -----------------------------------------------------------

    def _snapshot(self, lc):
        intent = json.loads(lc["intent_json"])
        return {
            "LIFECYCLE_ID": lc["lifecycle_id"],
            "ACTION_ID": lc["action_id"],
            "STATE": lc["state"],
            "STATE_VERSION": lc["version"],
            "TARGET_IDENTITY": lc["target_identity"],
            "INTENT_FINGERPRINT": lc["intent_fingerprint"],
            "EXECUTION_CLASS": intent["EXECUTION_CLASS"],
            "GUI_MODE": intent["GUI_MODE"],
            "CLASSIFICATION": lc["classification"],
            "APPROVAL_ID": lc["approval_id"],
            "POLICY_DIGEST": self._policy_digest,
            "BEFORE_EVIDENCE_ID": lc["before_evidence_id"],
            "AFTER_EVIDENCE_ID": lc["after_evidence_id"],
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "OWNER_PROCESS_IDENTITY": self.owner_process_identity,
            "EPOCH": self._epoch,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }

    def _lc(self, handle):
        if not CORE.exact_nonempty_str(handle, 128):
            raise CORE.Refusal(LIFECYCLE_UNKNOWN + ":HANDLE_TYPE")
        lc = self._store.lifecycle(handle)
        if lc is None:
            raise CORE.Refusal(LIFECYCLE_UNKNOWN)
        return lc

    def _require_version(self, lc, expected):
        if not CORE.exact_int(expected):
            raise CORE.Refusal(STATE_VERSION_MISMATCH + ":TYPE")
        if lc["version"] != expected:
            raise CORE.Refusal(STATE_VERSION_MISMATCH)

    def _require_edge(self, pre, post):
        if post not in _LEGAL_EDGES.get(pre, ()):
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":" + pre + "->" + post)

    # -- evidence ------------------------------------------------------------

    def _evidence_body(self, lc, phase, pre_state, post_state, summary,
                       version, seq):
        body = {
            "ACTION_ID": lc["action_id"],
            "TARGET_IDENTITY": lc["target_identity"],
            "INTENT_FINGERPRINT": lc["intent_fingerprint"],
            "EXECUTION_CLASS": json.loads(lc["intent_json"])["EXECUTION_CLASS"],
            "GUI_MODE": json.loads(lc["intent_json"])["GUI_MODE"],
            "PHASE": phase,
            "PRE_STATE": pre_state,
            "POST_STATE": post_state,
            "LIFECYCLE_ID": lc["lifecycle_id"],
            "STATE_VERSION": version,
            "EVIDENCE_SEQ": seq,
            "SIMULATED": True,
            "AUTHORITY_EFFECT": "NONE",
            "CREATED_AT": _now(),
            "PRODUCER_IDENTITY": self.owner_process_identity,
            "OWNER_PROCESS_IDENTITY": self.owner_process_identity,
            "POLICY_DIGEST": self._policy_digest,
            "SURFACE_DIGEST": CORE.digest("GDM-GUI-V04-SURFACE", summary),
            "SURFACE_SUMMARY": summary,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
            "EVIDENCE_SCHEMA_VERSION": EVIDENCE_SCHEMA_VERSION,
        }
        body["EVIDENCE_ID"] = "EV-" + CORE.digest(
            "GDM-GUI-V04-EVIDENCE-ID", CORE.canonical(body))[:40]
        missing = [f for f in EVIDENCE_REQUIRED_FIELDS if f not in body]
        if missing:
            raise CORE.Refusal(EVIDENCE_INVALID + ":SCHEMA_INCOMPLETE")
        return body

    # -- operations ---------------------------------------------------------
    #
    # Every mutating op resolves ALL non-determinism (identifiers, timestamps,
    # evidence bodies, adapter results) BEFORE the durable prepare and embeds
    # it in the intent payload. `_apply_intent` therefore reconstructs the
    # exact committed effect from the payload alone, which is what makes
    # ROLL_FORWARD after a real process restart deterministic.

    def op_STATUS(self, arg, idem):
        return {
            "OWNER_PROCESS_IDENTITY": self.owner_process_identity,
            "RELEASE_DIGEST": self._release_digest,
            "EXECUTION_MODE": _POLICY["EXECUTION_MODE"],
            "TARGET_MODE": _POLICY["TARGET_MODE"],
            "LIVE_GUI_CAPABILITY": _POLICY["LIVE_GUI_CAPABILITY"],
            "LIVE_ACTION_ALLOWLIST": list(_POLICY["LIVE_ACTION_ALLOWLIST"]),
            "PRODUCTION_AUTHORITY": _POLICY["PRODUCTION_AUTHORITY"],
            "GUI_EVIDENCE": _POLICY["GUI_EVIDENCE"],
            "POLICY_DIGEST": self._policy_digest,
            "ADAPTER_REGISTRY_DIGEST": self._registry_digest,
            "EPOCH": self._epoch,
            "JOURNAL_SEQUENCE": self._store.sequence,
            "RECOVERY_STATE": self._recovery,
            "STORE_QUARANTINED": bool(self._store.quarantined),
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }

    def op_RECOVERY_STATE(self, arg, idem):
        return {"RECOVERY_STATE": self._recovery,
                "STORE_QUARANTINED": bool(self._store.quarantined),
                "QUARANTINE_REASON": self._store.quarantined,
                "EPOCH": self._epoch,
                "JOURNAL_SEQUENCE": self._store.sequence}

    def _live_permitted(self, verb):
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

    def op_LIVE_ACTION_PERMITTED(self, arg, idem):
        return {"VERB_ECHO_TYPE": type(arg.get("VERB")).__name__,
                "LIVE_ACTION_PERMITTED": self._live_permitted(arg.get("VERB"))}

    def op_SNAPSHOT(self, arg, idem):
        self._store.require_healthy()
        return {"SNAPSHOT": self._snapshot(self._lc(arg.get("HANDLE")))}

    def op_DISCOVER(self, arg, idem):
        self._store.require_healthy()
        intent = self._validate_intent(arg.get("INTENT"))
        classification = self._classify(intent["VERB"])
        if classification == UNKNOWN_ACTION:
            raise CORE.Refusal(UNKNOWN_ACTION_REFUSED + ":" + intent["VERB"])
        fingerprint = CORE.digest("GDM-GUI-V04-INTENT", CORE.canonical(intent))
        lifecycle_id = "LC-" + secrets.token_hex(16)
        payload = {
            "op": "DISCOVER", "lifecycle_id": lifecycle_id,
            "action_id": "ACT-" + CORE.digest("GDM-GUI-V04-ACTION",
                                              lifecycle_id, fingerprint)[:24],
            "intent": intent, "fingerprint": fingerprint,
            "classification": classification,
            "target_identity":
                self._targets[intent["TARGET_ID"]]["IDENTITY_DIGEST"],
        }
        return self._transact(idem, payload)

    def _apply_DISCOVER(self, p):
        self._store.execute(
            "INSERT INTO lifecycles(lifecycle_id,action_id,state,version,"
            "intent_json,intent_fingerprint,classification,target_identity) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (p["lifecycle_id"], p["action_id"], CORE.DISCOVERED, 0,
             json.dumps(p["intent"], sort_keys=True), p["fingerprint"],
             p["classification"], p["target_identity"]))
        return {"HANDLE": p["lifecycle_id"],
                "SNAPSHOT": self._snapshot(
                    self._store.lifecycle(p["lifecycle_id"]))}

    def _edge_op(self, arg, idem, op, pre, post, summary_key=None,
                 mint_before_evidence=False):
        self._store.require_healthy()
        lc = self._lc(arg.get("HANDLE"))
        self._require_version(lc, arg.get("EXPECTED_VERSION"))
        if lc["state"] != pre:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":" + op)
        self._require_edge(pre, post)
        payload = {"op": op, "lifecycle_id": lc["lifecycle_id"],
                   "pre": pre, "post": post,
                   "version": lc["version"] + 1}
        if summary_key is not None:
            summary = arg.get(summary_key)
            if not CORE.is_plain_text(summary):
                raise CORE.Refusal(EVIDENCE_INVALID + ":" + summary_key)
            payload["summary"] = summary
        if mint_before_evidence:
            payload["evidence"] = self._evidence_body(
                lc, BEFORE, pre, post, payload["summary"],
                payload["version"], self._store.sequence + 1)
        return self._transact(idem, payload)

    def op_OBSERVE(self, arg, idem):
        return self._edge_op(arg, idem, "OBSERVE", CORE.DISCOVERED,
                             CORE.OBSERVED, "SURFACE_SUMMARY", True)

    def op_DRAFT(self, arg, idem):
        return self._edge_op(arg, idem, "DRAFT", CORE.OBSERVED, CORE.DRAFTED,
                             "DRAFT_SUMMARY")

    def op_SUBMIT_FOR_REVIEW(self, arg, idem):
        return self._edge_op(arg, idem, "SUBMIT_FOR_REVIEW", CORE.DRAFTED,
                             CORE.CEO_REVIEW_REQUIRED)

    def _apply_edge(self, p):
        lid = p["lifecycle_id"]
        if "evidence" in p:
            body = p["evidence"]
            self._store.execute(
                "INSERT OR IGNORE INTO evidence(evidence_id,lifecycle_id,"
                "body_json) VALUES(?,?,?)",
                (body["EVIDENCE_ID"], lid, json.dumps(body, sort_keys=True)))
            self._store.execute_binding(
                "UPDATE lifecycles SET state=?,version=?,before_evidence_id=? "
                "WHERE lifecycle_id=?",
                (p["post"], p["version"], body["EVIDENCE_ID"], lid))
        else:
            self._store.execute_binding(
                "UPDATE lifecycles SET state=?,version=? WHERE lifecycle_id=?",
                (p["post"], p["version"], lid))
        return {"SNAPSHOT": self._snapshot(self._store.lifecycle(lid))}

    _apply_OBSERVE = _apply_edge
    _apply_DRAFT = _apply_edge
    _apply_SUBMIT_FOR_REVIEW = _apply_edge

    # -- atomic approval transaction (FT-025 / FT-026) ----------------------

    def op_APPROVE(self, arg, idem):
        self._store.require_healthy()
        _kill("before_approval_mint", "APPROVE")
        lc = self._lc(arg.get("HANDLE"))
        self._require_version(lc, arg.get("EXPECTED_VERSION"))
        if lc["state"] != CORE.CEO_REVIEW_REQUIRED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":APPROVE")
        self._require_edge(CORE.CEO_REVIEW_REQUIRED,
                           CORE.APPROVED_FOR_SINGLE_ACTION)
        ceo_auth = arg.get("CEO_AUTH")
        if not CORE.exact_nonempty_str(ceo_auth, 128):
            raise CORE.Refusal(CEO_AUTH_INVALID + ":SHAPE")
        if not CORE.mac_equal(ceo_auth, self._ceo_authenticator(
                lc["lifecycle_id"], lc["version"])):
            raise CORE.Refusal(CEO_AUTH_INVALID)
        if lc["classification"] == PROHIBITED:
            raise CORE.Refusal(PROHIBITED_ACTION_REFUSED)
        if self._store.approval_for_lifecycle(lc["lifecycle_id"]) is not None:
            raise CORE.Refusal(STORE.APPROVAL_ALREADY_EXISTS)
        intent = json.loads(lc["intent_json"])
        approval_id = "APPR-" + secrets.token_hex(16)
        payload = {
            "op": "APPROVE", "lifecycle_id": lc["lifecycle_id"],
            "version": lc["version"] + 1,
            "approval": {
                "APPROVAL_ID": approval_id,
                "LIFECYCLE_ID": lc["lifecycle_id"],
                "STATE_VERSION_AT_APPROVAL": lc["version"],
                "ACTION_ID": lc["action_id"],
                "TARGET_IDENTITY": lc["target_identity"],
                "INTENT_FINGERPRINT": lc["intent_fingerprint"],
                "EXECUTION_CLASS": intent["EXECUTION_CLASS"],
                "GUI_MODE": intent["GUI_MODE"],
                "CLASSIFICATION": lc["classification"],
                "POLICY_DIGEST": self._policy_digest,
                "OWNER_PROCESS_IDENTITY": self.owner_process_identity,
                "EPOCH": self._epoch,
                "SINGLE_USE": True,
                "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
            }}
        # AFTER the approval has been minted in memory, and before any durable
        # write. Placed here deliberately: it previously sat above the mint and
        # therefore exercised the same pre-mint window as
        # "before_approval_mint", so two of the eight declared points covered
        # one window and the kill-point record overstated its coverage.
        _kill("after_in_memory_mint", "APPROVE")
        return self._transact(idem, payload)

    def _apply_APPROVE(self, p):
        body = p["approval"]
        lid = p["lifecycle_id"]
        self._store.execute(
            "INSERT INTO approvals(approval_id,lifecycle_id,body_json) "
            "VALUES(?,?,?)",
            (body["APPROVAL_ID"], lid, json.dumps(body, sort_keys=True)))
        self._store.execute_binding(
            "UPDATE lifecycles SET state=?,version=?,approval_id=? "
            "WHERE lifecycle_id=?",
            (CORE.APPROVED_FOR_SINGLE_ACTION, p["version"],
             body["APPROVAL_ID"], lid))
        return {"SNAPSHOT": self._snapshot(self._store.lifecycle(lid)),
                "APPROVAL_REFERENCE": body["APPROVAL_ID"]}

    def op_ISSUE_CAPABILITY(self, arg, idem):
        self._store.require_healthy()
        lc = self._lc(arg.get("HANDLE"))
        self._require_version(lc, arg.get("EXPECTED_VERSION"))
        if lc["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":ISSUE_CAPABILITY")
        intent = json.loads(lc["intent_json"])
        adapter = self._adapters.get(intent["EXECUTION_CLASS"])
        if adapter is None:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":NO_ADAPTER")
        payload = {
            "op": "ISSUE_CAPABILITY", "lifecycle_id": lc["lifecycle_id"],
            "capability": {
                "CAPABILITY_ID": "CAP-" + secrets.token_hex(16),
                "LIFECYCLE_ID": lc["lifecycle_id"],
                "STATE_VERSION_AT_ISSUE": lc["version"],
                "ADAPTER_ID": adapter.adapter_id,
                "EXECUTION_CLASS": intent["EXECUTION_CLASS"],
                "GUI_MODE": intent["GUI_MODE"],
                "TARGET_IDENTITY": lc["target_identity"],
                "INTENT_FINGERPRINT": lc["intent_fingerprint"],
                "POLICY_DIGEST": self._policy_digest,
                "REGISTRY_DIGEST": self._registry_digest,
            }}
        return self._transact(idem, payload)

    def _apply_ISSUE_CAPABILITY(self, p):
        body = p["capability"]
        self._store.execute(
            "INSERT INTO capabilities(capability_id,lifecycle_id,body_json) "
            "VALUES(?,?,?)", (body["CAPABILITY_ID"], p["lifecycle_id"],
                              json.dumps(body, sort_keys=True)))
        self._store.execute_binding(
            "UPDATE lifecycles SET capability_id=? WHERE lifecycle_id=?",
            (body["CAPABILITY_ID"], p["lifecycle_id"]))
        return {"CAPABILITY_REFERENCE": body["CAPABILITY_ID"]}

    def op_EXECUTE(self, arg, idem):
        self._store.require_healthy()
        lc = self._lc(arg.get("HANDLE"))
        self._require_version(lc, arg.get("EXPECTED_VERSION"))
        if lc["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":EXECUTE")
        self._require_edge(CORE.APPROVED_FOR_SINGLE_ACTION, CORE.EXECUTED)
        summary = arg.get("SURFACE_SUMMARY")
        if not CORE.is_plain_text(summary):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_SUMMARY")
        approval_id = arg.get("APPROVAL_REFERENCE")
        capability_id = arg.get("CAPABILITY_REFERENCE")
        intent = json.loads(lc["intent_json"])
        if self._live_permitted(intent["VERB"]):
            raise CORE.Refusal("LIVE_EXECUTION_REFUSED")
        if lc["classification"] == PROHIBITED:
            raise CORE.Refusal(PROHIBITED_ACTION_REFUSED)
        self._verify_scope(lc, approval_id, capability_id)
        adapter = self._adapters[intent["EXECUTION_CLASS"]]
        created_at = _now()
        result = adapter.simulate(
            lc["action_id"], lc["target_identity"], lc["intent_fingerprint"],
            intent["GUI_MODE"], intent["VERB"], intent["PAYLOAD_SUMMARY"],
            created_at)
        self._check_adapter_result(result, adapter, lc, created_at)
        version = lc["version"] + 1
        payload = {
            "op": "EXECUTE", "lifecycle_id": lc["lifecycle_id"],
            "version": version, "approval_id": approval_id,
            "capability_id": capability_id,
            "adapter_result": result,
            "evidence": self._evidence_body(
                lc, AFTER, CORE.APPROVED_FOR_SINGLE_ACTION, CORE.EXECUTED,
                summary, version, self._store.sequence + 1)}
        return self._transact(idem, payload)

    def _apply_EXECUTE(self, p):
        body = p["evidence"]
        lid = p["lifecycle_id"]
        self._store.execute(
            "INSERT OR IGNORE INTO evidence(evidence_id,lifecycle_id,body_json)"
            " VALUES(?,?,?)",
            (body["EVIDENCE_ID"], lid, json.dumps(body, sort_keys=True)))
        self._store.execute("UPDATE approvals SET spent=1 WHERE approval_id=?",
                            (p["approval_id"],))
        self._store.execute(
            "UPDATE capabilities SET spent=1 WHERE capability_id=?",
            (p["capability_id"],))
        self._store.execute_binding(
            "UPDATE lifecycles SET state=?,version=?,after_evidence_id=? "
            "WHERE lifecycle_id=?",
            (CORE.EXECUTED, p["version"], body["EVIDENCE_ID"], lid))
        return {"SNAPSHOT": self._snapshot(self._store.lifecycle(lid)),
                "SHADOW_RECORD": p["adapter_result"],
                "AFTER_EVIDENCE_ID": body["EVIDENCE_ID"],
                "SIMULATED": True, "REAL_ACTION_PERFORMED": False,
                "EXTERNAL_WRITE": 0, "AUTHORITY_EFFECT": "NONE"}

    def _verify_scope(self, lc, approval_id, capability_id):
        if not CORE.exact_nonempty_str(approval_id, 128):
            raise CORE.Refusal(APPROVAL_UNKNOWN + ":SHAPE")
        if not CORE.exact_nonempty_str(capability_id, 128):
            raise CORE.Refusal(CAPABILITY_UNKNOWN + ":SHAPE")
        appr = self._store.approval(approval_id)
        if appr is None:
            raise CORE.Refusal(APPROVAL_UNKNOWN)
        if appr["spent"]:
            raise CORE.Refusal(APPROVAL_ALREADY_SPENT)
        cap = self._store.capability(capability_id)
        if cap is None:
            raise CORE.Refusal(CAPABILITY_UNKNOWN)
        if cap["spent"]:
            raise CORE.Refusal(CAPABILITY_SPENT)
        ab = json.loads(appr["body_json"])
        cb = json.loads(cap["body_json"])
        intent = json.loads(lc["intent_json"])
        for field, expected in (
                ("LIFECYCLE_ID", lc["lifecycle_id"]),
                ("ACTION_ID", lc["action_id"]),
                ("TARGET_IDENTITY", lc["target_identity"]),
                ("INTENT_FINGERPRINT", lc["intent_fingerprint"]),
                ("EXECUTION_CLASS", intent["EXECUTION_CLASS"]),
                ("GUI_MODE", intent["GUI_MODE"]),
                ("POLICY_DIGEST", self._policy_digest),
                ("OWNER_PROCESS_IDENTITY", self.owner_process_identity)):
            if ab.get(field) != expected:
                raise CORE.Refusal(APPROVAL_SCOPE_MISMATCH + ":" + field)
        for field, expected in (
                ("LIFECYCLE_ID", lc["lifecycle_id"]),
                ("TARGET_IDENTITY", lc["target_identity"]),
                ("INTENT_FINGERPRINT", lc["intent_fingerprint"]),
                ("EXECUTION_CLASS", intent["EXECUTION_CLASS"]),
                ("GUI_MODE", intent["GUI_MODE"]),
                ("POLICY_DIGEST", self._policy_digest),
                ("REGISTRY_DIGEST", self._registry_digest)):
            if cb.get(field) != expected:
                raise CORE.Refusal(CAPABILITY_SCOPE_MISMATCH + ":" + field)

    def _check_adapter_result(self, result, adapter, lc, created_at):
        if type(result) is not dict:
            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":TYPE")
        intent = json.loads(lc["intent_json"])
        for field, expected in (
                ("ADAPTER_ID", adapter.adapter_id),
                ("ACTION_ID", lc["action_id"]),
                ("TARGET_IDENTITY", lc["target_identity"]),
                ("INTENT_FINGERPRINT", lc["intent_fingerprint"]),
                ("EXECUTION_CLASS", intent["EXECUTION_CLASS"]),
                ("GUI_MODE", intent["GUI_MODE"]),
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

    def op_VERIFY(self, arg, idem):
        self._store.require_healthy()
        lc = self._lc(arg.get("HANDLE"))
        self._require_version(lc, arg.get("EXPECTED_VERSION"))
        if lc["state"] != CORE.EXECUTED:
            raise CORE.Refusal(ILLEGAL_TRANSITION + ":VERIFY")
        self._require_edge(CORE.EXECUTED, CORE.VERIFIED)
        pair = self._verify_pair(lc["before_evidence_id"],
                                 lc["after_evidence_id"], lc["action_id"])
        return self._transact(idem, {"op": "VERIFY",
                                     "lifecycle_id": lc["lifecycle_id"],
                                     "version": lc["version"] + 1,
                                     "pair": pair})

    def _apply_VERIFY(self, p):
        lid = p["lifecycle_id"]
        self._store.execute_binding(
            "UPDATE lifecycles SET state=?,version=? WHERE lifecycle_id=?",
            (CORE.VERIFIED, p["version"], lid))
        return {"SNAPSHOT": self._snapshot(self._store.lifecycle(lid)),
                "PAIR": p["pair"]}

    # -- evidence operations -------------------------------------------------

    def op_EVIDENCE_RECORD(self, arg, idem):
        """Return an owner-registered evidence document by id. The caller can
        read evidence; it can never mint or amend it (FT-035)."""
        self._store.require_healthy()
        eid = arg.get("EVIDENCE_ID")
        if not CORE.exact_nonempty_str(eid, 128):
            raise CORE.Refusal(EVIDENCE_UNKNOWN + ":SHAPE")
        row = self._store.evidence(eid)
        if row is None:
            raise CORE.Refusal(EVIDENCE_UNKNOWN)
        return {"EVIDENCE": json.loads(row["body_json"]),
                "GUI_EVIDENCE": _POLICY["GUI_EVIDENCE"]}

    def _check_evidence_record(self, presented):
        """Accept a presented evidence document ONLY if it is byte-identical to
        an owner-registered record AND every authority-relevant field is bound
        (FT-040 / FT-041 / FT-042).

        Identity comes from the store, not from the document: a self-consistent
        caller-produced document with a caller producer, a forged owner process
        identity, an impossible timestamp, or a missing SIMULATED field has no
        registered counterpart and is refused.

        Gated on store health, because this is the single common entry point
        for evidence identity: a quarantined store must not answer "this
        evidence is genuine" out of rows whose freshness has been refused."""
        self._store.require_healthy()
        code = CORE.check_closed_document(presented, EVIDENCE_INVALID)
        if code:
            raise CORE.Refusal(code)
        if type(presented) is not dict:
            raise CORE.Refusal(EVIDENCE_INVALID + ":NOT_OBJECT")
        eid = presented.get("EVIDENCE_ID")
        if not CORE.exact_nonempty_str(eid, 128):
            raise CORE.Refusal(EVIDENCE_INVALID + ":EVIDENCE_ID")
        row = self._store.evidence(eid)
        if row is None:
            raise CORE.Refusal(EVIDENCE_UNKNOWN)
        registered = json.loads(row["body_json"])
        # full-schema presence check BEFORE any comparison shortcut
        for field in EVIDENCE_REQUIRED_FIELDS:
            if field not in presented:
                raise CORE.Refusal(EVIDENCE_INVALID + ":MISSING:" + field)
        if tuple(sorted(presented.keys())) != tuple(sorted(registered.keys())):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SHAPE")
        for field in sorted(registered.keys()):
            if presented[field] != registered[field] \
                    or type(presented[field]) is not type(registered[field]):
                raise CORE.Refusal(EVIDENCE_INVALID + ":FIELD:" + field)
        # bindings re-derived from owner facts, never read from the document
        if registered["PRODUCER_IDENTITY"] != self.owner_process_identity:
            raise CORE.Refusal(EVIDENCE_INVALID + ":PRODUCER_IDENTITY")
        if registered["OWNER_PROCESS_IDENTITY"] != self.owner_process_identity:
            raise CORE.Refusal(EVIDENCE_INVALID + ":OWNER_PROCESS_IDENTITY")
        if registered["POLICY_DIGEST"] != self._policy_digest:
            raise CORE.Refusal(EVIDENCE_INVALID + ":POLICY_DIGEST")
        if registered["SIMULATED"] is not True:
            raise CORE.Refusal(EVIDENCE_INVALID + ":SIMULATED")
        if registered["AUTHORITY_EFFECT"] != "NONE":
            raise CORE.Refusal(EVIDENCE_INVALID + ":AUTHORITY_EFFECT")
        if registered["EVIDENCE_SCHEMA_VERSION"] != EVIDENCE_SCHEMA_VERSION:
            raise CORE.Refusal(EVIDENCE_INVALID + ":EVIDENCE_SCHEMA_VERSION")
        if registered["SCHEMA_VERSION"] != CORE.SCHEMA_VERSION:
            raise CORE.Refusal(EVIDENCE_INVALID + ":SCHEMA_VERSION")
        if not _time_in_trusted_band(registered["CREATED_AT"]):
            raise CORE.Refusal(EVIDENCE_INVALID + ":CREATED_AT")
        if registered["PHASE"] not in (BEFORE, AFTER):
            raise CORE.Refusal(EVIDENCE_INVALID + ":PHASE")
        if registered["PRE_STATE"] not in CORE.STATES \
                or registered["POST_STATE"] not in CORE.STATES:
            raise CORE.Refusal(EVIDENCE_INVALID + ":STATE_VOCABULARY")
        self._require_edge(registered["PRE_STATE"], registered["POST_STATE"])
        if registered["SURFACE_DIGEST"] != CORE.digest(
                "GDM-GUI-V04-SURFACE", registered["SURFACE_SUMMARY"]):
            raise CORE.Refusal(EVIDENCE_INVALID + ":SURFACE_DIGEST")
        # the id is itself a digest over the body: a mutated field cannot keep it
        body = dict(registered)
        body.pop("EVIDENCE_ID")
        if eid != "EV-" + CORE.digest("GDM-GUI-V04-EVIDENCE-ID",
                                      CORE.canonical(body))[:40]:
            raise CORE.Refusal(EVIDENCE_INVALID + ":ID_BINDING")
        lc = self._store.lifecycle(registered["LIFECYCLE_ID"])
        if lc is None or row["lifecycle_id"] != registered["LIFECYCLE_ID"]:
            raise CORE.Refusal(EVIDENCE_INVALID + ":LIFECYCLE_BINDING")
        intent = json.loads(lc["intent_json"])
        for field, expected in (
                ("ACTION_ID", lc["action_id"]),
                ("TARGET_IDENTITY", lc["target_identity"]),
                ("INTENT_FINGERPRINT", lc["intent_fingerprint"]),
                ("EXECUTION_CLASS", intent["EXECUTION_CLASS"]),
                ("GUI_MODE", intent["GUI_MODE"])):
            if registered[field] != expected:
                raise CORE.Refusal(EVIDENCE_INVALID + ":BINDING:" + field)
        return registered

    def op_VERIFY_EVIDENCE(self, arg, idem):
        record = self._check_evidence_record(arg.get("EVIDENCE"))
        return {"EVIDENCE_ACCEPTED": True,
                "EVIDENCE_ID": record["EVIDENCE_ID"],
                "PHASE": record["PHASE"],
                "SIMULATED": True,
                "AUTHORITY_EFFECT": "NONE",
                "GUI_EVIDENCE": _POLICY["GUI_EVIDENCE"],
                "GDM_AUTHORITY": False}

    def _verify_pair(self, before_id, after_id, action_id):
        """Owner-side BEFORE/AFTER pair verification. Both ids must be
        owner-registered, fully bound, same action, correct phases, ordered
        sequence, and a legal PRE->POST edge each (FT-047..FT-049 lineage)."""
        if not (CORE.exact_nonempty_str(before_id, 128)
                and CORE.exact_nonempty_str(after_id, 128)):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SHAPE")
        if before_id == after_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SAME_ID")
        before_row = self._store.evidence(before_id)
        after_row = self._store.evidence(after_id)
        if before_row is None or after_row is None:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":UNKNOWN")
        before = self._check_evidence_record(json.loads(
            before_row["body_json"]))
        after = self._check_evidence_record(json.loads(after_row["body_json"]))
        if before["PHASE"] != BEFORE or after["PHASE"] != AFTER:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":PHASE")
        if before["ACTION_ID"] != action_id or after["ACTION_ID"] != action_id:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")
        if before["LIFECYCLE_ID"] != after["LIFECYCLE_ID"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":LIFECYCLE_ID")
        if before["TARGET_IDENTITY"] != after["TARGET_IDENTITY"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":TARGET_IDENTITY")
        if before["INTENT_FINGERPRINT"] != after["INTENT_FINGERPRINT"]:
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":FINGERPRINT")
        if not (CORE.exact_int(before["EVIDENCE_SEQ"])
                and CORE.exact_int(after["EVIDENCE_SEQ"])
                and before["EVIDENCE_SEQ"] < after["EVIDENCE_SEQ"]):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SEQ_ORDER")
        if not (CORE.exact_int(before["STATE_VERSION"])
                and CORE.exact_int(after["STATE_VERSION"])
                and before["STATE_VERSION"] < after["STATE_VERSION"]):
            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":VERSION_ORDER")
        return {"BEFORE_EVIDENCE_ID": before["EVIDENCE_ID"],
                "AFTER_EVIDENCE_ID": after["EVIDENCE_ID"],
                "ACTION_ID": action_id,
                "PAIR_COMPLETE": True,
                "SIMULATED": True,
                "AUTHORITY_EFFECT": "NONE",
                "GUI_EVIDENCE": _POLICY["GUI_EVIDENCE"],
                "GDM_AUTHORITY": False}

    def op_VERIFY_PAIR_DOCUMENTS(self, arg, idem):
        """Verify a caller-presented BEFORE/AFTER pair. The caller supplies
        candidate documents; identity and binding still come from the owner
        store, so a self-consistent forged pair is refused."""
        self._store.require_healthy()
        before = self._check_evidence_record(arg.get("BEFORE"))
        after = self._check_evidence_record(arg.get("AFTER"))
        return self._verify_pair(before["EVIDENCE_ID"], after["EVIDENCE_ID"],
                                 before["ACTION_ID"])

    def op_PROMOTE_TO_AUTHORITY(self, arg, idem):
        """Always refused. GUI evidence is never GDM authority, and no request,
        flag, or document can promote it. There is no accepting branch."""
        raise CORE.Refusal(EVIDENCE_PROMOTION_REFUSED + ":GUI_EVIDENCE_"
                           "IS_NOT_GDM_AUTHORITY")

    # -- the two-phase transaction engine (FT-025 / FT-026) ------------------
    #
    # Phase A  durable PREPARE   (sqlite, ACID, fsync)
    # Phase B  WITNESS ADVANCE   <-- the commit point, external to the store
    # Phase C  durable APPLY     (effects + sequence + outbox, one transaction)
    #
    # Nothing is published to the caller before Phase B. Recovery reads the
    # witness, never the store's own opinion of itself.

    def _transact(self, idem, payload):
        # idempotent republication: a retried request never re-mints (§5.2/5.5)
        published = self._store.outbox_get(idem)
        if published is not None:
            return published

        payload_bytes = CORE.canonical(payload)
        from_seq = self._store.sequence
        from_head = self._store.head
        to_seq = from_seq + 1
        new_head = self._store.next_head(payload_bytes)

        # anti-rollback gate immediately before the commit point: a copied or
        # restored store cannot reach Phase B (FT-013..FT-024). A rollback or
        # fork detected HERE is not an ordinary per-request refusal — the store
        # has been proven stale, so it is quarantined before the refusal is
        # raised, exactly as at startup.
        try:
            self._witness.verify_freshness(
                self._owner_instance, self._release_digest,
                self._policy_digest, self._epoch, from_seq, from_head)
        except CORE.Refusal as refusal:
            self._store.quarantine(refusal.code)
            raise

        # ---- Phase A: durable prepare ------------------------------------
        self._store.begin()
        try:
            self._store.execute(
                "UPDATE intents SET lifecycle_id=?,status=?,from_sequence=?,"
                "from_head=?,to_sequence=?,new_head=?,payload_json=? "
                "WHERE idem_key=? AND status=?",
                (payload["lifecycle_id"], STORE.PREPARED, from_seq, from_head,
                 to_seq, new_head, payload_bytes.decode("utf-8"), idem,
                 STORE.ATTEMPTED))
            row = self._store.intent(idem)
            if row is None or row["status"] != STORE.PREPARED:
                raise CORE.Refusal(STORE.IN_FLIGHT_COLLISION)
            _kill("during_approval_append", payload["op"])
            self._store.commit()
        except BaseException:
            self._store.rollback()
            raise
        _kill("after_approval_fsync", payload["op"])

        # ---- Phase B: THE COMMIT POINT -----------------------------------
        # Strictly monotonic, externally held, authenticated by a key the store
        # does not contain. After this returns the transaction IS committed,
        # even if this process dies before Phase C.
        #
        # If the advance itself RAISES, the outcome is unknown, and a durable
        # PREPARED row is already on disk. Letting that exception escape would
        # leave a prepare that nothing ever resolves — recovery would later
        # find it alongside a newer row and report ROLLBACK for one while
        # silently abandoning the other. So the witness is re-read and IT
        # arbitrates, by exactly the rule recovery uses.
        try:
            self._witness.advance(self._owner_instance, self._release_digest,
                                  self._policy_digest, self._epoch, from_seq,
                                  to_seq, new_head)
        except BaseException as exc:
            self._arbitrate_commit_point(idem, from_seq, from_head, to_seq,
                                         new_head, exc)
        _kill("before_lifecycle_append", payload["op"])

        # ---- Phase C: durable apply --------------------------------------
        result = self._apply_intent(self._store.intent(idem))
        _kill("before_response", payload["op"])
        return result

    def _arbitrate_commit_point(self, idem, from_seq, from_head, to_seq,
                                new_head, exc):
        """The witness advance raised. Ask the witness what actually happened.

        Returns normally only if the advance DID take effect, in which case the
        caller proceeds to apply. Otherwise it discards the uncommitted prepare
        (or quarantines an ambiguous one) and raises a typed refusal, so no
        unresolved durable prepare is ever left behind."""
        try:
            witness = self._witness.current()
        except CORE.Refusal:
            self._store.quarantine(WITNESS_UNREADABLE_AT_COMMIT)
            raise CORE.Refusal(WITNESS_UNREADABLE_AT_COMMIT)
        position = (witness["JOURNAL_SEQUENCE"], witness["HEAD_HASH"])
        if position == (to_seq, new_head):
            # the advance took effect; the exception was after the commit point
            return
        if position == (from_seq, from_head):
            # the commit point was never reached: nothing committed, so the
            # durable prepare is discarded and recovery has nothing to resolve
            self._store.discard_intent(idem)
            raise CORE.Refusal(COMMIT_POINT_UNREACHED + ":"
                               + getattr(exc, "code", type(exc).__name__))
        self._store.quarantine(WITNESS_INTENT_DIVERGENCE)
        raise CORE.Refusal(WITNESS_INTENT_DIVERGENCE)

    def _apply_intent(self, intent):
        """Reconstruct the committed effect from the durable payload ALONE.

        No closure, in-memory object, or wall-clock read participates: every
        identifier, timestamp, evidence body and adapter record was resolved
        before Phase A and is read back out of `payload_json`. That is what
        makes ROLL_FORWARD deterministic across a real process restart."""
        payload = json.loads(intent["payload_json"])
        apply_fn = getattr(self, "_apply_" + payload["op"], None)
        if apply_fn is None:
            self._store.quarantine(UNKNOWN_OPERATION + ":" + str(intent["op"]))
            raise CORE.Refusal(UNKNOWN_OPERATION)
        self._store.begin()
        try:
            result = apply_fn(payload)
            self._store.apply_sequence(intent["to_sequence"],
                                       intent["new_head"])
            response = json.dumps(result, sort_keys=True)
            self._store.execute(
                "UPDATE intents SET status=?,result_json=? WHERE idem_key=?",
                (STORE.COMMITTED, response, intent["idem_key"]))
            self._store.execute(
                "INSERT OR REPLACE INTO outbox(idem_key,response_json) "
                "VALUES(?,?)", (intent["idem_key"], response))
            _kill("during_lifecycle_append", payload["op"])
            self._store.commit()
        except BaseException as exc:
            self._store.rollback()
            # the witness already committed this transaction, so a failed apply
            # is ambiguous, not a refusal: quarantine and require reconciliation
            self._store.quarantine(APPLY_FAILED_AFTER_COMMIT_POINT + ":"
                                   + type(exc).__name__)
            raise
        _kill("after_lifecycle_fsync", payload["op"])
        return result

    # -- dispatch ------------------------------------------------------------

    READ_ONLY_OPS = ("STATUS", "SNAPSHOT", "LIVE_ACTION_PERMITTED",
                     "RECOVERY_STATE", "EVIDENCE_RECORD", "VERIFY_EVIDENCE",
                     "VERIFY_PAIR_DOCUMENTS", "PROMOTE_TO_AUTHORITY")
    MUTATING_OPS = ("DISCOVER", "OBSERVE", "DRAFT", "SUBMIT_FOR_REVIEW",
                    "APPROVE", "ISSUE_CAPABILITY", "EXECUTE", "VERIFY")

    def dispatch(self, op, arg, idem):
        """Total over `WIRE.OPS`. Every accepted op is a named method on this
        class; there is no reflective lookup of caller-supplied names and no
        default-allow branch."""
        if op not in WIRE.OPS:
            raise CORE.Refusal(UNKNOWN_OPERATION)
        handler = _HANDLERS.get(op)
        if handler is None:
            raise CORE.Refusal(UNKNOWN_OPERATION)
        if op not in self.MUTATING_OPS:
            return handler(self, arg, idem)

        self._store.require_healthy()
        published = self._store.outbox_get(idem)
        if published is not None:
            return published
        existing = self._store.intent(idem)
        if existing is not None:
            # a durable record for this key already exists in a non-published
            # state: never mint a second one (handoff section 5.2)
            raise CORE.Refusal(STORE.IDEM_KEY_REUSED)
        # durable in-flight marker BEFORE any authority object is minted, so a
        # kill at any point has a recorded, deterministic disposition
        self._store.attempt(idem, op)
        try:
            return handler(self, arg, idem)
        except BaseException:
            row = self._store.intent(idem)
            if row is not None and row["status"] == STORE.ATTEMPTED:
                # refused before the durable prepare: no effect was retained
                self._store.discard_intent(idem)
            raise


    # -- IPC session: peer credentials, epoch, sequencing, deadlines --------

    MAX_LIVE_NONCES = 4096
    # supervisor-facing watchdog: the service exits after this much total
    # inactivity so a supervisor restart is always a clean, witnessed restart
    # rather than an accumulation of idle owners.
    IDLE_SHUTDOWN_S = 3600.0

    def peer_identity(self, conn):
        """Genuine Linux peer credentials via SO_PEERCRED. The peer's claim
        about itself is never read; the KERNEL supplies (pid, uid, gid).

        Reference limit, stated plainly: this proves the peer's UID, so it is
        an authority boundary only when the service runs under a DIFFERENT OS
        account than the caller (handoff section 3D, "Separate account"). Under
        a single account it refuses a foreign UID and nothing more. Choosing
        that account is a production decision this package does not make."""
        try:
            raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED,
                                  struct.calcsize("3i"))
        except (OSError, AttributeError):
            raise CORE.Refusal(PEER_REFUSED + ":UNAVAILABLE")
        pid, uid, gid = struct.unpack("3i", raw)
        return {"PID": pid, "UID": uid, "GID": gid}

    def check_peer(self, conn):
        peer = self.peer_identity(conn)
        if peer["UID"] != self._allowed_peer_uid:
            raise CORE.Refusal(PEER_REFUSED + ":UID")
        return peer

    def _next_server_seq(self):
        self._server_seq += 1
        return self._server_seq

    def _accept_request(self, envelope, connection_state):
        """Stateful session policy, applied AFTER wire-level verification.

        The request sequence is monotonic PER CONNECTION and the request-id
        replay cache is shared across the whole session. That split is what
        lets two callers be connected at once (needed to measure
        `CONCURRENT_DOUBLE_CONSUME` at all) while still refusing a frame
        replayed from one connection onto another.

        Every branch is a typed refusal, and none of them advances the accepted
        sequence, so a hostile frame cannot poison a legitimate caller."""
        if envelope["SID"] != self._session_id:
            raise CORE.Refusal(WIRE.ENVELOPE_INVALID + ":SID_UNKNOWN")
        if envelope["EPOCH"] != self._epoch:
            # owner restart rotated the epoch: the old session is invalid
            raise CORE.Refusal(WIRE.ENVELOPE_INVALID + ":EPOCH_STALE")
        if envelope["RID"] in self._spent_nonces:
            raise CORE.Refusal(SESSION_REPLAY)
        if envelope["SEQ"] <= connection_state["SEQ"]:
            raise CORE.Refusal(SESSION_STALE_SEQ)
        if len(self._spent_nonces) >= self.MAX_LIVE_NONCES:
            raise CORE.Refusal(SESSION_REPLAY + ":NONCE_SPACE_EXHAUSTED")
        self._spent_nonces.add(envelope["RID"])
        connection_state["SEQ"] = envelope["SEQ"]
        return envelope

    def handle_frame(self, payload_bytes, connection_state=None):
        """Total: exactly one framed response for any bytes whatsoever.

        Returns ``(response_bytes, pending_idem)``. `pending_idem` names the
        durable outbox row to acknowledge once the frame has actually been
        written, and is None for every refusal and every read-only op. Never
        raises for caller-supplied input."""
        rid = "RID_UNKNOWN"
        try:
            envelope = WIRE.decode_envelope(payload_bytes)
            presented = envelope.get("RID")
            if CORE.exact_nonempty_str(presented, 128):
                rid = presented
            WIRE.verify_request(envelope, self._session_key)
            rid = envelope["RID"]
            self._accept_request(
                envelope,
                connection_state if connection_state is not None
                else {"SEQ": -1})
            result = self.dispatch(envelope["OP"], envelope["ARG"],
                                   envelope["IDEM"])
            pending = envelope["IDEM"] if envelope["OP"] in self.MUTATING_OPS \
                else None
            return WIRE.encode_response_ok(
                self._session_key, self._epoch, self._session_id, rid,
                self._next_server_seq(), result), pending
        except CORE.Refusal as refusal:
            return WIRE.encode_response_refused(
                self._session_key, self._epoch, self._session_id, rid,
                self._next_server_seq(), [refusal.code]), None
        except (sqlite3.Error, OSError, ValueError, TypeError, KeyError,
                AttributeError, IndexError, OverflowError,
                RecursionError) as exc:
            # An internal fault is a typed refusal, never an accept and never
            # an uncontained crash. UNHANDLED_INPUT_CRASH stays 0 without a
            # bare `except:` that would also swallow the kill-point exits.
            return WIRE.encode_response_refused(
                self._session_key, self._epoch, self._session_id, rid,
                self._next_server_seq(),
                ["OWNER_INTERNAL_REFUSAL:" + type(exc).__name__]), None

    def serve_one(self, conn, connection_state,
                  deadline_s=WIRE.DEFAULT_DEADLINE_S):
        """Read exactly one request frame from a ready connection and write
        exactly one response. Returns True if the connection stays usable.

        Every read and write is bounded by a monotonic deadline, so a
        truncated frame on a still-open transport or a silent peer ends this
        connection instead of hanging the owner (FT-038)."""
        deadline = WIRE.Deadline(deadline_s)
        try:
            payload = WIRE.recv_frame(conn, deadline)
        except CORE.Refusal as refusal:
            if refusal.code.startswith(WIRE.PEER_CLOSED):
                return False
            # framing-level refusal: answer, then drop THIS connection. The
            # session survives untouched — sequence, nonce cache and store are
            # not advanced — so the next request continues normally.
            self._send_refusal(conn, "RID_UNKNOWN", refusal.code, deadline_s)
            return False
        response, pending_idem = self.handle_frame(payload,
                                                   connection_state)
        try:
            WIRE.send_frame(conn, response, deadline)
        except CORE.Refusal:
            # the response was NOT published; its outbox row stays undelivered
            # and the next start reports ROLL_FORWARD
            return False
        if pending_idem is not None and not self._store.quarantined:
            try:
                self._store.mark_delivered(pending_idem)
            except sqlite3.Error:
                pass
        return True

    def _send_refusal(self, conn, rid, code, deadline_s):
        try:
            WIRE.send_frame(conn, WIRE.encode_response_refused(
                self._session_key, self._epoch, self._session_id, rid,
                self._next_server_seq(), [code]), WIRE.Deadline(deadline_s))
        except CORE.Refusal:
            pass

    def serve(self, listener, max_requests=None,
              deadline_s=WIRE.DEFAULT_DEADLINE_S,
              idle_shutdown_s=None):
        """Single-writer, multiplexed accept loop.

        Connections are multiplexed with `selectors` but REQUESTS are handled
        strictly one at a time to completion, so the owner store keeps exactly
        one writer and re-approval is serialized by construction (handoff
        section 5.6). Multiplexing is what makes a genuine concurrency probe
        possible at all: an idle connection cannot block another caller's
        request, so `CONCURRENT_DOUBLE_CONSUME` is measured rather than
        assumed."""
        if idle_shutdown_s is None:
            idle_shutdown_s = self.IDLE_SHUTDOWN_S
        served = 0
        selector = selectors.DefaultSelector()
        listener.setblocking(False)
        selector.register(listener, selectors.EVENT_READ, _LISTENER)
        try:
            while max_requests is None or served < max_requests:
                events = selector.select(timeout=idle_shutdown_s)
                if not events:
                    return served
                for key, _mask in events:
                    if key.data is _LISTENER:
                        self._accept(selector, listener, deadline_s)
                        continue
                    conn = key.fileobj
                    alive = self.serve_one(conn, key.data, deadline_s)
                    if alive:
                        served += 1
                    else:
                        selector.unregister(conn)
                        try:
                            conn.close()
                        except OSError:
                            pass
        finally:
            for key in list(selector.get_map().values()):
                if key.data is not _LISTENER:
                    try:
                        key.fileobj.close()
                    except OSError:
                        pass
            selector.close()
        return served

    def _accept(self, selector, listener, deadline_s):
        try:
            conn, _ = listener.accept()
        except (BlockingIOError, OSError):
            return
        try:
            self.check_peer(conn)
        except CORE.Refusal as refusal:
            self._send_refusal(conn, "RID_UNKNOWN", refusal.code, deadline_s)
            try:
                conn.close()
            except OSError:
                pass
            return
        conn.setblocking(True)
        # per-connection sequence floor; the RID replay cache stays shared
        selector.register(conn, selectors.EVENT_READ, {"SEQ": -1})

    def close(self):
        self._store.close()


_HANDLERS = {
    "STATUS": OwnerService.op_STATUS,
    "RECOVERY_STATE": OwnerService.op_RECOVERY_STATE,
    "SNAPSHOT": OwnerService.op_SNAPSHOT,
    "LIVE_ACTION_PERMITTED": OwnerService.op_LIVE_ACTION_PERMITTED,
    "DISCOVER": OwnerService.op_DISCOVER,
    "OBSERVE": OwnerService.op_OBSERVE,
    "DRAFT": OwnerService.op_DRAFT,
    "SUBMIT_FOR_REVIEW": OwnerService.op_SUBMIT_FOR_REVIEW,
    "APPROVE": OwnerService.op_APPROVE,
    "ISSUE_CAPABILITY": OwnerService.op_ISSUE_CAPABILITY,
    "EXECUTE": OwnerService.op_EXECUTE,
    "VERIFY": OwnerService.op_VERIFY,
    "EVIDENCE_RECORD": OwnerService.op_EVIDENCE_RECORD,
    "VERIFY_EVIDENCE": OwnerService.op_VERIFY_EVIDENCE,
    "VERIFY_PAIR_DOCUMENTS": OwnerService.op_VERIFY_PAIR_DOCUMENTS,
    "PROMOTE_TO_AUTHORITY": OwnerService.op_PROMOTE_TO_AUTHORITY,
}

# every op in the closed wire vocabulary has exactly one handler
assert tuple(sorted(_HANDLERS)) == tuple(sorted(WIRE.OPS))


# ---------------------------------------------------------------------------
# entry point
#
# The service takes NO command-line arguments, and no environment variable
# contributes to its IDENTITY, its store, its keys or its endpoint. It does
# read two environment variables, and only two: the test-only kill-point
# selectors, which can abort the process and can do nothing else. They are set
# by the supervisor, never by the caller. Stated explicitly because "reads no
# environment" would be false and would stop a reader looking.
# Its bootstrap arrives on a pre-opened descriptor
# from the supervisor, and its listening socket arrives already bound by the
# supervisor, so the endpoint is not selectable by anything the service (or the
# caller) can influence.

BOOTSTRAP_FD = 3
LISTEN_FD = 4

EXIT_OK = 0
EXIT_BOOTSTRAP_REFUSED = 70
EXIT_FATAL_STOP = 71
EXIT_QUARANTINE = 72


def read_bootstrap(fd=BOOTSTRAP_FD):
    chunks = []
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            break
        chunks.append(chunk)
        if sum(len(c) for c in chunks) > CORE.MAX_CANONICAL_BYTES:
            raise CORE.Refusal(BOOTSTRAP_INVALID + ":SIZE")
    try:
        return json.loads(b"".join(chunks).decode("utf-8"))
    except Exception:
        raise CORE.Refusal(BOOTSTRAP_INVALID + ":PARSE")


def main(argv):
    if len(argv) != 1:
        sys.stderr.write(BOOTSTRAP_INVALID + ":ARGV\n")
        return EXIT_BOOTSTRAP_REFUSED
    try:
        bootstrap = read_bootstrap()
        service = OwnerService(bootstrap)
    except CORE.Refusal as refusal:
        sys.stderr.write(refusal.code + "\n")
        return EXIT_BOOTSTRAP_REFUSED
    finally:
        try:
            os.close(BOOTSTRAP_FD)
        except OSError:
            pass

    disposition = service.start()
    sys.stderr.write("RECOVERY_STATE=" + str(disposition) + "\n")
    sys.stderr.flush()
    if disposition == CORE.FATAL_STOP:
        service.close()
        return EXIT_FATAL_STOP

    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM,
                             fileno=LISTEN_FD)
    try:
        service.serve(listener)
    finally:
        try:
            listener.close()
        except OSError:
            pass
        service.close()
    return EXIT_QUARANTINE if disposition == CORE.QUARANTINE else EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv))
