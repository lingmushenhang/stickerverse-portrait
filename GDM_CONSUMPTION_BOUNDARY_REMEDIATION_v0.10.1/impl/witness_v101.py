"""GDM v0.10 owner witness service (closes V10-WIT-001).

v0.9 defect: "The `witness_provider` is supplied by the caller's verification
context... Any caller can construct a provider that returns a matching-looking
witness." Copy isolation is not provenance.

v0.10 contract:
  * A witness is an OWNER-SIGNED ATTESTATION, never a caller dict and never a
    caller callback. `verify_witness` accepts only an attestation the owner
    root signed; a matching-looking mapping fails signature verification.
  * The current-head state is DURABLE and lives OUTSIDE the transported
    artifact, so the artifact's own bytes cannot claim their own freshness.
  * Generation is strictly monotonic. Rollback, same-generation forks, and
    cross-epoch attestations are typed rejections (V10-WIT-04).
  * Two-phase `reserve` / `commit` / `abort` makes witness advancement part
    of one transaction (V10-TXN-03, V10-TXN-05). A RESERVATION IS NOT A HEAD:
    nothing observes a new current head until `commit` succeeds.

FIXTURE_LOCAL_ONLY. Handoff section 6 decision 2 is unanswered: the Human CEO
has NOT named a production witness provider. This service models the required
contract for QA and carries NO production authority. `witness_production_
authority` stays "NO" and is asserted in every report.
"""

import json
import os
import threading

import owner_capability_v101 as OC
import parser_v101 as PARSE

_SEALED = OC.sealed_interface()

WITNESS_ATTESTATION_INVALID = "WITNESS_ATTESTATION_INVALID"
WITNESS_SCOPE_MISMATCH = "WITNESS_SCOPE_MISMATCH"
WITNESS_STALE = "WITNESS_STALE"
WITNESS_ROLLBACK = "WITNESS_ROLLBACK"
WITNESS_FORK = "WITNESS_FORK"
WITNESS_HEAD_MISMATCH = "WITNESS_HEAD_MISMATCH"
WITNESS_PROVIDER_FAILED = "WITNESS_PROVIDER_FAILED"
WITNESS_UNAVAILABLE = "WITNESS_UNAVAILABLE"

WITNESS_KEYS = ("LEDGER_ID", "LEDGER_SCHEMA", "LEDGER_EPOCH", "GENERATION",
                "HEAD_DIGEST", "EVENT_COUNT", "PREV_HEAD", "PROVIDER_ID",
                "OBSERVED_AT")
WITNESS_TYPES = {"LEDGER_ID": str, "LEDGER_SCHEMA": str, "LEDGER_EPOCH": int,
                 "GENERATION": int, "HEAD_DIGEST": str, "EVENT_COUNT": int,
                 "PROVIDER_ID": str, "OBSERVED_AT": str}


