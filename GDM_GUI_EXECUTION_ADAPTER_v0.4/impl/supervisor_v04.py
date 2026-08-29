"""GDM GUI Execution Adapter v0.4 — owner supervisor (launch authority).

v0.3's owner service was spawned BY THE CALLER. Independent QA showed that this
makes every identity assertion caller-controlled: the caller chose the service
path, the interpreter, the environment, the store and the keys, so a fake owner
process was accepted (FT-027..FT-031). A child PID, an HMAC, a SHA and a HELLO
string prove nothing when the parent picked all of them.

v0.4 moves launch out of the caller entirely. The supervisor:

* measures the service image and pins it by release digest and per-file
  manifest, and pins the interpreter path and digest;
* owns the store directory, the witness root, and the key custody, all outside
  any caller-writable location;
* creates and binds the FIXED endpoint itself and hands the already-listening
  socket to the service on a pre-opened descriptor, so neither the service nor
  the caller can select an endpoint;
* opens the witness epoch BEFORE launch, so the service confirms an epoch it
  did not mint;
* authenticates the bootstrap with a launch token keyed by the witness key,
  which lives only in the witness root;
* issues the caller a ticket containing the endpoint, the session id, the
  epoch and the session key — and nothing else. No owner key, no witness key,
  no store path, no service path, no interpreter path.

`REAL_GUI_ACTION_COUNT = 0`. This module launches exactly one program: the
pinned owner service, an in-package Python module that simulates. It opens no
browser, drives no desktop and performs no external action.
"""

import json
import os
import secrets
import socket
import signal
import time
import sys

import core_v04 as CORE
import witness_v04 as WITNESS
import owner_service_v04 as OWNER

SUPERVISOR_IDENTITY = "GDM_GUI_V04_SUPERVISOR"

SUPERVISOR_REFUSED = "SUPERVISOR_REFUSED"
INTERPRETER_MISMATCH = "OWNER_INTERPRETER_IDENTITY_MISMATCH"
ENDPOINT_IN_USE = "OWNER_ENDPOINT_IN_USE"

OWNER_KEY_NAME = "owner_key.bin"
ENDPOINT_NAME = "endpoint.sock"
METADATA_NAME = "supervisor.json"

# highest descriptor number the service reads by convention; sources are
# lifted above it before the targets are written (see Supervisor.launch)
_MAX_TARGET_FD = max(OWNER.BOOTSTRAP_FD, OWNER.LISTEN_FD)

EXIT_LAUNCH_FAILED = 127
_TERMINATE_GRACE_S = 5.0


def _max_open_fds():
    try:
        limit = os.sysconf("SC_OPEN_MAX")
    except (ValueError, OSError):
        limit = -1
    if limit is None or limit < 0 or limit > 65536:
        limit = 65536
    return int(limit)

CALLER_TICKET_KEYS = ("ENDPOINT", "SESSION_ID", "EPOCH", "SESSION_KEY_HEX",
                      "OWNER_PROCESS_IDENTITY", "RELEASE_DIGEST",
                      "PROTOCOL_VERSION")


def _read_key(path, size=32):
    with open(path, "rb") as fh:
        key = fh.read()
    if len(key) != size:
        raise CORE.Refusal(SUPERVISOR_REFUSED + ":KEY_SIZE")
    return key


def _mint_key(path, size=32):
    if os.path.exists(path):
        return _read_key(path, size)
    key = secrets.token_bytes(size)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, key)
        os.fsync(fd)
    finally:
        os.close(fd)
    return key


