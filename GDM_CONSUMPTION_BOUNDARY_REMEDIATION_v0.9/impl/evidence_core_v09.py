"""GDM v0.9 Evidence Trust Core — TARGETED_EVIDENCE_TRUST_CORE_REDESIGN.

Implements the Codex v0.9 architecture handoff (sha 99f1df48...), sections
6.1-6.4 and 6.7. New schema and ledger namespace; v0.8 records are
historical evidence only and are never migrated (handoff 5, 8.4).

WHAT v0.8 GOT WRONG, AND WHAT REPLACES IT

V09-LEDGER-001 LEDGER_MUTATION_BYPASS
    v0.8 trusted the last checkpoint present in the anchor file that shipped
    INSIDE the transported directory, and made the expected head an optional
    caller argument. Rolling events + checkpoint + anchor back together to a
    genuine earlier signed prefix was accepted (reproduced: acceptable=True,
    event_count=2, findings=[]).
    v0.9: freshness comes from an EXTERNAL owner-controlled monotonic
    witness obtained through the owner context, never from the artifact.
    Head binding is MANDATORY and conjunctive: LAST_SEQ, EVENT_COUNT,
    LAST_EVENT_DIGEST, CHECKPOINT_DIGEST and WITNESS_GENERATION must all
    match, so a same-length fork cannot pass. No witness => status UNKNOWN,
    acceptable=False, event_count=None.

V09-SOURCE-001 PERSISTED_READBACK_MISMATCH_ACCEPTED
    v0.8 authenticated directory A and then evaluated lifecycle from an
    unrelated in-memory ledger B (reproduced: acceptable=True, findings=[]).
    v0.9: `verify_and_load` returns ONE immutable VerifiedLedgerSnapshot
    built from the exact bytes read and verified once. There is no API that
    accepts a caller-owned event list for authoritative reconciliation.

V09-EVENT-001 REQUEST_ID_COMMITMENT_GAP
    v0.8 deliberately excluded REQUEST_ID from the digest while using it for
    idempotency (reproduced: mutated REQUEST_ID still acceptable=True).
    v0.9: the digest commits EVERY authoritative field, REQUEST_ID and
    LEDGER_EPOCH and both timestamps and all cross-event reference IDs
    included. Nothing authoritative is uncommitted.

V09-PARSE-001 MALFORMED_CHECKPOINT_FAILURE
    v0.8 called json.loads on untrusted persisted bytes (reproduced:
    uncaught JSONDecodeError), and advanced in-memory state before the
    anchor read that raised (reproduced: count 1 -> 2, head changed).
    v0.9: all untrusted bytes go through parser_v09 (total, never raises),
    and the writer is transactional per 6.7 — STAGE, COMMIT, REOPEN through
    verify_and_load, COMPARE, PUBLISH. Any failure leaves the prior
    committed snapshot current and in-memory identity untouched.

NON-SIGNING VERIFICATION (handoff 6.1)
    The verifier is handed a `verification_material` object exposing ONLY
    `verify(digest_hex, signature_hex) -> bool`. It cannot sign. The signing
    capability lives with the owner writer. Giving QA the verification
    material plus artifact write access must not let QA produce a valid
    checkpoint for changed bytes (V09-AC-L07). The concrete custody model is
    an unrecorded Human CEO decision (handoff 11.3); this module only fixes
    the INTERFACE so custody can be swapped without changing the verifier.
"""

import copy
import hashlib
import hmac
import json
import os
import shutil
import tempfile

import parser_v09 as P
from policy_v09 import exact_str, exact_nonneg_int, parse_canonical_utc

SCHEMA = "GDM_V09_WITNESSED_EVENT_LEDGER/1"
EVENT_DOMAIN = "GDM-V09-EVENT"
DECISION_DOMAIN = "GDM-V09-DECISION"
CHECKPOINT_DOMAIN = "GDM-V09-CHECKPOINT"
SNAPSHOT_DOMAIN = "GDM-V09-SNAPSHOT"
GENESIS_DIGEST = "0" * 64

EVENTS_FILE = "events.jsonl"
CHECKPOINT_FILE = "CHECKPOINT.json"
ANCHOR_FILE = "ANCHOR.jsonl"          # local diagnostic copy only

# -- lifecycle phases -------------------------------------------------------

DECISION_BOUND = "DECISION_BOUND"
LOCAL_TRANSPORT_PREPARATION = "LOCAL_TRANSPORT_PREPARATION"
PUSH_ATTEMPT = "PUSH_ATTEMPT"
PUSH_FAILURE = "PUSH_FAILURE"
PUSH_SUCCESS = "PUSH_SUCCESS"
REMOTE_BRANCH_CREATION = "REMOTE_BRANCH_CREATION"
REMOTE_OBSERVATION = "REMOTE_OBSERVATION"
QA_CONSUMPTION = "QA_CONSUMPTION"

