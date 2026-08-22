"""v0.11 evidence writer: the irreversible-commit transaction. REFERENCE_PROCESS_ONLY.

This module owns the S0..S8 walk that the Codex handoff specifies, and
nothing else. It holds no key, derives no canonical ref, and reaches no
acceptance verdict; each of those arrives as a signed decision from the
external trust root and is verified here.

THE RULE THAT v0.10.1 DID NOT HAVE
----------------------------------
There is exactly one irreversible line, at WITNESS_COMMITTED.

  * Before it, a failure rolls back and PROVES the exact prior fingerprint.
  * At or after it, rollback is not attempted, not permitted by the journal,
    and not accepted by the trust root. The transaction either rolls forward
    the exact authenticated candidate or is durably QUARANTINED and
    consumption stops.

QA-F05 failed because a single `fail()` helper ran on both sides of that
line. Here the two paths are different functions with different preconditions
and there is no code path from the post-witness side into the pre-witness
one.

MIXED STATE IS NEVER CONSUMABLE
-------------------------------
`consumable_state()` compares persisted, memory, and witness fingerprints and
refuses on any divergence. The witness half of that comparison is fetched
from the trust-root process, so a caller-side attacker cannot make the three
agree by editing the two it can reach (taxonomy Failure B: the shipped
v0.10.1 fixture compared only presence of active version and head, and passed
a divergent state).
"""

import json
import os
import uuid

import bundle_store_v011 as STORE
import parser_v011 as PARSE
import trust_root_client_v011 as TRC
import txn_journal_v011 as TXN

LEDGER_SCHEMA = "GDM_V0_11_LEDGER/1"

DECISION_DOMAIN = "GDM-V011-DECISION"
RESERVATION_DOMAIN = "GDM-V011-RESERVATION"
WITNESS_HEAD_DOMAIN = "GDM-V011-WITNESS-HEAD"
ACCEPTANCE_DOMAIN = "GDM-V011-ACCEPTANCE"

DECISION_BINDING_MISMATCH = "DECISION_BINDING_MISMATCH"
DECISION_UNAVAILABLE = "DECISION_UNAVAILABLE"
EVENT_ENVELOPE_INVALID = "EVENT_ENVELOPE_INVALID"
BOUNDARY_STATE_TAMPERED = "BOUNDARY_STATE_TAMPERED"
COMMIT_POST_READBACK_MISMATCH = "COMMIT_POST_READBACK_MISMATCH"
COMMIT_POST_WITNESS_MISMATCH = "COMMIT_POST_WITNESS_MISMATCH"
PERSISTED_MEMORY_WITNESS_DIVERGENCE = "PERSISTED_MEMORY_WITNESS_DIVERGENCE"
RECONCILIATION_REQUIRED = "RECONCILIATION_REQUIRED"
QUARANTINED = "QUARANTINED"
ROLL_FORWARD_CANDIDATE_MISSING = "ROLL_FORWARD_CANDIDATE_MISSING"
ROLL_FORWARD_CANDIDATE_CORRUPT = "ROLL_FORWARD_CANDIDATE_CORRUPT"
CONSUMPTION_STOPPED = "CONSUMPTION_STOPPED"

OUTCOME_PUBLISHED = "PUBLISHED"
OUTCOME_ROLLED_BACK = "ROLLED_BACK"
OUTCOME_ROLLED_FORWARD = "ROLLED_FORWARD"
OUTCOME_QUARANTINED = "QUARANTINED"

TERMINAL_EXACT_PRIOR = "EXACT_PRIOR_COMPLETE"
TERMINAL_EXACT_NEW = "EXACT_NEW_COMPLETE"
TERMINAL_QUARANTINED = "EXPLICIT_QUARANTINE"
TERMINAL_PARTIAL = "PARTIAL_STATE"

TRIP_POINTS = (
    "AFTER_STAGE",
    "AFTER_PREPARE",
    "AFTER_RESERVE",
    "AFTER_DURABLE_COMMIT",
    "AFTER_PRE_WITNESS_READBACK",
    "AFTER_WITNESS_COMMIT",
    "AFTER_PROMOTE",
    "DURING_POST_READBACK",
    "AFTER_POST_READBACK",
    "BEFORE_PUBLISH",
)


class InjectedFault(Exception):
    """Raised by a FaultPlan trip point. Test-only, never raised in normal use."""


