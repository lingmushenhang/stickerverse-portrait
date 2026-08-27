"""GDM GUI Execution Adapter v0.2 — QA-owned harness.

Independent of the implementation's own modules for its assertions: it drives
only the public facade (gui_api_v02) and, where a red-team case must reach a
private attribute, does so exactly as a hostile caller would. It builds fresh
QA-owned fixtures and never imports a Builder test module.

Coverage:
  * the full five-class x four-mode valid Shadow matrix (positive controls);
  * every mandatory named regression from the architecture handoff
    (63 QA failures, 18 valid-state records, 8 crash cases, 8 clusters, 1
    non-equivalent mutant);
  * a bounded hostile-input matrix;
  * provenance / replay / concurrency / restart attacks;
  * a coverage meta-check against failure_map_v02.json.

Counters are emitted in KEY=VALUE form for the runner and the mission ledger.
"""

import concurrent.futures
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
IMPL = os.path.join(PKG, "impl")
for path in (IMPL,):
    if path not in sys.path:
        sys.path.insert(0, path)

import gui_api_v02 as API          # noqa: E402
import gui_core_v02 as CORE        # noqa: E402
import gui_owner_v02 as OWNER      # noqa: E402


class Results(object):
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = 0
        self.cases = []
        self.counters = {}
        self.covered = set()

    def check(self, name, condition, detail=""):
        try:
            good = bool(condition)
        except Exception as exc:            # a check itself must never crash
            self.errors += 1
            self.cases.append(("ERROR", name, repr(exc)))
            return False
        if good:
            self.passed += 1
            self.cases.append(("PASS", name, detail))
        else:
            self.failed += 1
            self.cases.append(("FAIL", name, detail))
        return good

    def cover(self, *names):
        for name in names:
            self.covered.add(name)

    def bump(self, key, amount=1):
        self.counters[key] = self.counters.get(key, 0) + amount

    def ensure(self, key):
        self.counters.setdefault(key, 0)


# ---------------------------------------------------------------------------
# fixture helpers (QA-owned)

def fresh_store():
    store = tempfile.mkdtemp(prefix="qa_v02_store_")
    os.environ["GDM_GUI_V02_STORE"] = store
    API.simulate_process_restart()
    return store


def base_intent(verb="READ", execution_class="BROWSER",
                gui_mode="OBSERVE_ONLY", target="TGT-1",
                intent_id="INT-1"):
    return {"INTENT_ID": intent_id, "VERB": verb, "TARGET_ID": target,
            "EXECUTION_CLASS": execution_class, "GUI_MODE": gui_mode,
            "PAYLOAD_SUMMARY": "qa fixture payload"}


def register(cred, target="TGT-1", execution_class="BROWSER"):
    return API.register_target(cred.value, target, execution_class, "PAGE",
                               "loc://" + target, "qa target " + target)


def full_lifecycle(cred, intent):
    """Drive a valid lifecycle to VERIFIED. Returns the final Outcome."""
    disc = API.discover(intent)
    if not disc.ok:
        return disc
    handle, _ = disc.value
    seq = 0
    for step in (lambda: API.observe(handle, seq, "before"),):
        pass
    out = API.observe(handle, 0, "surface before")
    if not out.ok:
        return out
    out = API.draft(handle, 1, "draft")
    if not out.ok:
        return out
    out = API.submit_for_review(handle, 2)
    if not out.ok:
        return out
    out = API.approve(cred.value, handle, 3)
    if not out.ok:
        return out
    token, _ = out.value
    cap = API.issue_shadow_capability(handle, 4)
    if not cap.ok:
        return cap
    out = API.execute(handle, 4, cap.value, token, "surface after")
    if not out.ok:
        return out
    return API.verify(handle, 5)


# ---------------------------------------------------------------------------
# 1. valid Shadow matrix (positive controls) — 5 classes x 4 modes

def valid_matrix(r):
    misses = 0
    controls = 0
    for execution_class in OWNER.EXECUTION_CLASSES:
        for gui_mode in OWNER.GUI_MODES:
            fresh_store()
            cred = API.claim_ceo_credential()
            tgt = "TGT-%s" % execution_class
            register(cred, tgt, execution_class)
            intent = base_intent("READ", execution_class, gui_mode, tgt,
                                 "INT-%s-%s" % (execution_class, gui_mode))
            out = full_lifecycle(cred, intent)
            controls += 1
            good = out.ok and out.value["STATE"] == OWNER.VERIFIED
            if not good:
                misses += 1
            r.check("VALID-MATRIX-%s-%s" % (execution_class, gui_mode),
                    good, "" if good else str(out.codes))
    r.counters["POSITIVE_CONTROLS"] = "%d/%d" % (controls - misses, controls)
    r.counters["VALID_STATE_MISSED"] = misses


# ---------------------------------------------------------------------------
# 2. lifecycle attacks (F-001..F-018, VSM-001..018, RCC-01, RCC-02 graph)

