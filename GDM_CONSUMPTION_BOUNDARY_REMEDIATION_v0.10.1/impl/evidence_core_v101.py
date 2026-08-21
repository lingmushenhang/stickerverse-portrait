"""GDM v0.10 evidence trust core.

Binds the owner capability root, the immutable policy snapshot, the
authenticated external witness, the opaque verified snapshot, and the
transactional bundle store into ONE authority flow (handoff section 4).

Closes V10-EPOCH-001 here: a decision is an OWNER-ISSUED CAPABILITY carrying
a signed scope tuple (LEDGER_ID, LEDGER_SCHEMA, LEDGER_EPOCH, ACTION_SCOPE,
TARGET_TUPLE), and single-use spend is recorded DURABLY by the owner,
independent of any one epoch's event file. A decision issued or spent for
epoch N is rejected in epoch N+1.
"""

import owner_capability_v101 as OC
import parser_v101 as PARSE
import policy_v101 as POL
import snapshot_v101 as SNAP
import witness_v101 as WIT

_SEALED = OC.sealed_interface()

LEDGER_SCHEMA = "GDM_V10_LEDGER/1"

DECISION_CAPABILITY_INVALID = "DECISION_CAPABILITY_INVALID"
DECISION_SCOPE_MISMATCH = "DECISION_SCOPE_MISMATCH"
DECISION_REPLAY_CROSS_EPOCH = "DECISION_REPLAY_CROSS_EPOCH"
DECISION_ALREADY_CONSUMED = "DECISION_ALREADY_CONSUMED"
EVENT_ENVELOPE_INVALID = "EVENT_ENVELOPE_INVALID"
CLOCK_SKEW_EXCEEDED = "CLOCK_SKEW_EXCEEDED"
BOUNDARY_STATE_TAMPERED = "BOUNDARY_STATE_TAMPERED"
COMMIT_POST_READBACK_MISMATCH = "COMMIT_POST_READBACK_MISMATCH"
COMMIT_POST_WITNESS_MISMATCH = "COMMIT_POST_WITNESS_MISMATCH"

AUTHORITY_EFFECT_NONE = "NONE"

EVENT_KEYS = ("EVENT_ID", "EVENT_TYPE", "ACTOR_ID", "ACTOR_ROLE", "AT",
              "RECORDED_AT", "REQUEST_ID", "LEDGER_ID", "LEDGER_SCHEMA",
              "LEDGER_EPOCH", "DECISION_SCOPE_DIGEST", "POLICY_DIGEST",
              "CANONICAL_REF", "PAYLOAD", "PREV_EVENT_DIGEST", "EVENT_DIGEST")


def branch_of(target_tuple):
    """The branch component of a TARGET_TUPLE ("repo|branch")."""
    if type(target_tuple) is not str or "|" not in target_tuple:
        return None
    branch = target_tuple.rsplit("|", 1)[1]
    return branch or None


def resolve_canonical_ref(policy, scope, payload):
    """v0.10.1 correction for finding F08.

    In v0.10 `PolicySnapshot.canonical_ref` existed and was FROZEN, but no
    authority phase ever called it and `CANONICAL_REF_MISMATCH` was never
    produced anywhere -- the rule the handoff requires was dead code. Here it
    becomes a real precondition: the ref is DERIVED by the sealed rule from
    the decision's own scope, any caller-declared REMOTE_REF must equal it,
    and the derived value is bound into the event envelope so the digest
    covers it. Returns (ref, findings)."""
    branch = branch_of(scope.get("TARGET_TUPLE"))
    if branch is None:
        return None, [POL.CANONICAL_REF_MISMATCH + ":TARGET_TUPLE"]
    derived = policy.canonical_ref(branch)
    if derived is None:
        return None, [POL.CANONICAL_REF_MISMATCH + ":RULE"]
    declared = payload.get("REMOTE_REF") if type(payload) is dict else None
    if declared is not None and declared != derived:
        return None, [POL.CANONICAL_REF_MISMATCH + ":DECLARED"]
    return derived, []


