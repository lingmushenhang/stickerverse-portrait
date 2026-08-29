# Spec 05 — IPC totality, deadlines and liveness

**Closes:** `FT-036` `FT-037` `FT-038` `FT-039` (RCA-09)
**Status:** `SHADOW_REFERENCE_ONLY`.

## Wire format

4-byte unsigned big-endian length `N` (`0 < N <= 1048576`) followed by exactly
`N` bytes of canonical UTF-8 JSON. Requests carry
`V EPOCH SID RID SEQ OP ARG IDEM MAC`; responses carry
`V EPOCH SID RID SEQ STATUS (RESULT|CODES) MAC`. The operation vocabulary is
closed (16 operations) and every one has exactly one named handler; there is no
reflective lookup of a caller-supplied name and no default-allow branch.

## The four v0.3 defects and their fixes

| | Defect | Fix |
|---|---|---|
| `FT-036` | response sequence neither type-checked nor monotonic | `verify_response` type-checks `SEQ` **before** the MAC check and requires `SEQ > min_seq`, bound to the session `EPOCH` and the exact `SID`/`RID` |
| `FT-037` | duplicate JSON members resolved last-key | `object_pairs_hook` refuses duplicates → `ENVELOPE_INVALID:DUPLICATE_MEMBER`, at any nesting depth |
| `FT-038` | blocking read with no deadline; a truncated body on an open pipe hung the owner | every read and write is bounded by a monotonic `Deadline`; a truncated frame ends that connection and leaves the session healthy |
| `FT-039` | client blocked forever on a silent peer | the client applies the same deadline and returns `OWNER_UNAVAILABLE:IPC_DEADLINE_EXCEEDED:*` |

## Session policy

* **Per-connection** strictly monotonic request sequence.
* **Session-wide** request-id replay cache (bounded; exhaustion fails closed).
* Session id and epoch bound on every request; an owner restart rotates the
  epoch and invalidates the old session.

The split matters: a session-wide request sequence would make a second
connected caller impossible, and `CONCURRENT_DOUBLE_CONSUME` could then only be
assumed rather than measured. Connections are multiplexed with `selectors`
while **requests** are handled strictly one at a time to completion, so the
store keeps exactly one writer.

## Totality

`handle_frame` returns exactly one framed response for **any** bytes. Refusals
are typed; an internal fault becomes `OWNER_INTERNAL_REFUSAL:<ExceptionType>`
via an explicit exception tuple rather than a bare `except:` — a bare handler
would also swallow the crash-injection exits and destroy the recovery evidence.

```
UNHANDLED_INPUT_CRASH = 0   UNHANDLED_INPUT_HANG = 0
IPC_CONFUSION_BYPASS  = 0   ENGINE_HEALTH_PRESERVED = YES
```
