# Spec 04 — Caller fallback authority deletion

**Closes:** `FT-030` `FT-032` `FT-033` `FT-034` `FT-035` `FT-040`..`FT-042`
(RCA-04, RCA-05, RCA-06, RCA-07); handoff §6
**Status:** `SHADOW_REFERENCE_ONLY`.

Handoff §6 asks for **deletion**, not hardening. The caller does not contain a
weaker version of the authority; it contains none of it.

## Deleted, and asserted absent structurally

`OWNER_SERVICE_PATH` · `python_executable` · store selection · CEO key · CEO
authenticator · owner registry · adapter factory · adapter dispatch · policy
source · live allowlist · live gate · evidence minter · evidence verifier ·
witness · store handle · supervisor · fallback authority path.

`tests/structural_shadow_v04.py` asserts these by **AST identifier**, not text
search: a module that documents "the caller must not retain
`OWNER_SERVICE_PATH`" is keeping the promise, and a text search cannot tell the
difference.

## What the caller may do

Submit bounded requests; verify that a response is framed, MACed and bound to
its own request id, session and epoch; display the owner's document as
non-authoritative; fail closed.

## No-fallback rule

If the owner is unavailable, replaced, silent, sequence-inconsistent, or fails
peer authentication, the **only** permitted outcome is a typed refusal:

* `OWNER_UNAVAILABLE:*` — could not reach or complete;
* `OWNER_IDENTITY_REFUSED:*` — reached something that did not answer as the
  owner;
* `CALLER_REQUEST_NOT_ENCODABLE:*` — the caller refuses to *submit* a request
  outside the closed wire contract. A refusal to ask, never a local answer.

Structurally: **no `except` handler in the caller returns a value.** Every one
raises. That is what "no fallback" means as a property a reader can check.

## Why rebinding the caller changes nothing

Every authority object the v0.2/v0.3 attacks replaced no longer exists in the
caller process. Rebinding a caller name changes what the caller *displays*;
it cannot change what the owner *decided*, because nothing in the caller is
consulted by the owner.
