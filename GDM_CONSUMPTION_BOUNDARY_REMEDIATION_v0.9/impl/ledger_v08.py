"""LEGACY REGRESSION TARGET — SUPERSEDED BY THE v0.9 EVIDENCE TRUST CORE.

Carried UNMODIFIED into the v0.9 package so the preserved v0.6/v0.7/v0.8
regression suites keep running against their original target. This is NOT
the v0.9 evidence model: Codex v0.9 measured that this design accepts a
coherent ledger rollback, a persisted/memory mismatch, unbound successes,
future timestamps, and lets malformed JSON escape as an exception. The v0.9
trust core is evidence_core_v09.py + lifecycle_v09.py, a new namespace.
v0.8 records are historical evidence only and are never migrated.
Do not extend this module.
"""

"""GDM v0.8 authenticated event-identity ledger.

COMBINED_EVENT_IDENTITY_AND_LEDGER_REDESIGN. Implements the Codex v0.8
architecture handoff (sha 9673d3cc...), closing the two v0.7 QA failures
together because Codex found them interdependent:

V08-LEDGER-001 IMMUTABLE_LEDGER_FAILURE
    v0.7 protected a JSONL file with an in-file hash chain + manifest + SHA
    sidecar. An attacker who rewrote the whole artifact could re-chain every
    event, update the manifest root and rewrite the sidecar, and load()
    accepted it. The sidecar authenticated nothing.
    v0.8 fix (handoff 5): the trust root is an OWNER-HELD AUTHENTICATED
    CHECKPOINT (HMAC under a pinned root key the attacker does not hold) over
    (LEDGER_ID, LEDGER_EPOCH, FIRST_SEQ, LAST_SEQ, LAST_EVENT_DIGEST,
    EVENT_COUNT, SCHEMA, ROOT_KEY_ID), plus an INDEPENDENT append-only ANCHOR
    that stores each signed checkpoint and its predecessor. A ledger cannot
    prove itself from its own mutable bytes: verification requires the anchor
    and the key. Rewriting the JSONL cannot forge the checkpoint signature;
    deleting or truncating the artifact leaves the anchored sequence interval
    unsatisfiable -> UNKNOWN/fail-closed, never a zero-count green ledger.

V08-BIND-001 DECISION_BINDING_FAILURE + V08-REPLAY-001 DECISION_REPLAY_ACCEPTED
    v0.7 made the target-tuple fields OPTIONAL on downstream events and the
    comparator skipped absent fields, so a success could report a different
    commit/branch with a clean chain.
    v0.8 fix (handoff 6.2, 7.2): a COMPLETE binding envelope is mandatory on
    EVERY event from decision onward. A missing member is the hard failure
    MISSING_DECISION_BINDING — never skipped, defaulted, inferred or
    normalized. Result fields must equal the bound target
    (RESULT_COMMIT_SHA == TARGET_COMMIT, etc.). The EVENT_DIGEST binds
    LEDGER_ID, SEQ, EVENT_ID, EVENT_TYPE, DECISION_FINGERPRINT, the complete
    target tuple, the canonical payload and PREV_EVENT_DIGEST, so a copied
    event is not portable across ledgers, targets or epochs.

THREAT MODEL AND ITS HONEST EDGE
    The attacker can read and rewrite the ledger artifact and the anchor
    FILE bytes, and can call the public API. The attacker does NOT hold the
    root signing key. This is the Codex model: an owner-held signing
    capability whose key custody is an explicit Human-CEO decision (handoff
    13). Here the key is a process-held secret created at owner-writer
    construction; a production deployment substitutes the CEO-chosen KMS/HSM
    without changing the verifier contract. Anyone who can read THIS process
    memory or edit THIS source can forge a checkpoint — the same
    pure-Python edge stated in every prior version, and out of the Codex
    threat model. It is stated here, not implied away.

Strict identity typing (handoff 6.3): authoritative identifiers, target
strings, hashes and timestamps require exact built-in str; bool, numeric
strings, str subclasses, mutable mappings and sentinels are rejected before
any attacker-controlled __hash__/__eq__/encode/bool runs.

Pure and deterministic given its inputs: no network. The signing key is the
only non-deterministic element and is created once per owner writer; all
timestamps and identifiers are caller-supplied and validated.
"""