def event_digest(envelope):
    """Commit to the COMPLETE envelope (the v0.8 lesson: no omitted field)."""
    body = dict(envelope)
    body.pop("EVENT_DIGEST", None)
    return OC._h("GDM-V10-EVENT", OC._canonical(body))


def verify_decision(decision_attestation, verification_capability, authority,
                    policy_snapshot, expect_ledger_id, expect_epoch,
                    expect_action_scope, expect_target_tuple):
    """Total decision-capability check. Returns (scope_body, findings).

    Every scope field is compared independently so QA can see the EXACT
    changed field (V10-EPOCH-04). Cross-epoch use is rejected both by scope
    comparison and by the durable owner spend record (V10-EPOCH-01)."""
    try:
        cap = verification_capability
        if not _SEALED.owner_minted_capability(cap):
            return None, [POL.VERIFIER_INPUT_INVALID]
        ok, reason = cap.verify_attestation(decision_attestation,
                                            OC.DECISION_DOMAIN)
        if not ok:
            return None, [DECISION_CAPABILITY_INVALID + ":" + str(reason)]
        body = decision_attestation.body()
        shape = PARSE.exact_keys(body, ("DECISION_ID", "DECISION_NONCE",
                                        "LEDGER_ID", "LEDGER_SCHEMA",
                                        "LEDGER_EPOCH", "ACTION_SCOPE",
                                        "TARGET_TUPLE", "ROOT_KEY_ID",
                                        "SCHEMA"))
        if shape:
            return None, [DECISION_CAPABILITY_INVALID + ":SHAPE"]
        typed = PARSE.exact_types(body, {"DECISION_ID": str,
                                         "DECISION_NONCE": str,
                                         "LEDGER_ID": str,
                                         "LEDGER_SCHEMA": str,
                                         "LEDGER_EPOCH": int,
                                         "ACTION_SCOPE": str})
        if typed:
            return None, [DECISION_CAPABILITY_INVALID + ":" + typed[0]]
        for field, expected in (("LEDGER_ID", expect_ledger_id),
                                ("LEDGER_SCHEMA", LEDGER_SCHEMA),
                                ("LEDGER_EPOCH", expect_epoch),
                                ("ACTION_SCOPE", expect_action_scope),
                                ("TARGET_TUPLE", expect_target_tuple)):
            if body.get(field) != expected:
                if field == "LEDGER_EPOCH":
                    return None, [DECISION_REPLAY_CROSS_EPOCH]
                return None, [DECISION_SCOPE_MISMATCH + ":" + field]
        # the policy snapshot governing this operation must be the same
        # ledger/epoch the decision was issued for
        if (policy_snapshot.ledger_id != expect_ledger_id
                or policy_snapshot.ledger_epoch != expect_epoch):
            return None, [DECISION_SCOPE_MISMATCH + ":POLICY_SCOPE"]
        # durable, cross-epoch-file single-use spend record
        if authority.is_spent(decision_attestation):
            return None, [DECISION_ALREADY_CONSUMED]
        return body, []
    except Exception:
        return None, [DECISION_CAPABILITY_INVALID + ":CONTAINED"]