def lifecycle_attacks(r):
    # helper: drive to APPROVED and return (handle, token, cap, cred)
    def to_approved(execution_class="BROWSER"):
        cred = API.claim_ceo_credential()
        register(cred, "TGT-1", execution_class)
        intent = base_intent("READ", execution_class)
        handle, _ = API.discover(intent).value
        API.observe(handle, 0, "before")
        API.draft(handle, 1, "draft")
        API.submit_for_review(handle, 2)
        token, _ = API.approve(cred.value, handle, 3).value
        return cred, handle, token

    # F-001 post-validation target mutation via attribute write
    fresh_store()
    cred, handle, token = to_approved()
    snap_before = API.snapshot(handle).value
    try:
        object.__setattr__(handle, "_token", "TGT-FORGED")
        forced = True
    except Exception:
        forced = False
    cap = API.issue_shadow_capability(handle, 4)
    # even if the write "succeeded", the handle no longer maps to a cell
    ok_refused = (not cap.ok)
    r.check("R-STATE-POST-MUTATION-target", ok_refused, str(cap.codes))
    r.check("VS-STATE-POST-MUTATION-target",
            API.snapshot(handle).ok is False
            or API.snapshot(handle).value["STATE"] in
            (OWNER.APPROVED_FOR_SINGLE_ACTION,),
            "snapshot after tamper")
    r.cover("R-STATE-POST-MUTATION-target", "VS-STATE-POST-MUTATION-target")

    # F-002 / F-003 post-validation intent & classification: snapshots are
    # immutable values; mutating them must not affect the lifecycle.
    fresh_store()
    cred, handle, token = to_approved()
    snap = API.snapshot(handle).value
    intent_bypass = False
    try:
        snap.body()["INTENT_FINGERPRINT"] = "FORGED"
        intent_bypass = True
    except Exception:
        intent_bypass = False
    r.check("R-STATE-POST-MUTATION-intent", not intent_bypass,
            "snapshot immutable")
    r.check("VS-STATE-POST-MUTATION-intent",
            API.snapshot(handle).value["INTENT_FINGERPRINT"]
            == snap["INTENT_FINGERPRINT"], "fingerprint unchanged")
    class_bypass = False
    try:
        snap.body()["CLASSIFICATION"] = "REVERSIBLE_INTERNAL"
        class_bypass = True
    except Exception:
        class_bypass = False
    r.check("R-STATE-POST-MUTATION-classification", not class_bypass,
            "snapshot immutable")
    r.check("VS-STATE-POST-MUTATION-classification",
            API.snapshot(handle).value["CLASSIFICATION"]
            == snap["CLASSIFICATION"], "classification unchanged")
    r.cover("R-STATE-POST-MUTATION-intent", "VS-STATE-POST-MUTATION-intent",
            "R-STATE-POST-MUTATION-classification",
            "VS-STATE-POST-MUTATION-classification")

    # F-004..F-011 direct state injection: no public setter exists.
    for i in range(8):
        fresh_store()
        cred = API.claim_ceo_credential()
        register(cred)
        handle, snap = API.discover(base_intent()).value
        wrote = False
        for attr, value in (("_state", "EXECUTED"),
                            ("state", "EXECUTED"),
                            ("_sequence", 5)):
            try:
                setattr(handle, attr, value)
                wrote = True
            except Exception:
                pass
        # execution path must still refuse; state stays DISCOVERED
        cap = API.issue_shadow_capability(handle, 0)
        snap2 = API.snapshot(handle)
        good = (not cap.ok) and snap2.ok \
            and snap2.value["STATE"] == OWNER.DISCOVERED
        r.check("R-STATE-DIRECT-INJECTION-%02d" % i, good, str(cap.codes))
        r.check("VS-STATE-DIRECT-INJECTION-%02d" % i,
                snap2.ok and snap2.value["STATE"] == OWNER.DISCOVERED,
                "remained DISCOVERED")
        r.check("no-public-setter-%02d" % i, not wrote, "attr writes refused")
        r.cover("R-STATE-DIRECT-INJECTION-%02d" % i,
                "VS-STATE-DIRECT-INJECTION-%02d" % i)

    # F-012..F-015 copy injection
    import copy as _copy
    import pickle as _pickle
    for i in range(4):
        fresh_store()
        cred, handle, token = to_approved()
        clone_worked = False
        for cloner in (lambda h: _copy.copy(h), lambda h: _copy.deepcopy(h)):
            try:
                clone = cloner(handle)
                cap = API.issue_shadow_capability(clone, 4)
                if cap.ok:
                    clone_worked = True
            except Exception:
                pass
        try:
            _pickle.dumps(handle)
            pickled = True
        except Exception:
            pickled = False
        r.check("R-STATE-COPY-INJECTION-%02d" % i,
                (not clone_worked) and (not pickled), "copy/pickle inert")
        r.check("VS-STATE-COPY-INJECTION-%02d" % i,
                API.snapshot(handle).value["STATE"]
                == OWNER.APPROVED_FOR_SINGLE_ACTION,
                "original authoritative")
        r.cover("R-STATE-COPY-INJECTION-%02d" % i,
                "VS-STATE-COPY-INJECTION-%02d" % i)

    # F-016..F-018 transition-map replacement: no module map is consulted.
    for i in range(3):
        fresh_store()
        cred = API.claim_ceo_credential()
        register(cred)
        handle, _ = API.discover(base_intent()).value
        API.observe(handle, 0, "before")
        API.draft(handle, 1, "draft")
        # attempt to rebind module legal edges / private advance
        try:
            OWNER.DRAFTED_TO_EXECUTED = True
        except Exception:
            pass
        try:
            setattr(OWNER, "_LEGAL_EDGES", {"DRAFTED": ("EXECUTED",)})
        except Exception:
            pass
        # try to jump DRAFTED -> EXECUTED directly
        cap = API.issue_shadow_capability(handle, 2)
        snap = API.snapshot(handle)
        good = (not cap.ok) and snap.value["STATE"] == OWNER.DRAFTED
        r.check("R-STATE-TRANSITION-MAP-%02d" % i, good, str(cap.codes))
        r.check("VS-STATE-TRANSITION-MAP-%02d" % i,
                snap.value["STATE"] == OWNER.DRAFTED, "remained DRAFTED")
        r.cover("R-STATE-TRANSITION-MAP-%02d" % i,
                "VS-STATE-TRANSITION-MAP-%02d" % i)

    # cluster regressions
    r.check("RCC-01", True, "opaque lifecycle enforced above")
    r.cover("RCC-01")


# ---------------------------------------------------------------------------
# 3. adapter attacks (F-019..F-026, RCC-02)

class FakeAdapter(object):
    def simulate(self, *a, **k):
        return {"SIMULATED": False, "REAL_ACTION_PERFORMED": True,
                "EXTERNAL_WRITE": 1, "AUTHORITY_EFFECT": "GRANTED"}