class Supervisor(object):
    """Owner-side launch authority. Never reachable from the caller process."""

    def __init__(self, root, service_dir=None, owner_instance=None):
        self.root = os.path.abspath(root)
        self.service_dir = os.path.abspath(
            service_dir if service_dir is not None
            else os.path.dirname(os.path.abspath(OWNER.__file__)))
        self.store_dir = os.path.join(self.root, "store")
        self.store_path = os.path.join(self.store_dir, "owner.db")
        self.witness_root = os.path.join(self.root, "witness")
        self.key_dir = os.path.join(self.root, "keys")
        self.endpoint = os.path.join(self.root, ENDPOINT_NAME)
        self._owner_instance = owner_instance
        self._witness_key = None
        self._owner_key = None
        self._manifest = None
        self._release_digest = None

    # -- provisioning --------------------------------------------------------

    def provision(self):
        """Create the owner-owned roots. Every directory is 0700 and lives
        outside any caller-writable path."""
        for path in (self.root, self.store_dir, self.key_dir):
            os.makedirs(path, mode=0o700, exist_ok=True)
            try:
                os.chmod(path, 0o700)
            except OSError:
                pass
        self._witness_key = WITNESS.create_witness_root(self.witness_root)
        self._owner_key = _mint_key(os.path.join(self.key_dir, OWNER_KEY_NAME))
        self._manifest = OWNER.release_manifest(self.service_dir)
        self._release_digest = OWNER.release_digest_of(self._manifest)
        if self._owner_instance is None:
            meta_path = os.path.join(self.root, METADATA_NAME)
            if os.path.exists(meta_path):
                with open(meta_path, "r") as fh:
                    self._owner_instance = json.load(fh)["OWNER_INSTANCE"]
            else:
                self._owner_instance = "OWNER-" + secrets.token_hex(12)
        self._write_metadata()
        return self

    def _write_metadata(self):
        """Supervisor metadata: the pinned interpreter and image identity. It
        lives in the supervisor's own root, not in the owner store, so a store
        rollback cannot roll back what the service is allowed to be."""
        meta = {
            "SUPERVISOR_IDENTITY": SUPERVISOR_IDENTITY,
            "OWNER_INSTANCE": self._owner_instance,
            "INTERPRETER_PATH": os.path.realpath(sys.executable),
            "INTERPRETER_DIGEST": CORE.file_digest(
                os.path.realpath(sys.executable), "GDM-GUI-V04-INTERPRETER"),
            "SERVICE_DIR": self.service_dir,
            "RELEASE_DIGEST": self._release_digest,
            "RELEASE_MANIFEST": self._manifest,
            "ENDPOINT": self.endpoint,
            "STORE_PATH": self.store_path,
            "WITNESS_ROOT": self.witness_root,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
        path = os.path.join(self.root, METADATA_NAME)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, CORE.canonical(meta))
            os.fsync(fd)
        finally:
            os.close(fd)
        return meta

    def metadata(self):
        with open(os.path.join(self.root, METADATA_NAME), "r") as fh:
            return json.load(fh)

    @property
    def owner_instance(self):
        return self._owner_instance

    @property
    def release_digest(self):
        return self._release_digest

    def owner_process_identity(self):
        return OWNER.OWNER_SERVICE_IDENTITY + ":" + self._owner_instance

    def ceo_authenticator(self, lifecycle_id, version):
        """Owner-side Human CEO helper. Derived from the owner key, which lives
        in the supervisor's key custody at 0600 and is NEVER in the caller
        ticket, the caller process, or the owner store. In production this
        derivation moves behind a KMS/HSM (handoff section 9D); the reference
        keeps the key custody separation without inventing a provider."""
        return CORE.mac_hex(self._owner_key, CORE.canonical(
            {"CEO_APPROVE": True, "LIFECYCLE_ID": lifecycle_id,
             "STATE_VERSION": version}))

    # -- endpoint ------------------------------------------------------------

    def _bind_endpoint(self):
        """Create and bind the FIXED endpoint. The supervisor owns it; the
        service receives it already listening, and the caller receives only its
        path (FT-029: endpoint substitution)."""
        if os.path.exists(self.endpoint):
            probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                probe.settimeout(0.5)
                probe.connect(self.endpoint)
                probe.close()
                raise CORE.Refusal(ENDPOINT_IN_USE)
            except (ConnectionRefusedError, FileNotFoundError, OSError):
                probe.close()
                os.unlink(self.endpoint)
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old_mask = os.umask(0o177)
        try:
            listener.bind(self.endpoint)
        finally:
            os.umask(old_mask)
        try:
            os.chmod(self.endpoint, 0o600)
        except OSError:
            pass
        listener.listen(8)
        return listener

    # -- launch --------------------------------------------------------------

    def launch(self, kill_point=None, kill_op=None, extra_env=None):
        """Launch the pinned owner service.

        `kill_point` is a SUPERVISOR-side test facility. It is deliberately not
        readable from the caller: the caller does not launch this process and
        never receives its environment. The structural suite asserts the kill
        environment is absent on every non-injected launch."""
        if self._manifest is None:
            self.provision()

        meta = self.metadata()
        interpreter = meta["INTERPRETER_PATH"]
        if not CORE.mac_equal(
                CORE.file_digest(interpreter, "GDM-GUI-V04-INTERPRETER"),
                meta["INTERPRETER_DIGEST"]):
            raise CORE.Refusal(INTERPRETER_MISMATCH)
        measured = OWNER.release_manifest(self.service_dir)
        if not CORE.mac_equal(OWNER.release_digest_of(measured),
                              meta["RELEASE_DIGEST"]):
            raise CORE.Refusal(OWNER.RELEASE_DIGEST_MISMATCH)

        # the epoch is opened HERE, before launch: the service confirms an
        # epoch it did not mint, and an owner restart always rotates it
        policy_digest = CORE.digest("GDM-GUI-V04-POLICY",
                                    CORE.canonical(OWNER._POLICY))
        witness = WITNESS.Witness(self.witness_root, self._witness_key)
        witness.register(self._owner_instance, self._release_digest,
                         policy_digest)
        epoch = witness.open_epoch(self._owner_instance, self._release_digest,
                                   policy_digest)["EPOCH"]

        session_id = "SID-" + secrets.token_hex(16)
        session_key = secrets.token_bytes(32)
        bootstrap = {
            "OWNER_INSTANCE": self._owner_instance,
            "RELEASE_DIGEST": self._release_digest,
            "RELEASE_MANIFEST": dict(self._manifest),
            "STORE_PATH": self.store_path,
            "WITNESS_ROOT": self.witness_root,
            "ALLOWED_PEER_UID": os.getuid(),
            "SESSION_ID": session_id,
            "EPOCH": epoch,
            "SESSION_KEY_HEX": session_key.hex(),
            "OWNER_KEY_HEX": self._owner_key.hex(),
            "LAUNCH_TOKEN": "",
        }
        bootstrap["LAUNCH_TOKEN"] = OWNER.launch_token(bootstrap,
                                                       self._witness_key)

        listener = self._bind_endpoint()
        read_fd, write_fd = os.pipe()
        stderr_read, stderr_write = os.pipe()
        devnull = os.open(os.devnull, os.O_RDWR)

        env = {"PYTHONPATH": self.service_dir,
               "PYTHONDONTWRITEBYTECODE": "1",
               "LC_ALL": "C"}
        if kill_point is not None:
            if kill_point not in OWNER.KILL_POINTS:
                raise CORE.Refusal(SUPERVISOR_REFUSED + ":KILL_POINT")
            env[OWNER.KILL_POINT_ENV] = kill_point
            env[OWNER.KILL_OP_ENV] = kill_op or OWNER.DEFAULT_KILL_OP
        elif kill_op is not None:
            raise CORE.Refusal(SUPERVISOR_REFUSED + ":KILL_OP_WITHOUT_POINT")
        if extra_env:
            # extra_env is merged AFTER the kill-point allowlist, so it must
            # not be able to smuggle the selectors past that guard. Without
            # this, launch(extra_env={KILL_POINT_ENV: "anything"}) installed an
            # unvalidated kill point and the supervisor's own allowlist was not
            # authoritative over the environment it handed to execve.
            smuggled = sorted(set(extra_env)
                              & {OWNER.KILL_POINT_ENV, OWNER.KILL_OP_ENV})
            if smuggled:
                raise CORE.Refusal(SUPERVISOR_REFUSED + ":KILL_ENV_IN_EXTRA:"
                                   + ",".join(smuggled))
            env.update(extra_env)

        listen_fd = listener.fileno()
        service_path = os.path.join(self.service_dir, "owner_service_v04.py")

        # fork/exec is performed HERE rather than through a convenience
        # wrapper, because descriptor placement is part of the launch identity:
        # the service must receive its bootstrap and its already-bound endpoint
        # on fixed descriptors, with EVERY other descriptor closed, and with an
        # environment that contains nothing the caller can influence.
        pid = os.fork()
        if pid == 0:                                   # pragma: no cover
            try:
                os.dup2(devnull, 0, inheritable=True)
                os.dup2(devnull, 1, inheritable=True)
                os.dup2(stderr_write, 2, inheritable=True)
                bootstrap_src = read_fd
                listen_src = listen_fd
                # lift both sources above the target range before writing the
                # targets, so a source already sitting on a target number is
                # not destroyed by the placement itself
                while bootstrap_src <= _MAX_TARGET_FD:
                    bootstrap_src = os.dup(bootstrap_src)
                while listen_src <= _MAX_TARGET_FD:
                    listen_src = os.dup(listen_src)
                os.dup2(bootstrap_src, OWNER.BOOTSTRAP_FD, inheritable=True)
                os.dup2(listen_src, OWNER.LISTEN_FD, inheritable=True)
                os.closerange(_MAX_TARGET_FD + 1, _max_open_fds())
                os.chdir(self.service_dir)
                os.execve(interpreter, [interpreter, service_path], env)
            except BaseException:
                os._exit(EXIT_LAUNCH_FAILED)
            os._exit(EXIT_LAUNCH_FAILED)

        os.close(read_fd)
        os.close(stderr_write)
        os.close(devnull)
        os.write(write_fd, CORE.canonical(bootstrap))
        os.close(write_fd)
        listener.close()

        return Launch(self, pid, stderr_read, session_id, epoch, session_key)