import copy
import datetime
import hashlib
import hmac
import json
import os
import re

SCHEMA_VERSION = "GDM_V08_AUTHENTICATED_EVENT_LEDGER/1"
DECISION_DOMAIN = "GDM-V08-DECISION"
EVENT_DOMAIN = "GDM-V08-EVENT"
CHECKPOINT_DOMAIN = "GDM-V08-CHECKPOINT"
GENESIS_DIGEST = "0" * 64

# Lifecycle phases (handoff 7.2). DECISION_BOUND is the decision event.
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

# Handoff 6.2: the complete binding envelope, mandatory on EVERY event.
TARGET_TUPLE_FIELDS = ("REMOTE", "BRANCH", "TARGET_COMMIT", "TARGET_PARENT",
                       "PACKAGE_SHA", "TRANSPORT_MANIFEST_SHA", "ACTION_SCOPE")
ENVELOPE_FIELDS = ("SCHEMA_VERSION", "LEDGER_ID", "SEQ", "EVENT_ID",
                   "EVENT_TYPE", "DECISION_ID", "DECISION_FINGERPRINT",
                   "TARGET_TUPLE", "ACTOR_ID", "ACTOR_ROLE", "AT",
                   "RECORDED_AT", "PREV_EVENT_DIGEST", "EVENT_DIGEST")
# Result field that must equal TARGET_COMMIT, per phase (handoff 7.2).
RESULT_COMMIT_FIELD = {
    PUSH_SUCCESS: "RESULT_COMMIT_SHA",
    REMOTE_BRANCH_CREATION: "RESULT_SHA",
    REMOTE_OBSERVATION: "OBSERVED_SHA",
    QA_CONSUMPTION: "CONSUMED_COMMIT",
}

RETRY_FORBIDDEN = "NO_RETRY_STOP_ON_FAILURE"
RETRY_ENTITLED = "RETRY_ENTITLED"
RETRY_POLICIES = (RETRY_FORBIDDEN, RETRY_ENTITLED)
MAX_ATTEMPT_LIMIT = 100

_UTC_SHAPE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

LEDGER_FILE = "events.jsonl"
CHECKPOINT_FILE = "CHECKPOINT.json"
ANCHOR_FILE = "ANCHOR.jsonl"


class LedgerError(Exception):
    """Raised for structurally impossible appends and for any fail-closed
    verification failure. Authority questions are answered by verify()
    findings; a raise is the terminal fail-closed signal for load()."""


# --- strict typing (handoff 6.3) -------------------------------------------

def exact_str(value):
    return type(value) is str


def exact_bounded_int(value, upper):
    return (isinstance(value, int) and not isinstance(value, bool)
            and 1 <= value <= upper)


def parse_canonical_utc(value):
    """Semantic UTC (handoff 9.1). Exact str, exact profile, strict
    Gregorian/clock parse, canonical round-trip. Else None."""
    if not exact_str(value) or not _UTC_SHAPE_RE.match(value):
        return None
    try:
        parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, OverflowError):
        return None
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        return None
    return parsed.replace(tzinfo=datetime.timezone.utc)


