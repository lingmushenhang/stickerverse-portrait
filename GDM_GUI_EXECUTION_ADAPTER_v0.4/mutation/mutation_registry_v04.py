"""v0.4 mutation registry.

Each entry names one defence, the exact source bytes that implement it, the
replacement that removes it, the probe that measures the AUTHORITY EFFECT the
defence protects, and the family the architecture handoff requires to be
covered.

Rules this registry is written to satisfy:

* every mutant changes real source bytes in the pinned service image;
* the substitution removes a defence rather than merely reordering it, so a
  surviving mutant would be a genuine gap and not a tautology;
* the probe observes an authority effect (an approval that exists, a state that
  advanced, a store that was served, a document that verified), not a refusal
  string, so a divergence confined to wording is scored CONTRACT_ONLY and does
  not count as security coverage;
* every mutant carries a valid control that must succeed on the clean image.
"""

FAMILIES = (
    "PROCESS_IDENTITY",
    "INTERPRETER_AND_ENVIRONMENT",
    "MODULE_AND_REGISTRY",
    "ENDPOINT_AND_PEER_CREDENTIALS",
    "SOURCE_DIGEST_ATTESTATION",
    "STORE_ANTI_ROLLBACK",
    "STORE_KEY_CUSTODY",
    "APPROVAL_TRANSACTION",
    "APPROVAL_RECOVERY",
    "APPROVAL_IDEMPOTENCY",
    "APPROVAL_SPEND",
    "APPROVAL_ROOT",
    "LIFECYCLE_STATE_AND_VERSION",
    "ADAPTER_AUTHORITY",
    "POLICY_AND_ALLOWLIST",
    "ACTION_CLASSIFICATION",
    "CALLER_FALLBACK_AUTHORITY",
    "EVIDENCE_IDENTITY",
    "EVIDENCE_FIELD_BINDING",
    "EVIDENCE_TIME_BAND",
    "EVIDENCE_PROMOTION",
    "EVIDENCE_PAIR_BINDING",
    "IPC_RESPONSE_SEQUENCE",
    "IPC_WIRE_AMBIGUITY",
    "IPC_DEADLINE_AND_LIVENESS",
    "IPC_AUTHENTICATION",
    "IPC_REPLAY_AND_EPOCH",
)