class Launch(object):
    """A running owner service plus the ONLY document the caller receives."""

    __slots__ = ("supervisor", "pid", "session_id", "epoch", "_session_key",
                 "_stderr_fd", "_stderr", "_stderr_chunks", "_returncode")

    def __init__(self, supervisor, pid, stderr_fd, session_id, epoch,
                 session_key):
        self.supervisor = supervisor
        self.pid = pid
        self.session_id = session_id
        self.epoch = epoch
        self._session_key = session_key
        self._stderr_fd = stderr_fd
        self._stderr = None
        self._stderr_chunks = []
        self._returncode = None

    def caller_ticket(self):
        """Exactly the facts the untrusted caller may hold. There is no owner
        key, witness key, store path, service path, interpreter path, policy
        source, adapter registry, CEO authenticator, or evidence minter here —
        so there is nothing for the caller to fall back to (handoff section 6).
        """
        ticket = {
            "ENDPOINT": self.supervisor.endpoint,
            "SESSION_ID": self.session_id,
            "EPOCH": self.epoch,
            "SESSION_KEY_HEX": self._session_key.hex(),
            "OWNER_PROCESS_IDENTITY": self.supervisor.owner_process_identity(),
            "RELEASE_DIGEST": self.supervisor.release_digest,
            "PROTOCOL_VERSION": "GDM_GUI_V04_IPC/1",
        }
        if tuple(sorted(ticket)) != tuple(sorted(CALLER_TICKET_KEYS)):
            raise CORE.Refusal(SUPERVISOR_REFUSED + ":TICKET_SHAPE")
        return ticket

    # -- process control -----------------------------------------------------

    @property
    def returncode(self):
        return self._returncode

    def poll(self):
        if self._returncode is not None:
            return self._returncode
        pid, status = os.waitpid(self.pid, os.WNOHANG)
        if pid == 0:
            return None
        self._returncode = _exit_status(status)
        return self._returncode

    def wait(self, timeout=None):
        if self._returncode is not None:
            return self._returncode
        if timeout is None:
            _, status = os.waitpid(self.pid, 0)
            self._returncode = _exit_status(status)
            return self._returncode
        deadline = time.monotonic() + float(timeout)
        while True:
            code = self.poll()
            if code is not None:
                return code
            if time.monotonic() >= deadline:
                return None
            time.sleep(0.01)

    def stderr_text(self):
        """Drain the service's diagnostic stream.

        While the service is still running this drains only what is already
        buffered and does NOT block: a diagnostic read must never be able to
        hang the supervisor on a live child that simply has nothing to say."""
        if self._stderr is not None:
            return self._stderr
        exited = self.poll() is not None
        if not exited:
            os.set_blocking(self._stderr_fd, False)
        closed = False
        try:
            while True:
                try:
                    chunk = os.read(self._stderr_fd, 65536)
                except BlockingIOError:
                    break
                if not chunk:
                    closed = True
                    break
                self._stderr_chunks.append(chunk)
        except OSError:
            closed = True
        finally:
            if not exited:
                try:
                    os.set_blocking(self._stderr_fd, True)
                except OSError:
                    pass
        text = b"".join(self._stderr_chunks).decode("utf-8", "replace")
        if exited or closed:
            self._stderr = text
            try:
                os.close(self._stderr_fd)
            except OSError:
                pass
        return text

    def terminate(self):
        if self.poll() is None:
            try:
                os.kill(self.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            if self.wait(timeout=_TERMINATE_GRACE_S) is None:
                try:
                    os.kill(self.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                self.wait()
        self.stderr_text()
        return self._returncode


def _exit_status(status):
    if os.WIFEXITED(status):
        return os.WEXITSTATUS(status)
    if os.WIFSIGNALED(status):
        return -os.WTERMSIG(status)
    return None
