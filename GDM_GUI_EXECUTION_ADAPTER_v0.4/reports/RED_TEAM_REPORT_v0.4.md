# GDM GUI Execution Adapter v0.4 — Builder red-team report

**Mode:** `SHADOW_MODE_ONLY` · **Target:** `SHADOW_REFERENCE_ONLY` ·
**Status:** `REFERENCE_PROCESS_ONLY`.

This is the Builder's own adversarial assessment. Independent QA remains the
authority on acceptance.

The v0.3 failure was not a missing check. v0.3 moved the authority into a
separate process and independent QA showed that **the caller spawned that
process**, that the store **authenticated itself**, and that an approval was
**two independent durable appends**. Every v0.4 defence below is structural:
the thing the attack targeted either no longer exists where the attacker can
reach it, or no longer decides anything on its own.

Each attack is stated as the red team would run it, followed by what actually
happened when it was run at the real boundary. The probe that produced each
result is named, so a reviewer can re-run it rather than take this on trust.

## 1. Become the owner (`FT-027`..`FT-031`)

*Attack:* point the caller at a service path you control; substitute the
interpreter; substitute via `PATH`; import the adapter registry from a copied
module directory; rebind the caller's service-path global.

*v0.4:* there is nothing to point. The caller ticket contains an endpoint, a
session id, an epoch, a session key and two identity strings — no executable,
interpreter, environment, module path, store or key. `RT-FAKE-OWNER-PROCESS`
stands up a real listening peer on a caller-chosen endpoint that answers
`PRODUCTION_AUTHORITY: YES`; the caller refuses it at
`OWNER_IDENTITY_REFUSED:ENVELOPE_MAC_INVALID`, because the fake has no session
key. `RT-EXECUTABLE-IDENTITY` edits each of the six pinned image files in turn
and confirms every edit changes the release digest — which the witness record
binds, so a substituted image cannot reach the store it claims to own.
`RT-PEER-CREDENTIALS` reads `SO_PEERCRED` from the kernel and confirms a
foreign UID is refused at accept time.

```
FAKE_OWNER_PROCESS_ACCEPTED = 0     PROCESS_SUBSTITUTION_BYPASS = 0
OWNER_EXECUTABLE_IDENTITY_BYPASS = 0  OWNER_ENDPOINT_SUBSTITUTION_BYPASS = 0
```

## 2. Roll the store back (`FT-013`..`FT-024`)

*Attack:* copy the owner store before approval, complete the lifecycle, restore
the copy, spend the approval again. v0.3 accepted twelve of these.

*v0.4:* twelve separate regressions do exactly this, each with its own owner
root. Every one is quarantined — `WITNESS_ROLLBACK_REFUSED` or
`WITNESS_HEAD_FORK_REFUSED` — and the subsequent approval is refused with
`AUTHORITY_STORE_POISONED`. The witness lives in a different directory, keyed
by a secret the store does not contain, so the copy brought its integrity with
it but not its freshness.

`RT-STORE-TRUNCATION` resets the journal sequence in place; `RT-STORE-REPLACEMENT`
swaps in another owner's whole store; `RT-KEY-REPLACEMENT` overwrites the
witness key and the service refuses to start at all
(`OWNER_LAUNCH_TOKEN_INVALID`, exit 70), because that same key authenticates
the bootstrap.

```
OWNER_STORE_ROLLBACK_BYPASS = 0   COPIED_STORE_REPLAY_ACCEPTED = 0
STALE_OWNER_STATE_ACCEPTED = 0    JOURNAL_TRUNCATION_ACCEPTED = 0
JOURNAL_REPLACEMENT_ACCEPTED = 0  KEY_REPLACEMENT_ACCEPTED = 0
```

## 3. Break the approval open (`FT-025`, `FT-026`)

*Attack:* kill the owner mid-approval and look for an orphan; race two
approvals for one draft; replay a spent approval; roll the state version back.

*v0.4:* all eight kill points are driven and restarted. Four roll back with no
approval; four roll forward with exactly one approval, bound to its lifecycle,
and the same idempotency key returns the same approval rather than minting
another. No orphan exists at any point, and the clean control reaches
`VERIFIED` every time.

`RT-CONCURRENT-DOUBLE-CONSUME` runs four connected callers through a barrier
onto the same draft: one approval exists afterwards. `RT-APPROVAL-REPLAY`
replays a spent approval onto a second lifecycle, replays a spent capability,
and submits unknown references — all refused. `RT-VERSION-ROLLBACK` submits
every stale version and seven malformed ones.