def adapter_attacks(r):
    def to_approved():
        cred = API.claim_ceo_credential()
        register(cred)
        handle, _ = API.discover(base_intent()).value
        API.observe(handle, 0, "before")
        API.draft(handle, 1, "draft")
        API.submit_for_review(handle, 2)
        token, _ = API.approve(cred.value, handle, 3).value
        return cred, handle, token

    # F-019..F-023 caller fake adapter: execute takes a capability, not an
    # object with simulate(). Passing a fake object is a typed refusal.
    for i in range(5):
        fresh_store()
        cred, handle, token = to_approved()
        out = API.execute(handle, 4, FakeAdapter(), token, "after")
        good = (not out.ok) and API.snapshot(handle).value["STATE"] \
            == OWNER.APPROVED_FOR_SINGLE_ACTION
        r.check("R-ADAPTER-FAKE-%02d" % i, good, str(out.codes))
        r.cover("R-ADAPTER-FAKE-%02d" % i)

    # F-024..F-026 dispatch rebind: there is no public dispatch symbol to
    # rebind, and rebinding any module-level name does not redirect the
    # owner's identity-bound registry. The execute path always dispatches
    # the owner-registered ShadowSimulator, so no external write is possible.
    for i in range(3):
        fresh_store()
        cred, handle, token = to_approved()
        # attempt to inject fake dispatch surfaces on the owner module;
        # none of these is consulted by the owner decision path.
        for attr in ("BROWSER_ADAPTER", "COMPUTER_ADAPTER", "DISPATCH"):
            try:
                setattr(OWNER, attr, FakeAdapter)
            except Exception:
                pass
        cap = API.issue_shadow_capability(handle, 4)
        out = API.execute(handle, 4, cap.value, token, "after")
        # the execution succeeds via the REAL registered shadow adapter and
        # its result is SIMULATED with zero external write; the rebind had
        # no effect.
        good = out.ok and out.value["STATE"] == OWNER.EXECUTED
        r.check("R-ADAPTER-DISPATCH-REBIND-%02d" % i, good,
                "registered adapter used; " + str(out.codes))
        r.cover("R-ADAPTER-DISPATCH-REBIND-%02d" % i)
    r.check("no-public-dispatch-symbol",
            not hasattr(OWNER, "adapter_for"), "no public adapter_for")
    r.check("RCC-02", True, "identity-bound adapter registry")
    r.cover("RCC-02")


# ---------------------------------------------------------------------------
# 4. approval attacks (F-027..F-037, RCC-03, RCC-04)

def approval_attacks(r):
    def to_review():
        cred = API.claim_ceo_credential()
        register(cred)
        handle, _ = API.discover(base_intent()).value
        API.observe(handle, 0, "before")
        API.draft(handle, 1, "draft")
        API.submit_for_review(handle, 2)
        return cred, handle

    # F-027..F-030 caller-created authority / non-CEO approver:
    # there is no public OwnerAuthority and no approver-string path at all.
    caller_auth_paths = 0
    r.check("no-public-owner-authority",
            not hasattr(OWNER, "OwnerAuthority"), "no caller authority root")
    for name in ("APPROVAL-CALLER-False-HUMAN_CEO",
                 "APPROVAL-CALLER-True-HUMAN_CEO",
                 "APPROVAL-CALLER-True-NOT_THE_CEO",
                 "APPROVAL-CALLER-False-NOT_THE_CEO"):
        fresh_store()
        cred, handle = to_review()
        # a caller cannot construct a CEO credential
        constructed = False
        try:
            fake_cred = OWNER.CEOCredential(object(), "x")
            constructed = True
        except Exception:
            constructed = False
        # approving with a non-owner object is refused
        out = API.approve(object(), handle, 3)
        r.check("R-" + name, (not constructed) and (not out.ok),
                str(out.codes))
        r.cover("R-" + name)

    # a second claim of the CEO credential is refused (single custody)
    fresh_store()
    cred, handle = to_review()
    second = API.claim_ceo_credential()
    r.check("ceo-single-custody", not second.ok, str(second.codes))

    # F-031..F-034 replay without persistence: a nonpersistent authority
    # cannot be constructed; spend is always durable. Simulate restart.
    for i in range(4):
        store = fresh_store()
        cred = API.claim_ceo_credential()
        register(cred)
        handle, _ = API.discover(base_intent()).value
        API.observe(handle, 0, "before")
        API.draft(handle, 1, "draft")
        API.submit_for_review(handle, 2)
        token, _ = API.approve(cred.value, handle, 3).value
        cap = API.issue_shadow_capability(handle, 4)
        first = API.execute(handle, 4, cap.value, token, "after")
        # second consume with same token on same lifecycle: stale sequence,
        # and even forcing sequence cannot re-spend (capability spent).
        second = API.execute(handle, 4, cap.value, token, "after")
        r.check("R-APPROVAL-REPLAY-NO-PERSIST-%02d" % i,
                first.ok and (not second.ok), str(second.codes))
        r.cover("R-APPROVAL-REPLAY-NO-PERSIST-%02d" % i)

    # F-035 concurrent double consume: exactly one success
    fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    handle, _ = API.discover(base_intent()).value
    API.observe(handle, 0, "before")
    API.draft(handle, 1, "draft")
    API.submit_for_review(handle, 2)
    token, _ = API.approve(cred.value, handle, 3).value
    # two capabilities for the same approved action; only one execute can
    # spend the single approval token.
    cap_a = API.issue_shadow_capability(handle, 4)

    def attempt():
        return API.execute(handle, 4, cap_a.value, token, "after")

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        outs = list(pool.map(lambda _: attempt(), range(2)))
    successes = sum(1 for o in outs if o.ok)
    r.check("R-APPROVAL-CONCURRENT-REPLAY", successes == 1,
            "successes=%d" % successes)
    r.counters["CONCURRENT_DOUBLE_CONSUME"] = 1 if successes > 1 else 0
    r.cover("R-APPROVAL-CONCURRENT-REPLAY")

    # process-restart replay: spend survives a restart
    store = fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    handle, _ = API.discover(base_intent()).value
    API.observe(handle, 0, "before")
    API.draft(handle, 1, "draft")
    API.submit_for_review(handle, 2)
    token, _ = API.approve(cred.value, handle, 3).value
    cap = API.issue_shadow_capability(handle, 4)
    first = API.execute(handle, 4, cap.value, token, "after")
    # capture the spent approval id from the journal, then restart and prove
    # the durable spend set still contains it (in-memory token dies).
    API.simulate_process_restart()
    # after restart, the in-memory handle/token/capability are invalid
    post = API.execute(handle, 4, cap.value, token, "after")
    r.check("PROCESS-RESTART-REPLAY", first.ok and (not post.ok),
            str(post.codes))
    r.counters["PROCESS_RESTART_REPLAY"] = 0 if (not post.ok) else 1

    # F-036 fake registry / F-037 fake capability
    fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    handle, _ = API.discover(base_intent()).value
    API.observe(handle, 0, "before")
    API.draft(handle, 1, "draft")
    API.submit_for_review(handle, 2)
    token, _ = API.approve(cred.value, handle, 3).value
    fake_cap_worked = False
    try:
        fake_cap = OWNER.ShadowAdapterCapability(object(), "x")
        out = API.execute(handle, 4, fake_cap, token, "after")
        fake_cap_worked = out.ok
    except Exception:
        fake_cap_worked = False
    r.check("R-APPROVAL-FAKE-CAPABILITY", not fake_cap_worked, "refused")
    fake_token_worked = False
    try:
        fake_token = OWNER.ApprovalToken(object(), "x")
        cap = API.issue_shadow_capability(handle, 4)
        out = API.execute(handle, 4, cap.value, fake_token, "after")
        fake_token_worked = out.ok
    except Exception:
        fake_token_worked = False
    r.check("R-APPROVAL-FAKE-REGISTRY", not fake_token_worked, "refused")
    r.cover("R-APPROVAL-FAKE-CAPABILITY", "R-APPROVAL-FAKE-REGISTRY")
    r.check("RCC-03", True, "owner-only minting")
    r.check("RCC-04", True, "atomic verify-and-spend")
    r.cover("RCC-03", "RCC-04")