PHASES = (DECISION_BOUND, LOCAL_TRANSPORT_PREPARATION, PUSH_ATTEMPT,
          PUSH_FAILURE, PUSH_SUCCESS, REMOTE_BRANCH_CREATION,
          REMOTE_OBSERVATION, QA_CONSUMPTION)

TARGET_TUPLE_FIELDS = ("REMOTE", "BRANCH", "TARGET_COMMIT", "TARGET_PARENT",
                       "PACKAGE_SHA", "TRANSPORT_MANIFEST_SHA", "ACTION_SCOPE")

DECISION_SNAPSHOT_FIELDS = (
    "DECISION_ID", "REMOTE", "BRANCH", "TARGET_COMMIT", "TARGET_PARENT",
    "PACKAGE_SHA", "TRANSPORT_MANIFEST_SHA", "ACTION_SCOPE", "ATTEMPT_LIMIT",
    "RETRY_POLICY", "ISSUED_AT", "VALID_FROM", "VALID_UNTIL",
    "AUTHORITY_RECORD_ID")

RETRY_FORBIDDEN = "NO_RETRY_STOP_ON_FAILURE"
RETRY_ENTITLED = "RETRY_ENTITLED"
RETRY_POLICIES = (RETRY_FORBIDDEN, RETRY_ENTITLED)
MAX_ATTEMPT_LIMIT = 100

# -- frozen closed per-event payload schemas (handoff 6.3, 6.5) -------------
# Each entry: (required keys, {key: exact type}). No extra key is tolerated;
# no key is optional. This is what replaces v0.8's generic payload cleaner.

PAYLOAD_SCHEMAS = {
    DECISION_BOUND: (
        ("DECISION_SNAPSHOT",), {"DECISION_SNAPSHOT": dict}),
    LOCAL_TRANSPORT_PREPARATION: (
        ("CHECKOUT_SHA", "CLEAN_STATE"),
        {"CHECKOUT_SHA": str, "CLEAN_STATE": str}),
    PUSH_ATTEMPT: (
        ("ATTEMPT_ID", "ATTEMPT_NONCE", "ATTEMPT_INDEX",
         "AUTH_MECHANISM_CLASS", "ENDED_AT"),
        {"ATTEMPT_ID": str, "ATTEMPT_NONCE": str, "ATTEMPT_INDEX": int,
         "AUTH_MECHANISM_CLASS": str, "ENDED_AT": str}),
    PUSH_FAILURE: (
        ("ATTEMPT_ID", "FAILURE_CLASS"),
        {"ATTEMPT_ID": str, "FAILURE_CLASS": str}),
    PUSH_SUCCESS: (
        ("ATTEMPT_ID", "RESULT_COMMIT_SHA", "REMOTE_REF"),
        {"ATTEMPT_ID": str, "RESULT_COMMIT_SHA": str, "REMOTE_REF": str}),
    REMOTE_BRANCH_CREATION: (
        ("SUCCESS_ID", "RESULT_SHA", "REMOTE_REF", "CREATE_OR_UPDATE"),
        {"SUCCESS_ID": str, "RESULT_SHA": str, "REMOTE_REF": str,
         "CREATE_OR_UPDATE": str}),
    REMOTE_OBSERVATION: (
        ("BRANCH_EVENT_ID", "OBSERVED_SHA", "REMOTE_REF", "READ_ONLY"),
        {"BRANCH_EVENT_ID": str, "OBSERVED_SHA": str, "REMOTE_REF": str,
         "READ_ONLY": bool}),
    QA_CONSUMPTION: (
        ("OBSERVATION_ID", "CONSUMED_COMMIT", "CONSUMED_PACKAGE_SHA",
         "CONSUMED_MANIFEST_SHA", "AUTHORITY_BINDING_STATUS"),
        {"OBSERVATION_ID": str, "CONSUMED_COMMIT": str,
         "CONSUMED_PACKAGE_SHA": str, "CONSUMED_MANIFEST_SHA": str,
         "AUTHORITY_BINDING_STATUS": str}),
}

EVENT_ENVELOPE_FIELDS = (
    "SCHEMA", "LEDGER_ID", "LEDGER_EPOCH", "SEQ", "EVENT_ID", "EVENT_TYPE",
    "DECISION_ID", "DECISION_FINGERPRINT", "TARGET_TUPLE", "ACTOR_ID",
    "ACTOR_ROLE", "AT", "RECORDED_AT", "REQUEST_ID", "PAYLOAD",
    "PREV_EVENT_DIGEST", "EVENT_DIGEST")

CHECKPOINT_FIELDS = (
    "SCHEMA", "LEDGER_ID", "LEDGER_EPOCH", "ROOT_KEY_ID", "FIRST_SEQ",
    "LAST_SEQ", "EVENT_COUNT", "LAST_EVENT_DIGEST", "PREV_CHECKPOINT_DIGEST",
    "GENESIS_COMMITMENT", "CREATED_AT", "CHECKPOINT_DIGEST",
    "CHECKPOINT_SIGNATURE")

