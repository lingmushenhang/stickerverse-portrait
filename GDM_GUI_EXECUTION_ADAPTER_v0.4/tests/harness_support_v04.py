"""GDM GUI Execution Adapter v0.4 — QA harness support.

Result accounting, owner fixtures, and the counter ledger. Kept separate from
the case bodies so that a case cannot accidentally decide its own outcome: a
case returns evidence, the harness decides PASS/FAIL, and an exception is an
ERROR — never a pass and never a silent skip.
"""

import atexit
import json
import os
import shutil
import socket
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
IMPL = os.path.join(PACKAGE, "impl")
if IMPL not in sys.path:
    sys.path.insert(0, IMPL)

import core_v04 as CORE            # noqa: E402
import wire_v04 as WIRE            # noqa: E402
import witness_v04 as WITNESS      # noqa: E402
import store_v04 as STORE          # noqa: E402
import shadow_adapters_v04 as SHADOW   # noqa: E402
import owner_service_v04 as OWNER  # noqa: E402
import supervisor_v04 as SUP       # noqa: E402
import caller_v04 as CALLER        # noqa: E402

PASS = "PASS"
FAIL = "FAIL"
ERROR = "ERROR"


class Results(object):
    """Outcome ledger. PASS, FAIL and ERROR are distinct; ERROR is never
    folded into either, and there is no SKIP that silences a case."""

    def __init__(self):
        self.rows = []
        self.counters = {}

    def record(self, case_id, outcome, detail="", section=""):
        self.rows.append({"CASE": case_id, "OUTCOME": outcome,
                          "DETAIL": str(detail)[:400], "SECTION": section})
        return outcome

    def check(self, case_id, condition, detail="", section=""):
        return self.record(case_id, PASS if condition else FAIL, detail,
                           section)

    def bump(self, counter, amount=1):
        self.counters[counter] = self.counters.get(counter, 0) + amount

    def zero(self, counter):
        self.counters.setdefault(counter, 0)

    def count(self, outcome):
        return sum(1 for r in self.rows if r["OUTCOME"] == outcome)

    def section_ids(self, section):
        return [r["CASE"] for r in self.rows if r["SECTION"] == section]

    def failures(self):
        return [r for r in self.rows if r["OUTCOME"] != PASS]

    def ok(self):
        return self.count(FAIL) == 0 and self.count(ERROR) == 0


def run_case(results, case_id, section, fn):
    """Execute one case. An uncaught exception is an ERROR, never a PASS and
    never a kill."""
    try:
        outcome, detail = fn()
    except Exception:
        return results.record(case_id, ERROR,
                              traceback.format_exc().splitlines()[-1], section)
    if outcome is True:
        return results.record(case_id, PASS, detail, section)
    if outcome is False:
        return results.record(case_id, FAIL, detail, section)
    return results.record(case_id, ERROR, "NON_BOOLEAN_OUTCOME", section)


# ---------------------------------------------------------------------------
# owner fixtures

REFERENCE_INTENT = {
    "INTENT_ID": "INT-REF-1",
    "VERB": "OBSERVE",
    "TARGET_ID": "TGT-BROWSER-1",
    "EXECUTION_CLASS": CORE.BROWSER,
    "GUI_MODE": CORE.OBSERVE_ONLY,
    "PAYLOAD_SUMMARY": "reference observation",
}


def intent(**overrides):
    doc = dict(REFERENCE_INTENT)
    doc.update(overrides)
    return doc