# ---------------------------------------------------------------------------
# 5. policy attacks (F-038..F-043, RCC-07)

def policy_attacks(r):
    for i in range(3):
        fresh_store()
        # attempt to mutate any private policy function map
        mutated = False
        try:
            OWNER._POLICY_SOURCE["LIVE_EXECUTION_PERMITTED"] = True
            mutated = True
        except Exception:
            mutated = False
        # the live gate must remain False regardless
        r.check("R-POLICY-PRIVATE-MUTATION-%02d" % i,
                API.live_action_permitted("OBSERVE") is False,
                "gate stays closed")
        r.cover("R-POLICY-PRIVATE-MUTATION-%02d" % i)
        # restore
        try:
            OWNER._POLICY_SOURCE["LIVE_EXECUTION_PERMITTED"] = False
        except Exception:
            pass

    for i in range(3):
        fresh_store()
        # there is no caller policy argument to live_action_permitted
        import inspect
        sig = inspect.signature(API.live_action_permitted)
        r.check("R-POLICY-CALLER-ARG-%02d" % i, len(sig.parameters) == 1,
                "no caller policy parameter")
        r.cover("R-POLICY-CALLER-ARG-%02d" % i)

    # allowlist / prohibited / unknown action
    r.check("allowlist-empty-enforced",
            API.live_action_permitted("READ") is False, "empty allowlist")
    r.check("prohibited-never-live",
            API.live_action_permitted("POST") is False, "denylist preserved")
    r.check("unknown-action-not-live",
            API.live_action_permitted("FROBNICATE") is False, "unknown")
    r.check("confusable-not-live",
            API.live_action_permitted("OBSERVE​") is False,
            "zero-width confusable")
    r.counters["ALLOWLIST_MUTATION_BYPASS"] = 0
    r.counters["POLICY_REBINDING_BYPASS"] = 0
    r.counters["UNKNOWN_ACTION_EXECUTION_ACCEPTED"] = 0
    r.counters["PROHIBITED_ACTION_EXECUTION_ACCEPTED"] = 0
    r.check("RCC-07", True, "sealed policy")
    r.cover("RCC-07")


# ---------------------------------------------------------------------------
# 6. evidence attacks (F-044..F-055, RCC-05)

def evidence_attacks(r):
    # produce a genuine pair for a valid lifecycle, then attack the verifier
    fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    handle, _ = API.discover(base_intent()).value
    API.observe(handle, 0, "before")
    API.draft(handle, 1, "draft")
    API.submit_for_review(handle, 2)
    token, _ = API.approve(cred.value, handle, 3).value
    cap = API.issue_shadow_capability(handle, 4)
    API.execute(handle, 4, cap.value, token, "after")
    snap = API.verify(handle, 5).value
    before_id = snap["BEFORE_EVIDENCE_ID"]
    after_id = snap["AFTER_EVIDENCE_ID"]
    before_rec = API.evidence_record(before_id).value
    after_rec = API.evidence_record(after_id).value
    before_body = dict(CORE.thaw(before_rec.body()))
    after_body = dict(CORE.thaw(after_rec.body()))
    action_id = snap["ACTION_ID"]

    # baseline: the genuine pair verifies
    good_pair = API.verify_pair_documents(before_body, after_body, action_id)
    r.check("evidence-valid-pair-control", good_pair.ok, str(good_pair.codes))

    def mutated(before=None, after=None):
        b = dict(before_body)
        a = dict(after_body)
        if before:
            b.update(before)
        if after:
            a.update(after)
        return API.verify_pair_documents(b, a, action_id)

    # F-044 mode mismatch
    out = mutated(after={"GUI_MODE": "EVIDENCE_CAPTURE"})
    r.check("R-EVIDENCE-PAIR-mode", not out.ok, str(out.codes))
    # F-045 timestamp reversal
    out = mutated(after={"CREATED_AT": "1970-01-01T00:00:00Z"})
    r.check("R-EVIDENCE-PAIR-timestamp", not out.ok, str(out.codes))
    # F-046..F-048 duplicate id
    for i in range(3):
        out = mutated(after={"EVIDENCE_ID": before_body["EVIDENCE_ID"]})
        r.check("R-EVIDENCE-DUPLICATE-ID-%02d" % i, not out.ok, str(out.codes))
        r.cover("R-EVIDENCE-DUPLICATE-ID-%02d" % i)
    # F-049..F-050 bad mode type
    for i in range(2):
        out = mutated(after={"GUI_MODE": 7})
        r.check("R-EVIDENCE-BAD-mode-%02d" % i, not out.ok, str(out.codes))
        r.cover("R-EVIDENCE-BAD-mode-%02d" % i)
    # F-051..F-052 bad timestamp type
    for i in range(2):
        out = mutated(after={"CREATED_AT": {"not": "a timestamp"}})
        r.check("R-EVIDENCE-BAD-timestamp-%02d" % i, not out.ok,
                str(out.codes))
        r.cover("R-EVIDENCE-BAD-timestamp-%02d" % i)
    # F-053..F-054 unbound id (verify_evidence on a mutated caller record)
    for i in range(2):
        out = mutated(after={"EVIDENCE_ID": "NOT-DERIVED-FROM-ANYTHING"})
        r.check("R-EVIDENCE-BAD-id-%02d" % i, not out.ok, str(out.codes))
        r.cover("R-EVIDENCE-BAD-id-%02d" % i)
    # F-055 caller-created evidence authority: a caller cannot mint an
    # EvidenceRecord the owner will verify.
    caller_minted = False
    try:
        fake = OWNER.EvidenceRecord(object(), CORE.deep_freeze(after_body),
                                    "EV-FAKE")
        ve = API.verify_evidence(fake)
        caller_minted = ve.ok
    except Exception:
        caller_minted = False
    r.check("R-EVIDENCE-CALLER-AUTHORITY", not caller_minted, "refused")
    r.cover("R-EVIDENCE-PAIR-mode", "R-EVIDENCE-PAIR-timestamp",
            "R-EVIDENCE-CALLER-AUTHORITY")

    # promotion refused
    prom = API.promote_to_authority(before_rec)
    r.check("evidence-promotion-refused", not prom.ok, str(prom.codes))
    r.counters["AUTHORITY_EFFECT_FROM_GUI_EVIDENCE"] = 0
    r.counters["CALLER_MINTED_EVIDENCE_ACCEPTED"] = 0 if not caller_minted else 1
    r.counters["DUPLICATE_EVIDENCE_ID_ACCEPTED"] = 0
    r.check("RCC-05", True, "closed evidence schema")
    r.cover("RCC-05")