def _canonical_bytes(obj):
    """One frozen canonical encoding (handoff 5.2). Sorted keys, no
    whitespace, UTF-8. Applied only to already type-validated data."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode("utf-8")


def _h(*parts):
    hasher = hashlib.sha256()
    for part in parts:
        if isinstance(part, str):
            part = part.encode("utf-8")
        hasher.update(part)
        hasher.update(b"\x1f")   # unambiguous field delimiter
    return hasher.hexdigest()


def _validate_target_tuple(tuple_obj):
    """Every tuple field must be present and an exact non-empty str. A
    missing or non-canonical member is a hard failure (handoff 6.2)."""
    if type(tuple_obj) is not dict:
        return "MISSING_DECISION_BINDING"
    for field in TARGET_TUPLE_FIELDS:
        value = tuple_obj.get(field)
        if not exact_str(value) or not value:
            return "MISSING_DECISION_BINDING"
    if len(tuple_obj) != len(TARGET_TUPLE_FIELDS):
        return "MALFORMED_TARGET_TUPLE"
    return None


def decision_fingerprint(snapshot):
    """H(domain || canonical complete snapshot). Returns None if any field is
    non-canonical — an unbindable decision is never coerced into a bindable
    one (handoff 7.1)."""
    required_str = ("DECISION_ID", "REMOTE", "BRANCH", "TARGET_COMMIT",
                    "TARGET_PARENT", "PACKAGE_SHA", "TRANSPORT_MANIFEST_SHA",
                    "ACTION_SCOPE", "RETRY_POLICY", "ISSUED_AT", "VALID_FROM",
                    "VALID_UNTIL", "AUTHORITY_RECORD_ID")
    if type(snapshot) is not dict:
        return None
    for field in required_str:
        if not exact_str(snapshot.get(field)) or not snapshot.get(field):
            return None
    if snapshot["RETRY_POLICY"] not in RETRY_POLICIES:
        return None
    if not exact_bounded_int(snapshot.get("ATTEMPT_LIMIT"), MAX_ATTEMPT_LIMIT):
        return None
    for field in ("ISSUED_AT", "VALID_FROM", "VALID_UNTIL"):
        if parse_canonical_utc(snapshot[field]) is None:
            return None
    canonical = {k: snapshot[k] for k in required_str}
    canonical["ATTEMPT_LIMIT"] = snapshot["ATTEMPT_LIMIT"]
    return _h(DECISION_DOMAIN, _canonical_bytes(canonical))


def build_decision(decision_id, remote, branch, target_commit, target_parent,
                   package_sha, transport_manifest_sha, action_scope,
                   attempt_limit, retry_policy, issued_at, valid_from,
                   valid_until, authority_record_id):
    """Assemble an immutable decision snapshot + fingerprint. None if any
    field is non-canonical."""
    snapshot = {
        "DECISION_ID": decision_id, "REMOTE": remote, "BRANCH": branch,
        "TARGET_COMMIT": target_commit, "TARGET_PARENT": target_parent,
        "PACKAGE_SHA": package_sha,
        "TRANSPORT_MANIFEST_SHA": transport_manifest_sha,
        "ACTION_SCOPE": action_scope, "ATTEMPT_LIMIT": attempt_limit,
        "RETRY_POLICY": retry_policy, "ISSUED_AT": issued_at,
        "VALID_FROM": valid_from, "VALID_UNTIL": valid_until,
        "AUTHORITY_RECORD_ID": authority_record_id,
    }
    fingerprint = decision_fingerprint(snapshot)
    if fingerprint is None:
        return None
    snapshot = dict(snapshot)
    snapshot["DECISION_FINGERPRINT"] = fingerprint
    snapshot["TARGET_TUPLE"] = {k: snapshot[k] for k in TARGET_TUPLE_FIELDS}
    return snapshot


# Fields excluded from the digest: EVENT_DIGEST itself (it IS the output),
# and REQUEST_ID (an idempotency key, not authoritative content — a duplicate
# REQUEST_ID returns the prior committed event rather than a new digest).
_DIGEST_EXCLUDED = ("EVENT_DIGEST", "REQUEST_ID")


def _event_digest(envelope):
    """EVENT_DIGEST over the COMPLETE canonical envelope (handoff 5.2).

    V08-BUILDER-01 (Builder red team, fresh defect). A first cut hashed only
    the fields the Codex 5.2 formula names literally
    (LEDGER_ID, SEQ, EVENT_ID, EVENT_TYPE, DECISION_FINGERPRINT,
    TARGET_TUPLE, PAYLOAD, PREV_EVENT_DIGEST). That left ACTOR_ID, ACTOR_ROLE,
    AT and RECORDED_AT OUT of the commitment, so rewriting ACTOR_ROLE in the
    persisted artifact produced an identical head digest and verify() accepted
    the modified ledger - the very V08-LEDGER-001 failure this module exists
    to close. Fixed by committing the whole envelope (a strict superset of the
    Codex-named fields); the named fields remain individually present, so
    conformance to 5.2 is preserved and every other authoritative field is now
    covered too.
    """
    body = {k: v for k, v in envelope.items() if k not in _DIGEST_EXCLUDED}
    return _h(EVENT_DOMAIN, _canonical_bytes(body))


class _AnchorStore(object):
    """Independent append-only durable anchor (handoff 5.3).

    Stores each signed checkpoint with its predecessor. Append-only by
    construction: no update or delete method. Persisted as JSONL so an
    independent verifier can read it, and the tamper edge is explicit — a
    caller can edit the file, but cannot produce a valid signature, so an
    edited anchor fails verification rather than being trusted.
    """

    def __init__(self, path):
        self._path = path
        if not os.path.exists(path):
            with open(path, "w"):
                pass

    def append(self, checkpoint_record):
        with open(self._path, "a") as handle:
            handle.write(_canonical_bytes(checkpoint_record).decode("utf-8"))
            handle.write("\n")

    def records(self):
        if not os.path.exists(self._path):
            return []
        return [json.loads(line) for line in
                open(self._path).read().splitlines() if line.strip()]

    def latest(self):
        records = self.records()
        return records[-1] if records else None


class AuthenticatedLedger(object):
    """Owner-held authenticated append-only ledger.

    There is exactly one append capability, held by the owner writer. Public
    callers receive deep copies and read-only verification; there is no
    mutable event list, no reset, and no delete.
    """

    def __init__(self, ledger_id, ledger_epoch, root_key, root_key_id,
                 anchor_path, created_at):
        if not (exact_str(ledger_id) and ledger_id):
            raise LedgerError("NONEXACT_LEDGER_ID")
        if not exact_bounded_int(ledger_epoch, 10 ** 9):
            raise LedgerError("NONEXACT_LEDGER_EPOCH")
        if parse_canonical_utc(created_at) is None:
            raise LedgerError("NONEXACT_CREATED_AT")
        self._ledger_id = ledger_id
        self._epoch = ledger_epoch
        self._root_key = root_key            # owner-held secret; never exported
        self._root_key_id = root_key_id
        self._events = []
        self._event_ids = set()
        self._request_ids = {}
        self._anchor = _AnchorStore(anchor_path)
        self._created_at = created_at
        self._genesis_commitment = _h(
            CHECKPOINT_DOMAIN, "GENESIS", ledger_id, str(ledger_epoch),
            root_key_id, created_at)

    # -- identity accessors (no secret leaves) -----------------------------

    @property
    def ledger_id(self):
        return self._ledger_id

    @property
    def epoch(self):
        return self._epoch

    def events(self):
        return copy.deepcopy(self._events)

    def event_count(self):
        return len(self._events)

    def last_digest(self):
        return self._events[-1]["EVENT_DIGEST"] if self._events \
            else GENESIS_DIGEST

    # -- authenticated checkpoint ------------------------------------------

    def _sign(self, message_bytes):
        return hmac.new(self._root_key, message_bytes,
                        hashlib.sha256).hexdigest()

    def _checkpoint_body(self, prev_checkpoint_digest):
        return {
            "SCHEMA": SCHEMA_VERSION,
            "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch,
            "ROOT_KEY_ID": self._root_key_id,
            "FIRST_SEQ": 0,
            "LAST_SEQ": len(self._events) - 1,
            "EVENT_COUNT": len(self._events),
            "LAST_EVENT_DIGEST": self.last_digest(),
            "PREV_CHECKPOINT_DIGEST": prev_checkpoint_digest,
            "GENESIS_COMMITMENT": self._genesis_commitment,
            "CREATED_AT": self._created_at,
        }

    def _issue_checkpoint(self):
        prev = self._anchor.latest()
        prev_digest = prev["CHECKPOINT_DIGEST"] if prev else GENESIS_DIGEST
        body = self._checkpoint_body(prev_digest)
        body_digest = _h(CHECKPOINT_DOMAIN, _canonical_bytes(body))
        record = dict(body)
        record["CHECKPOINT_DIGEST"] = body_digest
        record["CHECKPOINT_SIGNATURE"] = self._sign(body_digest.encode())
        self._anchor.append(record)
        return record

    # -- append (handoff 5.5, 6.2, 7.2) ------------------------------------

    def append_event(self, event_type, event_id, decision_snapshot,
                     actor_id, actor_role, at, recorded_at, request_id,
                     payload=None, attempt_id=None):
        """Commit one event under the complete mandatory envelope. Raises
        LedgerError for any structural violation BEFORE anything is stored.
        Returns a deep copy of the committed event."""
        if event_type not in PHASES:
            raise LedgerError("UNKNOWN_EVENT_TYPE")
        if not (exact_str(event_id) and event_id):
            raise LedgerError("NONEXACT_EVENT_ID")
        if event_id in self._event_ids:
            raise LedgerError("DUPLICATE_EVENT_ID")
        if type(decision_snapshot) is not dict:
            raise LedgerError("MISSING_DECISION_BINDING")
        decision_id = decision_snapshot.get("DECISION_ID")
        fingerprint = decision_snapshot.get("DECISION_FINGERPRINT")
        target_tuple = decision_snapshot.get("TARGET_TUPLE")
        if not (exact_str(decision_id) and decision_id
                and exact_str(fingerprint) and _HEX64_RE.match(fingerprint)):
            raise LedgerError("MISSING_DECISION_BINDING")
        # Recompute the fingerprint from the snapshot: a decision cannot be
        # bound to a fingerprint it does not actually produce.
        if decision_fingerprint(decision_snapshot) != fingerprint:
            raise LedgerError("DECISION_SNAPSHOT_ALTERED")
        tuple_error = _validate_target_tuple(target_tuple)
        if tuple_error:
            raise LedgerError(tuple_error)
        # The TARGET_TUPLE must be exactly the tuple derived from the
        # FINGERPRINTED top-level fields. The fingerprint covers the top-level
        # fields, not TARGET_TUPLE, so without this check an attacker could
        # tamper the tuple to match a malicious result while the fingerprint
        # still validated. (Caught by the v08_bind_001 regression before ship.)
        derived_tuple = {k: decision_snapshot.get(k)
                         for k in TARGET_TUPLE_FIELDS}
        if target_tuple != derived_tuple:
            raise LedgerError("DECISION_SNAPSHOT_ALTERED")
        for field, value in (("ACTOR_ID", actor_id),
                             ("ACTOR_ROLE", actor_role)):
            if not (exact_str(value) and value):
                raise LedgerError("NONEXACT_%s" % field)
        # Current authoritative events require real UTC (handoff 9.1).
        if parse_canonical_utc(at) is None:
            raise LedgerError("NONEXACT_AT")
        if parse_canonical_utc(recorded_at) is None:
            raise LedgerError("NONEXACT_RECORDED_AT")
        if not (exact_str(request_id) and request_id):
            raise LedgerError("NONEXACT_REQUEST_ID")
        # Idempotency (handoff 8.1): a repeated REQUEST_ID returns the prior
        # committed outcome, never a second event.
        if request_id in self._request_ids:
            return copy.deepcopy(self._events[self._request_ids[request_id]])

        clean_payload = self._clean_payload(payload)
        if attempt_id is not None:
            if not (exact_str(attempt_id) and attempt_id):
                raise LedgerError("NONEXACT_ATTEMPT_ID")
            clean_payload["ATTEMPT_ID"] = attempt_id
        # Result-field == target binding (handoff 7.2).
        result_field = RESULT_COMMIT_FIELD.get(event_type)
        if result_field is not None:
            result_value = clean_payload.get(result_field)
            if not exact_str(result_value):
                raise LedgerError("MISSING_DECISION_BINDING")
            if result_value != target_tuple["TARGET_COMMIT"]:
                raise LedgerError("TARGET_TUPLE_MISMATCH:%s" % result_field)

        seq = len(self._events)
        prev_digest = self.last_digest()
        envelope = {
            "SCHEMA_VERSION": SCHEMA_VERSION,
            "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch,
            "SEQ": seq,
            "EVENT_ID": event_id,
            "EVENT_TYPE": event_type,
            "DECISION_ID": decision_id,
            "DECISION_FINGERPRINT": fingerprint,
            "TARGET_TUPLE": dict(target_tuple),
            "ACTOR_ID": actor_id,
            "ACTOR_ROLE": actor_role,
            "AT": at,
            "RECORDED_AT": recorded_at,
            "REQUEST_ID": request_id,
            "PAYLOAD": clean_payload,
            "PREV_EVENT_DIGEST": prev_digest,
        }
        envelope["EVENT_DIGEST"] = _event_digest(envelope)
        self._events.append(envelope)
        self._event_ids.add(event_id)
        self._request_ids[request_id] = seq
        self._issue_checkpoint()   # authenticated root advances with append
        return copy.deepcopy(envelope)

    def _clean_payload(self, payload):
        """Type-strict deep clone: strips subclasses, refuses hostile keys,
        so no attacker-controlled behaviour survives into the committed
        bytes."""
        if payload is None:
            return {}
        if type(payload) is not dict:
            raise LedgerError("MALFORMED_PAYLOAD")
        out = {}
        for key, value in dict.items(payload):
            if type(key) is not str:
                raise LedgerError("UNSAFE_PAYLOAD_KEY")
            out[key] = self._clean_value(value)
        return out

    def _clean_value(self, value):
        if type(value) is str:
            return value
        if isinstance(value, str):
            return str.__str__(value)
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return int(value)
        if isinstance(value, (list, tuple)):
            return [self._clean_value(v) for v in list(value)]
        if isinstance(value, dict):
            return {str(k): self._clean_value(v)
                    for k, v in dict.items(value) if type(k) is str}
        if value is None:
            return None
        raise LedgerError("MALFORMED_PAYLOAD_VALUE")

    # -- persistence (diagnostic artifact; NOT the trust root) -------------

    def persist(self, directory):
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, LEDGER_FILE), "w") as handle:
            for event in self._events:
                handle.write(_canonical_bytes(event).decode("utf-8"))
                handle.write("\n")
        checkpoint = self._anchor.latest()
        with open(os.path.join(directory, CHECKPOINT_FILE), "w") as handle:
            handle.write(json.dumps(checkpoint, indent=2, sort_keys=True))
            handle.write("\n")
        # the anchor file is written incrementally at each append; ensure a
        # copy travels with the artifact for the independent verifier.
        import shutil
        if os.path.abspath(self._anchor._path) != \
                os.path.abspath(os.path.join(directory, ANCHOR_FILE)):
            shutil.copyfile(self._anchor._path,
                            os.path.join(directory, ANCHOR_FILE))
        return checkpoint


def verify(directory, ledger_id, epoch, root_key, root_key_id,
           expected_first_seq=0, expected_last_seq=None):
    """Independent, fail-closed verifier (handoff 5.3, 5.4).

    Returns {"acceptable": bool, "findings": [...], "event_count": int}.
    The trust root is the anchored, signed checkpoint under the pinned key —
    NOT the JSONL bytes. Rewriting events/manifest/sidecar cannot forge the
    signature; deleting/truncating leaves the anchored interval unsatisfiable.
    """
    findings = []

    ledger_path = os.path.join(directory, LEDGER_FILE)
    checkpoint_path = os.path.join(directory, CHECKPOINT_FILE)
    anchor_path = os.path.join(directory, ANCHOR_FILE)
    for path, tag in ((ledger_path, "LEDGER"), (checkpoint_path, "CHECKPOINT"),
                      (anchor_path, "ANCHOR")):
        if not os.path.isfile(path):
            findings.append("%s_MISSING" % ("ANCHOR" if tag == "ANCHOR"
                                            else tag + "_FILE"))
    if findings:
        return {"acceptable": False, "findings": findings, "event_count": 0}

    # 1. The anchor is the durable trust source. Read its checkpoint lineage.
    anchor_records = [json.loads(l) for l in
                      open(anchor_path).read().splitlines() if l.strip()]
    if not anchor_records:
        return {"acceptable": False, "findings": ["ANCHOR_EMPTY"],
                "event_count": 0}

    # 2. Every anchored checkpoint must carry a valid signature under the
    #    pinned key and a correct body digest, and chain to its predecessor.
    prev_digest = GENESIS_DIGEST
    for record in anchor_records:
        if record.get("ROOT_KEY_ID") != root_key_id:
            findings.append("CHECKPOINT_ROOT_KEY_MISMATCH")
            break
        if record.get("LEDGER_ID") != ledger_id:
            findings.append("LEDGER_ID_MISMATCH")
            break
        if record.get("LEDGER_EPOCH") != epoch:
            findings.append("LEDGER_EPOCH_REUSE")
            break
        body = {k: record[k] for k in (
            "SCHEMA", "LEDGER_ID", "LEDGER_EPOCH", "ROOT_KEY_ID", "FIRST_SEQ",
            "LAST_SEQ", "EVENT_COUNT", "LAST_EVENT_DIGEST",
            "PREV_CHECKPOINT_DIGEST", "GENESIS_COMMITMENT", "CREATED_AT")}
        body_digest = _h(CHECKPOINT_DOMAIN, _canonical_bytes(body))
        if body_digest != record.get("CHECKPOINT_DIGEST"):
            findings.append("CHECKPOINT_DIGEST_MISMATCH")
            break
        expected_sig = hmac.new(root_key, body_digest.encode(),
                                hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_sig,
                                   record.get("CHECKPOINT_SIGNATURE", "")):
            findings.append("CHECKPOINT_SIGNATURE_INVALID")
            break
        if record.get("PREV_CHECKPOINT_DIGEST") != prev_digest:
            findings.append("CHECKPOINT_FORK")
            break
        prev_digest = record["CHECKPOINT_DIGEST"]
    if findings:
        return {"acceptable": False, "findings": findings, "event_count": 0}

    trusted = anchor_records[-1]

    # 3. The standalone CHECKPOINT.json must equal the anchored head (a
    #    rolled-back or forked checkpoint file is detected here).
    checkpoint = json.loads(open(checkpoint_path).read())
    if checkpoint.get("CHECKPOINT_DIGEST") != trusted["CHECKPOINT_DIGEST"] or \
            checkpoint.get("CHECKPOINT_SIGNATURE") != \
            trusted["CHECKPOINT_SIGNATURE"]:
        findings.append("CHECKPOINT_ROLLBACK")
        return {"acceptable": False, "findings": findings, "event_count": 0}

    # 4. Replay the JSONL events and bind them to the TRUSTED checkpoint.
    lines = [l for l in open(ledger_path).read().splitlines() if l.strip()]
    if len(lines) != trusted["EVENT_COUNT"]:
        findings.append("EVENT_COUNT_MISMATCH")
        return {"acceptable": False, "findings": findings,
                "event_count": len(lines)}
    prev_event_digest = GENESIS_DIGEST
    for index, line in enumerate(lines):
        event = json.loads(line)
        if event.get("LEDGER_ID") != ledger_id or \
                event.get("LEDGER_EPOCH") != epoch:
            findings.append("EVENT_LEDGER_IDENTITY_MISMATCH:%d" % index)
            continue
        if event.get("SEQ") != index:
            findings.append("SEQUENCE_GAP:%d" % index)
        if event.get("PREV_EVENT_DIGEST") != prev_event_digest:
            findings.append("EVENT_HASH_CHAIN_BROKEN:%d" % index)
        tuple_error = _validate_target_tuple(event.get("TARGET_TUPLE"))
        if tuple_error:
            findings.append("%s:%d" % (tuple_error, index))
        recomputed = _event_digest(event)
        if recomputed != event.get("EVENT_DIGEST"):
            findings.append("EVENT_BYTES_CHANGED:%d" % index)
        prev_event_digest = event.get("EVENT_DIGEST")

    # 5. The replayed head digest must equal the SIGNED checkpoint's head.
    #    THIS is what a full-artifact rewrite cannot satisfy: re-chaining the
    #    JSONL changes the head digest, which no longer matches the signed
    #    LAST_EVENT_DIGEST, and the attacker cannot re-sign.
    if prev_event_digest != trusted["LAST_EVENT_DIGEST"]:
        findings.append("EVENT_BYTES_CHANGED")
    if expected_last_seq is not None and \
            trusted["LAST_SEQ"] != expected_last_seq:
        findings.append("SEQUENCE_INTERVAL_MISMATCH")
    if trusted["FIRST_SEQ"] != expected_first_seq:
        findings.append("SEQUENCE_INTERVAL_MISMATCH")

    findings = sorted(set(findings))
    return {"acceptable": not findings, "findings": findings,
            "event_count": len(lines)}
