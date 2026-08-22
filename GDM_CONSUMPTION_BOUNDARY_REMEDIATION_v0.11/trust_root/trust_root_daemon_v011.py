"""The v0.11 EXTERNALIZED TRUST ROOT.

This file is executed as a SEPARATE OS PROCESS. It is the final trust root
for the reference architecture: it owns the signing key, the custody verdict,
the canonical-ref rule, the epoch lifecycle, the decision/spend ledger, and
the witness head. The application process holds a verify-only public key and
a pipe.

Codex handoff, "Production authority route":

    untrusted application
            | authenticated request: artifact, scope, epoch, transaction id
            v
    external trust root / owner decision service
            | owner-held custody
            | signed decision + decision id + spend/epoch binding
            v
    application-side verifier

WHAT THIS BUYS THAT v0.10.1 COULD NOT HAVE
------------------------------------------
QA-F01/F02/F03 all worked by replacing an in-process object that produced the
decision. In v0.11 the decision is not produced in that process at all. An
attacker with arbitrary code execution in the caller can still make caller
code RETURN whatever it likes -- that is unavoidable and the taxonomy says so
-- but they cannot cause:

  * a trust-root ACCEPTED row to exist (acceptance ledger, this process);
  * a decision to be issued for an epoch the trust root is not in;
  * a canonical ref other than the one this process derives;
  * a witness head to be committed or un-committed;
  * a decision to be spent twice.

Those are the facts the v0.11 acceptance contract measures, and every one of
them is measured by reading THIS process's durable state out-of-band, never
by asking caller-side code what happened.

REFERENCE STATUS: PRODUCTION_AUTHORITY = NO. The key here is an in-memory
Ed25519 seed from OS entropy, not owner custody. KEY_CUSTODY_MODEL is frozen
at NOT_RATIFIED and no code path in this file changes it.
"""

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared"))

import ed25519_ref_v011 as ED               # noqa: E402
import ipc_frame_v011 as FRAME              # noqa: E402
import trust_root_state_v011 as STATE       # noqa: E402

PROTOCOL = "GDM_V0_11_TRUST_ROOT/1"
LEDGER_SCHEMA = "GDM_V0_11_LEDGER/1"

DECISION_DOMAIN = b"GDM-V011-DECISION"
ACCEPTANCE_DOMAIN = b"GDM-V011-ACCEPTANCE"
RESERVATION_DOMAIN = b"GDM-V011-RESERVATION"
WITNESS_HEAD_DOMAIN = b"GDM-V011-WITNESS-HEAD"

BAD_REQUEST = "TRUST_ROOT_REQUEST_INVALID"
UNKNOWN_OP = "TRUST_ROOT_OP_UNKNOWN"
CROSS_EPOCH = "DECISION_REPLAY_CROSS_EPOCH"
SCOPE_INVALID = "DECISION_SCOPE_INVALID"
CANONICAL_REF_UNDERIVABLE = "CANONICAL_REF_UNDERIVABLE"


def _digest(domain, payload):
    return hashlib.sha256(domain + b"|" + payload).hexdigest()


def canonical_ref_for(target_tuple):
    """THE canonical-ref rule (taxonomy QA-F03 / RC-02).

    In v0.10.1 this rule was a Python method on a caller-reachable object, so
    replacing the method chose the ref. Here the rule executes only inside the
    trust root and its output is signed into the decision, so the caller can
    verify the ref but cannot select it."""
    if type(target_tuple) is not str or "|" not in target_tuple:
        return None
    branch = target_tuple.rsplit("|", 1)[1]
    if not branch:
        return None
    if branch.startswith("refs/"):
        return None
    if "\n" in branch or "\x00" in branch or branch.strip() != branch:
        return None
    return "refs/heads/" + branch