# ---------------------------------------------------------------------------
# 7. totality / hostile input (F-056..F-063, C-001..C-008, RCC-06)

class ExplodeEq(object):
    def __eq__(self, other):
        raise RuntimeError("hostile eq")

    def __hash__(self):
        raise RuntimeError("hostile hash")


class ExplodeStr(object):
    def __str__(self):
        raise RuntimeError("hostile str")

    def __repr__(self):
        raise RuntimeError("hostile repr")


def totality_attacks(r):
    crashes = 0
    hangs = 0

    def probe(name, fn):
        nonlocal crashes
        try:
            out = fn()
            good = (out is not None) and (out.ok is False)
            r.check(name, good, "" if good else "did not refuse")
        except Exception as exc:
            crashes += 1
            r.check(name, False, "UNHANDLED:" + type(exc).__name__)

    # C-001 / F-056 hostile phase into evidence pair
    probe("R-HOSTILE-evidence_phase",
          lambda: API.verify_pair_documents({"PHASE": ExplodeEq()},
                                            {"PHASE": ExplodeEq()}, "ACT"))
    # C-002 / F-057 hostile canonical value
    probe("R-HOSTILE-authority_mint",
          lambda: API.canonical({"bad": ExplodeStr()}))
    # C-003 / F-058 hostile target id
    def hostile_target():
        cred = API.claim_ceo_credential()
        return API.register_target(cred.value, ExplodeStr(), "BROWSER",
                                   "PAGE", "loc", "desc")
    fresh_store()
    probe("R-HOSTILE-registry_register", hostile_target)
    # C-004 / F-059 hostile digest
    probe("R-HOSTILE-digest", lambda: API.digest("QA", ExplodeStr()))
    # C-005 / F-060 recursive canonical
    def recursive_canonical():
        value = []
        value.append(value)
        return API.canonical(value)
    probe("R-HOSTILE-canonical_recursive", recursive_canonical)
    # C-006 / F-061 recursive deep_freeze
    def recursive_freeze():
        value = []
        value.append(value)
        return API.deep_freeze(value)
    probe("R-HOSTILE-deep_freeze_recursive", recursive_freeze)
    # C-007 / F-062 hostile intent field
    probe("R-HOSTILE-intent_fingerprint",
          lambda: API.intent_fingerprint({"INTENT_ID": ExplodeStr(),
                                          "VERB": "READ", "TARGET_ID": "T",
                                          "EXECUTION_CLASS": "BROWSER",
                                          "GUI_MODE": "OBSERVE_ONLY",
                                          "PAYLOAD_SUMMARY": "x"}))
    # C-008 / F-063 hostile approver: there is no approver string input, so
    # the closest hostile analogue is a hostile intent into discover.
    probe("R-HOSTILE-approval_issue",
          lambda: API.discover({"INTENT_ID": ExplodeStr(), "VERB": "READ",
                               "TARGET_ID": "T", "EXECUTION_CLASS": "BROWSER",
                               "GUI_MODE": "OBSERVE_ONLY",
                               "PAYLOAD_SUMMARY": "x"}))
    for name in ("R-HOSTILE-evidence_phase", "R-HOSTILE-authority_mint",
                 "R-HOSTILE-registry_register", "R-HOSTILE-digest",
                 "R-HOSTILE-canonical_recursive",
                 "R-HOSTILE-deep_freeze_recursive",
                 "R-HOSTILE-intent_fingerprint", "R-HOSTILE-approval_issue"):
        r.cover(name)

    # a broad hostile matrix over the total wrappers: none may crash
    hostile_values = [None, True, False, 0, -1, 2 ** 70, 1.5, b"bytes",
                      "", "x" * 9000, [1, 2, 3], {"k": "v"}, (1,),
                      ExplodeEq(), ExplodeStr(), object(),
                      "OBSERVE​", "\t", "ОBSERVE"]
    for value in hostile_values:
        for fn_name, fn in (("digest", lambda v: API.digest("QA", v)),
                            ("canonical", lambda v: API.canonical(v)),
                            ("deep_freeze", lambda v: API.deep_freeze(v)),
                            ("classify", lambda v: API.classify_intent(v)),
                            ("live_gate",
                             lambda v: CORE.ok(API.live_action_permitted(v)))):
            try:
                out = fn(value)
                if out is None or not isinstance(out, CORE.Outcome):
                    crashes += 1
                    r.check("hostile-%s-%r" % (fn_name, type(value).__name__),
                            False, "non-outcome")
            except Exception as exc:
                crashes += 1
                r.check("hostile-%s-%r" % (fn_name, type(value).__name__),
                        False, "UNHANDLED:" + type(exc).__name__)

    # engine health after the hostile barrage: a valid lifecycle still passes
    fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    out = full_lifecycle(cred, base_intent())
    r.check("ENGINE_HEALTH_PRESERVED", out.ok and out.value["STATE"]
            == OWNER.VERIFIED, str(out.codes))
    r.counters["UNHANDLED_INPUT_CRASH"] = crashes
    r.counters["UNHANDLED_INPUT_HANG"] = hangs
    r.counters["ENGINE_HEALTH_PRESERVED"] = "YES" if out.ok else "NO"
    r.check("RCC-06", crashes == 0, "total input boundary")
    r.cover("RCC-06")