def _atomic_write_json(path, payload):
    tmp = path + ".tmp"
    with open(tmp, "w") as handle:
        json.dump(payload, handle, sort_keys=True, separators=(",", ":"))
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    directory = os.path.dirname(path) or "."
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class OwnerWitnessService(object):
    """Durable monotonic current-head service held by the owner."""

    PROVIDER_ID = "GDM_V10_FIXTURE_WITNESS"

    def __init__(self, authority, state_directory):
        self._authority = authority
        self._dir = state_directory
        self._lock = threading.Lock()
        if not os.path.isdir(self._dir):
            os.makedirs(self._dir)

    def _head_path(self, ledger_id, epoch):
        return os.path.join(self._dir, "head_%s_%s.json" %
                            (OC._h("W", ledger_id)[:16], epoch))

    def _reservation_path(self, ledger_id, epoch):
        return os.path.join(self._dir, "reservation_%s_%s.json" %
                            (OC._h("W", ledger_id)[:16], epoch))

    def _load_head(self, ledger_id, epoch):
        path = self._head_path(ledger_id, epoch)
        if not os.path.exists(path):
            return None
        value, findings = PARSE.read_object(path)
        if findings:
            return "CORRUPT"
        return value

    # -- read side ---------------------------------------------------------

    def current_head_attestation(self, ledger_id, epoch, observed_at):
        """Owner-signed attestation of the durable current head, or None."""
        with self._lock:
            head = self._load_head(ledger_id, epoch)
        if head is None or head == "CORRUPT":
            return None
        body = dict(head)
        body["OBSERVED_AT"] = observed_at
        return self._authority.issue_witness_attestation(body)

    # -- write side: two-phase, reservation is NOT a head ------------------

    def reserve(self, ledger_id, schema, epoch, candidate_digest,
                event_count, prev_head):
        """Phase 1. Durable intent only. Returns (reservation, findings).
        Nothing observes a new current head from a reservation."""
        try:
            with self._lock:
                head = self._load_head(ledger_id, epoch)
                if head == "CORRUPT":
                    return None, [WITNESS_UNAVAILABLE]
                if head is None:
                    generation, expected_prev = 1, None
                else:
                    generation = head["GENERATION"] + 1
                    expected_prev = head["HEAD_DIGEST"]
                if prev_head != expected_prev:
                    # a fork or a rollback attempt against the durable head
                    return None, [WITNESS_FORK]
                reservation = {
                    "LEDGER_ID": ledger_id, "LEDGER_SCHEMA": schema,
                    "LEDGER_EPOCH": epoch, "GENERATION": generation,
                    "HEAD_DIGEST": candidate_digest,
                    "EVENT_COUNT": event_count,
                    "PREV_HEAD": prev_head,
                    "PROVIDER_ID": self.PROVIDER_ID,
                    "STATE": "RESERVED",
                }
                _atomic_write_json(
                    self._reservation_path(ledger_id, epoch), reservation)
                return reservation, []
        except Exception:
            return None, [WITNESS_PROVIDER_FAILED]

    def commit(self, reservation):
        """Phase 2. THE atomic commit decision point. After this returns
        cleanly the durable head has advanced; before it, it has not."""
        try:
            with self._lock:
                ledger_id = reservation["LEDGER_ID"]
                epoch = reservation["LEDGER_EPOCH"]
                path = self._reservation_path(ledger_id, epoch)
                if not os.path.exists(path):
                    return False, [WITNESS_UNAVAILABLE]
                head = self._load_head(ledger_id, epoch)
                if head == "CORRUPT":
                    return False, [WITNESS_UNAVAILABLE]
                expected_generation = 1 if head is None \
                    else head["GENERATION"] + 1
                if reservation["GENERATION"] != expected_generation:
                    return False, [WITNESS_FORK]
                committed = dict(reservation)
                committed["STATE"] = "COMMITTED"
                _atomic_write_json(self._head_path(ledger_id, epoch),
                                   committed)
                os.remove(path)
                return True, []
        except Exception:
            return False, [WITNESS_PROVIDER_FAILED]

    def abort(self, ledger_id, epoch):
        """Discard a reservation. The durable head is untouched."""
        try:
            path = self._reservation_path(ledger_id, epoch)
            if os.path.exists(path):
                os.remove(path)
            return True
        except Exception:
            return False

    def pending_reservation(self, ledger_id, epoch):
        path = self._reservation_path(ledger_id, epoch)
        if not os.path.exists(path):
            return None
        value, findings = PARSE.read_object(path)
        return None if findings else value

    def head_fingerprint(self, ledger_id, epoch):
        """For pre/post-call authoritative state fingerprints (5.5)."""
        head = self._load_head(ledger_id, epoch)
        reservation = self.pending_reservation(ledger_id, epoch)
        return OC._h("GDM-V10-WIT-FP", OC._canonical(
            {"HEAD": head if head != "CORRUPT" else "CORRUPT",
             "RESERVATION": reservation}))