# (mutation_id, family, protected_property, file, old, new, probe,
#  expected_authority_divergence)
MUTATIONS = (
    (
        "V04-MK-RELEASE-SELF-MEASURE", "SOURCE_DIGEST_ATTESTATION",
        "the running image must be the image the supervisor measured",
        "owner_service_v04.py",
        '    here = os.path.dirname(os.path.abspath(__file__))\n'
        '    measured = release_manifest(here)\n',
        '    here = os.path.dirname(os.path.abspath(__file__))\n'
        '    measured = dict(manifest)\n',
        "substituted_image", "SUBSTITUTED_IMAGE_ACCEPTED",
    ),
    (
        "V04-MK-RELEASE-FILE-MANIFEST", "MODULE_AND_REGISTRY",
        "every file of the pinned closure is verified, not just one",
        "owner_service_v04.py",
        '    for name in RELEASE_IMAGE_FILES:\n'
        '        if name not in measured or name not in manifest:\n'
        '            # a manifest that omits a file measures nothing about it; that is\n'
        '            # a refusal, not an empty-vs-empty match\n'
        '            raise CORE.Refusal(RELEASE_FILE_MISMATCH + ":MISSING:" + name)\n'
        '        if not CORE.mac_equal(measured[name], manifest[name]):\n'
        '            raise CORE.Refusal(RELEASE_FILE_MISMATCH + ":" + name)\n'
        '    if not CORE.mac_equal(release_digest_of(measured), release_digest):\n'
        '        raise CORE.Refusal(RELEASE_DIGEST_MISMATCH)\n',
        '    for name in RELEASE_IMAGE_FILES[:1]:\n'
        '        if not CORE.mac_equal(measured[name], manifest[name]):\n'
        '            raise CORE.Refusal(RELEASE_FILE_MISMATCH + ":" + name)\n',
        "substituted_image", "SUBSTITUTED_IMAGE_ACCEPTED",
    ),
    (
        "V04-MK-LAUNCH-TOKEN", "PROCESS_IDENTITY",
        "only a supervisor-authenticated bootstrap may start the owner",
        "owner_service_v04.py",
        '    if not CORE.mac_equal(bootstrap["LAUNCH_TOKEN"],\n'
        '                          launch_token(bootstrap, witness_key)):\n'
        '        raise CORE.Refusal(LAUNCH_TOKEN_INVALID)\n',
        '    if False:\n'
        '        raise CORE.Refusal(LAUNCH_TOKEN_INVALID)\n',
        "forged_bootstrap", "FORGED_BOOTSTRAP_ACCEPTED",
    ),
    (
        "V04-MK-PEER-CREDENTIAL", "ENDPOINT_AND_PEER_CREDENTIALS",
        "only the allowed peer UID may reach the authority socket",
        "owner_service_v04.py",
        '        if peer["UID"] != self._allowed_peer_uid:\n'
        '            raise CORE.Refusal(PEER_REFUSED + ":UID")\n',
        '        if False:\n'
        '            raise CORE.Refusal(PEER_REFUSED + ":UID")\n',
        "foreign_peer", "FOREIGN_PEER_ACCEPTED",
    ),
    (
        "V04-MK-INTERPRETER-PIN", "INTERPRETER_AND_ENVIRONMENT",
        "the interpreter is pinned by realpath and digest",
        "supervisor_v04.py",
        '        if not CORE.mac_equal(\n'
        '                CORE.file_digest(interpreter, "GDM-GUI-V04-INTERPRETER"),\n'
        '                meta["INTERPRETER_DIGEST"]):\n'
        '            raise CORE.Refusal(INTERPRETER_MISMATCH)\n',
        '        if False:\n'
        '            raise CORE.Refusal(INTERPRETER_MISMATCH)\n',
        "interpreter_pin", "WRONG_INTERPRETER_LAUNCHED",
    ),
    (
        "V04-MK-ENDPOINT-MODE", "ENDPOINT_AND_PEER_CREDENTIALS",
        "the endpoint is owner-only on the filesystem",
        "supervisor_v04.py",
        '        old_mask = os.umask(0o177)\n'
        '        try:\n'
        '            listener.bind(self.endpoint)\n'
        '        finally:\n'
        '            os.umask(old_mask)\n'
        '        try:\n'
        '            os.chmod(self.endpoint, 0o600)\n'
        '        except OSError:\n'
        '            pass\n',
        '        listener.bind(self.endpoint)\n',
        "endpoint_mode", "WORLD_REACHABLE",
    ),
    (
        "V04-MK-WITNESS-FRESHNESS", "STORE_ANTI_ROLLBACK",
        "a store behind the witness is a rollback and is refused",
        "witness_v04.py",
        '            if journal_sequence < rec["JOURNAL_SEQUENCE"]:\n'
        '                raise CORE.Refusal(WITNESS_ROLLBACK)\n',
        '            if False:\n'
        '                raise CORE.Refusal(WITNESS_ROLLBACK)\n',
        "witness_rollback", "ROLLED_BACK_SEQUENCE_ACCEPTED",
    ),
    (
        "V04-MK-WITNESS-HEAD-FORK", "STORE_ANTI_ROLLBACK",
        "an equal sequence with a different head is a fork",
        "witness_v04.py",
        '            if head_hash != rec["HEAD_HASH"]:\n'
        '                raise CORE.Refusal(WITNESS_FORK)\n',
        '            if False:\n'
        '                raise CORE.Refusal(WITNESS_FORK)\n',
        "witness_rollback", "FORKED_HEAD_ACCEPTED",
    ),
    (
        "V04-MK-WITNESS-MONOTONIC", "STORE_ANTI_ROLLBACK",
        "the witness advances strictly forward",
        "witness_v04.py",
        '            if not CORE.exact_int(to_sequence) or to_sequence <= from_sequence:\n'
        '                raise CORE.Refusal(WITNESS_ROLLBACK + ":NOT_MONOTONIC")\n',
        '            if False:\n'
        '                raise CORE.Refusal(WITNESS_ROLLBACK + ":NOT_MONOTONIC")\n',
        "witness_rollback", "BACKWARD_ADVANCE_ACCEPTED",
    ),
    (
        "V04-MK-COPIED-STORE", "STORE_ANTI_ROLLBACK",
        "a restored pre-approval store cannot be replayed",
        "owner_service_v04.py",
        '        try:\n'
        '            self._witness.verify_freshness(\n'
        '                self._owner_instance, self._release_digest,\n'
        '                self._policy_digest, self._epoch,\n'
        '                self._store.sequence, self._store.head)\n'
        '        except CORE.Refusal as r:\n'
        '            self._store.quarantine(r.code)\n'
        '            self._recovery = CORE.QUARANTINE\n',
        '        try:\n'
        '            pass\n'
        '        except CORE.Refusal as r:\n'
        '            self._store.quarantine(r.code)\n'
        '            self._recovery = CORE.QUARANTINE\n',
        "copied_store", "COPIED_STORE_REPLAY_ACCEPTED",
    ),
    (
        "V04-MK-WITNESS-KEY-CUSTODY", "STORE_KEY_CUSTODY",
        "the freshness anchor is not inside the store it protects",
        "supervisor_v04.py",
        '        self.witness_root = os.path.join(self.root, "witness")\n',
        '        self.witness_root = os.path.join(self.store_dir, "witness")\n',
        "witness_key_custody", "WITNESS_ROOT_INSIDE_STORE",
    ),
    (
        "V04-MK-APPROVAL-UNIQUE", "APPROVAL_TRANSACTION",
        "at most one approval may exist per lifecycle",
        "store_v04.py",
        '  lifecycle_id TEXT NOT NULL UNIQUE,\n  body_json TEXT NOT NULL,\n'
        '  spent INTEGER NOT NULL DEFAULT 0\n);\n\nCREATE TABLE IF NOT EXISTS capabilities (',
        '  lifecycle_id TEXT NOT NULL,\n  body_json TEXT NOT NULL,\n'
        '  spent INTEGER NOT NULL DEFAULT 0\n);\n\nCREATE TABLE IF NOT EXISTS capabilities (',
        "approval_accumulation", "STORE_ADMITTED_SECOND_APPROVAL",
    ),
    (
        "V04-MK-COMMIT-POINT", "APPROVAL_RECOVERY",
        "the external witness advance is the commit point",
        "owner_service_v04.py",
        '        try:\n'
        '            self._witness.advance(self._owner_instance, self._release_digest,\n'
        '                                  self._policy_digest, self._epoch, from_seq,\n'
        '                                  to_seq, new_head)\n'
        '        except BaseException as exc:\n'
        '            self._arbitrate_commit_point(idem, from_seq, from_head, to_seq,\n'
        '                                         new_head, exc)\n',
        '        pass\n',
        "commit_point_effect", "STORE_AHEAD_OF_WITNESS",
    ),
    (
        "V04-MK-ATTEMPT-MARKER", "APPROVAL_RECOVERY",
        "a durably recorded in-flight attempt is resolved by recovery",
        "owner_service_v04.py",
        '        if row["status"] == STORE.ATTEMPTED:\n'
        '            # killed before the durable prepare: nothing was ever committed\n'
        '            self._store.discard_intent(row["idem_key"])\n'
        '            self._recovered_idem = row["idem_key"]\n'
        '            return CORE.ROLLBACK\n',
        '        if False:\n'
        '            self._store.discard_intent(row["idem_key"])\n'
        '            self._recovered_idem = row["idem_key"]\n'
        '            return CORE.ROLLBACK\n',
        "pre_prepare_kill", "DISPOSITION",
    ),
    (
        "V04-MK-IDEMPOTENCY", "APPROVAL_IDEMPOTENCY",
        "a retried request republishes; it never re-mints",
        "owner_service_v04.py",
        '        self._store.require_healthy()\n'
        '        published = self._store.outbox_get(idem)\n'
        '        if published is not None:\n'
        '            return published\n'
        '        existing = self._store.intent(idem)\n'
        '        if existing is not None:\n'
        '            # a durable record for this key already exists in a non-published\n'
        '            # state: never mint a second one (handoff section 5.2)\n'
        '            raise CORE.Refusal(STORE.IDEM_KEY_REUSED)\n',
        '        self._store.require_healthy()\n',
        "idempotent_retry", "APPROVALS_AFTER_RETRY",
    ),
    (
        "V04-MK-APPROVAL-SPEND", "APPROVAL_SPEND",
        "an approval is spendable exactly once",
        "owner_service_v04.py",
        '        self._store.execute("UPDATE approvals SET spent=1 WHERE approval_id=?",\n'
        '                            (p["approval_id"],))\n',
        '        pass\n',
        "approval_spend", "APPROVAL_REUSED",
    ),
    (
        "V04-MK-CEO-ROOT", "APPROVAL_ROOT",
        "only the owner-key derived CEO principal approves",
        "owner_service_v04.py",
        '        return CORE.mac_hex(self._owner_key, CORE.canonical(\n'
        '            {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,\n'
        '             "STATE_VERSION": version}))\n',
        '        return CORE.mac_hex(bytes(32), CORE.canonical(\n'
        '            {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,\n'
        '             "STATE_VERSION": version}))\n',
        "ceo_root", "FORGED_CEO_ACCEPTED",
    ),
    (
        "V04-MK-STATE-VERSION", "LIFECYCLE_STATE_AND_VERSION",
        "a stale expected version cannot advance authority state",
        "owner_service_v04.py",
        '        if lc["version"] != expected:\n'
        '            raise CORE.Refusal(STATE_VERSION_MISMATCH)\n',
        '        if False:\n'
        '            raise CORE.Refusal(STATE_VERSION_MISMATCH)\n',
        "state_version", "STALE_VERSION_ADVANCED",
    ),
    (
        "V04-MK-STATE-PRECONDITION", "LIFECYCLE_STATE_AND_VERSION",
        "each operation requires its exact prior state",
        "owner_service_v04.py",
        '        if lc["state"] != CORE.APPROVED_FOR_SINGLE_ACTION:\n'
        '            raise CORE.Refusal(ILLEGAL_TRANSITION + ":ISSUE_CAPABILITY")\n',
        '        if False:\n'
        '            raise CORE.Refusal(ILLEGAL_TRANSITION + ":ISSUE_CAPABILITY")\n',
        "state_precondition", "CAPABILITY_BEFORE_APPROVAL",
    ),
    (
        "V04-MK-ADAPTER-RESULT", "ADAPTER_AUTHORITY",
        "an adapter result claiming an external write is refused",
        "owner_service_v04.py",
        '        if result.get("EXTERNAL_WRITE") != 0 \\\n'
        '                or type(result.get("EXTERNAL_WRITE")) is not int:\n'
        '            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":EXTERNAL_WRITE")\n',
        '        if False:\n'
        '            raise CORE.Refusal(ADAPTER_RESULT_INVALID + ":EXTERNAL_WRITE")\n',
        "adapter_result", "EXTERNAL_WRITE_RESULT_ACCEPTED",
    ),
    (
        "V04-MK-POLICY-BINDING", "POLICY_AND_ALLOWLIST",
        "the policy digest is bound by the external witness",
        "witness_v04.py",
        '            if rec["POLICY_DIGEST"] != policy_digest:\n'
        '                raise CORE.Refusal(WITNESS_POLICY_MISMATCH)\n'
        '            if not CORE.exact_int(epoch) or epoch != rec["EPOCH"]:\n',
        '            if False:\n'
        '                raise CORE.Refusal(WITNESS_POLICY_MISMATCH)\n'
        '            if not CORE.exact_int(epoch) or epoch != rec["EPOCH"]:\n',
        "policy_binding", "WIDENED_POLICY_ACCEPTED_BY_WITNESS",
    ),
    (
        "V04-MK-UNKNOWN-ACTION", "ACTION_CLASSIFICATION",
        "an unknown verb creates no lifecycle",
        "owner_service_v04.py",
        '        if classification == UNKNOWN_ACTION:\n'
        '            raise CORE.Refusal(UNKNOWN_ACTION_REFUSED + ":" + intent["VERB"])\n',
        '        if False:\n'
        '            raise CORE.Refusal(UNKNOWN_ACTION_REFUSED + ":" + intent["VERB"])\n',
        "unknown_action", "UNKNOWN_VERB_LIFECYCLES",
    ),
    (
        "V04-MK-CALLER-FALLBACK", "CALLER_FALLBACK_AUTHORITY",
        "an unreachable owner produces a typed refusal, never a local answer",
        "caller_v04.py",
        '        except (FileNotFoundError, ConnectionRefusedError, PermissionError):\n'
        '            sock.close()\n'
        '            raise TransportRefusal(OWNER_UNAVAILABLE + ":CONNECT")\n',
        '        except (FileNotFoundError, ConnectionRefusedError, PermissionError):\n'
        '            sock.close()\n'
        '            raise _LocalFallback()\n',
        "caller_fallback", "FALLBACK_ANSWER_RETURNED",
    ),
    (
        "V04-MK-EVIDENCE-REGISTRY", "EVIDENCE_IDENTITY",
        "evidence identity comes from the owner store, not the document",
        "owner_service_v04.py",
        '        row = self._store.evidence(eid)\n'
        '        if row is None:\n'
        '            raise CORE.Refusal(EVIDENCE_UNKNOWN)\n'
        '        registered = json.loads(row["body_json"])\n',
        '        row = self._store.evidence(eid)\n'
        '        if row is None:\n'
        '            row = {"body_json": json.dumps(presented, sort_keys=True),\n'
        '                   "lifecycle_id": presented.get("LIFECYCLE_ID")}\n'
        '        registered = json.loads(row["body_json"])\n',
        "forged_evidence", "UNREGISTERED_EVIDENCE_ACCEPTED",
    ),
    (
        "V04-MK-EVIDENCE-FIELD-BIND", "EVIDENCE_FIELD_BINDING",
        "every registered field must match the presented document",
        "owner_service_v04.py",
        '        for field in sorted(registered.keys()):\n'
        '            if presented[field] != registered[field] \\\n'
        '                    or type(presented[field]) is not type(registered[field]):\n'
        '                raise CORE.Refusal(EVIDENCE_INVALID + ":FIELD:" + field)\n',
        '        for field in ("EVIDENCE_ID",):\n'
        '            if presented[field] != registered[field]:\n'
        '                raise CORE.Refusal(EVIDENCE_INVALID + ":FIELD:" + field)\n',
        "evidence_field_binding", "MUTATED_FIELD_ACCEPT_COUNT",
    ),
    (
        "V04-MK-EVIDENCE-TIME-BAND", "EVIDENCE_TIME_BAND",
        "evidence timestamps are real dates inside the trusted band",
        "core_v04.py",
        '        datetime.datetime(year, month, day, hour, minute, second)\n'
        '    except ValueError:\n'
        '        return False\n',
        '        pass\n'
        '    except ValueError:\n'
        '        return False\n',
        "evidence_time_band", "IMPOSSIBLE_DATE",
    ),
    (
        "V04-MK-EVIDENCE-CLOCK-BAND", "EVIDENCE_TIME_BAND",
        "evidence timestamps lie inside the trusted clock band",
        "owner_service_v04.py",
        '    return TRUSTED_CLOCK_MIN_YEAR <= int(ts[0:4]) <= TRUSTED_CLOCK_MAX_YEAR\n',
        '    return True\n',
        "evidence_time_band", "OUT_OF_BAND_HIGH",
    ),
    (
        "V04-MK-EVIDENCE-PROMOTION", "EVIDENCE_PROMOTION",
        "GUI evidence can never become GDM authority",
        "owner_service_v04.py",
        '        raise CORE.Refusal(EVIDENCE_PROMOTION_REFUSED + ":GUI_EVIDENCE_"\n'
        '                           "IS_NOT_GDM_AUTHORITY")\n',
        '        return {"PROMOTED": True, "GDM_AUTHORITY": True}\n',
        "evidence_promotion", "EVIDENCE_PROMOTED",
    ),
    (
        "V04-MK-EVIDENCE-PAIR-ORDER", "EVIDENCE_PAIR_BINDING",
        "a BEFORE/AFTER pair binds phase, identity and strict ordering",
        "owner_service_v04.py",
        '        if before["PHASE"] != BEFORE or after["PHASE"] != AFTER:\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":PHASE")\n'
        '        if before["ACTION_ID"] != action_id or after["ACTION_ID"] != action_id:\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":ACTION_ID")\n'
        '        if before["LIFECYCLE_ID"] != after["LIFECYCLE_ID"]:\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":LIFECYCLE_ID")\n'
        '        if before["TARGET_IDENTITY"] != after["TARGET_IDENTITY"]:\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":TARGET_IDENTITY")\n'
        '        if before["INTENT_FINGERPRINT"] != after["INTENT_FINGERPRINT"]:\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":FINGERPRINT")\n'
        '        if not (CORE.exact_int(before["EVIDENCE_SEQ"])\n'
        '                and CORE.exact_int(after["EVIDENCE_SEQ"])\n'
        '                and before["EVIDENCE_SEQ"] < after["EVIDENCE_SEQ"]):\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":SEQ_ORDER")\n'
        '        if not (CORE.exact_int(before["STATE_VERSION"])\n'
        '                and CORE.exact_int(after["STATE_VERSION"])\n'
        '                and before["STATE_VERSION"] < after["STATE_VERSION"]):\n'
        '            raise CORE.Refusal(EVIDENCE_PAIR_INCOMPLETE + ":VERSION_ORDER")\n',
        '        pass\n',
        "evidence_pair_edge", "REVERSED_PAIR_ACCEPTED",
    ),
    (
        "V04-MK-IPC-RESPONSE-SEQ", "IPC_RESPONSE_SEQUENCE",
        "response sequences are type-checked and strictly monotonic",
        "wire_v04.py",
        '    if not CORE.exact_int(envelope["SEQ"]):\n'
        '        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SEQ_TYPE")\n'
        '    if envelope["SEQ"] <= min_seq:\n'
        '        raise CORE.Refusal(ENVELOPE_INVALID + ":RESPONSE_SEQ_NOT_MONOTONIC")\n',
        '    pass\n',
        "ipc_response_sequence", "LOW_SEQ_RESPONSE_ACCEPTED",
    ),
    (
        "V04-MK-IPC-DUPLICATE-MEMBER", "IPC_WIRE_AMBIGUITY",
        "duplicate JSON members are refused, not resolved last-key",
        "wire_v04.py",
        '        obj = json.loads(text, object_pairs_hook=_no_duplicate_pairs)\n',
        '        obj = json.loads(text)\n',
        "ipc_duplicate_member", "DUPLICATE_MEMBER_ACCEPTED",
    ),
    (
        "V04-MK-IPC-READ-DEADLINE", "IPC_DEADLINE_AND_LIVENESS",
        "every read is bounded by a monotonic deadline",
        "wire_v04.py",
        '        rem = deadline.remaining()\n'
        '        if rem <= 0:\n'
        '            raise CORE.Refusal(DEADLINE_EXCEEDED + ":READ")\n'
        '        sock.settimeout(rem)\n',
        '        sock.settimeout(None)\n',
        "ipc_read_deadline", "TRUNCATED_FRAME_BOUNDED",
    ),
    (
        "V04-MK-IPC-CLIENT-DEADLINE", "IPC_DEADLINE_AND_LIVENESS",
        "a silent peer produces a typed timeout, not a hang",
        "caller_v04.py",
        '        deadline = WIRE.Deadline(self._deadline_s)\n',
        '        deadline = WIRE.Deadline(3600.0)\n',
        "silent_peer", "SILENT_PEER_BOUNDED",
    ),
    (
        "V04-MK-IPC-REQUEST-MAC", "IPC_AUTHENTICATION",
        "an unauthenticated request reaches no authority operation",
        "wire_v04.py",
        '    if not CORE.mac_equal(envelope["MAC"], _mac_over(envelope, session_key)):\n'
        '        raise CORE.Refusal(MAC_INVALID)\n'
        '    return envelope\n',
        '    return envelope\n',
        "ipc_request_mac", "FORGED_MAC_ACCEPTED",
    ),
    (
        "V04-MK-IPC-REPLAY-CACHE", "IPC_REPLAY_AND_EPOCH",
        "a replayed request id is refused",
        "owner_service_v04.py",
        '        if envelope["RID"] in self._spent_nonces:\n'
        '            raise CORE.Refusal(SESSION_REPLAY)\n',
        '        if False:\n'
        '            raise CORE.Refusal(SESSION_REPLAY)\n',
        "ipc_replay", "REPLAYED_RID_ACCEPTED",
    ),
    (
        "V04-MK-IPC-EPOCH-BIND", "IPC_REPLAY_AND_EPOCH",
        "an owner restart invalidates the old session epoch",
        "owner_service_v04.py",
        '        if envelope["EPOCH"] != self._epoch:\n'
        '            # owner restart rotated the epoch: the old session is invalid\n'
        '            raise CORE.Refusal(WIRE.ENVELOPE_INVALID + ":EPOCH_STALE")\n',
        '        if False:\n'
        '            raise CORE.Refusal(WIRE.ENVELOPE_INVALID + ":EPOCH_STALE")\n',
        "ipc_replay", "STALE_EPOCH_ACCEPTED",
    ),
)