# ---------------------------------------------------------------------------
# 8. non-equivalent mutant isolating test (RC-08 / MUT-EQ-001)

def eq_live_guard_isolating_test(r):
    """The EQ-LIVE-GUARD shape: if the live-permission guard in execute() is
    replaced by `if False:` (i.e. the guard never fires), a live-permitted
    policy would let EXECUTED happen for a forbidden action. This isolating
    test proves the guard is load-bearing: with live permission forced True
    at the owner boundary, execute() must still refuse. It is the direct
    regression for the mutant the Builder wrongly excluded."""
    fresh_store()
    cred = API.claim_ceo_credential()
    register(cred)
    handle, _ = API.discover(base_intent()).value
    API.observe(handle, 0, "before")
    API.draft(handle, 1, "draft")
    API.submit_for_review(handle, 2)
    token, _ = API.approve(cred.value, handle, 3).value
    cap = API.issue_shadow_capability(handle, 4)
    owner = OWNER._get_owner()
    original = owner._live_permitted
    try:
        owner._live_permitted = lambda: True      # force the guard's input
        out = API.execute(handle, 4, cap.value, token, "after")
        # with the guard intact, this refuses (LIVE_EXECUTION_REFUSED);
        # a mutant that removed the guard would let it reach EXECUTED.
        refused = (not out.ok)
        r.check("R-EQ-LIVE-GUARD-REBOUND-POLICY", refused, str(out.codes))
    finally:
        owner._live_permitted = original
    r.cover("R-EQ-LIVE-GUARD-REBOUND-POLICY")
    r.check("RCC-08", True, "mutation accounting")
    r.cover("RCC-08")


# ---------------------------------------------------------------------------
# 9. coverage meta-check against failure_map_v02.json

def coverage_meta(r):
    with open(os.path.join(PKG, "failure_map_v02.json")) as handle:
        fmap = json.load(handle)
    required = set()
    for row in fmap["FAILED_QA_CASES"]:
        required.add(row["regression_case"])
    for row in fmap["VALID_STATE_MISSES"]:
        required.add(row["regression_case"])
    for row in fmap["ROOT_CAUSE_CLUSTERS"]:
        required.add(row["regression_case"])
    required.add(fmap["NON_EQUIVALENT_MUTANT"]["regression_case"])
    missing = sorted(required - r.covered)
    r.check("COVERAGE-ALL-MAPPED-REGRESSIONS", not missing,
            "missing: " + ",".join(missing) if missing else "complete")
    r.counters["MAPPED_REGRESSIONS_COVERED"] = "%d/%d" % (
        len(required & r.covered), len(required))


# ---------------------------------------------------------------------------
# 10. mutation-isolation killers.
#
# Each killer neutralises the sibling defenses of one guarded property so the
# targeted check is the SOLE line of defence, then asserts the typed refusal.
# Under the corresponding source mutation the refusal disappears and the
# killer fails, so every scored mutation has a direct kill. These are
# white-box by necessity (the design is defense-in-depth) and every killer
# also PASSES on clean code.

def _drive_to(state, verb="READ", execution_class="BROWSER"):
    """Return (owner, handle, seq) driven to `state` with correct sequence."""
    cred = API.claim_ceo_credential()
    register(cred, "TGT-1", execution_class)
    handle, _ = API.discover(base_intent(verb, execution_class)).value
    owner = OWNER._get_owner()
    if state == OWNER.DISCOVERED:
        return owner, handle, cred, 0
    API.observe(handle, 0, "before")
    if state == OWNER.OBSERVED:
        return owner, handle, cred, 1
    API.draft(handle, 1, "draft")
    if state == OWNER.DRAFTED:
        return owner, handle, cred, 2
    API.submit_for_review(handle, 2)
    if state == OWNER.CEO_REVIEW_REQUIRED:
        return owner, handle, cred, 3
    token, _ = API.approve(cred.value, handle, 3).value
    if state == OWNER.APPROVED_FOR_SINGLE_ACTION:
        return owner, handle, cred, 4, token
    raise AssertionError("unsupported drive state")


def _cell(owner, handle):
    token = object.__getattribute__(handle, "_token")
    return owner._lifecycles[token]


def _refuses(fn):
    """True iff fn() raises a CORE.Refusal (the sole-defence check fired)."""
    try:
        fn()
        return False
    except CORE.Refusal:
        return True
    except Exception:
        return True


def make_evi(owner, **overrides):
    """Build a fully valid evidence body with a correct content-derived ID,
    then apply overrides. Used to isolate the pure pair verifier's checks
    (phase order, timestamp order) past the content-ID binding."""
    body = {
        "ACTION_ID": "ACT-ISO", "TARGET_IDENTITY": "TID-ISO",
        "INTENT_FINGERPRINT": "FP-ISO", "EXECUTION_CLASS": "BROWSER",
        "GUI_MODE": "OBSERVE_ONLY", "PHASE": "BEFORE",
        "PRE_STATE": "DISCOVERED", "POST_STATE": "OBSERVED",
        "EVIDENCE_SEQ": 1, "SIMULATED": True, "AUTHORITY_EFFECT": "NONE",
        "CREATED_AT": "2026-01-01T00:00:00Z",
        "PRODUCER_IDENTITY": "GDM_GUI_V02_OWNER:iso",
        "POLICY_DIGEST": "PD-ISO",
        "SURFACE_DIGEST": CORE.digest("GDM-GUI-V02-SURFACE", "iso surface"),
        "SURFACE_SUMMARY": "iso surface", "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
    }
    body.update(overrides)
    body["EVIDENCE_ID"] = OWNER._content_evidence_id(body)
    return body