def verify_witness(attestation, verification_capability, expect_ledger_id,
                   expect_schema, expect_epoch, expect_head_digest,
                   expect_event_count, expect_prev_head="UNBOUND"):
    """Total verification of an owner witness attestation.

    Returns findings (empty == acceptable). A caller-built mapping, a hostile
    type, a raising object, a stale/forked/cross-epoch attestation, and a
    provider error are all typed findings. Never raises (V10-WIT-02)."""
    try:
        cap = verification_capability
        if not _SEALED.owner_minted_capability(cap):
            return [WITNESS_ATTESTATION_INVALID + ":VERIFIER_INPUT_INVALID"]
        ok, reason = cap.verify_attestation(attestation, OC.WITNESS_DOMAIN)
        if not ok:
            return [WITNESS_ATTESTATION_INVALID + ":" + str(reason)]
        body = attestation.body()
        shape = PARSE.exact_keys(body, WITNESS_KEYS + ("ROOT_KEY_ID",
                                                       "SCHEMA", "STATE"))
        if shape:
            return [WITNESS_ATTESTATION_INVALID + ":SHAPE"]
        typed = PARSE.exact_types(body, WITNESS_TYPES)
        if typed:
            return [WITNESS_ATTESTATION_INVALID + ":" + typed[0]]
        if body["PROVIDER_ID"] != OwnerWitnessService.PROVIDER_ID:
            return [WITNESS_ATTESTATION_INVALID + ":PROVIDER_ID"]
        if body["STATE"] != "COMMITTED":
            # a reservation is not a head
            return [WITNESS_ATTESTATION_INVALID + ":NOT_COMMITTED"]
        if body["LEDGER_ID"] != expect_ledger_id:
            return [WITNESS_SCOPE_MISMATCH + ":LEDGER_ID"]
        if body["LEDGER_SCHEMA"] != expect_schema:
            return [WITNESS_SCOPE_MISMATCH + ":LEDGER_SCHEMA"]
        if body["LEDGER_EPOCH"] != expect_epoch:
            return [WITNESS_SCOPE_MISMATCH + ":LEDGER_EPOCH"]
        if body["GENERATION"] < 1:
            return [WITNESS_ATTESTATION_INVALID + ":GENERATION"]
        # MANDATORY CONJUNCTIVE HEAD BINDING: the external witness must name
        # exactly the bundle being verified. A rollback or same-length fork
        # has a different digest and is rejected here (V10-WIT-04).
        if body["HEAD_DIGEST"] != expect_head_digest:
            return [WITNESS_HEAD_MISMATCH]
        if body["EVENT_COUNT"] != expect_event_count:
            return [WITNESS_HEAD_MISMATCH + ":EVENT_COUNT"]
        # PREV_HEAD is part of the witness chain and must be bound too, or a
        # mutated predecessor link passes unnoticed (V10-WIT-01).
        prev = body["PREV_HEAD"]
        if body["GENERATION"] == 1:
            # the first generation has no predecessor, so any value here is
            # a mutated chain link
            if prev is not None:
                return [WITNESS_ATTESTATION_INVALID + ":PREV_HEAD"]
        else:
            if type(prev) is not str or len(prev) != 64:
                return [WITNESS_ATTESTATION_INVALID + ":PREV_HEAD"]
            if prev == body["HEAD_DIGEST"]:
                # a self-link would let a head vouch for itself
                return [WITNESS_ATTESTATION_INVALID + ":PREV_HEAD_SELF_LINK"]
        # Bind the predecessor digest ONLY when the caller can actually
        # supply it. Historical bundles are prunable, so requiring every
        # predecessor to remain on disk would make witness verification
        # depend on retention rather than on the chain itself.
        if expect_prev_head != "UNBOUND" and prev != expect_prev_head:
            return [WITNESS_HEAD_MISMATCH + ":PREV_HEAD"]
        return []
    except Exception:
        return [WITNESS_PROVIDER_FAILED]