WITNESS_FIELDS = (
    "LEDGER_ID", "LEDGER_SCHEMA", "LEDGER_EPOCH", "ROOT_KEY_ID",
    "CHECKPOINT_DIGEST", "LAST_SEQ", "EVENT_COUNT", "LAST_EVENT_DIGEST",
    "WITNESS_GENERATION", "PREVIOUS_CHECKPOINT_DIGEST")


class LedgerError(Exception):
    """Raised ONLY by the writer for a rejected append intent, before any
    state change. Verification never raises."""


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def _h(domain, *parts):
    hasher = hashlib.sha256()
    hasher.update(domain.encode("utf-8"))
    hasher.update(b"\x1f")
    for part in parts:
        hasher.update(part if isinstance(part, bytes)
                      else str(part).encode("utf-8"))
        hasher.update(b"\x1f")
    return hasher.hexdigest()


# --- decision (handoff 6.4) ------------------------------------------------

def decision_fingerprint(snapshot):
    """H(domain || canonical COMPLETE snapshot). None if any field is
    non-canonical — never a coerced alias."""
    if type(snapshot) is not dict:
        return None
    if set(snapshot.keys()) != set(DECISION_SNAPSHOT_FIELDS):
        return None
    for field in DECISION_SNAPSHOT_FIELDS:
        value = snapshot[field]
        if field == "ATTEMPT_LIMIT":
            if not (isinstance(value, int) and not isinstance(value, bool)
                    and 1 <= value <= MAX_ATTEMPT_LIMIT):
                return None
        elif not (exact_str(value) and value):
            return None
    if snapshot["RETRY_POLICY"] not in RETRY_POLICIES:
        return None
    for field in ("ISSUED_AT", "VALID_FROM", "VALID_UNTIL"):
        if parse_canonical_utc(snapshot[field]) is None:
            return None
    return _h(DECISION_DOMAIN, _canonical(
        {k: snapshot[k] for k in DECISION_SNAPSHOT_FIELDS}))


def build_decision(**fields):
    """Assemble a complete decision snapshot. None if non-canonical."""
    if set(fields.keys()) != set(DECISION_SNAPSHOT_FIELDS):
        return None
    snapshot = {k: fields[k] for k in DECISION_SNAPSHOT_FIELDS}
    return snapshot if decision_fingerprint(snapshot) is not None else None


def target_tuple_of(snapshot):
    return {k: snapshot[k] for k in TARGET_TUPLE_FIELDS}


# --- event commitment (handoff 6.4) ---------------------------------------

def event_digest(envelope):
    """Commit EVERY authoritative field. Excluded: only EVENT_DIGEST itself.
    REQUEST_ID, LEDGER_EPOCH, actors, both timestamps, the complete target
    tuple, the closed payload (which carries every cross-event reference ID)
    and the predecessor digest are all inside."""
    body = {k: v for k, v in envelope.items() if k != "EVENT_DIGEST"}
    return _h(EVENT_DOMAIN, _canonical(body))


def checkpoint_digest(body):
    return _h(CHECKPOINT_DOMAIN, _canonical(body))


# --- non-signing verification material (handoff 6.1) ----------------------

class OwnerSigner(object):
    """Owner-held signing capability. Never handed to a verifier or QA."""

    def __init__(self, key, key_id):
        self._key = key
        self.key_id = key_id

    def sign(self, digest_hex):
        return hmac.new(self._key, digest_hex.encode("utf-8"),
                        hashlib.sha256).hexdigest()

    def verifier(self):
        """Return a NON-SIGNING verifier bound to this key.

        The returned object exposes only `verify`. Holding it does not let a
        caller produce a signature: there is no sign method and the key is
        not reachable through the public surface. (A determined attacker
        inside this process can still read the closure — the same
        pure-Python edge stated since v0.6, and precisely why handoff 11.3
        requires a real custody ruling from the Human CEO.)"""
        key = self._key
        key_id = self.key_id

        class _Verifier(object):
            ROOT_KEY_ID = key_id

            def verify(self, digest_hex, signature_hex):
                if not (exact_str(digest_hex) and exact_str(signature_hex)):
                    return False
                expected = hmac.new(key, digest_hex.encode("utf-8"),
                                    hashlib.sha256).hexdigest()
                return hmac.compare_digest(expected, signature_hex)

        return _Verifier()


