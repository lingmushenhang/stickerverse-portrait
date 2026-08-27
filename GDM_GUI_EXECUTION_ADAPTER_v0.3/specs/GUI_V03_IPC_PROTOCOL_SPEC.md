# GUI v0.3 — Authenticated IPC Protocol Spec

**Module:** `impl/protocol_v03.py` · **Version:** `GDM_GUI_V03_IPC/1`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

The protocol carries requests from the untrusted caller process to the owner
authority service and responses back. It holds **no authority**: it frames,
canonicalizes, MACs, and validates bytes. Every binding and replay decision is
made by the service (`owner_service_v03.py`); the protocol module only
guarantees that a tampered or truncated frame becomes a typed refusal, never a
crash or a hang.

## 1. Wire format

A frame is a 4-byte unsigned big-endian length prefix `N` (`0 < N <=
MAX_FRAME`, where `MAX_FRAME = 1 MiB`) followed by exactly `N` bytes of
canonical JSON (the envelope). Canonical JSON is `sort_keys`, `(",", ":")`
separators, `ensure_ascii`, over a closed document (`gui_core_v03.canonical`).

## 2. Envelopes

Request envelope (exact key set, sorted-compared):

| Field | Meaning |
|---|---|
| `V` | protocol version, exact string `GDM_GUI_V03_IPC/1` |
| `SID` | session id (opaque hex issued by the service in HELLO) |
| `RID` | request id / nonce (unique per request within a session) |
| `SEQ` | monotonic client sequence (strictly increasing int ≥ 0) |
| `OP` | operation name, one of the closed `OPS` set |
| `ARG` | closed argument document (dict) |
| `MAC` | hex HMAC-SHA256 over `canonical(envelope without MAC)` with the session key |

Response envelope: `V`, `SID`, `RID` (echoes the request), `SEQ` (server
monotonic), `STATUS` (`OK`/`REFUSED`), and either `RESULT` (closed doc) or
`CODES` (list of typed refusal codes), plus `MAC`.

## 3. Closed operation set (`OPS`)

```
OPEN_SESSION DISCOVER OBSERVE DRAFT SUBMIT_FOR_REVIEW APPROVE
ISSUE_CAPABILITY EXECUTE VERIFY SNAPSHOT STATUS LIVE_ACTION_PERMITTED
EVIDENCE_RECORD VERIFY_EVIDENCE VERIFY_PAIR_DOCUMENTS PROMOTE_TO_AUTHORITY
```

An `OP` outside this set is refused at `encode_request`, at `verify_request`,
and again at the service dispatch (`ENVELOPE_INVALID:OP`). There is no dynamic
op, no reflection into the service, and no caller-supplied handler name.

## 4. Authentication

`_mac_over(envelope, session_key)` computes `mac_hex(session_key,
canonical(envelope without MAC))`. The session key is a fresh 32-byte secret
minted by the service per connection and delivered once in the HELLO frame
over the trusted spawn pipe (see the Process Identity spec). Constant-time
comparison (`hmac.compare_digest`) is used for every MAC check.

- `verify_request` checks the exact request shape, version, id types, `OP`
  membership, `ARG` type, MAC shape, and MAC value. It deliberately does **not**
  check SID/SEQ/nonce policy — those are the service's stateful responsibility
  (`process_request_frame`).
- `verify_response` checks the response shape, version, MAC, **and** that the
  response is bound to the exact request (`SID` and `RID`), so a caller cannot
  be fooled by a response meant for a different request.

## 5. Totality

`read_frame`, `decode_envelope`, `verify_request`, and `verify_response` are
total: invalid UTF-8, malformed JSON, a non-object root, a value outside the
closed document contract, a short header, a zero-length frame, an oversize
claim, or a truncated body each raise a typed `Refusal` built from constant
codes — hostile bytes are never formatted into a message and hostile objects
are never iterated, hashed, compared, or stringified before validation.

Framing errors are classified for the service loop:

| Condition | Code | Recoverable |
|---|---|---|
| clean EOF (0-byte header) | — | loop ends |
| header shorter than 4 bytes | `FRAME_INPUT_INVALID:SHORT_HEADER` | no — stream desynced |
| `N == 0` | `FRAME_INPUT_INVALID:ZERO_LENGTH` | yes — no body consumed |
| `N > MAX_FRAME` | `FRAME_INPUT_INVALID:OVERSIZE` | no |
| body shorter than `N` | `FRAME_INPUT_INVALID:TRUNCATED_BODY` | no |
| bad UTF-8 / JSON / non-object / non-closed | `ENVELOPE_INVALID:*` | yes — full body read |

## 6. Replay and sequence model (service-enforced)

- The monotonic client sequence advances **only on an accepted request**. An
  accepted request requires a valid MAC, which only the session-key holder can
  produce, so a hostile or malformed frame cannot raise the sequence bar for the
  legitimate client.
- Every request RID is recorded in a spent-nonce set; a duplicate RID (accepted
  or refused) is rejected `SESSION_REPLAY_REFUSED`.
- A frame whose SID does not match the live session is refused
  `ENVELOPE_INVALID:SID_UNKNOWN`; there is no cross-session acceptance.

## 7. Counters

```
PROTOCOL_VERSION = GDM_GUI_V03_IPC/1
IPC_CONFUSION_BYPASS = 0
REQUEST_RESPONSE_BINDING_BYPASS = 0
APPROVAL_REPLAY_BYPASS = 0
UNHANDLED_INPUT_CRASH = 0
UNHANDLED_INPUT_HANG = 0
```