class FaultPlan(object):
    """Deterministic fault injection for the required transition tests.

    `raise_at` raises at the named trip point. `corrupt_at` rewrites the
    committed bundle's events.json in place at that point, which is how
    taxonomy Failure B (after-promote corruption) is reproduced."""

    __slots__ = ("raise_at", "corrupt_at", "exit_at", "delete_at", "tripped")

    def __init__(self, raise_at=None, corrupt_at=None, exit_at=None,
                 delete_at=None):
        self.raise_at = raise_at
        self.corrupt_at = corrupt_at
        self.exit_at = exit_at
        self.delete_at = delete_at
        self.tripped = []

    def trip(self, name, store=None, version=None):
        self.tripped.append(name)
        if self.corrupt_at == name and store is not None:
            path = os.path.join(store.root, "committed", str(version),
                                "events.json")
            if os.path.exists(path):
                with open(path, "wb") as stream:
                    stream.write(b'[{"EVENT_TYPE": "PUSH_TAMPERED"}]')
        if self.delete_at == name and store is not None:
            # Reproduces the exact v0.10.1 QA-F05 post-state: witness head
            # committed, new bundle gone, memory old. v0.10.1 called this a
            # rollback; the correct outcome is quarantine.
            store.discard_version(version, allow_committed=True)
        if self.exit_at == name:
            # Hard process death with no unwinding: the durability contract
            # must hold without any cleanup handler running.
            os._exit(97)
        if self.raise_at == name:
            raise InjectedFault(name)


_NULL_FAULT = FaultPlan()