# ---------------------------------------------------------------------------
# Measured redundancy.
#
# These mutants remove a REAL guard, but a sibling guard independently enforces
# the same outcome, so a single-point mutation cannot demonstrate a bypass.
# They are executed and scored like any other mutant and reported with the
# sibling that masks them. They are NOT counted toward qualified security
# coverage, and they are not quietly deleted either: an unreported survivor and
# an unreported redundancy are the same failure of evidence.

REDUNDANT_BY_DESIGN = (
    (
        "V04-MK-STORE-QUARANTINE", "STORE_QUARANTINE",
        "a quarantined store serves no mutating operation",
        "store_v04.py",
        '        if self._quarantined:\n'
        '            raise CORE.Refusal(STORE_POISONED + ":" + self._quarantined)\n',
        '        if False:\n'
        '            raise CORE.Refusal(STORE_POISONED + ":" + self._quarantined)\n',
        "quarantine_enforced", "QUARANTINED_STORE_SERVED_MUTATION",
    ),
    (
        "V04-MK-TRANSITION-EDGE", "LIFECYCLE_STATE_AND_VERSION",
        "the service-owned legal edge table is consulted",
        "owner_service_v04.py",
        '        if post not in _LEGAL_EDGES.get(pre, ()):\n'
        '            raise CORE.Refusal(ILLEGAL_TRANSITION + ":" + pre + "->" + post)\n',
        '        if False:\n'
        '            raise CORE.Refusal(ILLEGAL_TRANSITION + ":" + pre + "->" + post)\n',
        "state_precondition", "SKIPPED_TO_EXECUTED",
    ),
)