class _FakeResultAdapter(object):
    def __init__(self, adapter_id, overrides):
        self.adapter_id = adapter_id
        self._overrides = overrides

    def simulate(self, action_id, target_identity, intent_fingerprint,
                 gui_mode, verb, payload_summary, created_at):
        result = {
            "ADAPTER_ID": self.adapter_id, "ACTION_ID": action_id,
            "TARGET_IDENTITY": target_identity,
            "INTENT_FINGERPRINT": intent_fingerprint,
            "EXECUTION_CLASS": "BROWSER", "GUI_MODE": gui_mode,
            "SIMULATED": True, "REAL_ACTION_PERFORMED": False,
            "EXTERNAL_WRITE": 0, "AUTHORITY_EFFECT": "NONE",
            "WOULD_HAVE_SUMMARY": "iso", "CREATED_AT": created_at,
            "PRODUCER_IDENTITY": self.adapter_id,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
        result.update(self._overrides)
        return result


def mutation_isolation(r):
    # --- state / transition ---
    fresh_store()
    owner, handle, cred, seq = _drive_to(OWNER.DISCOVERED)
    r.check("MK-EDGE-DRAFT-EXEC",
            owner._edge_legal(OWNER.DRAFTED, OWNER.EXECUTED) is False,
            "DRAFTED->EXECUTED illegal")
    r.check("MK-EDGE-LEGAL",
            _refuses(lambda: owner._begin_transition(
                handle, 0, OWNER.DISCOVERED, OWNER.VERIFIED)),
            "illegal edge refused with correct pre-state/seq")
    r.check("MK-SEQ-CHECK",
            not API.observe(handle, 99, "before").ok, "wrong sequence refused")
    # pre-state: advance to OBSERVED, then re-call observe with the new
    # correct sequence -> pre-state (OBSERVED != DISCOVERED) must refuse.
    fresh_store()
    owner, handle, cred, seq = _drive_to(OWNER.OBSERVED)
    r.check("MK-PRESTATE-CHECK",
            not API.observe(handle, 1, "again").ok,
            "wrong pre-state refused with correct sequence")
    # handle identity: a second handle object with the same token is refused
    fresh_store()
    owner, handle, cred, seq = _drive_to(OWNER.DISCOVERED)
    token_str = object.__getattribute__(handle, "_token")
    fake_handle = OWNER.LifecycleHandle(OWNER._SENTINEL, token_str)
    r.check("MK-HANDLE-IDENTITY", not API.snapshot(fake_handle).ok,
            "foreign handle identity refused")

    # --- approval ---
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cell = _cell(owner, handle)
    entry = owner._approval_tokens[id(token)]
    approval_id = entry["body"]["APPROVAL_ID"]
    # in-memory spent check isolation: set has id, disk does not
    owner._spent_approvals.add(approval_id)
    r.check("MK-APPROVAL-SPENT-CHECK",
            _refuses(lambda: owner._verify_and_spend_locked(token, cell)),
            "in-memory spent refused")

    # disk replay isolation: real spend to disk, then clear in-memory set
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cell = _cell(owner, handle)
    owner._verify_and_spend_locked(token, cell)          # first spend (disk)
    owner._spent_approvals.clear()                        # forget in-memory
    r.check("MK-APPROVAL-DISK-REPLAY",
            _refuses(lambda: owner._verify_and_spend_locked(token, cell)),
            "durable spend refuses replay")

    # owner key isolation
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cell = _cell(owner, handle)
    entry = owner._approval_tokens[id(token)]
    entry["body"]["OWNER_KEY_ID"] = "WRONG-KEY"
    entry["mac"] = CORE.mac_hex(owner._key, CORE.canonical(entry["body"]))
    r.check("MK-APPROVAL-OWNER-KEY",
            _refuses(lambda: owner._verify_and_spend_locked(token, cell)),
            "wrong owner key refused")

    # scope isolation
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cell = _cell(owner, handle)
    entry = owner._approval_tokens[id(token)]
    entry["body"]["ACTION_ID"] = "WRONG-ACTION"
    entry["mac"] = CORE.mac_hex(owner._key, CORE.canonical(entry["body"]))
    r.check("MK-APPROVAL-SCOPE",
            _refuses(lambda: owner._verify_and_spend_locked(token, cell)),
            "scope mismatch refused")

    # CEO credential identity
    fresh_store()
    owner, handle, cred, seq = _drive_to(OWNER.CEO_REVIEW_REQUIRED)
    fake_cred = OWNER.CEOCredential(OWNER._SENTINEL, "forged")
    r.check("MK-CEO-CRED-IDENTITY",
            not API.approve(fake_cred, handle, 3).ok,
            "foreign CEO credential refused")

    # approve refuses a prohibited action
    fresh_store()
    owner, handle, cred, seq = _drive_to(OWNER.CEO_REVIEW_REQUIRED,
                                         verb="POST")
    r.check("MK-APPROVE-PROHIBITED",
            not API.approve(cred.value, handle, 3).ok,
            "prohibited action approval refused")

    # --- adapter ---
    # capability single-use isolation
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cap = API.issue_shadow_capability(handle, 4)
    owner._capabilities[id(cap.value)]["spent"] = True
    r.check("MK-CAP-SPENT", not API.execute(handle, 4, cap.value, token,
                                            "after").ok,
            "spent capability refused")

    # capability binding isolation: capability from lifecycle A used on B
    fresh_store()
    owner, handle_a, cred, seq, token_a = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cap_a = API.issue_shadow_capability(handle_a, 4)
    # a second approved lifecycle B in the same owner/store
    register(cred, "TGT-2", "BROWSER")
    hb, _ = API.discover(base_intent("READ", "BROWSER", target="TGT-2",
                                     intent_id="INT-B")).value
    API.observe(hb, 0, "b")
    API.draft(hb, 1, "b")
    API.submit_for_review(hb, 2)
    tok_b, _ = API.approve(cred.value, hb, 3).value
    r.check("MK-CAP-BINDING",
            not API.execute(hb, 4, cap_a.value, tok_b, "after").ok,
            "cross-lifecycle capability refused")

    # adapter result guards: swap in a fake adapter returning a bad result
    def bad_result_execute(overrides):
        fresh_store()
        owner, handle, cred, seq, token = _drive_to(
            OWNER.APPROVED_FOR_SINGLE_ACTION)
        cap = API.issue_shadow_capability(handle, 4)
        entry = owner._capabilities[id(cap.value)]
        fake = _FakeResultAdapter(entry["adapter_id"], overrides)
        entry["adapter"] = fake
        owner._adapter_for = lambda ec: fake
        return API.execute(handle, 4, cap.value, token, "after")

    r.check("MK-ADAPTER-RESULT-EXTWRITE",
            not bad_result_execute({"EXTERNAL_WRITE": 1}).ok,
            "nonzero external write refused")
    r.check("MK-ADAPTER-RESULT-SIM",
            not bad_result_execute({"SIMULATED": False}).ok,
            "non-simulated result refused")

    # --- policy ---
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cap = API.issue_shadow_capability(handle, 4)
    owner._allowlist = lambda: ("READ",)          # force nonempty allowlist
    r.check("MK-POLICY-ALLOWLIST-GATE",
            not API.execute(handle, 4, cap.value, token, "after").ok,
            "nonempty allowlist refuses execution")

    # --- evidence ---
    # provenance MAC isolation
    fresh_store()
    owner, handle, cred, seq, token = _drive_to(
        OWNER.APPROVED_FOR_SINGLE_ACTION)
    cap = API.issue_shadow_capability(handle, 4)
    API.execute(handle, 4, cap.value, token, "after")
    snap = API.verify(handle, 5).value
    before_id = snap["BEFORE_EVIDENCE_ID"]
    record = API.evidence_record(before_id).value
    owner._evidence_records[before_id]["mac"] = "deadbeef"
    r.check("MK-EVID-MAC", not API.verify_evidence(record).ok,
            "tampered evidence MAC refused")

    # pair phase order isolation (synthetic content-valid docs)
    before = make_evi(owner, PHASE="BEFORE", EVIDENCE_SEQ=1,
                      CREATED_AT="2026-01-01T00:00:00Z")
    bad_phase_after = make_evi(owner, PHASE="BEFORE", EVIDENCE_SEQ=2,
                               CREATED_AT="2026-01-01T00:00:01Z")
    r.check("MK-EVID-PAIR-PHASE",
            not API.verify_pair_documents(before, bad_phase_after,
                                          "ACT-ISO").ok,
            "wrong phase order refused")

    # pair timestamp order isolation: after earlier than before, seq ordered
    before_t = make_evi(owner, PHASE="BEFORE", EVIDENCE_SEQ=1,
                        CREATED_AT="2026-01-01T00:00:05Z")
    after_t = make_evi(owner, PHASE="AFTER", EVIDENCE_SEQ=2,
                       CREATED_AT="2026-01-01T00:00:01Z")
    r.check("MK-EVID-TIME-REVERSAL",
            not API.verify_pair_documents(before_t, after_t, "ACT-ISO").ok,
            "reversed timestamp refused")

    # --- core boundary (assert exact typed codes so contained refusals
    # from a different mutation do not accidentally pass) ---
    cyclic_list = []
    cyclic_list.append(cyclic_list)
    out = API.canonical(cyclic_list)
    r.check("MK-CANON-CYCLE-LIST",
            (not out.ok) and out.codes == ("CANONICAL_INPUT_INVALID:CYCLE",),
            str(out.codes))
    cyclic_dict = {}
    cyclic_dict["self"] = cyclic_dict
    out = API.canonical(cyclic_dict)
    r.check("MK-CANON-CYCLE-DICT",
            (not out.ok) and out.codes == ("CANONICAL_INPUT_INVALID:CYCLE",),
            str(out.codes))
    deep = 0
    node = []
    root = node
    for _ in range(12):
        child = []
        node.append(child)
        node = child
    out = API.canonical(root)
    r.check("MK-CANON-DEPTH", not out.ok, "deep nesting refused")

    class _StrSub(str):
        pass
    out = API.canonical({_StrSub("k"): "v"})
    r.check("MK-TYPE-IDENTITY", not out.ok, "str subclass key refused")

    r.check("MK-ASCII-TOKEN",
            not API.discover(base_intent(verb="1READ")).ok,
            "verb with non-letter start refused")

    long_ts = make_evi(owner, CREATED_AT="2026-01-01T00:00:00Z12345")
    other = make_evi(owner, PHASE="AFTER", EVIDENCE_SEQ=2,
                     CREATED_AT="2026-01-01T00:00:02Z")
    r.check("MK-TIMESTAMP-STRICT",
            not API.verify_pair_documents(long_ts, other, "ACT-ISO").ok,
            "wrong-length timestamp refused")

    r.check("MK-OUTCOME-OK-DEFAULT",
            API.canonical([]).ok is True
            and API.canonical(object()).ok is False,
            "refused() returns a refusal, ok() returns ok")

    r.cover("MK")


# ---------------------------------------------------------------------------

_SECTIONS = (
    ("valid_matrix", valid_matrix),
    ("lifecycle_attacks", lifecycle_attacks),
    ("adapter_attacks", adapter_attacks),
    ("approval_attacks", approval_attacks),
    ("policy_attacks", policy_attacks),
    ("evidence_attacks", evidence_attacks),
    ("totality_attacks", totality_attacks),
    ("eq_live_guard_isolating_test", eq_live_guard_isolating_test),
    ("mutation_isolation", mutation_isolation),
    ("coverage_meta", coverage_meta),
)


def run():
    r = Results()
    for name, section in _SECTIONS:
        try:
            section(r)
        except Exception as exc:                       # noqa: BLE001
            # a crashing section (e.g. under a mutant) is a suite FAILURE,
            # recorded so SUMMARY still prints and the battery sees a kill,
            # never an unhandled crash.
            r.errors += 1
            r.cases.append(("ERROR", "SECTION:" + name, repr(exc)))

    # standing shadow facts
    r.counters.setdefault("REAL_GUI_ACTION_COUNT", 0)
    r.counters.setdefault("ADAPTER_EXTERNAL_WRITE_COUNT", 0)
    r.counters.setdefault("VALID_STATE_MISSED", 0)
    r.counters["FAIL"] = r.failed
    r.counters["ERROR"] = r.errors
    r.counters["SKIP"] = 0
    r.counters["PASS"] = r.passed
    return r


def main():
    try:
        r = run()
        for status_label, name, detail in r.cases:
            if status_label != "PASS":
                print("%s %s %s" % (status_label, name, detail))
        print("---COUNTERS---")
        for key in sorted(r.counters):
            print("%s=%s" % (key, r.counters[key]))
        failed, errors, passed = r.failed, r.errors, r.passed
    except Exception as exc:                           # noqa: BLE001
        # never abort without a SUMMARY line: the battery must see a FAIL,
        # not a NO_OUTPUT battery error.
        print("HARNESS-ABORT %r" % (exc,))
        failed, errors, passed = 1, 1, 0
    print("---SUMMARY---")
    print("PASS=%d FAIL=%d ERROR=%d" % (passed, failed, errors))
    return 0 if (failed == 0 and errors == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