class EvidenceWriter(object):
    """One ledger, one epoch, one durable transaction at a time."""

    def __init__(self, client, store, journal, ledger_id, epoch):
        self._client = client
        self._store = store
        self._journal = journal
        self._ledger_id = ledger_id
        self._epoch = epoch
        self._events = []
        self._version = 0
        self._published_digest = None

    # -- read-only views ----------------------------------------------------

    @property
    def events(self):
        return list(self._events)

    @property
    def version(self):
        return self._version

    def witness_head(self):
        """Authoritative witness head, read from the trust-root process.

        Verified against the trust-root public key before it is believed, so
        an in-process attacker cannot substitute a head."""
        ok, findings, result = self._client.call({
            "OP": "WITNESS_HEAD", "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch})
        if not ok:
            return None, findings
        envelope = result.get("HEAD")
        if envelope is None:
            return None, []
        body, findings = self._client.verify_envelope(envelope,
                                                      WITNESS_HEAD_DOMAIN)
        if findings:
            return None, findings
        return body, []

    def state_fingerprint(self):
        """The full persisted / memory / witness triple.

        Not a presence check. Each leg carries the value that would differ if
        that leg alone had moved."""
        head, head_findings = self.witness_head()
        active_version = self._store.active_version()
        return {
            "PERSISTED": {
                "ACTIVE_VERSION": active_version,
                "ACTIVE_RECORDED_DIGEST": self._store.active_recorded_digest(),
                "RECOMPUTED_DIGEST": (
                    None if active_version is None
                    else self._store.bundle_digest(active_version)),
                "PREPARED": self._store.prepared(),
            },
            "MEMORY": {
                "VERSION": self._version,
                "EVENT_COUNT": len(self._events),
                "PUBLISHED_DIGEST": self._published_digest,
            },
            "WITNESS": {
                "HEAD_DIGEST": None if head is None else head.get("HEAD_DIGEST"),
                "EVENT_COUNT": None if head is None else head.get("EVENT_COUNT"),
                "GENERATION": None if head is None else head.get("GENERATION"),
                "STATE": None if head is None else head.get("STATE"),
                "FINDINGS": head_findings,
            },
        }

    def consumable_state(self):
        """Returns (consumable, findings).

        A mixed witness/disk/memory state is never consumable -- it produces
        RECONCILIATION_REQUIRED, exactly as the handoff requires."""
        findings = []
        if self.quarantine_record() is not None:
            return False, [CONSUMPTION_STOPPED, QUARANTINED]
        unfinished = self._journal.unfinished_transactions()
        if unfinished:
            return False, [RECONCILIATION_REQUIRED + ":UNFINISHED"]
        fingerprint = self.state_fingerprint()
        persisted = fingerprint["PERSISTED"]
        memory = fingerprint["MEMORY"]
        witness = fingerprint["WITNESS"]
        if persisted["ACTIVE_VERSION"] is None and witness["HEAD_DIGEST"] is None \
                and memory["VERSION"] == 0 and memory["EVENT_COUNT"] == 0:
            return True, []          # the empty prior-complete state
        if persisted["ACTIVE_VERSION"] is None or witness["HEAD_DIGEST"] is None:
            findings.append(PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":ABSENT_LEG")
        else:
            if persisted["RECOMPUTED_DIGEST"] != persisted["ACTIVE_RECORDED_DIGEST"]:
                findings.append(COMMIT_POST_READBACK_MISMATCH)
            if persisted["RECOMPUTED_DIGEST"] != witness["HEAD_DIGEST"]:
                findings.append(PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":WITNESS")
            if memory["PUBLISHED_DIGEST"] != persisted["RECOMPUTED_DIGEST"]:
                findings.append(PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":MEMORY")
            if memory["VERSION"] != persisted["ACTIVE_VERSION"]:
                findings.append(PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":VERSION")
            if memory["EVENT_COUNT"] != witness["EVENT_COUNT"]:
                findings.append(PERSISTED_MEMORY_WITNESS_DIVERGENCE + ":COUNT")
        if persisted["PREPARED"] is not None:
            findings.append(RECONCILIATION_REQUIRED + ":PREPARED_RESIDUE")
        if findings:
            return False, [RECONCILIATION_REQUIRED] + findings
        return True, []

    def classify_terminal_state(self, prior_fingerprint):
        """EXACT_PRIOR / EXACT_NEW_COMPLETE / EXPLICIT_QUARANTINE / PARTIAL_STATE.

        FAILED_OPERATION_PARTIAL_STATE = 0 is asserted by the fault suite as
        "this never returns PARTIAL_STATE"."""
        if self.quarantine_record() is not None:
            return TERMINAL_QUARANTINED
        consumable, _findings = self.consumable_state()
        if not consumable:
            return TERMINAL_PARTIAL
        current = self.state_fingerprint()
        if _comparable(current) == _comparable(prior_fingerprint):
            return TERMINAL_EXACT_PRIOR
        return TERMINAL_EXACT_NEW

    # -- quarantine ---------------------------------------------------------

    def _quarantine_path(self):
        return os.path.join(self._store.root, "quarantine.json")

    def quarantine_record(self):
        path = self._quarantine_path()
        if not os.path.exists(path):
            return None
        try:
            with open(path, "rb") as stream:
                return json.loads(stream.read().decode("utf-8"))
        except Exception:
            return {"QUARANTINE": "UNREADABLE"}

    def _write_quarantine(self, txn_id, reason, detail):
        record = {
            "TXN_ID": txn_id,
            "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch,
            "REASON": reason,
            "DETAIL": detail,
            "CONSUMPTION": "STOPPED",
            "RESOLUTION_AUTHORITY": "HUMAN_CEO_OR_NEW_OWNER_DECISION",
        }
        directory = os.path.dirname(self._quarantine_path())
        temp = self._quarantine_path() + ".tmp"
        with open(temp, "wb") as stream:
            stream.write(json.dumps(record, sort_keys=True).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self._quarantine_path())
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return record

    # -- the transaction ----------------------------------------------------

    def append_event(self, event_type, event_id, actor_id, actor_role, at,
                     recorded_at, request_id, action_scope, target_tuple,
                     payload, fault=None):
        """Run one S0..S8 transaction. Returns (ok, findings, outcome).

        Total: every failure is a typed finding plus a terminal outcome. The
        only exception that escapes is a deliberate `os._exit` from a fault
        plan, which is the point of the process-kill tests."""
        fault = fault or _NULL_FAULT
        txn_id = uuid.uuid4().hex
        prior = self.state_fingerprint()
        version = self._version + 1
        recorded, findings = self._journal.record(
            txn_id, TXN.PRIOR_COMPLETE, {"PRIOR_VERSION": self._version})
        if not recorded:
            return False, findings, OUTCOME_ROLLED_BACK

        digest = None
        try:
            # --- S0 request an owner decision from the EXTERNAL trust root --
            request_digest, findings = PARSE.digest("GDM-V011-REQUEST", {
                "EVENT_ID": event_id, "EVENT_TYPE": event_type,
                "ACTOR_ID": actor_id, "ACTOR_ROLE": actor_role,
                "AT": at, "RECORDED_AT": recorded_at,
                "REQUEST_ID": request_id, "PAYLOAD": payload,
            })
            if findings:
                return self._rollback(txn_id, prior, version,
                                      [EVENT_ENVELOPE_INVALID] + findings)
            decision, findings = self._obtain_decision(
                txn_id, action_scope, target_tuple, request_digest)
            if findings:
                return self._rollback(txn_id, prior, version, findings)

            for value in (at, recorded_at):
                if type(value) is not str or not value:
                    return self._rollback(txn_id, prior, version,
                                          [EVENT_ENVELOPE_INVALID + ":TIMESTAMP"])
            for name, value in (("EVENT_ID", event_id),
                                ("EVENT_TYPE", event_type),
                                ("REQUEST_ID", request_id),
                                ("ACTOR_ID", actor_id),
                                ("ACTOR_ROLE", actor_role),
                                ("ACTION_SCOPE", action_scope),
                                ("TARGET_TUPLE", target_tuple)):
                # Exact `str`, non-empty. A subclass is refused too: the
                # envelope is about to be digested and persisted, and a
                # hostile `__eq__`/`__hash__` must never get that far.
                if type(value) is not str or not value:
                    return self._rollback(
                        txn_id, prior, version,
                        [EVENT_ENVELOPE_INVALID + ":" + name])
            for existing in self._events:
                if existing["EVENT_ID"] == event_id:
                    return self._rollback(
                        txn_id, prior, version,
                        [EVENT_ENVELOPE_INVALID + ":DUPLICATE_ID"])
                if existing["REQUEST_ID"] == request_id:
                    return self._rollback(
                        txn_id, prior, version,
                        [EVENT_ENVELOPE_INVALID + ":DUPLICATE_REQUEST"])

            envelope = {
                "EVENT_ID": event_id, "EVENT_TYPE": event_type,
                "ACTOR_ID": actor_id, "ACTOR_ROLE": actor_role,
                "AT": at, "RECORDED_AT": recorded_at,
                "REQUEST_ID": request_id,
                "LEDGER_ID": self._ledger_id,
                "LEDGER_SCHEMA": LEDGER_SCHEMA,
                "LEDGER_EPOCH": self._epoch,
                "DECISION_ID": decision["DECISION_ID"],
                "DECISION_SCOPE_DIGEST": decision["DECISION_SCOPE_DIGEST"],
                # NOT derived locally: taken from the signed decision (QA-F03)
                "CANONICAL_REF": decision["CANONICAL_REF"],
                "ROOT_KEY_ID": decision["ROOT_KEY_ID"],
                "PAYLOAD": payload,
                "PREV_EVENT_DIGEST": self._prev_digest(),
            }
            event_hex, findings = PARSE.event_digest(envelope)
            if findings:
                return self._rollback(txn_id, prior, version,
                                      [EVENT_ENVELOPE_INVALID] + findings)
            envelope["EVENT_DIGEST"] = event_hex
            candidate = list(self._events) + [envelope]

            # --- S1 STAGE ---------------------------------------------------
            files, findings = self._bundle_files(candidate, version, decision)
            if findings:
                return self._rollback(txn_id, prior, version, findings)
            digest, findings = self._store.stage(version, files)
            if findings:
                return self._rollback(txn_id, prior, version, findings)
            self._journal.record(txn_id, TXN.STAGED,
                                 {"VERSION": version, "BUNDLE_DIGEST": digest})
            fault.trip("AFTER_STAGE", self._store, version)

            # --- S2 PREPARE -------------------------------------------------
            ok, findings = self._store.prepare({
                "TXN_ID": txn_id, "COMMIT_VERSION": version,
                "BUNDLE_DIGEST": digest, "LEDGER_ID": self._ledger_id,
                "LEDGER_EPOCH": self._epoch,
                "DECISION_ID": decision["DECISION_ID"],
                "EVENT_COUNT": len(candidate)})
            if not ok:
                return self._rollback(txn_id, prior, version, findings)
            self._journal.record(txn_id, TXN.PREPARED, {"VERSION": version})
            fault.trip("AFTER_PREPARE", self._store, version)

            # --- S3 RESERVE (a reservation is NOT a head) -------------------
            reservation, findings = self._reserve(
                txn_id, digest, len(candidate))
            if findings:
                return self._rollback(txn_id, prior, version, findings)
            self._journal.record(txn_id, TXN.RESERVED,
                                 {"RESERVATION_ID": reservation["RESERVATION_ID"]})
            fault.trip("AFTER_RESERVE", self._store, version)

            # --- S4 DURABLE COMMIT ------------------------------------------
            ok, findings = self._store.durable_commit(version)
            if not ok:
                return self._rollback(txn_id, prior, version, findings)
            self._journal.record(txn_id, TXN.DURABLE_COMMITTED,
                                 {"VERSION": version})
            fault.trip("AFTER_DURABLE_COMMIT", self._store, version)

            # --- pre-witness exact readback ---------------------------------
            ok, findings = self._store.readback_matches(version, digest)
            if not ok:
                return self._rollback(txn_id, prior, version, findings)
            fault.trip("AFTER_PRE_WITNESS_READBACK", self._store, version)

            # === S5 WITNESS COMMIT: THE IRREVERSIBLE LINE ===================
            ok, findings, result = self._client.call({
                "OP": "WITNESS_COMMIT",
                "RESERVATION_ID": reservation["RESERVATION_ID"]})
            if not ok:
                # still pre-witness: the trust root did not record a head
                return self._rollback(txn_id, prior, version, findings)
            head, findings = self._client.verify_envelope(result["HEAD"],
                                                          WITNESS_HEAD_DOMAIN)
            if findings:
                # The head IS committed at the trust root even though we could
                # not verify the response, so this is NOT a rollback path.
                self._journal.record(txn_id, TXN.WITNESS_COMMITTED,
                                     {"VERIFY_FAILED": findings})
                return self._post_witness(txn_id, prior, version, digest,
                                          len(candidate), decision, candidate,
                                          findings, fault)
            self._journal.record(txn_id, TXN.WITNESS_COMMITTED, {
                "HEAD_DIGEST": head["HEAD_DIGEST"],
                "GENERATION": head["GENERATION"],
                "EVENT_COUNT": head["EVENT_COUNT"]})
            fault.trip("AFTER_WITNESS_COMMIT", self._store, version)

            # --- S6 PROMOTE -------------------------------------------------
            ok, findings = self._store.promote(version)
            if not ok:
                return self._post_witness(txn_id, prior, version, digest,
                                          len(candidate), decision, candidate,
                                          findings, fault)
            self._journal.record(txn_id, TXN.PROMOTED, {"VERSION": version})
            fault.trip("AFTER_PROMOTE", self._store, version)

            # --- S7 POST-COMMIT READBACK ------------------------------------
            fault.trip("DURING_POST_READBACK", self._store, version)
            findings = self._post_readback(version, digest, len(candidate))
            if findings:
                return self._post_witness(txn_id, prior, version, digest,
                                          len(candidate), decision, candidate,
                                          findings, fault)
            self._journal.record(txn_id, TXN.POST_READBACK_VERIFIED,
                                 {"VERSION": version})
            fault.trip("AFTER_POST_READBACK", self._store, version)

            # --- S8 PUBLISH (memory is a cache of a verified terminal state) -
            fault.trip("BEFORE_PUBLISH", self._store, version)
            ok, findings, _result = self._client.call({
                "OP": "SPEND_DECISION",
                "DECISION_ID": decision["DECISION_ID"],
                "LEDGER_EPOCH": self._epoch})
            if not ok:
                return self._post_witness(txn_id, prior, version, digest,
                                          len(candidate), decision, candidate,
                                          findings, fault)
            self._publish(candidate, version, digest)
            self._store.clear_prepared()
            self._journal.record(txn_id, TXN.PUBLISHED, {"VERSION": version})
            return True, [], OUTCOME_PUBLISHED

        except InjectedFault as fault_error:
            point = str(fault_error)
            state = self._journal.state_of(txn_id)
            if TXN.is_at_or_after_witness(state):
                return self._post_witness(txn_id, prior, version, digest,
                                          None, None, None,
                                          ["FAULT_INJECTED:" + point], fault)
            return self._rollback(txn_id, prior, version,
                                  ["FAULT_INJECTED:" + point])
        except Exception as error:
            state = self._journal.state_of(txn_id)
            contained = ["APPEND_CONTAINED:" + type(error).__name__]
            if TXN.is_at_or_after_witness(state):
                return self._post_witness(txn_id, prior, version, digest,
                                          None, None, None, contained, fault)
            return self._rollback(txn_id, prior, version, contained)

    # -- trust-root interactions -------------------------------------------

    def _obtain_decision(self, txn_id, action_scope, target_tuple,
                         request_digest):
        ok, findings, result = self._client.call({
            "OP": "ISSUE_DECISION",
            "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch,
            "ACTION_SCOPE": action_scope,
            "TARGET_TUPLE": target_tuple,
            "TXN_ID": txn_id,
            "REQUEST_DIGEST": request_digest})
        if not ok:
            return None, findings
        body, findings = self._client.verify_envelope(result.get("DECISION"),
                                                      DECISION_DOMAIN)
        if findings:
            return None, findings
        # Independent binding check. The signature proves the trust root said
        # it; these comparisons prove it said it about THIS request.
        for field, expected in (("LEDGER_ID", self._ledger_id),
                                ("LEDGER_SCHEMA", LEDGER_SCHEMA),
                                ("LEDGER_EPOCH", self._epoch),
                                ("ACTION_SCOPE", action_scope),
                                ("TARGET_TUPLE", target_tuple),
                                ("TXN_ID", txn_id),
                                ("REQUEST_DIGEST", request_digest),
                                ("ROOT_KEY_ID", self._client.root_key_id)):
            if body.get(field) != expected:
                return None, [DECISION_BINDING_MISMATCH + ":" + field]
        if type(body.get("CANONICAL_REF")) is not str \
                or not body["CANONICAL_REF"].startswith("refs/heads/"):
            return None, [DECISION_BINDING_MISMATCH + ":CANONICAL_REF"]
        return body, []

    def _reserve(self, txn_id, digest, event_count):
        head, findings = self.witness_head()
        if findings:
            return None, findings
        ok, findings, result = self._client.call({
            "OP": "WITNESS_RESERVE",
            "LEDGER_ID": self._ledger_id,
            "LEDGER_EPOCH": self._epoch,
            "BUNDLE_DIGEST": digest,
            "EVENT_COUNT": event_count,
            "PREV_HEAD": None if head is None else head.get("HEAD_DIGEST"),
            "TXN_ID": txn_id})
        if not ok:
            return None, findings
        body, findings = self._client.verify_envelope(result.get("RESERVATION"),
                                                      RESERVATION_DOMAIN)
        if findings:
            return None, findings
        if body.get("BUNDLE_DIGEST") != digest \
                or body.get("EVENT_COUNT") != event_count \
                or body.get("TXN_ID") != txn_id:
            return None, [DECISION_BINDING_MISMATCH + ":RESERVATION"]
        return body, []

    def request_acceptance(self, decision_id, bundle_digest, witness_head):
        """Ask the trust root to adjudicate acceptance. Returns (body, findings).

        The caller never computes this verdict. Under the standing CEO record
        it is always REFUSED with KEY_CUSTODY_NOT_RATIFIED."""
        ok, findings, result = self._client.call({
            "OP": "REQUEST_ACCEPTANCE",
            "LEDGER_ID": self._ledger_id,
            "DECISION_ID": decision_id,
            "BUNDLE_DIGEST": bundle_digest,
            "WITNESS_HEAD": witness_head})
        if not ok:
            return None, findings
        return self._client.verify_envelope(result.get("ACCEPTANCE"),
                                            ACCEPTANCE_DOMAIN)

    # -- failure paths ------------------------------------------------------

    def _rollback(self, txn_id, prior, version, findings):
        """PRE-WITNESS ONLY. Restores and PROVES the exact prior fingerprint."""
        state = self._journal.state_of(txn_id)
        if TXN.is_at_or_after_witness(state):
            # Unreachable by construction; if it ever happened, refusing here
            # is safer than silently rolling back a committed decision.
            return self._post_witness(txn_id, prior, version, None, None,
                                      None, None,
                                      findings + [TXN.ROLLBACK_AFTER_WITNESS_FORBIDDEN],
                                      _NULL_FAULT)
        self._store.discard_version(version, allow_committed=True)
        self._store.clear_prepared()
        recorded, journal_findings = self._journal.record(
            txn_id, TXN.ROLLED_BACK, {"FINDINGS": findings})
        if not recorded:
            findings = findings + journal_findings
        current = self.state_fingerprint()
        if _comparable(current) != _comparable(prior):
            return False, findings + [BOUNDARY_STATE_TAMPERED], \
                OUTCOME_QUARANTINED
        return False, findings, OUTCOME_ROLLED_BACK

    def _post_readback(self, version, digest, event_count):
        """Full fingerprint comparison, not a presence check (Failure B)."""
        findings = []
        if self._store.active_version() != version:
            findings.append(BOUNDARY_STATE_TAMPERED + ":ACTIVE_VERSION")
        if self._store.bundle_digest(version) != digest:
            findings.append(COMMIT_POST_READBACK_MISMATCH)
        if self._store.active_recorded_digest() != digest:
            findings.append(COMMIT_POST_READBACK_MISMATCH + ":POINTER")
        head, head_findings = self.witness_head()
        if head_findings:
            return findings + head_findings
        if head is None or head.get("HEAD_DIGEST") != digest \
                or head.get("EVENT_COUNT") != event_count \
                or head.get("STATE") != "COMMITTED":
            findings.append(COMMIT_POST_WITNESS_MISMATCH)
        return findings

    def _post_witness(self, txn_id, prior, version, digest, event_count,
                      decision, candidate, findings, fault):
        """AT OR AFTER WITNESS COMMIT. Roll forward exactly, or quarantine.

        Rollback is not attempted here and is not reachable from here."""
        head, head_findings = self.witness_head()
        if head_findings or head is None:
            self._journal.record(txn_id, TXN.RECONCILIATION_REQUIRED,
                                 {"FINDINGS": findings + head_findings})
            self._journal.record(txn_id, TXN.QUARANTINED, {"REASON": "WITNESS_UNREADABLE"})
            self._write_quarantine(txn_id, "WITNESS_UNREADABLE",
                                   findings + head_findings)
            return False, findings + head_findings + [QUARANTINED], \
                OUTCOME_QUARANTINED

        committed_digest = head.get("HEAD_DIGEST")
        recomputed = self._store.bundle_digest(version)
        if recomputed is None:
            self._journal.record(txn_id, TXN.RECONCILIATION_REQUIRED,
                                 {"FINDINGS": findings})
            self._journal.record(txn_id, TXN.QUARANTINED,
                                 {"REASON": ROLL_FORWARD_CANDIDATE_MISSING})
            self._write_quarantine(txn_id, ROLL_FORWARD_CANDIDATE_MISSING,
                                   findings)
            return False, findings + [ROLL_FORWARD_CANDIDATE_MISSING,
                                      QUARANTINED], OUTCOME_QUARANTINED
        if recomputed != committed_digest:
            # The witnessed decision stands; the on-disk generation does not
            # match it. Quarantine the generation, do not roll the witness back.
            self._journal.record(txn_id, TXN.RECONCILIATION_REQUIRED,
                                 {"FINDINGS": findings})
            self._journal.record(txn_id, TXN.QUARANTINED,
                                 {"REASON": ROLL_FORWARD_CANDIDATE_CORRUPT})
            self._write_quarantine(txn_id, ROLL_FORWARD_CANDIDATE_CORRUPT, {
                "WITNESS_HEAD_DIGEST": committed_digest,
                "RECOMPUTED_BUNDLE_DIGEST": recomputed,
                "FINDINGS": findings})
            return False, findings + [ROLL_FORWARD_CANDIDATE_CORRUPT,
                                      QUARANTINED], OUTCOME_QUARANTINED

        # The exact authenticated candidate is present and intact: roll forward.
        ok, promote_findings = self._store.promote(version)
        if not ok:
            self._journal.record(txn_id, TXN.RECONCILIATION_REQUIRED,
                                 {"FINDINGS": findings + promote_findings})
            self._journal.record(txn_id, TXN.QUARANTINED,
                                 {"REASON": "PROMOTE_UNAVAILABLE"})
            self._write_quarantine(txn_id, "PROMOTE_UNAVAILABLE",
                                   findings + promote_findings)
            return False, findings + promote_findings + [QUARANTINED], \
                OUTCOME_QUARANTINED
        if self._journal.state_of(txn_id) == TXN.WITNESS_COMMITTED:
            self._journal.record(txn_id, TXN.PROMOTED, {"VERSION": version})
        forward_findings = self._post_readback(
            version, committed_digest, head.get("EVENT_COUNT"))
        if forward_findings:
            self._journal.record(txn_id, TXN.RECONCILIATION_REQUIRED,
                                 {"FINDINGS": forward_findings})
            self._journal.record(txn_id, TXN.QUARANTINED,
                                 {"REASON": "POST_READBACK_UNVERIFIABLE"})
            self._write_quarantine(txn_id, "POST_READBACK_UNVERIFIABLE",
                                   findings + forward_findings)
            return False, findings + forward_findings + [QUARANTINED], \
                OUTCOME_QUARANTINED
        self._journal.record(txn_id, TXN.POST_READBACK_VERIFIED,
                             {"VERSION": version, "ROLLED_FORWARD": True})
        rebuilt, rebuild_findings = self._rebuild_memory(version)
        if rebuild_findings:
            self._journal.record(txn_id, TXN.QUARANTINED,
                                 {"REASON": "MEMORY_REBUILD_FAILED"})
            self._write_quarantine(txn_id, "MEMORY_REBUILD_FAILED",
                                   rebuild_findings)
            return False, findings + rebuild_findings + [QUARANTINED], \
                OUTCOME_QUARANTINED
        self._publish(rebuilt, version, committed_digest)
        self._store.clear_prepared()
        self._journal.record(txn_id, TXN.PUBLISHED,
                             {"VERSION": version, "ROLLED_FORWARD": True})
        return True, findings + ["ROLLED_FORWARD"], OUTCOME_ROLLED_FORWARD

    # -- restart reconciliation --------------------------------------------

    def reconcile_on_restart(self):
        """Rebuild memory from the verified durable terminal state.

        Returns (outcomes, findings). Called by a FRESH process after a kill;
        memory is never trusted as a co-equal commit authority."""
        outcomes = []
        all_findings = []
        for txn_id in self._journal.unfinished_transactions():
            state = self._journal.state_of(txn_id)
            version = self._version_of(txn_id)
            if not TXN.is_at_or_after_witness(state):
                if version is not None:
                    self._store.discard_version(version, allow_committed=True)
                self._store.clear_prepared()
                self._journal.record(txn_id, TXN.ROLLED_BACK,
                                     {"RESTART_RECONCILED": True})
                outcomes.append((txn_id, OUTCOME_ROLLED_BACK))
                continue
            ok, findings, outcome = self._post_witness(
                txn_id, None, version, None, None, None, None,
                ["RESTART_RECONCILIATION"], _NULL_FAULT)
            outcomes.append((txn_id, outcome))
            all_findings.extend(findings)
        if self.quarantine_record() is None:
            active = self._store.active_version()
            if active is not None:
                rebuilt, findings = self._rebuild_memory(active)
                if findings:
                    all_findings.extend(findings)
                else:
                    self._publish(rebuilt, active,
                                  self._store.bundle_digest(active))
        return outcomes, all_findings

    def _version_of(self, txn_id):
        version = None
        for record in self._journal.records_of(txn_id):
            payload = record.get("PAYLOAD")
            if type(payload) is dict and type(payload.get("VERSION")) is int:
                version = payload["VERSION"]
        return version

    def _rebuild_memory(self, version):
        files = self._store.committed_files(version)
        if files is None:
            return None, [ROLL_FORWARD_CANDIDATE_MISSING]
        try:
            events = json.loads(files["events.json"].decode("utf-8"))
        except Exception:
            return None, [ROLL_FORWARD_CANDIDATE_CORRUPT + ":EVENTS"]
        if type(events) is not list:
            return None, [ROLL_FORWARD_CANDIDATE_CORRUPT + ":EVENTS_TYPE"]
        return events, []

    # -- helpers ------------------------------------------------------------

    def _publish(self, events, version, digest):
        self._events = events
        self._version = version
        self._published_digest = digest

    def _prev_digest(self):
        if not self._events:
            return None
        return self._events[-1].get("EVENT_DIGEST")

    def _bundle_files(self, candidate, version, decision):
        events_bytes, findings = _json_bytes(candidate)
        if findings:
            return None, findings
        checkpoint = {
            "SCHEMA": "GDM_V0_11_CHECKPOINT/1",
            "LEDGER_ID": self._ledger_id,
            "LEDGER_SCHEMA": LEDGER_SCHEMA,
            "LEDGER_EPOCH": self._epoch,
            "COMMIT_VERSION": version,
            "EVENT_COUNT": len(candidate),
            "DECISION_ID": decision["DECISION_ID"],
            "CANONICAL_REF": decision["CANONICAL_REF"],
            "ROOT_KEY_ID": decision["ROOT_KEY_ID"],
            "HEAD_EVENT_DIGEST": candidate[-1]["EVENT_DIGEST"],
        }
        checkpoint_bytes, findings = _json_bytes(checkpoint)
        if findings:
            return None, findings
        return {"events.json": events_bytes,
                "checkpoint.json": checkpoint_bytes}, []


def _json_bytes(value):
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False, allow_nan=False).encode("utf-8"), []
    except Exception:
        return None, [EVENT_ENVELOPE_INVALID + ":SERIALIZE"]


def _comparable(fingerprint):
    """Fingerprint minus the transient witness FINDINGS list."""
    copy = json.loads(json.dumps(fingerprint, sort_keys=True, default=str))
    copy["WITNESS"].pop("FINDINGS", None)
    return json.dumps(copy, sort_keys=True)