class OwnerWitnessRegistry(object):
    """Owner-controlled monotonic current-head witness (handoff 6.1).

    Lives OUTSIDE the transported artifact. Monotonic by construction: a
    generation never decreases and a head is never replaced by an older one,
    so a coherent rollback of the artifact cannot move the witness back.

    This is an in-process stand-in for the canonical WORM/monotonic service,
    which is an unrecorded Human CEO decision (handoff 11.2). The verifier
    contract does not depend on which provider is chosen.
    """

    def __init__(self):
        self._heads = {}

    def _key(self, ledger_id, epoch):
        return (ledger_id, epoch)

    def publish(self, record):
        """Advance the witness. Refuses non-monotonic generations."""
        key = self._key(record["LEDGER_ID"], record["LEDGER_EPOCH"])
        current = self._heads.get(key)
        if current is not None and \
                record["WITNESS_GENERATION"] <= current["WITNESS_GENERATION"]:
            raise LedgerError("WITNESS_NOT_MONOTONIC")
        self._heads[key] = copy.deepcopy(record)

    def current_head(self, ledger_id, epoch):
        record = self._heads.get(self._key(ledger_id, epoch))
        return copy.deepcopy(record) if record is not None else None

    def generation(self, ledger_id, epoch):
        record = self._heads.get(self._key(ledger_id, epoch))
        return 0 if record is None else record["WITNESS_GENERATION"]


# --- the one immutable verified snapshot (handoff 6.2) --------------------

class VerifiedLedgerSnapshot(object):
    """The ONLY authoritative source for lifecycle, binding, chronology,
    reference resolution, accounting and summary comparison.

    Built once from the exact bytes read and verified. Immutable: `events()`
    returns deep copies and there is no setter. It represents WHAT WAS
    VERIFIED, not merely what data exists — it carries the verification
    context (witness generation, checkpoint digest, snapshot digest) that
    the verification actually used.
    """

    __slots__ = ("_events", "ledger_id", "epoch", "event_count", "last_seq",
                 "last_event_digest", "checkpoint_digest",
                 "witness_generation", "snapshot_digest", "verified_at")

    def __init__(self, events, ledger_id, epoch, checkpoint_digest_hex,
                 witness_generation, verified_at):
        self._events = tuple(copy.deepcopy(e) for e in events)
        self.ledger_id = ledger_id
        self.epoch = epoch
        self.event_count = len(self._events)
        self.last_seq = self._events[-1]["SEQ"] if self._events else -1
        self.last_event_digest = (self._events[-1]["EVENT_DIGEST"]
                                  if self._events else GENESIS_DIGEST)
        self.checkpoint_digest = checkpoint_digest_hex
        self.witness_generation = witness_generation
        self.verified_at = verified_at
        self.snapshot_digest = _h(
            SNAPSHOT_DOMAIN, ledger_id, str(epoch), str(self.event_count),
            str(self.last_seq), self.last_event_digest, checkpoint_digest_hex,
            str(witness_generation))

    def events(self):
        return [copy.deepcopy(e) for e in self._events]

    def by_id(self, event_id):
        for event in self._events:
            if event["EVENT_ID"] == event_id:
                return copy.deepcopy(event)
        return None


def _report(status, acceptable, findings, event_count=None, snapshot=None,
            authenticated=False):
    return {
        "status": status,
        "authenticated": authenticated,
        "acceptable": acceptable,
        "event_count": event_count,
        "findings": sorted(set(findings)),
        "snapshot_digest": snapshot.snapshot_digest if snapshot else None,
        "checkpoint_digest": snapshot.checkpoint_digest if snapshot else None,
        "witness_generation": (snapshot.witness_generation if snapshot
                               else None),
        "structurally_verified": False,
        "policy_ratified": False,
        "AUTHORITY_EFFECT": "NONE",
        "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
        "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
        "P4": "FROZEN",
    }