class WitnessedLedgerWriter(object):
    """Transactional append. Every append is one owner transaction.

    On ANY failure: memory unchanged, disk unchanged, witness unchanged
    (mission requirement 5)."""

    def __init__(self, ledger_id, epoch, authority, witness_service, store):
        self._ledger_id = ledger_id
        self._epoch = epoch
        self._authority = authority
        self._witness = witness_service
        self._store = store
        self._events = []           # in-memory authoritative state
        self._version = 0
        self._published_digest = None

    # -- state fingerprints (handoff 5.5) ----------------------------------

    def memory_fingerprint(self):
        return OC._h("GDM-V10-MEM-FP", OC._canonical({
            "EVENTS": self._events,
            "VERSION": self._version,
            "PUBLISHED": self._published_digest,
        }))

    def authoritative_state_fingerprint(self):
        """Memory + durable store + owner witness, in one value."""
        return OC._h("GDM-V10-AUTH-FP", OC._canonical({
            "MEMORY": self.memory_fingerprint(),
            "STORE": self._store.fingerprint(),
            "WITNESS": self._witness.head_fingerprint(self._ledger_id,
                                                      self._epoch),
        }))

    def _prev_digest(self):
        return self._events[-1]["EVENT_DIGEST"] if self._events else None

    def _bundle_files(self, events, policy_digest):
        checkpoint_body = {
            "LEDGER_ID": self._ledger_id,
            "LEDGER_SCHEMA": LEDGER_SCHEMA,
            "LEDGER_EPOCH": self._epoch,
            "EVENT_COUNT": len(events),
            "HEAD_EVENT_DIGEST": events[-1]["EVENT_DIGEST"] if events
                                 else None,
            "POLICY_DIGEST": policy_digest,
        }
        checkpoint_digest = OC._h(OC.CHECKPOINT_DOMAIN,
                                  OC._canonical(checkpoint_body))
        checkpoint = dict(checkpoint_body)
        checkpoint["CHECKPOINT_DIGEST"] = checkpoint_digest
        anchor = {
            "CHECKPOINT_DIGEST": checkpoint_digest,
            "SIGNATURE": self._authority.sign_checkpoint(checkpoint_digest),
            "ROOT_KEY_ID": self._authority.key_id,
        }
        return {
            "events.json": OC._canonical(events),
            "checkpoint.json": OC._canonical(checkpoint),
            "anchor.json": OC._canonical(anchor),
        }

    def append_event(self, event_type, event_id, decision_attestation,
                     actor_id, actor_role, at, recorded_at, request_id,
                     payload, policy_attestation, verification_capability):
        """One transaction. Returns (ok, findings).

        Nothing is mutated until step 8/9; every earlier failure returns with
        memory, disk and witness at their pre-call values."""
        pre = self.authoritative_state_fingerprint()

        def fail(findings):
            # roll back anything staged, then assert nothing moved
            self._witness.abort(self._ledger_id, self._epoch)
            self._store.discard_version(self._version + 1)
            self._store.clear_prepared()
            if self.authoritative_state_fingerprint() != pre:
                return False, findings + [BOUNDARY_STATE_TAMPERED]
            return False, findings

        try:
            # --- 1 VALIDATE -------------------------------------------------
            policy, findings = POL.open_policy(policy_attestation,
                                               verification_capability)
            if findings:
                return fail(findings)
            if not policy.assert_intact():
                return fail([POL.POLICY_FREEZE_TAMPERED])
            scope, findings = verify_decision(
                decision_attestation, verification_capability,
                self._authority, policy, self._ledger_id, self._epoch,
                payload.get("ACTION_SCOPE"), payload.get("TARGET_TUPLE"))
            if findings:
                return fail(findings)
            for value in (at, recorded_at):
                if POL.parse_canonical_utc(value) is None:
                    return fail([EVENT_ENVELOPE_INVALID + ":TIMESTAMP"])
            now = POL.parse_canonical_utc(policy.trusted_now)
            skew = (POL.parse_canonical_utc(recorded_at) - now).total_seconds()
            if skew > policy.max_future_skew_seconds:
                return fail([CLOCK_SKEW_EXCEEDED])
            if type(event_id) is not str or not event_id:
                return fail([EVENT_ENVELOPE_INVALID + ":EVENT_ID"])
            for existing in self._events:
                if existing["EVENT_ID"] == event_id:
                    return fail([EVENT_ENVELOPE_INVALID + ":DUPLICATE_ID"])
                if existing["REQUEST_ID"] == request_id:
                    return fail([EVENT_ENVELOPE_INVALID + ":DUPLICATE_REQUEST"])

            canonical_ref, findings = resolve_canonical_ref(
                policy, scope, payload)
            if findings:
                return fail(findings)

            envelope = {
                "EVENT_ID": event_id, "EVENT_TYPE": event_type,
                "ACTOR_ID": actor_id, "ACTOR_ROLE": actor_role,
                "AT": at, "RECORDED_AT": recorded_at,
                "REQUEST_ID": request_id,
                "LEDGER_ID": self._ledger_id,
                "LEDGER_SCHEMA": LEDGER_SCHEMA,
                "LEDGER_EPOCH": self._epoch,
                "DECISION_SCOPE_DIGEST": OC.decision_scope_digest(scope),
                "POLICY_DIGEST": policy.policy_digest,
                "CANONICAL_REF": canonical_ref,
                "PAYLOAD": OC.thaw(payload),
                "PREV_EVENT_DIGEST": self._prev_digest(),
            }
            envelope["EVENT_DIGEST"] = event_digest(envelope)
            candidate = list(self._events) + [envelope]

            # --- 2 STAGE ----------------------------------------------------
            version = self._version + 1
            files = self._bundle_files(candidate, policy.policy_digest)
            digest, findings = self._store.stage(version, files)
            if findings:
                return fail(findings)

            # --- 3 PREPARE --------------------------------------------------
            ok, findings = self._store.prepare({
                "COMMIT_VERSION": version, "BUNDLE_DIGEST": digest,
                "LEDGER_ID": self._ledger_id, "LEDGER_EPOCH": self._epoch,
                "POLICY_DIGEST": policy.policy_digest,
                "EVENT_COUNT": len(candidate),
            })
            if not ok:
                return fail(findings)

            # --- 4 RESERVE (a reservation is NOT a head) --------------------
            head = self._witness._load_head(self._ledger_id, self._epoch)
            prev_head = None if head in (None, "CORRUPT") \
                else head["HEAD_DIGEST"]
            reservation, findings = self._witness.reserve(
                self._ledger_id, LEDGER_SCHEMA, self._epoch, digest,
                len(candidate), prev_head)
            if findings:
                return fail(findings)

            # --- 5 DURABLE COMMIT -------------------------------------------
            ok, findings = self._store.durable_commit(version)
            if not ok:
                return fail(findings)

            # --- 6 READBACK of the EXACT bundle -----------------------------
            ok, findings = self._store.readback_matches(version, digest)
            if not ok:
                return fail(findings)

            # --- 7 WITNESS COMMIT: the atomic decision point ----------------
            ok, findings = self._witness.commit(reservation)
            if not ok:
                return fail(findings)

            # --- 8 PROMOTE (recoverable past this line: roll forward) -------
            ok, findings = self._store.promote(version)
            if not ok:
                outcome, rfindings = self._store.recover(
                    self._witness, self._ledger_id, self._epoch)
                if outcome != "ROLLED_FORWARD":
                    return False, findings + rfindings
            # --- 8b POST-COMMIT COMPARISON (v0.10.1 correction for F10) ---
            # v0.10 re-opened the bundle at step 6, BEFORE the witness commit
            # decided the transaction, and published memory afterwards with no
            # further comparison. The handoff requires publishing "only after
            # the committed bundle and owner witness have been re-opened,
            # compared, and matched". Both are re-read here, after the commit
            # and after the pointer promotion.
            if self._store.active_version() != version:
                return fail([BOUNDARY_STATE_TAMPERED + ":ACTIVE_VERSION"])
            if self._store.bundle_digest(version) != digest:
                return fail([COMMIT_POST_READBACK_MISMATCH])
            committed_head = self._witness._load_head(self._ledger_id,
                                                      self._epoch)
            if committed_head in (None, "CORRUPT") \
                    or committed_head.get("HEAD_DIGEST") != digest \
                    or committed_head.get("EVENT_COUNT") != len(candidate) \
                    or committed_head.get("STATE") != "COMMITTED":
                return fail([COMMIT_POST_WITNESS_MISMATCH])
            self._store.clear_prepared()

            # --- 9 PUBLISH in-memory state ONLY now -------------------------
            self._events = candidate
            self._version = version
            self._published_digest = digest
            # durable spend of the single-use decision capability
            self._authority.record_spend(decision_attestation)
            return True, []
        except Exception:
            return fail(["APPEND_CONTAINED"])

    # -- verified load ------------------------------------------------------

    def snapshot_handle(self, policy_attestation, verification_capability,
                        observed_at):
        return verify_and_load(self._store, self._witness, self._authority,
                               self._ledger_id, self._epoch,
                               policy_attestation, verification_capability,
                               observed_at)