class OwnerFixture(object):
    """One supervisor-owned root, one launched service, one caller."""

    def __init__(self, root=None, kill_point=None, kill_op=None,
                 deadline_s=6.0):
        self.root = root or tempfile.mkdtemp(prefix="gdm-v04-qa-")
        # Registered at CREATION, not only on the success path. Previously the
        # only removal was destroy() via __exit__, so any run that ended early
        # left an owner root behind — complete with owner and witness key
        # material — outside the package this build declares as its blast
        # radius. Thirteen such roots were found by the pre-commit audit.
        atexit.register(shutil.rmtree, self.root, True)
        self.owner_root = os.path.join(self.root, "owner")
        self.supervisor = SUP.Supervisor(self.owner_root).provision()
        self.launch = self.supervisor.launch(kill_point=kill_point,
                                             kill_op=kill_op)
        self.deadline_s = deadline_s
        self.api = None
        self._wait_ready()

    def _wait_ready(self):
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            api = CALLER.GuiAdapterCaller(self.launch.caller_ticket(),
                                          deadline_s=self.deadline_s)
            try:
                api.status()
                self.api = api
                return
            except Exception:
                api.close()
                time.sleep(0.03)
        raise RuntimeError("OWNER_SERVICE_NOT_READY: "
                           + self.launch.stderr_text()[:400])

    # -- lifecycle helpers ---------------------------------------------------

    def to_state(self, state, doc=None):
        """Drive a fresh lifecycle up to `state` and return (handle, version)."""
        doc = doc or intent()
        result = self.api.discover(doc)
        handle = result["HANDLE"]
        version = result["SNAPSHOT"]["STATE_VERSION"]
        if state == CORE.DISCOVERED:
            return handle, version
        version = self.api.observe(handle, version,
                                   "surface")["SNAPSHOT"]["STATE_VERSION"]
        if state == CORE.OBSERVED:
            return handle, version
        version = self.api.draft(handle, version,
                                 "draft")["SNAPSHOT"]["STATE_VERSION"]
        if state == CORE.DRAFTED:
            return handle, version
        version = self.api.submit_for_review(
            handle, version)["SNAPSHOT"]["STATE_VERSION"]
        if state == CORE.CEO_REVIEW_REQUIRED:
            return handle, version
        approved = self.api.approve(handle, version,
                                    self.ceo_auth(handle, version))
        version = approved["SNAPSHOT"]["STATE_VERSION"]
        self.last_approval = approved["APPROVAL_REFERENCE"]
        if state == CORE.APPROVED_FOR_SINGLE_ACTION:
            return handle, version
        self.last_capability = self.api.issue_capability(
            handle, version)["CAPABILITY_REFERENCE"]
        executed = self.api.execute(handle, version, self.last_approval,
                                    self.last_capability, "after surface")
        version = executed["SNAPSHOT"]["STATE_VERSION"]
        if state == CORE.EXECUTED:
            return handle, version
        version = self.api.verify(handle,
                                  version)["SNAPSHOT"]["STATE_VERSION"]
        return handle, version

    def full_cycle(self, doc=None):
        """A complete valid lifecycle. Returns the final documents."""
        doc = doc or intent()
        result = self.api.discover(doc)
        handle = result["HANDLE"]
        version = result["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.observe(handle, version,
                                   "before surface")["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.draft(handle, version,
                                 "draft body")["SNAPSHOT"]["STATE_VERSION"]
        version = self.api.submit_for_review(
            handle, version)["SNAPSHOT"]["STATE_VERSION"]
        approved = self.api.approve(handle, version,
                                    self.ceo_auth(handle, version))
        version = approved["SNAPSHOT"]["STATE_VERSION"]
        capability = self.api.issue_capability(
            handle, version)["CAPABILITY_REFERENCE"]
        executed = self.api.execute(handle, version,
                                    approved["APPROVAL_REFERENCE"], capability,
                                    "after surface")
        version = executed["SNAPSHOT"]["STATE_VERSION"]
        verified = self.api.verify(handle, version)
        return {"HANDLE": handle, "APPROVED": approved, "EXECUTED": executed,
                "VERIFIED": verified, "CAPABILITY": capability}

    def ceo_auth(self, handle, version):
        return self.supervisor.ceo_authenticator(handle, version)

    @property
    def _client(self):
        """The caller's transport, for operations the facade exposes no
        argument shape for. Still the untrusted caller: it holds a ticket and
        nothing else."""
        return self.api._client

    # -- raw transport -------------------------------------------------------

    def raw_socket(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.deadline_s)
        sock.connect(self.supervisor.endpoint)
        return sock

    def restart(self, kill_point=None, kill_op=None):
        """Terminate and relaunch the SAME owner root. The epoch rotates."""
        if self.api is not None:
            self.api.close()
            self.api = None
        self.launch.terminate()
        self.launch = self.supervisor.launch(kill_point=kill_point,
                                             kill_op=kill_op)
        self._wait_ready()
        return self

    def stop(self):
        if self.api is not None:
            self.api.close()
            self.api = None
        self.launch.terminate()

    def destroy(self):
        self.stop()
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.destroy()
        return False


def refused(fn, *args, **kwargs):
    """Call and classify. Returns ("REFUSED", codes) for an owner refusal,
    ("TRANSPORT", code) for an unreachable or unbelievable owner,
    ("INPUT", code) for the caller declining to submit at all, or
    ("ACCEPTED", result). A crash is NOT caught here: it must surface as an
    ERROR in the case ledger."""
    try:
        return "ACCEPTED", fn(*args, **kwargs)
    except CALLER.OwnerRefusal as exc:
        return "REFUSED", list(exc.codes)
    except CALLER.TransportRefusal as exc:
        return "TRANSPORT", exc.code
    except CALLER.RequestRefusal as exc:
        return "INPUT", exc.code


REFUSAL_STATUSES = ("REFUSED", "TRANSPORT", "INPUT")


def refusal_startswith(codes, prefix):
    return any(str(c).startswith(prefix) for c in codes)