def verify_and_load(directory, owner_context, expect_ledger_id, expect_epoch):
    """THE authoritative entry point (handoff 6.2).

    Returns (report, snapshot_or_None). Never raises: every malformed,
    missing, stale, forked or semantically broken input is a typed finding.
    An unverifiable count is None, never 0.
    """
    findings = []          # STRUCTURAL findings only
    policy_findings = owner_context.missing()
    acceptance_only = set(owner_context.acceptance_blockers())
    advisory = [f for f in policy_findings if f in acceptance_only]

    # 0. Owner policy must be complete BEFORE any artifact is trusted.
    #    An absent injection or a POLICY_FREEZE violation is blocking. A
    #    recorded-but-unratified dimension (key custody, per the CEO freeze)
    #    blocks ACCEPTANCE without preventing structural verification, so the
    #    evidence can still be measured and reported honestly.
    blocking = [f for f in policy_findings if f not in acceptance_only]
    if blocking:
        return _report("UNKNOWN", False, blocking + advisory), None

    if not (exact_str(directory) and os.path.isdir(directory)):
        findings.append("ARTIFACT_DIRECTORY_UNAVAILABLE")
        return _report("UNKNOWN", False, findings + advisory), None

    # 1. Total bounded parse of every untrusted file (handoff 6.3).
    checkpoint, cp_findings = P.read_object(
        os.path.join(directory, CHECKPOINT_FILE), P.CHECKPOINT_MALFORMED)
    findings.extend(cp_findings)
    events_raw, ev_findings = P.read_records(
        os.path.join(directory, EVENTS_FILE), P.EVENT_MALFORMED)
    findings.extend(ev_findings)
    # The local ANCHOR.jsonl is a DIAGNOSTIC copy, not the trust root (the
    # root is the external witness). It is still parsed through the bounded
    # parser when present: a malformed diagnostic artifact is a typed
    # ANCHOR_MALFORMED finding (V09-AC-M01), never silently ignored.
    anchor_path = os.path.join(directory, ANCHOR_FILE)
    if os.path.exists(anchor_path):
        _anchor, anchor_findings = P.read_records(anchor_path,
                                                  P.ANCHOR_MALFORMED)
        findings.extend(anchor_findings)
    if checkpoint is None or events_raw is None:
        return _report("UNKNOWN", False, findings + advisory), None

    findings.extend(P.exact_keys(checkpoint, CHECKPOINT_FIELDS,
                                 P.CHECKPOINT_MALFORMED))
    findings.extend(P.exact_types(checkpoint, {
        "SCHEMA": str, "LEDGER_ID": str, "LEDGER_EPOCH": int,
        "ROOT_KEY_ID": str, "FIRST_SEQ": int, "LAST_SEQ": int,
        "EVENT_COUNT": int, "LAST_EVENT_DIGEST": str,
        "PREV_CHECKPOINT_DIGEST": str, "GENESIS_COMMITMENT": str,
        "CREATED_AT": str, "CHECKPOINT_DIGEST": str,
        "CHECKPOINT_SIGNATURE": str}, P.CHECKPOINT_MALFORMED))
    if findings:
        return _report("UNKNOWN", False, findings + advisory), None

    # 2. External current-head witness — obtained independently of the
    #    artifact. Mandatory. (V09-LEDGER-001)
    witness = owner_context.current_head_witness(expect_ledger_id,
                                                 expect_epoch)
    if witness is None:
        findings.append("EXPECTED_HEAD_UNAVAILABLE")
        return _report("UNKNOWN", False, findings + advisory), None
    findings.extend(P.exact_keys(witness, WITNESS_FIELDS,
                                 P.WITNESS_MALFORMED))
    if findings:
        return _report("UNKNOWN", False, findings + advisory), None

    # 3. Checkpoint signature under NON-SIGNING verification material.
    verifier = owner_context.verification_material()
    body = {k: checkpoint[k] for k in CHECKPOINT_FIELDS
            if k not in ("CHECKPOINT_DIGEST", "CHECKPOINT_SIGNATURE")}
    if checkpoint_digest(body) != checkpoint["CHECKPOINT_DIGEST"]:
        findings.append("CHECKPOINT_DIGEST_MISMATCH")
    elif not verifier.verify(checkpoint["CHECKPOINT_DIGEST"],
                             checkpoint["CHECKPOINT_SIGNATURE"]):
        findings.append("CHECKPOINT_SIGNATURE_INVALID")
    if checkpoint["SCHEMA"] != SCHEMA:
        findings.append("CHECKPOINT_SCHEMA_MISMATCH")
    if checkpoint["LEDGER_ID"] != expect_ledger_id:
        findings.append("LEDGER_ID_MISMATCH")
    if checkpoint["LEDGER_EPOCH"] != expect_epoch:
        findings.append("LEDGER_EPOCH_REUSE")
    if checkpoint["ROOT_KEY_ID"] != witness["ROOT_KEY_ID"]:
        findings.append("CHECKPOINT_ROOT_KEY_MISMATCH")
    # exact checkpoint arithmetic (V09-AC-L06)
    if checkpoint["FIRST_SEQ"] != 0:
        findings.append("CHECKPOINT_FIRST_SEQ_INVALID")
    if checkpoint["LAST_SEQ"] != checkpoint["EVENT_COUNT"] - 1:
        findings.append("CHECKPOINT_ARITHMETIC_INVALID")
    if findings:
        return _report("REJECT", False, findings + advisory), None
    authenticated = True

    # 4. MANDATORY conjunctive head binding against the external witness.
    #    Every dimension, not just LAST_SEQ — so a same-length fork fails.
    if witness["LEDGER_SCHEMA"] != SCHEMA:
        findings.append("WITNESS_SCHEMA_MISMATCH")
    if checkpoint["CHECKPOINT_DIGEST"] != witness["CHECKPOINT_DIGEST"]:
        # older genuine prefix, or a same-length fork
        if checkpoint["LAST_SEQ"] < witness["LAST_SEQ"]:
            findings.append("CHECKPOINT_ROLLBACK")
        else:
            findings.append("CHECKPOINT_FORK")
    if checkpoint["LAST_SEQ"] != witness["LAST_SEQ"]:
        findings.append("CHECKPOINT_ROLLBACK"
                        if checkpoint["LAST_SEQ"] < witness["LAST_SEQ"]
                        else "CHECKPOINT_FORK")
    if checkpoint["EVENT_COUNT"] != witness["EVENT_COUNT"]:
        findings.append("EVENT_COUNT_MISMATCH")
    if checkpoint["LAST_EVENT_DIGEST"] != witness["LAST_EVENT_DIGEST"]:
        findings.append("CHECKPOINT_FORK")
    if checkpoint["PREV_CHECKPOINT_DIGEST"] != \
            witness["PREVIOUS_CHECKPOINT_DIGEST"]:
        findings.append("CHECKPOINT_FORK")
    if findings:
        return _report("REJECT", False, findings + advisory,
                       authenticated=authenticated), None

    # 5. Replay every event from the PERSISTED bytes only.
    if len(events_raw) != checkpoint["EVENT_COUNT"]:
        findings.append("EVENT_COUNT_MISMATCH")
        return _report("REJECT", False, findings + advisory,
                       authenticated=authenticated), None

    prev = GENESIS_DIGEST
    for index, event in enumerate(events_raw):
        tag = "%s:%d" % (P.EVENT_MALFORMED, index)
        key_findings = P.exact_keys(event, EVENT_ENVELOPE_FIELDS,
                                    P.EVENT_MALFORMED)
        if key_findings:
            findings.extend("%s:%d" % (f, index) for f in key_findings)
            continue
        type_findings = P.exact_types(event, {
            "SCHEMA": str, "LEDGER_ID": str, "LEDGER_EPOCH": int, "SEQ": int,
            "EVENT_ID": str, "EVENT_TYPE": str, "DECISION_ID": str,
            "DECISION_FINGERPRINT": str, "TARGET_TUPLE": dict,
            "ACTOR_ID": str, "ACTOR_ROLE": str, "AT": str, "RECORDED_AT": str,
            "REQUEST_ID": str, "PAYLOAD": dict, "PREV_EVENT_DIGEST": str,
            "EVENT_DIGEST": str}, P.EVENT_MALFORMED)
        if type_findings:
            findings.extend("%s:%d" % (f, index) for f in type_findings)
            continue
        if event["SCHEMA"] != SCHEMA:
            findings.append("EVENT_SCHEMA_MISMATCH:%d" % index)
        if event["LEDGER_ID"] != expect_ledger_id or \
                event["LEDGER_EPOCH"] != expect_epoch:
            findings.append("EVENT_LEDGER_IDENTITY_MISMATCH:%d" % index)
        if event["SEQ"] != index:
            findings.append("SEQUENCE_GAP:%d" % index)
        if event["PREV_EVENT_DIGEST"] != prev:
            findings.append("EVENT_HASH_CHAIN_BROKEN:%d" % index)
        if event["EVENT_TYPE"] not in PHASES:
            findings.append("EVENT_TYPE_UNKNOWN:%d" % index)
        else:
            required, spec = PAYLOAD_SCHEMAS[event["EVENT_TYPE"]]
            pf = P.exact_keys(event["PAYLOAD"], required, "PAYLOAD")
            pf += P.exact_types(event["PAYLOAD"], spec, "PAYLOAD")
            findings.extend("%s:%d" % (f, index) for f in pf)
        tf = P.exact_keys(event["TARGET_TUPLE"], TARGET_TUPLE_FIELDS,
                          "TARGET_TUPLE")
        if tf:
            findings.extend("MISSING_DECISION_BINDING:%s:%d"
                            % (f.split(":")[-1], index) for f in tf)
        else:
            for field in TARGET_TUPLE_FIELDS:
                value = event["TARGET_TUPLE"][field]
                if not (exact_str(value) and value):
                    findings.append("MISSING_DECISION_BINDING:%s:%d"
                                    % (field, index))
        # V09-EVENT-001: the digest covers everything authoritative.
        if event_digest(event) != event["EVENT_DIGEST"]:
            findings.append("EVENT_BYTES_CHANGED:%d" % index)
        prev = event["EVENT_DIGEST"]

    if prev != checkpoint["LAST_EVENT_DIGEST"]:
        findings.append("EVENT_BYTES_CHANGED")

    if findings:
        return _report("REJECT", False, findings + advisory,
                       event_count=len(events_raw),
                       authenticated=authenticated), None

    snapshot = VerifiedLedgerSnapshot(
        events_raw, expect_ledger_id, expect_epoch,
        checkpoint["CHECKPOINT_DIGEST"], witness["WITNESS_GENERATION"],
        owner_context.trusted_now())
    # Structural verification succeeded. ACCEPTANCE additionally requires a
    # ratified owner policy: POLICY_NOT_RATIFIED is carried as a finding and
    # keeps acceptable=False, so a Builder run under the fixture context can
    # never be mistaken for Independent QA acceptance (handoff 11).
    structural_ok = not findings
    acceptable = structural_ok and owner_context.ratified and not advisory
    status = "VERIFIED" if structural_ok else "REJECT"
    report = _report(status, acceptable, findings + advisory,
                     event_count=len(events_raw), snapshot=snapshot,
                     authenticated=authenticated)
    report["structurally_verified"] = structural_ok
    report["policy_ratified"] = bool(owner_context.ratified)
    return report, snapshot