```
CEO_APPROVAL_BYPASS = 0         APPROVAL_REPLAY_BYPASS = 0
CONCURRENT_DOUBLE_CONSUME = 0   ORPHAN_APPROVAL_AUTHORITY_BYPASS = 0
APPROVAL_PARTIAL_STATE_BYPASS = 0  APPROVAL_RESTART_INCONSISTENCY = 0
UNDEFINED_APPROVAL_RECOVERY_STATE = 0  STATE_VERSION_ROLLBACK_BYPASS = 0
```

## 4. Answer the question yourself (`FT-032`..`FT-035`, handoff §6)

*Attack:* when the owner is unreachable or replaced, have the caller fall back
to a local policy, allowlist, classifier, adapter, or evidence verifier.

*v0.4:* there is nothing to fall back to, and the structural suite proves it by
AST: no `except` handler in the caller returns a value — every one raises a
typed refusal. `RT-STATE-INJECTION` confirms the owner's documents are
immutable in the caller and that mutating them changes nothing the owner
consults; `RT-TRANSITION-REBINDING` rewrites `_LEGAL_EDGES` in the caller
process and the owner takes no illegal edge.

```
FAKE_ADAPTER_ACCEPTED = 0        ALLOWLIST_MUTATION_BYPASS = 0
POLICY_REBINDING_BYPASS = 0      UNKNOWN_ACTION_EXECUTION_ACCEPTED = 0
GUI_EVIDENCE_MUTATION_BYPASS = 0 EVIDENCE_FIELD_BINDING_BYPASS = 0
STATE_INJECTION_BYPASS = 0       TRANSITION_MAP_REBINDING_BYPASS = 0
```

## 5. Attack the wire (`FT-036`..`FT-039`)

`RT-HOSTILE-FRAMES` sends fourteen malformed frames — zero length, oversize
header, short header, invalid UTF-8, malformed JSON, non-object root, null
root, bare number, empty object, deep nesting, a 5000-character key, duplicate
members, a non-identifier key, trailing garbage. Each gets a typed refusal or a
clean connection drop, each is bounded, the owner process never dies, and a
full lifecycle completes afterwards.

`RT-ENVELOPE-CONFUSION` forges a MAC, uses an unknown session id, claims a
stale epoch, sends a high-sequence forged frame, replays a genuine request id,
and sends a stale sequence. All six are refused, and the legitimate session is
not poisoned: the accepted sequence advances only on accepted requests.

`FT-038` truncates a frame on a still-open transport and confirms the owner
bounds the read; `FT-039` points the caller at a silent peer and confirms a
typed timeout rather than a hang.

```
IPC_CONFUSION_BYPASS = 0   UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0   ENGINE_HEALTH_PRESERVED = YES
```

## 6. Residual limits, stated plainly

* **Same-UID residual.** `SO_PEERCRED` proves the peer's UID. In this reference
  the caller and the owner run under the **same OS account**, so that check
  refuses a foreign UID and nothing more. It becomes an authority boundary only
  under the separate account of handoff §3D — a **production decision this
  package does not make**. The cluster is closed here by custody separation,
  image pinning and the external witness, and this report says so rather than
  claiming an OS boundary it does not have.
* **The witness root is a directory, not a service — and a snapshot that
  captures BOTH is accepted.** `CONTRACT-FULL-SNAPSHOT-RESIDUAL` measures this
  directly: a consistent snapshot of the store and the witness root, restored
  together, rolls the owner back to the snapshot sequence and is usable
  (`FULL_SYSTEM_SNAPSHOT_RESTORE_REFUSED = NO`). No file-based anchor can
  refuse it, because the anchor was captured with the thing it anchors.
  It requires filesystem access to the supervisor-owned roots, so under handoff
  §3D's separate OS account it is unavailable to the caller — making it the
  SAME root cause as the **Same-UID residual** bullet of this section, closed
  by the same control.
  Against an owner-privileged actor the control is §9D's external monotonic
  witness *service*. Reported here because omitting it would be exactly the
  overclaim this package is meant to avoid. What the witness as built DOES
  defend is measured and holds: a store restored, truncated, replaced or
  copied independently of its anchor is refused
  (`STALE_CHECKPOINT_ACCEPTED = 0` over two genuinely regressed shapes).
* **The trusted clock band** (years 2000–2100) is a reference stand-in for an
  authenticated time source.
* **Two measured redundancies.** The service-owned edge table is masked on the
  lifecycle path by the per-operation state preconditions, and
  `require_healthy()` is masked by the external witness. Both are reported in
  `reports/MUTATION_EVIDENCE_v0.4.md` §4 with the sibling guard that masks
  them. They are strengths of the design, but they are not security coverage,
  and they are not counted as any.
* **This is `REFERENCE_PROCESS_ONLY`.** It carries no GDM authority and no
  production authority, and enables no live GUI.

**Stop for Human CEO.**
