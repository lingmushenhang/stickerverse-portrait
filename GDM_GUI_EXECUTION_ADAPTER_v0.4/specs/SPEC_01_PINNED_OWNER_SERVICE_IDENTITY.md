# Spec 01 — Pinned owner service identity

**Closes:** `FT-027` `FT-028` `FT-029` `FT-030` `FT-031` (RCA-01)
**Status:** `SHADOW_REFERENCE_ONLY`. No production authority.

## The v0.3 defect, stated exactly

v0.3 put the authority in a separate process, and independent QA showed that
this was not a boundary: **the caller spawned that process.** The caller chose
the service path, the interpreter, `PATH`, the module directory, the store and
the keys, so every identity assertion the service made was an assertion the
caller had already decided. A child PID, an HMAC, a SHA and a `HELLO` string
prove nothing about a child you selected.

## The v0.4 rule

The caller has **no launch input at all**. It never names an executable, an
interpreter, an environment, a working directory, a module path, an endpoint, a
store, or a key.

| Decision | v0.3 | v0.4 |
|---|---|---|
| which program runs | caller | supervisor, by pinned digest |
| which interpreter | caller | supervisor, absolute realpath + digest |
| environment / `PATH` | caller | supervisor; the child gets no `PATH` |
| working directory | caller | supervisor (`service_dir`) |
| module import path | caller | supervisor (`PYTHONPATH` = pinned image) |
| endpoint | caller | supervisor binds it and passes it already listening |
| store / witness root | caller | supervisor |
| keys | caller-readable | supervisor key custody, 0600 |

## Mechanism

1. **Release measurement.** `release_manifest()` digests every file of the
   pinned closure (`RELEASE_IMAGE_FILES`); `release_digest_of()` folds them
   into one release digest. The supervisor records both before launch.
2. **Interpreter pinning.** The supervisor stores the interpreter's
   `os.path.realpath` and its digest, and re-verifies both on every launch.
   The child is exec'd by absolute path with an environment containing no
   `PATH`, so `PATH` substitution has nothing to substitute.
3. **Descriptor placement.** The supervisor forks and execs directly. The
   bootstrap arrives on descriptor 3 and the already-bound listening socket on
   descriptor 4; every other descriptor is closed. The service takes no
   command-line argument and reads no environment variable for its identity.
4. **Launch token.** The bootstrap is MACed with the **witness key**, which is
   read from the supervisor-owned witness root and is *not* carried in the
   bootstrap. A bootstrap fabricated by a process without filesystem access to
   that root cannot carry a valid token.
5. **Self-measurement.** Before serving anything, the service re-measures its
   own running image against the supervisor's manifest and refuses on any
   mismatch. The witness record binds the release digest as well, so a
   substituted image cannot even reach the store it claims to own.

## What the caller receives

Exactly seven fields: `ENDPOINT`, `SESSION_ID`, `EPOCH`, `SESSION_KEY_HEX`,
`OWNER_PROCESS_IDENTITY`, `RELEASE_DIGEST`, `PROTOCOL_VERSION`. Nothing else.

## Residual limit, stated plainly

`SO_PEERCRED` proves the peer's UID. Under a **single OS account** that refuses
a foreign UID and nothing more; it is a real boundary only when the service
runs under a different account, which is handoff §3D's "separate account" and a
**production decision this package does not make**. This reference closes the
cluster by custody separation, image pinning and the external witness, and says
so rather than claiming an OS boundary it does not have.