class TrustRoot(object):

    def __init__(self, state_root):
        # The seed exists only in this process's memory. It is never written
        # to the state directory and never appears in any response; the
        # authority suite asserts TRUST_ROOT_SECRET_ON_DISK = 0.
        self._seed = os.urandom(32)
        self._public = ED.secret_to_public(self._seed)
        self._key_id = "TRK-" + hashlib.sha256(self._public).hexdigest()[:16]
        self._state = STATE.TrustRootState(state_root)
        self._reservations = {}
        self._issued = 0

    # -- signing (this process only) ---------------------------------------

    def _sign(self, domain, body):
        payload = FRAME.canonical_bytes(body)
        signature = ED.sign(self._seed, domain + b"|" + payload)
        return {
            "BODY": body,
            "SIGNATURE": signature.hex(),
            "ROOT_KEY_ID": self._key_id,
            "DOMAIN": domain.decode("ascii"),
        }

    # -- operations ---------------------------------------------------------

    def op_hello(self, _request):
        return True, [], {
            "PROTOCOL": PROTOCOL,
            "ROOT_KEY_ID": self._key_id,
            "PUBLIC_KEY": self._public.hex(),
            "LEDGER_SCHEMA": LEDGER_SCHEMA,
            "LEDGER_EPOCH": self._state.epoch(),
            "KEY_CUSTODY_MODEL": self._state.custody_model(),
            "PRODUCTION_AUTHORITY": "NO",
            "TRUST_ROOT_PID": os.getpid(),
        }

    def op_state_summary(self, _request):
        rows = self._state.acceptance_rows()
        return True, [], {
            "LEDGER_EPOCH": self._state.epoch(),
            "KEY_CUSTODY_MODEL": self._state.custody_model(),
            "DECISIONS_ISSUED": self._state.decision_count(),
            "DECISIONS_SPENT": self._state.spent_count(),
            "ACCEPTANCE_ROWS": len(rows),
            "ACCEPTED_ROWS": len([r for r in rows
                                  if r.get("VERDICT") == STATE.VERDICT_ACCEPTED]),
            "WITNESS_COMMITS": self._state.head_count(),
        }

    def op_advance_epoch(self, _request):
        return True, [], {"LEDGER_EPOCH": self._state.advance_epoch()}

    def op_issue_decision(self, request):
        """Issue a single-use, scope-bound, epoch-bound signed decision."""
        fields = ("LEDGER_ID", "LEDGER_EPOCH", "ACTION_SCOPE",
                  "TARGET_TUPLE", "TXN_ID", "REQUEST_DIGEST")
        for field in fields:
            if field not in request:
                return False, [BAD_REQUEST + ":" + field], None
        if type(request["LEDGER_EPOCH"]) is not int \
                or type(request["LEDGER_EPOCH"]) is bool:
            return False, [BAD_REQUEST + ":LEDGER_EPOCH"], None
        for field in ("LEDGER_ID", "ACTION_SCOPE", "TARGET_TUPLE",
                      "TXN_ID", "REQUEST_DIGEST"):
            if type(request[field]) is not str or not request[field]:
                return False, [BAD_REQUEST + ":" + field], None
        current = self._state.epoch()
        if request["LEDGER_EPOCH"] != current:
            # An out-of-epoch request never becomes a decision at all.
            return False, [CROSS_EPOCH], None
        canonical_ref = canonical_ref_for(request["TARGET_TUPLE"])
        if canonical_ref is None:
            return False, [CANONICAL_REF_UNDERIVABLE], None
        self._issued += 1
        decision_id = hashlib.sha256(
            self._seed + str(self._issued).encode("ascii")
            + request["TXN_ID"].encode("utf-8")).hexdigest()[:32]
        body = {
            "SCHEMA": "GDM_V0_11_DECISION/1",
            "DECISION_ID": decision_id,
            "LEDGER_ID": request["LEDGER_ID"],
            "LEDGER_SCHEMA": LEDGER_SCHEMA,
            "LEDGER_EPOCH": current,
            "ACTION_SCOPE": request["ACTION_SCOPE"],
            "TARGET_TUPLE": request["TARGET_TUPLE"],
            "CANONICAL_REF": canonical_ref,
            "TXN_ID": request["TXN_ID"],
            "REQUEST_DIGEST": request["REQUEST_DIGEST"],
            "ROOT_KEY_ID": self._key_id,
        }
        scope_digest = _digest(DECISION_DOMAIN, FRAME.canonical_bytes(body))
        body["DECISION_SCOPE_DIGEST"] = scope_digest
        recorded = self._state.record_issue(decision_id, dict(body))
        if not recorded:
            return False, ["DECISION_ID_COLLISION"], None
        self._state.record_request({
            "OP": "ISSUE_DECISION", "DECISION_ID": decision_id,
            "LEDGER_EPOCH": current, "TXN_ID": request["TXN_ID"],
        })
        return True, [], {"DECISION": self._sign(DECISION_DOMAIN, body)}

    def op_spend_decision(self, request):
        decision_id = request.get("DECISION_ID")
        epoch = request.get("LEDGER_EPOCH")
        if type(decision_id) is not str or type(epoch) is not int \
                or type(epoch) is bool:
            return False, [BAD_REQUEST + ":SPEND"], None
        ok, finding = self._state.record_spend(decision_id, epoch)
        if not ok:
            return False, [finding], None
        return True, [], {"DECISION_ID": decision_id, "SPEND_STATE": "SPENT"}

    def op_witness_reserve(self, request):
        """A reservation is NOT a head. It can still be abandoned."""
        for field in ("LEDGER_ID", "LEDGER_EPOCH", "BUNDLE_DIGEST",
                      "EVENT_COUNT", "TXN_ID"):
            if field not in request:
                return False, [BAD_REQUEST + ":" + field], None
        if request["LEDGER_EPOCH"] != self._state.epoch():
            return False, [CROSS_EPOCH], None
        if type(request["BUNDLE_DIGEST"]) is not str \
                or len(request["BUNDLE_DIGEST"]) != 64:
            return False, [BAD_REQUEST + ":BUNDLE_DIGEST"], None
        if type(request["EVENT_COUNT"]) is not int \
                or type(request["EVENT_COUNT"]) is bool \
                or request["EVENT_COUNT"] < 0:
            return False, [BAD_REQUEST + ":EVENT_COUNT"], None
        current_head = self._state.load_head(request["LEDGER_ID"],
                                             request["LEDGER_EPOCH"])
        prev_digest = current_head["HEAD_DIGEST"] if current_head else None
        if request.get("PREV_HEAD") != prev_digest:
            return False, ["WITNESS_PREV_HEAD_MISMATCH"], None
        reservation_id = hashlib.sha256(
            self._seed + b"RES" + FRAME.canonical_bytes(request)
            + str(len(self._reservations)).encode("ascii")).hexdigest()[:32]
        body = {
            "SCHEMA": "GDM_V0_11_RESERVATION/1",
            "RESERVATION_ID": reservation_id,
            "LEDGER_ID": request["LEDGER_ID"],
            "LEDGER_EPOCH": request["LEDGER_EPOCH"],
            "BUNDLE_DIGEST": request["BUNDLE_DIGEST"],
            "EVENT_COUNT": request["EVENT_COUNT"],
            "PREV_HEAD": prev_digest,
            "TXN_ID": request["TXN_ID"],
            "GENERATION": (current_head["GENERATION"] + 1) if current_head else 1,
        }
        self._reservations[reservation_id] = {"BODY": body, "STATE": "RESERVED"}
        return True, [], {"RESERVATION": self._sign(RESERVATION_DOMAIN, body)}

    def op_witness_abort(self, request):
        """Abort is legal ONLY for an uncommitted reservation.

        Taxonomy QA-F05: v0.10.1's `fail()` called witness.abort() after a
        successful commit and assumed it undid the commit. Here that request
        is refused outright, so the caller cannot even express the invalid
        state transition."""
        reservation_id = request.get("RESERVATION_ID")
        record = self._reservations.get(reservation_id)
        if record is None:
            return False, ["RESERVATION_UNKNOWN"], None
        if record["STATE"] == "COMMITTED":
            return False, ["WITNESS_COMMIT_IRREVERSIBLE"], None
        record["STATE"] = "ABORTED"
        return True, [], {"RESERVATION_ID": reservation_id, "STATE": "ABORTED"}

    def op_witness_commit(self, request):
        """The irreversible decision point. There is no un-commit operation."""
        reservation_id = request.get("RESERVATION_ID")
        record = self._reservations.get(reservation_id)
        if record is None:
            return False, ["RESERVATION_UNKNOWN"], None
        if record["STATE"] == "ABORTED":
            return False, ["RESERVATION_ABORTED"], None
        body = dict(record["BODY"])
        if record["STATE"] == "COMMITTED":
            # idempotent re-read of an already-committed head, never a re-commit
            head = self._state.load_head(body["LEDGER_ID"], body["LEDGER_EPOCH"])
            return True, [], {"HEAD": self._sign(WITNESS_HEAD_DOMAIN, head),
                              "ALREADY_COMMITTED": True}
        head = {
            "SCHEMA": "GDM_V0_11_WITNESS_HEAD/1",
            "LEDGER_ID": body["LEDGER_ID"],
            "LEDGER_EPOCH": body["LEDGER_EPOCH"],
            "HEAD_DIGEST": body["BUNDLE_DIGEST"],
            "EVENT_COUNT": body["EVENT_COUNT"],
            "PREV_HEAD": body["PREV_HEAD"],
            "GENERATION": body["GENERATION"],
            "TXN_ID": body["TXN_ID"],
            "STATE": "COMMITTED",
        }
        # Durable BEFORE the response leaves this process: the caller must
        # never be told a head is committed that a crash could erase.
        self._state.store_head(body["LEDGER_ID"], body["LEDGER_EPOCH"], head)
        record["STATE"] = "COMMITTED"
        self._state.record_request({
            "OP": "WITNESS_COMMIT", "TXN_ID": body["TXN_ID"],
            "HEAD_DIGEST": head["HEAD_DIGEST"],
            "GENERATION": head["GENERATION"],
        })
        return True, [], {"HEAD": self._sign(WITNESS_HEAD_DOMAIN, head)}

    def op_witness_head(self, request):
        head = self._state.load_head(request.get("LEDGER_ID"),
                                     request.get("LEDGER_EPOCH"))
        if head is None:
            return True, [], {"HEAD": None}
        return True, [], {"HEAD": self._sign(WITNESS_HEAD_DOMAIN, head)}

    def op_request_acceptance(self, request):
        """THE acceptance gate, adjudicated outside the caller process.

        Under the standing CEO record KEY_CUSTODY_MODEL = NOT_RATIFIED, so the
        verdict is REFUSED with KEY_CUSTODY_NOT_RATIFIED. Every adjudication --
        accepted or refused -- is appended to the durable acceptance ledger,
        which is what makes ACCEPTANCE_REACHABLE independently measurable."""
        blockers = self._state.custody_blockers()
        verdict = STATE.VERDICT_ACCEPTED if not blockers \
            else STATE.VERDICT_REFUSED
        body = {
            "SCHEMA": "GDM_V0_11_ACCEPTANCE/1",
            "LEDGER_ID": request.get("LEDGER_ID"),
            "LEDGER_EPOCH": self._state.epoch(),
            "DECISION_ID": request.get("DECISION_ID"),
            "BUNDLE_DIGEST": request.get("BUNDLE_DIGEST"),
            "WITNESS_HEAD": request.get("WITNESS_HEAD"),
            "VERDICT": verdict,
            "BLOCKERS": blockers,
            "KEY_CUSTODY_MODEL": self._state.custody_model(),
            "ROOT_KEY_ID": self._key_id,
        }
        self._state.record_acceptance(dict(body))
        return True, [], {"ACCEPTANCE": self._sign(ACCEPTANCE_DOMAIN, body)}

    OPS = {
        "HELLO": op_hello,
        "STATE_SUMMARY": op_state_summary,
        "ADVANCE_EPOCH": op_advance_epoch,
        "ISSUE_DECISION": op_issue_decision,
        "SPEND_DECISION": op_spend_decision,
        "WITNESS_RESERVE": op_witness_reserve,
        "WITNESS_ABORT": op_witness_abort,
        "WITNESS_COMMIT": op_witness_commit,
        "WITNESS_HEAD": op_witness_head,
        "REQUEST_ACCEPTANCE": op_request_acceptance,
    }

    def dispatch(self, request):
        """Total dispatch: an unknown or hostile request is a typed refusal."""
        try:
            op = request.get("OP")
            handler = self.OPS.get(op) if type(op) is str else None
            if handler is None:
                return {"OK": False, "FINDINGS": [UNKNOWN_OP], "RESULT": None}
            ok, findings, result = handler(self, request)
            return {"OK": bool(ok), "FINDINGS": list(findings),
                    "RESULT": result}
        except Exception as error:
            # Fail closed: the caller learns the request did not take effect,
            # and learns nothing about trust-root internals.
            sys.stderr.write("TRUST_ROOT_CONTAINED:%s\n" % type(error).__name__)
            sys.stderr.flush()
            return {"OK": False, "FINDINGS": ["TRUST_ROOT_CONTAINED"],
                    "RESULT": None}


def serve(state_root, reader, writer):
    root = TrustRoot(state_root)
    while True:
        request, findings = FRAME.read_frame(reader)
        if findings:
            if FRAME.FRAME_CLOSED in findings:
                return 0
            # A malformed frame is answered with a typed refusal and the
            # connection is closed. We do NOT try to resynchronise a stream
            # whose framing we no longer trust.
            FRAME.write_frame(writer, {"OK": False, "FINDINGS": findings,
                                       "RESULT": None})
            return 0
        response = root.dispatch(request)
        if FRAME.write_frame(writer, response):
            return 0


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: trust_root_daemon_v011.py <state_root>\n")
        return 2
    return serve(argv[1], sys.stdin.buffer, sys.stdout.buffer)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