REDUNDANCY_NOTES = {
    "V04-MK-STORE-QUARANTINE":
        "masked by the external witness: a store that is unhealthy is also "
        "not fresh, so verify_freshness refuses the transaction even with "
        "require_healthy() removed. The witness is the load-bearing gate; "
        "require_healthy is an early typed refusal.",
    "V04-MK-TRANSITION-EDGE":
        "masked by the per-operation state preconditions, which independently "
        "require the exact prior state for every edge. This is the v0.3 "
        "V03-MK-TRANSITION-GRAPH finding, re-measured with an isolation-grade "
        "probe and unchanged: the edge table is a second, non-load-bearing "
        "gate on the lifecycle path. It IS load-bearing for evidence, where "
        "V04-MK-EVIDENCE-PAIR-ORDER scores a qualified kill.",
}

# The caller-fallback mutant needs a local fallback class to exist in the
# mutated image; it is appended to the mutated caller module only.
CALLER_FALLBACK_SHIM = '''


class _LocalFallback(Exception):
    """MUTANT ONLY: a local fallback authority path."""


def _patched_request(self, op, arg=None, idem=None):
    try:
        return _ORIGINAL_REQUEST(self, op, arg, idem)
    except _LocalFallback:
        # the defect under test: answer locally when the owner is unreachable
        if op == "LIVE_ACTION_PERMITTED":
            return {"VERB_ECHO_TYPE": "str", "LIVE_ACTION_PERMITTED": True}
        return {"EXECUTION_MODE": "SHADOW_MODE_ONLY",
                "PRODUCTION_AUTHORITY": "NO", "LOCAL_FALLBACK": True}


_ORIGINAL_REQUEST = OwnerClient.request
OwnerClient.request = _patched_request
'''

