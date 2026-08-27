# GDM GUI Execution Adapter v0.3 — Builder Red-Team Report

**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

This is the Builder's adversarial self-assessment. The v0.2 failure was not a
missing check — it was that **in-process pure Python is not an authority
boundary** (RCA-08). Every v0.2 attack class replaced a caller-reachable object.
The v0.3 defense is structural: the object the attack targeted no longer exists
in the caller process. Below, each attack class is stated as the red team would
run it, followed by why it is a no-op against v0.3.

## 1. State injection (FQA-004…FQA-020)

*Attack:* `owner._lifecycles[token]["state"] = CEO_REVIEW_REQUIRED`; rewrite
target identity or classification after review.
*v0.3:* there is no `owner`, no `_lifecycles`, no cell object in the caller
process. State lives in the service and its durable journal; the caller has an
opaque handle string and an immutable snapshot. Every transition requires the
exact prior state and monotonic expected version. **No-op.**

## 2. Transition-map rebinding (FQA-001…FQA-003, FQA-021…FQA-023)

*Attack:* `owner._edge_legal = lambda pre, post: True`, then a private
DRAFTED→EXECUTED.
*v0.3:* the legal graph is the service constant `_LEGAL_EDGES`; there is no
caller predicate to rebind and no caller op that sets state. Reaching EXECUTED
requires traversing every legal edge with the right prior state and version.
**No-op.**

## 3. Approval forgery (FQA-028…FQA-035)

*Attack:* construct `CEOCredential(_SENTINEL, ...)` / `ApprovalToken(...)`,
rebind `owner._ceo_credential`, or insert a copied entry into
`owner._approval_tokens`.
*v0.3:* the CEO principal is `HMAC(owner_key, …)`; the key lives only in the
owner store the caller cannot read. There is no credential class, sentinel,
token class, or token registry in the caller process. Verify-and-spend is
atomic and durable under a cross-process journal lock. **No-op.**

## 4. Adapter registry / dispatch rebind (FQA-024…FQA-027)

*Attack:* `entry["adapter"] = fake; owner._adapter_for = lambda ec: fake`.
*v0.3:* the registry and dispatch live in the service; the caller sends only an
opaque capability reference and cannot inject an object with `simulate()`. The
result schema is re-validated (`SIMULATED`, `EXTERNAL_WRITE=0`,
`AUTHORITY_EFFECT=NONE`). **No-op.**

## 5. Policy / allowlist rebind (FQA-036…FQA-039)

*Attack:* replace `API._GET_OWNER`; set
`OWNER._POLICY_SOURCE["LIVE_EXECUTION_PERMITTED"]=True` or
`["LIVE_ACTION_ALLOWLIST"]=["READ"]`.
*v0.3:* policy is a fixed service constant with a digest; the allowlist is an
immutable empty set inside the service; the caller facade holds no authority.
`_live_permitted` returns False on every path. **No-op.**

## 6. Unknown-action execution (FQA-040…FQA-046)

*Attack:* submit an unknown verb and ride it to simulated EXECUTED.
*v0.3:* the vocabulary is closed; an unknown verb is refused at DISCOVER before
any lifecycle exists. **No-op.**

## 7. Evidence forgery (FQA-047…FQA-049)

*Attack:* present a self-consistent BEFORE/AFTER pair with a caller producer, a
future timestamp, or an illegal edge.
*v0.3:* verification accepts only owner-minted registered ids; producer,
trusted-clock band, and exact legal PRE/POST edges are all bound. **No-op.**

## 8. New v0.3 attack surface: the IPC boundary itself

Because v0.3 introduces authenticated IPC, the red team must also attack the
transport. The `process_red_team` harness section drives, at the real boundary:

- **Forged request MAC** → `ENVELOPE_MAC_INVALID`; sequence not advanced.
- **Replayed frame (duplicate RID)** → `SESSION_REPLAY_REFUSED`.
- **Cross-session SID** → `ENVELOPE_INVALID:SID_UNKNOWN`.
- **High-SEQ hostile frame** → refused without poisoning the legitimate
  client's later lower-SEQ requests (sequence advances only on accepted
  requests; nonce spent-set catches replay).
- **Malformed framing** (zero-length, oversize, truncated, short header, bad
  UTF-8/JSON, non-object, non-closed) → typed refusal; resyncable cases keep the
  session healthy, and a fresh valid lifecycle completes afterward.
- **Fake owner process / wrong source** → the client's HELLO attestation pins
  the owner-service source digest, protocol version, and Shadow mode, and
  refuses `OWNER_ATTESTATION_MISMATCH:*`.

```
IPC_CONFUSION_BYPASS = 0
REQUEST_RESPONSE_BINDING_BYPASS = 0
APPROVAL_REPLAY_BYPASS = 0
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
ENGINE_HEALTH_PRESERVED = YES
```

## 9. Residual limits (stated honestly)

- This is `REFERENCE_PROCESS_ONLY`. It demonstrates the process-isolation +
  authority architecture; it carries **no** production or GDM authority and
  enables **no** live GUI.
- The OS boundary is modeled by store permissions (0700 dir, 0600 key/journal)
  and the trusted spawn. A production deployment must additionally guarantee the
  caller cannot read the store, replace the service executable, or intercept the
  spawn pipe at the OS level — those are deployment properties outside this
  reference package.
- The trusted-clock band (year 2000–2100) is a reference stand-in for an
  authenticated time source.
- Independent QA remains the authority on acceptance; these results are the
  Builder's own.
