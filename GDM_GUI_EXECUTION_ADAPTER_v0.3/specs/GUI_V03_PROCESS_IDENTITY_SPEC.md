# GUI v0.3 — Process Identity & Trusted Spawn Spec (RCA-08)

**Owner:** `impl/owner_service_v03.py`, `impl/ipc_client_v03.py`
**Mode:** `SHADOW_MODE_ONLY` · **Status:** REFERENCE_PROCESS_ONLY.

## 1. Why identity matters here

Process isolation only helps if the caller is talking to the **genuine** owner
authority code over a channel no third party controls. This spec covers how the
client attests the service it launched and how the session is bound, so that
neither a fake owner process nor a wrong executable can stand in for the
authority.

## 2. Trusted spawn

`ipc_client_v03.OwnerServiceClient.connect` spawns a **fixed** entry point:

```
[python, "-S", owner_service_v03.py, "--store", <store_dir>]
```

over `subprocess.PIPE` for stdin/stdout (stderr discarded). `-S` suppresses
site imports. The service path is a constant computed from the client module's
own directory (`OWNER_SERVICE_PATH`); there is no caller-supplied module name,
entry point, or interpreter path on the default path. The channel is OS pipes
only — no socket, no network, no shell.

## 3. HELLO attestation

Before any request, the service writes one unauthenticated HELLO frame over the
trusted spawn pipe carrying the fresh session id, the fresh 32-byte session
key, and an attestation:

```
OWNER_PROCESS_IDENTITY       GDM_GUI_V03_OWNER_SERVICE:<key_id>
OWNER_SERVICE_SOURCE_SHA256  digest of the owner-service source file
PROTOCOL_VERSION             GDM_GUI_V03_IPC/1
EXECUTION_MODE               SHADOW_MODE_ONLY
POLICY_DIGEST                <policy digest>
PID                          <os.getpid()>
```

The client **pins** the attestation: it recomputes the owner-service source
digest from `OWNER_SERVICE_PATH` and refuses to proceed unless the protocol
version, execution mode, and source digest all match
(`OWNER_ATTESTATION_MISMATCH:*`). A service running different (e.g. non-Shadow)
source code fails the source-digest pin.

## 4. Session binding

The session key is per-connection and delivered once, in HELLO, over the spawn
pipe. Every subsequent request is MAC'd with it; a frame carrying the wrong SID
is refused `ENVELOPE_INVALID:SID_UNKNOWN` and a forged MAC is refused
`ENVELOPE_MAC_INVALID` (`V03-MK-IPC-AUTH`). The key never appears in any
request or response body, so an observer of the request stream cannot mint a
valid frame.

## 5. Authority transport, not a live path

This spawn is the **sanctioned authority-isolation mechanism** required by the
architecture handoff §5. It is reported separately as
`AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1` and is explicitly **not** a
live-driver, live-GUI, subprocess-execution, or network-execution path — those
counters remain 0 for the live/adapter graph (see the Structural Shadow
Guarantee report). The only code that could ever touch a real GUI (the Shadow
adapters) lives inside the service and contains no driver.

## 6. Counters

```
OWNER_PROCESS_BOUNDARY_IMPLEMENTED = YES
IN_PROCESS_FINAL_AUTHORITY = NO
AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1
SUBPROCESS_EXECUTION_PATH_COUNT = 0   (live/adapter graph)
NETWORK_EXECUTION_PATH_COUNT = 0
REFERENCE_PROCESS_ONLY = YES
PRODUCTION_AUTHORITY = NO
```