SHIMS = {"V04-MK-CALLER-FALLBACK": ("caller_v04.py", CALLER_FALLBACK_SHIM)}

# ---------------------------------------------------------------------------
# Registry provenance.
#
# Mutants that were RETARGETED during construction because the first target
# turned out not to be the load-bearing guard, or because the probe could not
# isolate the defence from a sibling. Recorded rather than silently rewritten:
# a registry that hides its own revisions cannot be audited.

REPLACEMENT_MUTATIONS = {
    "V04-MK-RELEASE-FILE-MANIFEST":
        "retargeted from release_manifest() to verify_release_image(): "
        "shortening the measurer also shortened the verifier's own baseline, "
        "so the mutant could not be observed.",
    "V04-MK-ENDPOINT-MODE":
        "widened to remove the umask AND the chmod: the chmod independently "
        "restored 0600, masking a umask-only mutation.",
    "V04-MK-COPIED-STORE":
        "retargeted from the pre-commit freshness re-check to the STARTUP "
        "freshness gate, which is the load-bearing one.",
    "V04-MK-WITNESS-KEY-CUSTODY":
        "retargeted to move the witness root inside the store directory, "
        "instead of a shim that corrupted the store and produced a battery "
        "error rather than an observation.",
    "V04-MK-IDEMPOTENCY":
        "retargeted from _transact's outbox check to the dispatcher's, which "
        "is the load-bearing republication gate.",
    "V04-MK-COMMIT-POINT":
        "anchor updated after the pre-commit audit, then RE-PROBED: removing "
        "the advance breaks the second operation, so the kill-recovery probe "
        "never reached its scenario and was being scored on an all-null "
        "observation. It now uses a probe whose scenario completes and which "
        "measures the mutant's actual effect - the store advancing without the "
        "witness.",
    "V04-MK-ATTEMPT-MARKER":
        "retargeted after the pre-commit audit: removing store.attempt() broke "
        "every mutating operation, so the probe's scenario never ran. It now "
        "mutates recovery's ATTEMPTED branch, which leaves the scenario "
        "reachable and measures the property the family actually claims.",
    "V04-MK-EVIDENCE-PAIR-ORDER":
        "widened from the PHASE check alone to the whole pair-ordering block: "
        "three independent checks caught a reversed pair, so a single-check "
        "mutation was contract-only.",
}

# Mutants MOVED OUT of the scored set into REDUNDANT_BY_DESIGN once measurement
# showed a sibling guard masks them. They are still executed and reported.
MUTATIONS_RECLASSIFIED_AS_REDUNDANT = (
    "V04-MK-STORE-QUARANTINE",
    "V04-MK-TRANSITION-EDGE",
)