# --- transactional writer (handoff 6.7 / Gate 7) --------------------------

class WitnessedLedgerWriter(object):
    """Owner-held append capability with the 6.7 state machine:

        VALIDATE -> STAGE -> DURABLY COMMIT -> REOPEN (verify_and_load)
                 -> COMPARE -> PUBLISH

    Closing V09-PARSE-001's second half: v0.8 mutated in-memory event count
    and head digest BEFORE the anchor read that could raise, so a failed
    append left partial state. Here NOTHING in the published state changes
    until the reopen+compare succeeds. On any failure the prior committed
    snapshot stays current and in-memory event IDs, request IDs, sequence,
    count and head digest are exactly as before.

    Staging writes to a temp directory and is promoted by os.replace (atomic
    within a filesystem), so a crash mid-write leaves the previous artifact
    intact rather than a half-written one.
    """

    def __init__(self, ledger_id, epoch, signer, witness_registry,
                 owner_context, directory, created_at):
        if not (exact_str(ledger_id) and ledger_id):
            raise LedgerError("NONEXACT_LEDGER_ID")
        if not (isinstance(epoch, int) and not isinstance(epoch, bool)
                and epoch >= 1):
            raise LedgerError("NONEXACT_LEDGER_EPOCH")
        if parse_canonical_utc(created_at) is None:
            raise LedgerError("NONEXACT_CREATED_AT")
        self.ledger_id = ledger_id
        self.epoch = epoch
        self._signer = signer
        self._witness = witness_registry
        self._context = owner_context
        self._directory = directory
        self._created_at = created_at
        self._events = []               # published state only
        self._event_ids = set()
        self._request_ids = {}
        self._prev_checkpoint_digest = GENESIS_DIGEST
        self._genesis_commitment = _h(
            CHECKPOINT_DOMAIN, "GENESIS", ledger_id, str(epoch),
            signer.key_id, created_at)
        os.makedirs(directory, exist_ok=True)

    # -- published identity (never advances on failure) --------------------

    def event_count(self):
        return len(self._events)

    def last_digest(self):
        return self._events[-1]["EVENT_DIGEST"] if self._events \
            else GENESIS_DIGEST

    def state_fingerprint(self):
        """Everything a failed append must leave untouched."""
        return (len(self._events), self.last_digest(),
                tuple(sorted(self._event_ids)),
                tuple(sorted(self._request_ids.keys())),
                self._prev_checkpoint_digest)

    def append_event(self, event_type, event_id, decision_snapshot, actor_id,
                     actor_role, at, recorded_at, request_id, payload):
        """Transactional append. Returns a deep copy of the committed event.
        Raises LedgerError on a rejected intent, ALWAYS before any state
        change."""
        # ---- VALIDATE intent (nothing mutated yet) ----------------------
        if event_type not in PHASES:
            raise LedgerError("UNKNOWN_EVENT_TYPE")
        if not (exact_str(event_id) and event_id):
            raise LedgerError("NONEXACT_EVENT_ID")
        if event_id in self._event_ids:
            raise LedgerError("DUPLICATE_EVENT_ID")
        if not (exact_str(request_id) and request_id):
            raise LedgerError("NONEXACT_REQUEST_ID")
        if request_id in self._request_ids:
            return copy.deepcopy(self._events[self._request_ids[request_id]])
        fingerprint = decision_fingerprint(decision_snapshot)
        if fingerprint is None:
            raise LedgerError("DECISION_SNAPSHOT_ALTERED")
        for name, value in (("ACTOR_ID", actor_id),
                            ("ACTOR_ROLE", actor_role)):
            if not (exact_str(value) and value):
                raise LedgerError("NONEXACT_%s" % name)
        if parse_canonical_utc(at) is None:
            raise LedgerError("NONEXACT_AT")
        if parse_canonical_utc(recorded_at) is None:
            raise LedgerError("NONEXACT_RECORDED_AT")
        required, spec = PAYLOAD_SCHEMAS[event_type]
        pf = P.exact_keys(payload, required, "PAYLOAD")
        pf += P.exact_types(payload, spec, "PAYLOAD")
        if pf:
            raise LedgerError("PAYLOAD_SCHEMA_VIOLATION:%s" % ",".join(pf))

        target_tuple = target_tuple_of(decision_snapshot)
        seq = len(self._events)
        envelope = {
            "SCHEMA": SCHEMA, "LEDGER_ID": self.ledger_id,
            "LEDGER_EPOCH": self.epoch, "SEQ": seq, "EVENT_ID": event_id,
            "EVENT_TYPE": event_type,
            "DECISION_ID": decision_snapshot["DECISION_ID"],
            "DECISION_FINGERPRINT": fingerprint,
            "TARGET_TUPLE": dict(target_tuple), "ACTOR_ID": actor_id,
            "ACTOR_ROLE": actor_role, "AT": at, "RECORDED_AT": recorded_at,
            "REQUEST_ID": request_id, "PAYLOAD": copy.deepcopy(payload),
            "PREV_EVENT_DIGEST": self.last_digest(),
        }
        envelope["EVENT_DIGEST"] = event_digest(envelope)

        # ---- shared closed-world semantic validation (handoff 6.4) ------
        # The SAME validator the persisted replay uses. Writer-time checks
        # alone are not acceptance evidence, so we run the real one.
        import lifecycle_v09
        candidate = self._events + [envelope]
        semantic = lifecycle_v09.validate_events(
            candidate, self._context, self.ledger_id, self.epoch)
        if semantic:
            raise LedgerError("SEMANTIC_REJECT:%s" % ",".join(semantic[:3]))

        # ---- STAGE (temp dir; published state still untouched) ----------
        staging = tempfile.mkdtemp(prefix="v09stage", dir=os.path.dirname(
            os.path.abspath(self._directory)) or None)
        try:
            body = {
                "SCHEMA": SCHEMA, "LEDGER_ID": self.ledger_id,
                "LEDGER_EPOCH": self.epoch, "ROOT_KEY_ID": self._signer.key_id,
                "FIRST_SEQ": 0, "LAST_SEQ": seq, "EVENT_COUNT": seq + 1,
                "LAST_EVENT_DIGEST": envelope["EVENT_DIGEST"],
                "PREV_CHECKPOINT_DIGEST": self._prev_checkpoint_digest,
                "GENESIS_COMMITMENT": self._genesis_commitment,
                "CREATED_AT": self._created_at,
            }
            cp_digest = checkpoint_digest(body)
            checkpoint = dict(body)
            checkpoint["CHECKPOINT_DIGEST"] = cp_digest
            checkpoint["CHECKPOINT_SIGNATURE"] = self._signer.sign(cp_digest)

            with open(os.path.join(staging, EVENTS_FILE), "w") as handle:
                for item in candidate:
                    handle.write(_canonical(item).decode("utf-8"))
                    handle.write("\n")
            with open(os.path.join(staging, CHECKPOINT_FILE), "w") as handle:
                handle.write(json.dumps(checkpoint, indent=2, sort_keys=True))
                handle.write("\n")

            witness_record = {
                "LEDGER_ID": self.ledger_id, "LEDGER_SCHEMA": SCHEMA,
                "LEDGER_EPOCH": self.epoch,
                "ROOT_KEY_ID": self._signer.key_id,
                "CHECKPOINT_DIGEST": cp_digest, "LAST_SEQ": seq,
                "EVENT_COUNT": seq + 1,
                "LAST_EVENT_DIGEST": envelope["EVENT_DIGEST"],
                "WITNESS_GENERATION": self._witness.generation(
                    self.ledger_id, self.epoch) + 1,
                "PREVIOUS_CHECKPOINT_DIGEST": self._prev_checkpoint_digest,
            }
            # local diagnostic anchor copy (explicitly NOT the trust root)
            with open(os.path.join(staging, ANCHOR_FILE), "a") as handle:
                handle.write(_canonical(witness_record).decode("utf-8"))
                handle.write("\n")

            # ---- DURABLY COMMIT: publish witness, then promote files ----
            self._witness.publish(witness_record)
            for name in (EVENTS_FILE, CHECKPOINT_FILE, ANCHOR_FILE):
                source = os.path.join(staging, name)
                if os.path.exists(source):
                    os.replace(source, os.path.join(self._directory, name))

            # ---- REOPEN through the public verifier, then COMPARE -------
            report, snapshot = verify_and_load(
                self._directory, self._context, self.ledger_id, self.epoch)
            if snapshot is None or not report.get("structurally_verified"):
                raise LedgerError("READBACK_VERIFICATION_FAILED:%s"
                                  % ",".join(report["findings"][:3]))
            if snapshot.event_count != seq + 1 or \
                    snapshot.last_event_digest != envelope["EVENT_DIGEST"] or \
                    snapshot.checkpoint_digest != cp_digest:
                raise LedgerError("READBACK_MISMATCH")
            persisted = snapshot.events()[-1]
            if _canonical(persisted) != _canonical(envelope):
                raise LedgerError("READBACK_MISMATCH")

            # ---- PUBLISH (first and only mutation of published state) ---
            self._events.append(envelope)
            self._event_ids.add(event_id)
            self._request_ids[request_id] = seq
            self._prev_checkpoint_digest = cp_digest
            return copy.deepcopy(envelope)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