def verify_and_load(store, witness_service, authority, ledger_id, epoch,
                    policy_attestation, verification_capability, observed_at):
    """Verify the committed bundle and issue an OPAQUE snapshot handle.

    Returns (report, handle_or_None). Total: never raises.

    `structurally_verified` means the mechanism is sound. `acceptable` means
    the OWNER has decided. Under the standing CEO record these are different
    answers and v0.10 keeps both visible, so no Builder green can substitute
    for a CEO ruling (V10-KC-01)."""
    report = {
        "status": "UNKNOWN",
        "authenticated": False,
        "structurally_verified": False,
        "acceptable": False,
        "findings": [],
        "AUTHORITY_EFFECT": AUTHORITY_EFFECT_NONE,
        "LIVE_GDM_AUTHORITY_BINDING": "BLOCKED",
        "ROOT_AUTHORITY_PROVENANCE_GAP": "YES",
        "P4": "FROZEN",
        "WITNESS_PRODUCTION_AUTHORITY": "NO",
        "snapshot_digest": None,
    }
    try:
        policy, findings = POL.open_policy(policy_attestation,
                                           verification_capability)
        if findings:
            report["findings"] = findings
            report["status"] = "REJECT"
            return report, None
        if not policy.assert_intact():
            report["findings"] = [POL.POLICY_FREEZE_TAMPERED]
            report["status"] = "REJECT"
            return report, None
        report["policy_digest"] = policy.policy_digest
        report["WITNESS_PRODUCTION_AUTHORITY"] = \
            policy.witness_production_authority

        version = store.active_version()
        if version is None:
            report["findings"] = [BUNDLE_MISSING_FINDING]
            report["status"] = "REJECT"
            return report, None
        bundle, findings = store.read_bundle(version)
        if findings:
            report["findings"] = findings
            report["status"] = "REJECT"
            return report, None
        digest = store.bundle_digest(version)
        if digest is None:
            report["findings"] = ["BUNDLE_UNREADABLE"]
            report["status"] = "REJECT"
            return report, None

        # --- anchor signature over the checkpoint ---------------------------
        checkpoint, anchor = bundle["CHECKPOINT"], bundle["ANCHOR"]
        body = dict(checkpoint)
        body.pop("CHECKPOINT_DIGEST", None)
        recomputed = OC._h(OC.CHECKPOINT_DOMAIN, OC._canonical(body))
        if recomputed != checkpoint.get("CHECKPOINT_DIGEST"):
            report["findings"] = ["CHECKPOINT_DIGEST_MISMATCH"]
            report["status"] = "REJECT"
            return report, None
        if anchor.get("CHECKPOINT_DIGEST") != recomputed:
            report["findings"] = ["ANCHOR_CHECKPOINT_MISMATCH"]
            report["status"] = "REJECT"
            return report, None
        if not verification_capability.verify_checkpoint(
                recomputed, anchor.get("SIGNATURE")):
            report["findings"] = ["ANCHOR_SIGNATURE_INVALID"]
            report["status"] = "REJECT"
            return report, None
        report["authenticated"] = True

        # --- event chain over the EXACT persisted bytes ---------------------
        events = bundle["EVENTS"]
        prev = None
        for index, envelope in enumerate(events):
            shape = PARSE.exact_keys(envelope, EVENT_KEYS)
            if shape:
                report["findings"] = ["EVENT_SHAPE_INVALID:%d" % index]
                report["status"] = "REJECT"
                return report, None
            if envelope["PREV_EVENT_DIGEST"] != prev:
                report["findings"] = ["EVENT_CHAIN_BROKEN:%d" % index]
                report["status"] = "REJECT"
                return report, None
            if event_digest(envelope) != envelope["EVENT_DIGEST"]:
                report["findings"] = ["EVENT_DIGEST_MISMATCH:%d" % index]
                report["status"] = "REJECT"
                return report, None
            if envelope["LEDGER_EPOCH"] != epoch:
                report["findings"] = ["EVENT_EPOCH_MISMATCH:%d" % index]
                report["status"] = "REJECT"
                return report, None
            if envelope["POLICY_DIGEST"] != policy.policy_digest:
                report["findings"] = ["EVENT_POLICY_DIGEST_MISMATCH:%d"
                                      % index]
                report["status"] = "REJECT"
                return report, None
            # the frozen canonical-ref rule is re-applied on the READ path
            # too, so a persisted ref that the rule would not produce is
            # rejected (F08)
            declared_ref = envelope["CANONICAL_REF"]
            payload = envelope["PAYLOAD"]
            target = payload.get("TARGET_TUPLE") \
                if type(payload) is dict else None
            expected_ref = policy.canonical_ref(branch_of(target) or "")
            if declared_ref != expected_ref:
                report["findings"] = [POL.CANONICAL_REF_MISMATCH + ":%d"
                                      % index]
                report["status"] = "REJECT"
                return report, None
            prev = envelope["EVENT_DIGEST"]
        if checkpoint.get("EVENT_COUNT") != len(events) \
                or checkpoint.get("HEAD_EVENT_DIGEST") != prev:
            report["findings"] = ["CHECKPOINT_COVERAGE_MISMATCH"]
            report["status"] = "REJECT"
            return report, None

        # --- MANDATORY external current-head binding ------------------------
        witness = witness_service.current_head_attestation(
            ledger_id, epoch, observed_at)
        if witness is None:
            report["findings"] = [WIT.WITNESS_UNAVAILABLE]
            report["status"] = "UNKNOWN"
            return report, None
        # Bind the predecessor link conjunctively WHEN the predecessor
        # bundle is still retained; when it has been pruned, verify_witness
        # still enforces the structural chain rules (generation-1 has no
        # predecessor, later generations need a well-formed non-self link).
        if version > 1:
            expected_prev = store.bundle_digest(version - 1)
            if expected_prev is None:
                expected_prev = "UNBOUND"
        else:
            expected_prev = None
        wfindings = WIT.verify_witness(
            witness, verification_capability, ledger_id, LEDGER_SCHEMA,
            epoch, digest, len(events), expected_prev)
        if wfindings:
            report["findings"] = wfindings
            report["status"] = "REJECT"
            return report, None

        # --- structurally verified ------------------------------------------
        report["structurally_verified"] = True
        report["status"] = "VERIFIED"

        witness_body = witness.body()
        record = {
            "LEDGER_ID": ledger_id,
            "LEDGER_SCHEMA": LEDGER_SCHEMA,
            "LEDGER_EPOCH": epoch,
            "COMMIT_VERSION": version,
            "BUNDLE_DIGEST": digest,
            "EVENT_STREAM": events,
            "EVENT_COUNT": len(events),
            "POLICY_DIGEST": policy.policy_digest,
            "WITNESS_BINDING": {
                "GENERATION": witness_body["GENERATION"],
                "HEAD_DIGEST": witness_body["HEAD_DIGEST"],
                "PROVIDER_ID": witness_body["PROVIDER_ID"],
                "EVENT_COUNT": witness_body["EVENT_COUNT"],
            },
        }
        handle = SNAP.issue(record)
        report["snapshot_digest"] = SNAP.snapshot_digest(handle)

        # --- OWNER ACCEPTANCE: a separate gate, decided only by the CEO -----
        blockers = policy.custody_blockers()
        report["findings"] = list(blockers)
        report["acceptable"] = (report["structurally_verified"]
                                and not blockers)
        return report, handle
    except Exception:
        report["findings"] = ["VERIFY_CONTAINED"]
        report["status"] = "UNKNOWN"
        return report, None


BUNDLE_MISSING_FINDING = "BUNDLE_MISSING"
