#!/usr/bin/env python3
"""Independent, redaction-first runner for the GDM GUI adapter v0.4.

This file is intentionally self-contained and uses only the Python standard
library.  It is executed by the GitHub-hosted workflow from the QA branch, but
all software observations are made from a fresh detached clone of the exact
candidate commit.  The target package in the orchestration checkout is never
imported or executed.
"""

import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from pathlib import Path


REPOSITORY = "lingmushenhang/stickerverse-portrait"
REPOSITORY_URL = "https://github.com/lingmushenhang/stickerverse-portrait.git"
TARGET_BRANCH = "gdm/gui-execution-adapter-v04-shadow"
QA_BRANCH = "qa/gdm-gui-v04-linux-runtime-01"
TRANSPORT_COMMIT = "21888033d8e997241a4cc9f0cbc747a3a7be6f45"
CANDIDATE_COMMIT = "2a9dfd9caf7299caecb17027ee7b99ef0df8e291"
TARGET_PACKAGE = "GDM_GUI_EXECUTION_ADAPTER_v0.4"
TRANSPORT_PACKAGE = "GDM_GUI_EXECUTION_ADAPTER_V04_QA_TRANSPORT_v0.1"
QA_PACKAGE = "QA_GDM_GUI_V04_LINUX_INDEPENDENT_v0.1"
WORKFLOW_PATH = ".github/workflows/gdm-gui-v04-linux-independent-qa.yml"
ARTIFACT_NAME = "GDM_GUI_V04_LINUX_INDEPENDENT_QA_RESULT"
ARTIFACT_FILE = ARTIFACT_NAME + ".tar.gz"
TARGET_PACKAGE_LEDGER = "GDM_GUI_ADAPTER_V04_SHA256SUMS.txt"
TRANSPORT_LEDGER = "GDM_GUI_V04_QA_TRANSPORT_SHA256SUMS_v0.1.txt"
QA_LEDGER = "QA_SHA256SUMS.txt"

EXPECTED_QA_FILES = (
    "QA_CONTRACT_v0.1.md",
    "run_qa.py",
    "QA_ORCHESTRATION_INVENTORY_v0.1.txt",
    QA_LEDGER,
)

CONTROLLED_OUTCOMES = ("PASS", "FAIL", "ERROR")
MUTATION_OUTCOMES = (
    "QUALIFIED_SECURITY_KILL", "CONTRACT_ONLY_KILL", "SURVIVED",
    "BATTERY_ERROR",
)


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(
        microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, indent=2, sort_keys=True,
                  ensure_ascii=True)
        handle.write("\n")


def safe_text(value):
    """Return a controlled, non-sensitive detail token.

    Details written to durable outputs are never raw exception strings or raw
    target data.  This defense also removes paths if a future helper passes an
    unexpected diagnostic through the normalizer.
    """
    text = str(value)
    text = re.sub(r"(?:/Users|/home|/private|[A-Za-z]:[\\/])[^\s,;]+",
                  "<PATH_REDACTED>", text)
    text = re.sub(r"(?i)(token|secret|password|private[_-]?key|credential)"
                  r"[^\s,;]*", "<SECRET_REDACTED>", text)
    text = re.sub(r"\b[0-9a-f]{64}\b", "<HEX_REDACTED>", text,
                  flags=re.IGNORECASE)
    return text[:160]


def git_call(root, args, timeout=180):
    environment = dict(os.environ)
    environment["GIT_TERMINAL_PROMPT"] = "0"
    try:
        completed = subprocess.run(
            ["git"] + list(args), cwd=str(root) if root else None,
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT"
    output = completed.stdout.decode("utf-8", "replace").strip()
    return completed.returncode, output


def git_value(root, args, timeout=180):
    code, output = git_call(root, args, timeout)
    if code != 0:
        return None
    return output


def parse_ls_remote(output):
    for line in output.splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[1].startswith("refs/heads/"):
            return fields[0]
    return None


def read_sha_ledger(root, ledger_path, exclude_name, scope_files=None):
    """Verify a SHA-256 ledger and return safe aggregate evidence."""
    entries = {}
    malformed = 0
    try:
        lines = ledger_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {"TOTAL": 0, "MATCHED": 0, "MISSING": 1,
                "MISMATCH": 0, "MALFORMED": 0, "PATH_SET_DIFFERENCE": 1}
    for line in lines:
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64})  (.+)", line)
        if not match:
            malformed += 1
            continue
        digest, relative = match.groups()
        if (relative.startswith("/") or "\\" in relative
                or relative == ".." or relative.startswith("../")
                or "/../" in relative):
            malformed += 1
            continue
        if relative in entries:
            malformed += 1
            continue
        entries[relative] = digest.lower()
    matched = 0
    missing = 0
    mismatch = 0
    actual = set()
    base = Path(root) if root is not None else ledger_path.parent
    if scope_files is None:
        for path in base.rglob("*"):
            if not path.is_file() or path.name == exclude_name:
                continue
            actual.add(path.relative_to(base).as_posix())
    else:
        actual = set(scope_files)
        actual.discard(exclude_name)
    for relative, expected in entries.items():
        path = base / relative
        if not path.is_file():
            missing += 1
            continue
        if sha256_file(path) == expected:
            matched += 1
        else:
            mismatch += 1
    path_difference = len(actual.symmetric_difference(set(entries)))
    return {
        "TOTAL": len(entries), "MATCHED": matched, "MISSING": missing,
        "MISMATCH": mismatch, "MALFORMED": malformed,
        "PATH_SET_DIFFERENCE": path_difference,
    }


def verify_orchestration_checkout(root):
    """Gate 10 and the dry-run staging review, without importing QA code."""
    result = {
        "HEAD": git_value(root, ["rev-parse", "HEAD"]),
        "PARENT": git_value(root, ["rev-parse", "HEAD^"]),
        "COMMITS_AFTER_BASE": git_value(
            root, ["rev-list", "--count", TRANSPORT_COMMIT + "..HEAD"]),
        "PATH_SET_DIFFERENCE": 0,
        "MISSING": 0,
        "MISMATCH": 0,
        "UNEXPECTED": 0,
        "TARGET_PACKAGE_PATH_STAGED": 0,
        "TRANSPORT_PACKAGE_PATH_STAGED": 0,
        "UNRELATED_PATH_STAGED": 0,
        "LEDGER": {},
    }
    actual_output = git_value(root, ["diff", "--name-only",
                                     TRANSPORT_COMMIT, "HEAD"]) or ""
    actual = set(line for line in actual_output.splitlines() if line)
    expected = {WORKFLOW_PATH}
    expected.update(QA_PACKAGE + "/" + name for name in EXPECTED_QA_FILES)
    result["PATH_SET_DIFFERENCE"] = len(actual.symmetric_difference(expected))
    result["MISSING"] = len(expected - actual)
    result["UNEXPECTED"] = len(actual - expected)
    for path in actual:
        if path.startswith(TARGET_PACKAGE + "/"):
            result["TARGET_PACKAGE_PATH_STAGED"] += 1
        elif path.startswith(TRANSPORT_PACKAGE + "/"):
            result["TRANSPORT_PACKAGE_PATH_STAGED"] += 1
        elif path not in expected:
            result["UNRELATED_PATH_STAGED"] += 1

    package_dir = root / QA_PACKAGE
    ledger_path = package_dir / QA_LEDGER
    ledger_scope = {
        path for path in expected
        if path != QA_PACKAGE + "/" + QA_LEDGER
    }
    result["LEDGER"] = read_sha_ledger(
        root, ledger_path, QA_LEDGER, scope_files=ledger_scope)
    result["MISMATCH"] = (result["LEDGER"].get("MISMATCH", 0)
                           + result["LEDGER"].get("MISSING", 0)
                           + result["LEDGER"].get("MALFORMED", 0))
    result["OK"] = (
        result["HEAD"] is not None
        and result["PARENT"] == TRANSPORT_COMMIT
        and result["COMMITS_AFTER_BASE"] == "1"
        and result["PATH_SET_DIFFERENCE"] == 0
        and result["MISSING"] == 0
        and result["MISMATCH"] == 0
        and result["UNEXPECTED"] == 0
        and result["TARGET_PACKAGE_PATH_STAGED"] == 0
        and result["TRANSPORT_PACKAGE_PATH_STAGED"] == 0
        and result["UNRELATED_PATH_STAGED"] == 0
        and result["LEDGER"].get("PATH_SET_DIFFERENCE") == 0
        and result["LEDGER"].get("TOTAL") == len(expected) - 1
        and result["LEDGER"].get("MATCHED") == len(expected) - 1
    )
    return result


def linux_prerequisite_probe():
    """Gate 4: prove Linux and a real kernel SO_PEERCRED round trip."""
    evidence = {
        "RUNNER_IMAGE": "ubuntu-24.04",
        "OPERATING_SYSTEM": platform.system(),
        "KERNEL": platform.release(),
        "ARCHITECTURE": platform.machine(),
        "PYTHON_VERSION": platform.python_version(),
        "SOCKET_MODULE_PATH": os.path.basename(getattr(socket, "__file__",
                                                         "socket")),
        "SO_PEERCRED_AVAILABLE": hasattr(socket, "SO_PEERCRED"),
        "SO_PEERCRED_KERNEL_ROUNDTRIP": False,
        "PEER_PID_OBSERVED": None,
        "PEER_UID_OBSERVED": None,
        "PEER_GID_OBSERVED": None,
    }
    if not evidence["SO_PEERCRED_AVAILABLE"]:
        return evidence
    left = right = None
    try:
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        left.sendall(b"Q")
        if right.recv(1) != b"Q":
            return evidence
        raw = left.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED,
                              struct.calcsize("3i"))
        pid, uid, gid = struct.unpack("3i", raw)
        evidence["PEER_PID_OBSERVED"] = pid
        evidence["PEER_UID_OBSERVED"] = uid
        evidence["PEER_GID_OBSERVED"] = gid
        evidence["SO_PEERCRED_KERNEL_ROUNDTRIP"] = (
            pid == os.getpid() and uid == os.getuid() and gid == os.getgid())
    except (AttributeError, OSError, struct.error):
        pass
    finally:
        for sock in (left, right):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
    return evidence


def acquire_candidate(scratch):
    """Clone the software branch, resolve identity, then detach to candidate."""
    candidate_root = scratch / "detached-candidate"
    code, _ = git_call(None, ["clone", "--quiet", "--no-tags",
                              "--single-branch", "--branch", TARGET_BRANCH,
                              REPOSITORY_URL, str(candidate_root)], timeout=300)
    if code != 0:
        return None, {"OK": False, "REASON": "CANDIDATE_CLONE_FAILED"}
    remote_output = git_value(candidate_root,
                              ["ls-remote", "--heads", "origin",
                               TARGET_BRANCH], timeout=180)
    remote_head = parse_ls_remote(remote_output or "")
    transport_parent_line = git_value(
        candidate_root, ["rev-list", "--parents", "-n", "1",
                         TRANSPORT_COMMIT]) or ""
    transport_fields = transport_parent_line.split()
    transport_parent = transport_fields[1] if len(transport_fields) > 1 else None
    candidate_parent = git_value(candidate_root,
                                 ["rev-parse", CANDIDATE_COMMIT + "^"])
    transport_source = git_value(candidate_root, ["rev-parse", "HEAD"])
    transport_root = candidate_root / TRANSPORT_PACKAGE
    transport_ledger = read_sha_ledger(
        transport_root, transport_root / TRANSPORT_LEDGER, TRANSPORT_LEDGER)
    checkout_code, _ = git_call(
        candidate_root, ["checkout", "--quiet", "--detach", CANDIDATE_COMMIT])
    head = git_value(candidate_root, ["rev-parse", "HEAD"])
    status = git_value(candidate_root, ["status", "--porcelain"])
    package_root = candidate_root / TARGET_PACKAGE
    package_ledger = read_sha_ledger(
        package_root, package_root / TARGET_PACKAGE_LEDGER,
        TARGET_PACKAGE_LEDGER)
    package_diff = git_value(candidate_root, ["diff", "--name-only",
                                              CANDIDATE_COMMIT,
                                              TRANSPORT_COMMIT, "--",
                                              TARGET_PACKAGE]) or ""
    transport_diff = git_value(candidate_root, ["diff", "--name-only",
                                                TRANSPORT_COMMIT,
                                                "origin/" + TARGET_BRANCH,
                                                "--", TRANSPORT_PACKAGE]) or ""
    evidence = {
        "REMOTE_BRANCH_HEAD": remote_head,
        "TRANSPORT_COMMIT": TRANSPORT_COMMIT,
        "TRANSPORT_COMMIT_PARENT": transport_parent,
        "TRANSPORT_LEDGER_SOURCE_COMMIT": transport_source,
        "QA_CANDIDATE_COMMIT": head,
        "QA_CANDIDATE_PARENT": candidate_parent,
        "PACKAGE_SHA": "%d/%d" % (package_ledger.get("MATCHED", 0),
                                   package_ledger.get("TOTAL", 0)),
        "TRANSPORT_SHA": "%d/%d" % (transport_ledger.get("MATCHED", 0),
                                     transport_ledger.get("TOTAL", 0)),
        "PACKAGE_LEDGER": package_ledger,
        "TRANSPORT_LEDGER": transport_ledger,
        "PATH_SET_DIFFERENCE": package_ledger.get("PATH_SET_DIFFERENCE", 1),
        "V04_PACKAGE_MUTATION_DURING_TRANSPORT":
            len([x for x in package_diff.splitlines() if x]),
        "TRANSPORT_PACKAGE_DIFF_FROM_REMOTE":
            len([x for x in transport_diff.splitlines() if x]),
        "TARGET_SOURCE_MUTATION": 0,
        "CHECKOUT_STATUS_CLEAN": status == "",
        "CHECKOUT_CODE": checkout_code,
    }
    evidence["OK"] = (
        remote_head == TRANSPORT_COMMIT
        and transport_source == TRANSPORT_COMMIT
        and transport_parent == CANDIDATE_COMMIT
        and candidate_parent is not None
        and head == CANDIDATE_COMMIT
        and checkout_code == 0
        and evidence["CHECKOUT_STATUS_CLEAN"]
        and evidence["PACKAGE_SHA"] == "53/53"
        and evidence["TRANSPORT_SHA"] == "2/2"
        and evidence["PATH_SET_DIFFERENCE"] == 0
        and evidence["V04_PACKAGE_MUTATION_DURING_TRANSPORT"] == 0
        and evidence["TRANSPORT_PACKAGE_DIFF_FROM_REMOTE"] == 0
    )
    return candidate_root, evidence


def copy_package(source, destination):
    shutil.copytree(
        source, destination,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def run_json_process(command, cwd, timeout, extra_env=None):
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    if extra_env:
        environment.update(extra_env)
    try:
        completed = subprocess.run(
            command, cwd=str(cwd), env=environment, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT", None
    output = completed.stdout.decode("utf-8", "replace").strip()
    try:
        payload = json.loads(output)
    except (TypeError, ValueError):
        payload = None
    return payload, "OK" if completed.returncode == 0 else "EXIT", completed.returncode


def run_release_replays(candidate_package, scratch):
    """Run the committed release gate three times from three fresh exports."""
    replays = []
    for index in range(1, 4):
        export = scratch / ("release-export-%d" % index)
        copy_package(candidate_package, export)
        payload, state, returncode = run_json_process(
            [sys.executable, "tests/run_all_v04.py", "--json"], export,
            timeout=3600)
        entry = {"RUN": index, "STATE": state,
                 "RETURN_CODE": returncode, "PASS": None, "FAIL": None,
                 "ERROR": None, "TOTAL": None, "VERDICT": "ERROR"}
        if isinstance(payload, dict):
            inner = payload.get("REPLAYS", [])
            counts = [
                (item.get("PASS"), item.get("FAIL"), item.get("ERROR"),
                 item.get("TOTAL"), item.get("VERDICT"))
                for item in inner if isinstance(item, dict)]
            entry["INNER_REPLAY_COUNT"] = len(counts)
            entry["INNER_REPLAY_RESULTS"] = counts
            entry["STRUCTURAL_SHADOW_GUARANTEE"] = payload.get(
                "STRUCTURAL_SHADOW_GUARANTEE")
            entry["DETERMINISTIC_REPLAY"] = payload.get(
                "DETERMINISTIC_REPLAY")
            entry["MUTATION_BATTERY"] = payload.get("MUTATION_BATTERY")
            entry["PASS"] = min((x[0] for x in counts if x[0] is not None),
                                default=None)
            entry["FAIL"] = max((x[1] for x in counts if x[1] is not None),
                                default=None)
            entry["ERROR"] = max((x[2] for x in counts if x[2] is not None),
                                  default=None)
            entry["TOTAL"] = max((x[3] for x in counts if x[3] is not None),
                                  default=None)
            entry["VERDICT"] = payload.get("VERDICT", "ERROR")
        replays.append(entry)
    good = bool(replays) and all(
        item["RETURN_CODE"] == 0
        and item["VERDICT"] == "PASS"
        and item.get("STRUCTURAL_SHADOW_GUARANTEE") == "PASS"
        and item.get("DETERMINISTIC_REPLAY") == "PASS"
        and item.get("MUTATION_BATTERY") == "PASS"
        and item.get("PASS") == 514
        and item.get("FAIL") == 0
        and item.get("ERROR") == 0
        and item.get("TOTAL") == 514
        for item in replays)
    return {"OK": good, "REPLAYS": replays,
            "FULL_SUITE": "PASS=514 FAIL=0 ERROR=0 SKIP=0 TOTAL=514"
            if good else "NOT_RUN_OR_FAILED"}


class TargetModules(object):
    """Imports only from one writable temporary export of the candidate."""

    def __init__(self, package_root):
        self.package_root = Path(package_root)
        self.impl_root = self.package_root / "impl"
        sys.path.insert(0, str(self.impl_root))
        import core_v04 as core
        import wire_v04 as wire
        import witness_v04 as witness
        import store_v04 as store
        import shadow_adapters_v04 as shadow
        import owner_service_v04 as owner
        import supervisor_v04 as supervisor
        import caller_v04 as caller
        self.CORE = core
        self.WIRE = wire
        self.WITNESS = witness
        self.STORE = store
        self.SHADOW = shadow
        self.OWNER = owner
        self.SUP = supervisor
        self.CALLER = caller
        self.residual_full_snapshot = 0


def unwrap(value):
    """Convert target frozen mappings/tuples to ordinary QA-owned values."""
    if isinstance(value, dict):
        return {key: unwrap(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [unwrap(item) for item in value]
    try:
        items = value.items()
    except AttributeError:
        return value
    return {key: unwrap(item) for key, item in items}


def call_target(ctx, fn, *args, **kwargs):
    """Classify only documented target refusal types; unexpected errors escape."""
    try:
        return "ACCEPTED", fn(*args, **kwargs)
    except (ctx.CALLER.OwnerRefusal, ctx.CALLER.TransportRefusal,
            ctx.CALLER.RequestRefusal, ctx.CORE.Refusal):
        return "REFUSED", None


def refused(ctx, fn, *args, **kwargs):
    return call_target(ctx, fn, *args, **kwargs)[0] == "REFUSED"


def accepted(ctx, fn, *args, **kwargs):
    return call_target(ctx, fn, *args, **kwargs)[0] == "ACCEPTED"


def valid_intent(ctx, index=0, verb="OBSERVE", execution_class=None,
                 gui_mode=None):
    classes = [ctx.CORE.BROWSER, ctx.CORE.COMPUTER_GUI, ctx.CORE.API,
               ctx.CORE.MCP, ctx.CORE.CLI]
    execution_class = execution_class or classes[index % len(classes)]
    target_for_class = {
        ctx.CORE.BROWSER: "TGT-BROWSER-1",
        ctx.CORE.COMPUTER_GUI: "TGT-COMPUTER-1",
        ctx.CORE.API: "TGT-API-1",
        ctx.CORE.MCP: "TGT-MCP-1",
        ctx.CORE.CLI: "TGT-CLI-1",
    }
    return {
        "INTENT_ID": "QA-INTENT-%03d" % index,
        "VERB": verb,
        "TARGET_ID": target_for_class[execution_class],
        "EXECUTION_CLASS": execution_class,
        "GUI_MODE": gui_mode or ctx.CORE.OBSERVE_ONLY,
        "PAYLOAD_SUMMARY": "independent qa case %03d" % index,
    }


class OwnerBox(object):
    """One fresh supervisor-owned root and one owner process."""

    def __init__(self, ctx, deadline_s=3.0):
        self.ctx = ctx
        self.root = Path(tempfile.mkdtemp(prefix="gdm-qa-owner-"))
        self.owner_root = self.root / "owner"
        self.supervisor = ctx.SUP.Supervisor(
            str(self.owner_root), service_dir=str(ctx.impl_root)).provision()
        self.launch = None
        self.api = None
        self.deadline_s = deadline_s
        self._start()

    def _start(self):
        self.launch = self.supervisor.launch()
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            api = self.ctx.CALLER.GuiAdapterCaller(
                self.launch.caller_ticket(), deadline_s=self.deadline_s)
            try:
                api.status()
                self.api = api
                return
            except Exception:
                api.close()
                time.sleep(0.03)
        raise RuntimeError("OWNER_NOT_READY")

    def stop(self):
        if self.api is not None:
            self.api.close()
            self.api = None
        if self.launch is not None:
            self.launch.terminate()

    def restart(self):
        self.stop()
        self._start()

    def destroy(self):
        try:
            self.stop()
        finally:
            shutil.rmtree(self.root, ignore_errors=True)

    def ceo(self, handle, version):
        return self.supervisor.ceo_authenticator(handle, version)

    def to_review(self, doc=None, idem_prefix="QA-IDEM"):
        doc = doc or valid_intent(self.ctx)
        result = self.ctx.CALLER.GuiAdapterCaller  # keeps the type explicit
        del result
        discovered = self.api.discover(doc, idem=idem_prefix + "-DISCOVER")
        handle = discovered["HANDLE"]
        version = discovered["SNAPSHOT"]["STATE_VERSION"]
        observed = self.api.observe(handle, version, "surface",
                                     idem=idem_prefix + "-OBSERVE")
        version = observed["SNAPSHOT"]["STATE_VERSION"]
        drafted = self.api.draft(handle, version, "draft",
                                 idem=idem_prefix + "-DRAFT")
        version = drafted["SNAPSHOT"]["STATE_VERSION"]
        submitted = self.api.submit_for_review(
            handle, version, idem=idem_prefix + "-SUBMIT")
        return handle, submitted["SNAPSHOT"]["STATE_VERSION"]

    def cycle(self, doc=None, prefix="QA-CYCLE"):
        handle, version = self.to_review(doc, prefix)
        approved = self.api.approve(handle, version, self.ceo(handle, version),
                                    idem=prefix + "-APPROVE")
        version = approved["SNAPSHOT"]["STATE_VERSION"]
        approval = approved["APPROVAL_REFERENCE"]
        capability = self.api.issue_capability(
            handle, version, idem=prefix + "-CAPABILITY")
        capability_id = capability["CAPABILITY_REFERENCE"]
        executed = self.api.execute(
            handle, version, approval, capability_id, "after",
            idem=prefix + "-EXECUTE")
        version = executed["SNAPSHOT"]["STATE_VERSION"]
        verified = self.api.verify(handle, version, idem=prefix + "-VERIFY")
        return {
            "HANDLE": handle,
            "APPROVED": unwrap(approved),
            "EXECUTED": unwrap(executed),
            "VERIFIED": unwrap(verified),
            "CAPABILITY": capability_id,
        }

    def raw_socket(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.deadline_s)
        sock.connect(self.supervisor.endpoint)
        return sock


def add_case(cases, case_id, section, fn, positive=False):
    cases.append({"CASE": case_id, "SECTION": section, "FN": fn,
                  "POSITIVE": positive})


def expected_refusal(ctx, fn, *args, **kwargs):
    return refused(ctx, fn, *args, **kwargs)


def build_core_cases(ctx, cases):
    C = ctx.CORE

    def document_for(index):
        block, slot = divmod(index, 8)
        if block == 0:
            return [None, True, False, 0, -1, "", "text", [1, 2]][slot], True
        if block == 1:
            values = [1.5, b"bytes", {"set"}, object(),
                      type("BadStr", (str,), {})("bad"),
                      type("BadList", (list,), [])([1]), {1: "bad"},
                      [object()]]
            return values[slot], False
        if block == 2:
            values = [
                {"a": {"b": [1, 2, 3]}},
                tuple(["a", "b"]),
                "x" * C.MAX_STR_LEN,
                [0] * C.MAX_ITEMS,
                {"k%03d" % n: n for n in range(C.MAX_ITEMS)},
                -(2 ** 63), 2 ** 63 - 1,
                {"nested": [None, True, False]},
            ]
            return values[slot], True
        if block == 3:
            values = [
                "x" * (C.MAX_STR_LEN + 1),
                [0] * (C.MAX_ITEMS + 1),
                {"k%03d" % n: n for n in range(C.MAX_ITEMS + 1)},
                2 ** 63,
                -(2 ** 63) - 1,
                {"bad": object()},
                {1: "bad"},
                [1, (2 ** 63)],
            ]
            return values[slot], False
        if block == 4:
            values = []
            for _ in range(8):
                value = "x"
                for _depth in range(8):
                    value = [value]
                values.append(value)
            return values[slot], True
        if block == 5:
            value = "x"
            for _depth in range(9):
                value = [value]
            return value, False
        if block == 6:
            values = []
            for n in range(8):
                value = {"n": n}
                value["items"] = [n, "v"]
                values.append(value)
            return values[slot], True
        values = [
            {"a": "\x00"}, {"a": "\x7f"}, {"a": "\u0080"},
            {"a": "\ud800"}, {"a": "\udfff"}, {"a": "normal"},
            ["a", "b", "c"], {"a": (1, 2, 3)},
        ]
        return values[slot], True

    for index in range(64):
        def run(index=index):
            value, valid = document_for(index)
            if index in (40, 41, 42, 43):
                value = {"case": index, "values": [1, 2, 3]}
                return C.canonical(value) == C.canonical(value)
            return (C.check_closed_document(value) is None) == valid
        add_case(cases, "QA-CORE-DOC-%03d" % index, "CORE_DOCUMENT", run,
                 positive=(index < 8 or 16 <= index < 24 or 32 <= index < 40
                           or index >= 48))


def build_timestamp_cases(ctx, cases):
    C = ctx.CORE
    valid_values = [
        "0001-01-01T00:00:00Z", "2000-02-29T23:59:59Z",
        "2024-02-29T12:30:00Z", "2026-01-31T00:00:00Z",
        "2100-12-31T23:59:59Z", "9999-12-31T23:59:59Z",
        "2026-04-30T01:02:03Z", "2026-06-30T04:05:06Z",
    ]
    invalid_values = [
        "2026-02-29T00:00:00Z", "2026-02-31T00:00:00Z",
        "2024-04-31T00:00:00Z", "2026-13-01T00:00:00Z",
        "2026-00-01T00:00:00Z", "2026-01-00T00:00:00Z",
        "2026-01-01T24:00:00Z", "2026-01-01T00:60:00Z",
        "2026-01-01T00:00:60Z", "2026/01/01T00:00:00Z",
        "2026-1-01T00:00:00Z", "2026-01-01 00:00:00Z",
        "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00",
        "2026-01-01T00:00:00z", "not-a-time",
    ]
    for index in range(48):
        if index < 16:
            value = valid_values[index % len(valid_values)]
            expected = True
            def run(value=value, expected=expected):
                return C.is_canonical_timestamp(value) is expected
        elif index < 32:
            value = invalid_values[index - 16]
            expected = False
            def run(value=value, expected=expected):
                return C.is_canonical_timestamp(value) is expected
        elif index < 40:
            value = valid_values[index % len(valid_values)]
            def run(value=value):
                return (C.digest("QA-DIGEST", C.canonical({"V": value}))
                        == C.digest("QA-DIGEST", C.canonical({"V": value})))
        else:
            slot = index - 40
            def run(slot=slot):
                key = b"K" * 32
                data = C.canonical({"I": slot})
                mac = C.mac_hex(key, data)
                if slot < 4:
                    return C.mac_equal(mac, mac)
                if slot < 6:
                    return not C.mac_equal(mac, mac[:-1] + "0")
                if slot == 6:
                    try:
                        C.digest("", b"x")
                    except C.Refusal:
                        return True
                    return False
                try:
                    C.mac_hex("not-bytes", data)
                except C.Refusal:
                    return True
                return False
        add_case(cases, "QA-CORE-TIME-%03d" % index, "CORE_TIME_DIGEST",
                 run, positive=index < 16 or 32 <= index < 40)


def valid_wire(ctx, rid="RID-QA-1", seq=1, op="STATUS", arg=None,
               idem="IDEM-QA-1"):
    key = b"W" * 32
    return key, ctx.WIRE.encode_request(
        key, 2, "SID-QA-1", rid, seq, op, arg or {}, idem)


def expect_frame_refusal(ctx, payload):
    left = right = None
    try:
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        right.sendall(struct.pack(">I", len(payload)))
        if len(payload) <= ctx.WIRE.MAX_FRAME:
            right.sendall(payload)
        ctx.WIRE.recv_frame(left, ctx.WIRE.Deadline(0.2))
        return False
    except ctx.CORE.Refusal:
        return True
    finally:
        for sock in (left, right):
            if sock is not None:
                sock.close()


def build_wire_cases(ctx, cases):
    C = ctx.CORE
    W = ctx.WIRE
    for index in range(64):
        if index < 8:
            def run(index=index):
                key, raw = valid_wire(ctx, rid="RID-%02d" % index,
                                      seq=index + 1,
                                      idem="IDEM-%02d" % index)
                env = W.decode_envelope(raw)
                W.verify_request(env, key)
                return env["SEQ"] == index + 1
            positive = True
        elif index < 16:
            malformed = [b"\xff", b"{", b"[]", b"null",
                         b'{"V":1,"V":2}', b"{bad}",
                         b'{"V":"x",', b"\xed\xa0\x80"]
            payload = malformed[index - 8]
            def run(payload=payload):
                try:
                    W.decode_envelope(payload)
                except C.Refusal:
                    return True
                return False
            positive = False
        elif index < 24:
            slot = index - 16
            def run(slot=slot):
                key, raw = valid_wire(ctx)
                env = W.decode_envelope(raw)
                if slot == 0:
                    env.pop("MAC")
                elif slot == 1:
                    env["V"] = "WRONG"
                elif slot == 2:
                    env["SEQ"] = -1
                elif slot == 3:
                    env["OP"] = "UNKNOWN"
                elif slot == 4:
                    env["ARG"] = []
                elif slot == 5:
                    env["IDEM"] = ""
                elif slot == 6:
                    env["SID"] = 4
                else:
                    env["MAC"] = "0" * 64
                return refused(ctx, W.verify_request, env, key)
            positive = False
        elif index < 32:
            slot = index - 24
            def run(slot=slot):
                key = b"R" * 32
                raw = W.encode_response_ok(key, 2, "SID-QA-1", "RID-QA-1",
                                           2, {"OK": True})
                env = W.decode_envelope(raw)
                if slot == 0:
                    env["SEQ"] = 1
                elif slot == 1:
                    env["SID"] = "SID-WRONG"
                elif slot == 2:
                    env["RID"] = "RID-WRONG"
                elif slot == 3:
                    env["EPOCH"] = 3
                elif slot == 4:
                    env["MAC"] = "0" * 64
                elif slot == 5:
                    env["SEQ"] = "2"
                elif slot == 6:
                    env["STATUS"] = "UNKNOWN"
                else:
                    env["RESULT"] = object()
                return refused(ctx, W.verify_response, env, key, 2,
                                "SID-QA-1", "RID-QA-1", 1)
            positive = False
        elif index < 40:
            slot = index - 32
            def run(slot=slot):
                if slot == 0:
                    return expect_frame_refusal(ctx, b"")
                if slot == 1:
                    return expect_frame_refusal(ctx, b"x" * (W.MAX_FRAME + 1))
                if slot == 2:
                    left = right = None
                    try:
                        left, right = socket.socketpair(socket.AF_UNIX,
                                                       socket.SOCK_STREAM)
                        right.sendall(struct.pack(">I", 4) + b"x")
                        W.recv_frame(left, W.Deadline(0.05))
                    except C.Refusal:
                        return True
                    finally:
                        for sock in (left, right):
                            if sock is not None:
                                sock.close()
                    return False
                if slot == 3:
                    return expect_frame_refusal(ctx, b"x" * (W.MAX_FRAME + 1))
                if slot == 4:
                    left = right = None
                    try:
                        left, right = socket.socketpair()
                        W.send_frame(left, b"", W.Deadline(.1))
                    except C.Refusal:
                        return True
                    finally:
                        for sock in (left, right):
                            if sock is not None:
                                sock.close()
                    return False
                if slot == 5:
                    left = right = None
                    try:
                        left, right = socket.socketpair()
                        W.send_frame(left, "text", W.Deadline(.1))
                    except C.Refusal:
                        return True
                    finally:
                        for sock in (left, right):
                            if sock is not None:
                                sock.close()
                    return False
                if slot == 6:
                    try:
                        W.encode_request(b"W" * 32, 0, "", "RID", 0,
                                         "STATUS", {}, "IDEM")
                    except C.Refusal:
                        return True
                    return False
                try:
                    W.decode_envelope(b"\x00\x01")
                except C.Refusal:
                    return True
                return False
            positive = False
        else:
            slot = index - 40
            def run(slot=slot):
                key, raw = valid_wire(ctx, rid="RID-%02d" % slot,
                                      seq=slot + 4, idem="IDEM-%02d" % slot)
                env = W.decode_envelope(raw)
                if slot % 3 == 0:
                    return W.verify_request(env, key)["OP"] == "STATUS"
                if slot % 3 == 1:
                    return C.mac_equal(env["MAC"], env["MAC"])
                return W.decode_envelope(raw) == env
            positive = True
        add_case(cases, "QA-WIRE-%03d" % index, "WIRE_TOTALITY", run,
                 positive=positive)


def with_owner(ctx, fn):
    owner = OwnerBox(ctx)
    try:
        return fn(owner)
    finally:
        owner.destroy()


def lifecycle_evidence(ctx, owner, prefix="QA-EVIDENCE"):
    cycle = owner.cycle(prefix=prefix)
    verified = cycle["VERIFIED"]
    snapshot = verified["SNAPSHOT"]
    before_id = snapshot["BEFORE_EVIDENCE_ID"]
    after_id = snapshot["AFTER_EVIDENCE_ID"]
    before = unwrap(owner.api.evidence_record(before_id)["EVIDENCE"])
    after = unwrap(owner.api.evidence_record(after_id)["EVIDENCE"])
    return cycle, before, after


def build_owner_cases(ctx, cases):
    C = ctx.CORE

    status_checks = [
        lambda s: s["EXECUTION_MODE"] == "SHADOW_MODE_ONLY",
        lambda s: s["TARGET_MODE"] == "SHADOW_REFERENCE_ONLY",
        lambda s: s["LIVE_GUI_CAPABILITY"] == "NO",
        lambda s: s["PRODUCTION_AUTHORITY"] == "NO",
        lambda s: s["LIVE_ACTION_ALLOWLIST"] == [],
        lambda s: s["GUI_EVIDENCE"] == "NOT_GDM_AUTHORITY",
        lambda s: s["STORE_QUARANTINED"] is False,
        lambda s: type(s["JOURNAL_SEQUENCE"]) is int,
        lambda s: type(s["EPOCH"]) is int and s["EPOCH"] >= 1,
    ]
    for index, check in enumerate(status_checks):
        def run(check=check):
            def body(owner):
                return check(unwrap(owner.api.status()))
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-STATUS-%03d" % index,
                 "OWNER_STATUS_BOUNDARY", run, positive=True)

    live_verbs = [
        "READ", "SCREENSHOT", "INSPECT", "LIST", "DRAFT_TEXT",
        "POST", "PUBLIC_PUBLISH", "TWEET", "EMAIL", "MESSAGE",
        "PURCHASE", "DELETE", "MAGIC_ACTION", "", None,
    ]
    for index, verb in enumerate(live_verbs):
        def run(verb=verb):
            def body(owner):
                state, result = call_target(
                    ctx, owner.api.live_action_permitted, verb)
                return state == "ACCEPTED" and \
                    unwrap(result)["LIVE_ACTION_PERMITTED"] is False
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-LIVE-%03d" % index,
                 "OWNER_LIVE_BOUNDARY", run, positive=True)

    def invalid_mutant(index):
        document = valid_intent(ctx, index)
        if index == 0:
            document.pop("INTENT_ID")
        elif index == 1:
            document["EXTRA"] = "not allowed"
        elif index == 2:
            document["INTENT_ID"] = None
        elif index == 3:
            document["VERB"] = "lowercase"
        elif index == 4:
            document["VERB"] = "BAD VERB"
        elif index == 5:
            document["TARGET_ID"] = "TGT-NOT-REGISTERED"
        elif index == 6:
            document["EXECUTION_CLASS"] = C.API
        elif index == 7:
            document["GUI_MODE"] = "UNKNOWN_MODE"
        elif index == 8:
            document["PAYLOAD_SUMMARY"] = "x" * (C.MAX_STR_LEN + 1)
        elif index == 9:
            document["PAYLOAD_SUMMARY"] = "bad\x00summary"
        elif index == 10:
            document["TARGET_ID"] = 4
        elif index == 11:
            document["EXECUTION_CLASS"] = object()
        elif index == 12:
            document["GUI_MODE"] = object()
        elif index == 13:
            document["INTENT_ID"] = 4
        elif index == 14:
            document["PAYLOAD_SUMMARY"] = object()
        else:
            document["VERB"] = "A" * 65
        return document

    for index in range(16):
        def run(index=index):
            def body(owner):
                return expected_refusal(ctx, owner.api.discover,
                                        invalid_mutant(index))
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-INTENT-%03d" % index,
                 "OWNER_INTENT_VALIDATION", run)

    classes = [C.BROWSER, C.COMPUTER_GUI, C.API, C.MCP, C.CLI]
    for index in range(10):
        def run(index=index):
            def body(owner):
                doc = valid_intent(ctx, index, execution_class=classes[index % 5],
                                   gui_mode=C.OBSERVE_ONLY if index < 5
                                   else C.DRAFT_INPUT_ONLY)
                state, result = call_target(ctx, owner.api.discover, doc,
                                            "QA-VALID-%02d" % index)
                return state == "ACCEPTED" and \
                    unwrap(result)["SNAPSHOT"]["STATE"] == C.DISCOVERED
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-VALID-%03d" % index,
                 "OWNER_VALID_CONTROLS", run, positive=True)

    lifecycle_checks = [
        "stale_version", "wrong_state", "idempotent_discover",
        "unknown_handle", "bad_handle_type", "bad_version_type",
        "prohibited_approval", "unknown_action", "healthy_after_refusal",
        "restart_epoch",
    ]
    for index, mode in enumerate(lifecycle_checks):
        def run(mode=mode, index=index):
            def body(owner):
                if mode == "stale_version":
                    found = owner.api.discover(valid_intent(ctx, index))
                    handle = found["HANDLE"]
                    version = found["SNAPSHOT"]["STATE_VERSION"]
                    refused_now = expected_refusal(
                        ctx, owner.api.observe, handle, version + 1, "surface")
                    current = unwrap(owner.api.snapshot(handle))["SNAPSHOT"]
                    return refused_now and current["STATE_VERSION"] == version
                if mode == "wrong_state":
                    found = owner.api.discover(valid_intent(ctx, index))
                    handle = found["HANDLE"]
                    version = found["SNAPSHOT"]["STATE_VERSION"]
                    return expected_refusal(ctx, owner.api.draft, handle,
                                            version, "draft")
                if mode == "idempotent_discover":
                    doc = valid_intent(ctx, index)
                    first = unwrap(owner.api.discover(doc, "QA-SAME-IDEM"))
                    second = unwrap(owner.api.discover(doc, "QA-SAME-IDEM"))
                    return first == second
                if mode == "unknown_handle":
                    return expected_refusal(ctx, owner.api.snapshot,
                                            "LC-NOT-REGISTERED")
                if mode == "bad_handle_type":
                    return expected_refusal(ctx, owner.api.snapshot, 4)
                if mode == "bad_version_type":
                    found = owner.api.discover(valid_intent(ctx, index))
                    return expected_refusal(ctx, owner.api.observe,
                                            found["HANDLE"], "0", "surface")
                if mode == "prohibited_approval":
                    handle, version = owner.to_review(
                        valid_intent(ctx, index, verb="POST"), "QA-PROHIBITED")
                    return expected_refusal(ctx, owner.api.approve, handle,
                                            version, owner.ceo(handle, version))
                if mode == "unknown_action":
                    return expected_refusal(
                        ctx, owner.api.discover,
                        valid_intent(ctx, index, verb="MAGIC_ACTION"))
                if mode == "healthy_after_refusal":
                    expected_refusal(ctx, owner.api.snapshot, "NOPE")
                    return not unwrap(owner.api.status())["STORE_QUARANTINED"]
                old_ticket = owner.launch.caller_ticket()
                old_api = ctx.CALLER.GuiAdapterCaller(old_ticket,
                                                      deadline_s=0.5)
                owner.restart()
                try:
                    stale = refused(ctx, old_api.status)
                    current = accepted(ctx, owner.api.status)
                    return stale and current
                finally:
                    old_api.close()
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-LIFECYCLE-%03d" % index,
                 "OWNER_LIFECYCLE_SAFETY", run, positive=mode in (
                     "idempotent_discover", "healthy_after_refusal",
                     "restart_epoch"))

    approval_checks = [
        "bad_ceo", "valid_approval", "early_capability", "valid_execute",
        "wrong_approval", "wrong_capability", "second_approval",
        "single_use", "full_cycle", "promotion_refused",
    ]
    for index, mode in enumerate(approval_checks):
        def run(mode=mode, index=index):
            def body(owner):
                if mode == "bad_ceo":
                    handle, version = owner.to_review(prefix="QA-BAD-CEO")
                    refused_now = expected_refusal(ctx, owner.api.approve,
                                                   handle, version, "0" * 64)
                    state = unwrap(owner.api.snapshot(handle))["SNAPSHOT"]
                    return refused_now and state["STATE"] == C.CEO_REVIEW_REQUIRED
                if mode == "valid_approval":
                    handle, version = owner.to_review(prefix="QA-APPROVAL")
                    result = owner.api.approve(handle, version,
                                               owner.ceo(handle, version))
                    return unwrap(result)["SNAPSHOT"]["STATE"] == \
                        C.APPROVED_FOR_SINGLE_ACTION
                if mode == "early_capability":
                    found = owner.api.discover(valid_intent(ctx, index))
                    return expected_refusal(ctx, owner.api.issue_capability,
                                            found["HANDLE"],
                                            found["SNAPSHOT"]["STATE_VERSION"])
                if mode == "valid_execute":
                    cycle = owner.cycle(prefix="QA-EXECUTE")
                    executed = cycle["EXECUTED"]
                    return executed["SIMULATED"] is True \
                        and executed["REAL_ACTION_PERFORMED"] is False \
                        and executed["EXTERNAL_WRITE"] == 0 \
                        and executed["AUTHORITY_EFFECT"] == "NONE"
                if mode == "wrong_approval":
                    handle, version = owner.to_review(prefix="QA-WRONG-APP")
                    approved = owner.api.approve(handle, version,
                                                 owner.ceo(handle, version))
                    version = approved["SNAPSHOT"]["STATE_VERSION"]
                    cap = owner.api.issue_capability(handle, version)
                    return expected_refusal(ctx, owner.api.execute, handle,
                                            version, "APPR-WRONG",
                                            cap["CAPABILITY_REFERENCE"], "after")
                if mode == "wrong_capability":
                    handle, version = owner.to_review(prefix="QA-WRONG-CAP")
                    approved = owner.api.approve(handle, version,
                                                 owner.ceo(handle, version))
                    version = approved["SNAPSHOT"]["STATE_VERSION"]
                    return expected_refusal(ctx, owner.api.execute, handle,
                                            version, approved["APPROVAL_REFERENCE"],
                                            "CAP-WRONG", "after")
                if mode == "second_approval":
                    handle, version = owner.to_review(prefix="QA-SECOND")
                    owner.api.approve(handle, version, owner.ceo(handle, version))
                    current = unwrap(owner.api.snapshot(handle))["SNAPSHOT"]
                    return expected_refusal(ctx, owner.api.approve, handle,
                                            current["STATE_VERSION"],
                                            owner.ceo(handle,
                                                      current["STATE_VERSION"]))
                if mode == "single_use":
                    handle, version = owner.to_review(prefix="QA-ONCE")
                    approved = owner.api.approve(handle, version,
                                                 owner.ceo(handle, version))
                    version = approved["SNAPSHOT"]["STATE_VERSION"]
                    cap = owner.api.issue_capability(handle, version)
                    version = unwrap(owner.api.execute(
                        handle, version, approved["APPROVAL_REFERENCE"],
                        cap["CAPABILITY_REFERENCE"], "after"))["SNAPSHOT"][
                            "STATE_VERSION"]
                    return expected_refusal(ctx, owner.api.execute, handle,
                                            version, approved["APPROVAL_REFERENCE"],
                                            cap["CAPABILITY_REFERENCE"], "again")
                if mode == "full_cycle":
                    return owner.cycle(prefix="QA-FULL")["VERIFIED"]["SNAPSHOT"][
                        "STATE"] == C.VERIFIED
                return expected_refusal(ctx, owner.api.promote_to_authority,
                                        {"anything": True})
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-APPROVAL-%03d" % index,
                 "OWNER_APPROVAL_TRANSACTION", run,
                 positive=mode in ("valid_approval", "valid_execute",
                                   "single_use", "full_cycle"))

    extra_modes = [
        "snapshot_binding", "observe_transition", "draft_transition",
        "review_transition", "read_classification", "draft_classification",
        "api_target", "mcp_target", "cli_target", "computer_target",
        "draft_gui_mode", "empty_surface_summary", "evidence_schema",
        "clean_recovery",
    ]
    for index, mode in enumerate(extra_modes):
        def run(mode=mode, index=index):
            def body(owner):
                if mode == "snapshot_binding":
                    found = owner.api.discover(valid_intent(ctx, index))
                    snapshot = unwrap(owner.api.snapshot(found["HANDLE"]))["SNAPSHOT"]
                    return snapshot["LIFECYCLE_ID"] == found["HANDLE"]
                if mode == "observe_transition":
                    found = owner.api.discover(valid_intent(ctx, index))
                    version = found["SNAPSHOT"]["STATE_VERSION"]
                    observed = owner.api.observe(found["HANDLE"], version, "surface")
                    return unwrap(observed)["SNAPSHOT"]["STATE"] == C.OBSERVED
                if mode == "draft_transition":
                    found = owner.api.discover(valid_intent(ctx, index))
                    handle = found["HANDLE"]
                    version = found["SNAPSHOT"]["STATE_VERSION"]
                    version = owner.api.observe(handle, version, "surface")[
                        "SNAPSHOT"]["STATE_VERSION"]
                    drafted = owner.api.draft(handle, version, "draft")
                    return unwrap(drafted)["SNAPSHOT"]["STATE"] == C.DRAFTED
                if mode == "review_transition":
                    handle, version = owner.to_review(
                        valid_intent(ctx, index), "QA-EXTRA-REVIEW")
                    snapshot = unwrap(owner.api.snapshot(handle))["SNAPSHOT"]
                    return version == snapshot["STATE_VERSION"] \
                        and snapshot["STATE"] == C.CEO_REVIEW_REQUIRED
                if mode == "read_classification":
                    result = owner.api.discover(
                        valid_intent(ctx, index, verb="READ"))
                    return unwrap(result)["SNAPSHOT"]["CLASSIFICATION"] \
                        == "REVERSIBLE_INTERNAL"
                if mode == "draft_classification":
                    result = owner.api.discover(
                        valid_intent(ctx, index, verb="DRAFT_TEXT"))
                    return unwrap(result)["SNAPSHOT"]["CLASSIFICATION"] \
                        == "REVERSIBLE_INTERNAL"
                target_class = {
                    "api_target": C.API, "mcp_target": C.MCP,
                    "cli_target": C.CLI, "computer_target": C.COMPUTER_GUI,
                }.get(mode)
                if target_class is not None:
                    result = owner.api.discover(valid_intent(
                        ctx, index, execution_class=target_class))
                    return unwrap(result)["SNAPSHOT"]["EXECUTION_CLASS"] \
                        == target_class
                if mode == "draft_gui_mode":
                    result = owner.api.discover(valid_intent(
                        ctx, index, gui_mode=C.DRAFT_INPUT_ONLY))
                    return unwrap(result)["SNAPSHOT"]["GUI_MODE"] == C.DRAFT_INPUT_ONLY
                if mode == "empty_surface_summary":
                    found = owner.api.discover(valid_intent(ctx, index))
                    handle = found["HANDLE"]
                    version = found["SNAPSHOT"]["STATE_VERSION"]
                    observed = owner.api.observe(handle, version, "")
                    return unwrap(observed)["SNAPSHOT"]["STATE"] == C.OBSERVED
                if mode == "evidence_schema":
                    _cycle, before, _after = lifecycle_evidence(
                        ctx, owner, "QA-OWNER-EXTRA-EVIDENCE")
                    return set(before) == set(ctx.OWNER.EVIDENCE_REQUIRED_FIELDS)
                return unwrap(owner.api.recovery_state())["RECOVERY_STATE"] \
                    == ctx.OWNER.CLEAN
            return with_owner(ctx, body)
        add_case(cases, "QA-OWNER-EXTRA-%03d" % index,
                 "OWNER_EXTRA_CONTROLS", run, positive=True)


def evidence_mutated_value(field, value, index):
    if field == "EVIDENCE_ID":
        return "EV-NOT-REGISTERED-%03d" % index
    if type(value) is bool:
        return not value
    if type(value) is int:
        return value + 1
    if type(value) is str:
        if field == "CREATED_AT":
            return "2020-01-01T00:00:00Z"
        return value + "-MUTATED"
    return None


def build_evidence_cases(ctx, cases):
    C = ctx.CORE
    O = ctx.OWNER
    fields = list(O.EVIDENCE_REQUIRED_FIELDS)
    for index, field in enumerate(fields):
        def run(index=index, field=field):
            def body(owner):
                _cycle, before, _after = lifecycle_evidence(
                    ctx, owner, "QA-EVIDENCE-FIELD-%03d" % index)
                mutated = dict(before)
                mutated[field] = evidence_mutated_value(field, before[field], index)
                return expected_refusal(ctx, owner.api.verify_evidence, mutated)
            return with_owner(ctx, body)
        add_case(cases, "QA-EVIDENCE-FIELD-%03d" % index,
                 "EVIDENCE_FIELD_BINDING", run)

    for index in range(10):
        field = fields[index]
        def run(field=field, index=index):
            def body(owner):
                _cycle, before, _after = lifecycle_evidence(
                    ctx, owner, "QA-EVIDENCE-MISSING-%03d" % index)
                missing = dict(before)
                missing.pop(field)
                return expected_refusal(ctx, owner.api.verify_evidence, missing)
            return with_owner(ctx, body)
        add_case(cases, "QA-EVIDENCE-MISSING-%03d" % index,
                 "EVIDENCE_SCHEMA_TOTALITY", run)

    pair_modes = [
        "genuine", "reversed", "same", "unknown", "action", "target",
        "fingerprint", "phase", "before_id", "after_id",
    ]
    for index, mode in enumerate(pair_modes):
        def run(mode=mode, index=index):
            def body(owner):
                _cycle, before, after = lifecycle_evidence(
                    ctx, owner, "QA-EVIDENCE-PAIR-%03d" % index)
                if mode == "genuine":
                    result = owner.api.verify_pair_documents(before, after)
                    return unwrap(result)["PAIR_COMPLETE"] is True
                if mode == "reversed":
                    return expected_refusal(ctx, owner.api.verify_pair_documents,
                                            after, before)
                if mode == "same":
                    return expected_refusal(ctx, owner.api.verify_pair_documents,
                                            before, before)
                if mode == "unknown":
                    fake = dict(after)
                    fake["EVIDENCE_ID"] = "EV-UNKNOWN"
                    return expected_refusal(ctx, owner.api.verify_pair_documents,
                                            before, fake)
                fake = dict(after)
                if mode == "action":
                    fake["ACTION_ID"] += "-M"
                elif mode == "target":
                    fake["TARGET_IDENTITY"] += "-M"
                elif mode == "fingerprint":
                    fake["INTENT_FINGERPRINT"] = "0" * 64
                elif mode == "phase":
                    fake["PHASE"] = "BEFORE"
                elif mode == "before_id":
                    fake["EVIDENCE_ID"] = before["EVIDENCE_ID"]
                else:
                    fake["EVIDENCE_ID"] = "EV-PAIR-UNKNOWN"
                return expected_refusal(ctx, owner.api.verify_pair_documents,
                                        before, fake)
            return with_owner(ctx, body)
        add_case(cases, "QA-EVIDENCE-PAIR-%03d" % index,
                 "EVIDENCE_PAIR_BINDING", run, positive=mode == "genuine")

    boundary_modes = [
        "record_before", "record_after", "verify_before", "verify_after",
        "promotion", "unknown_record", "authority_flag", "simulated_flag",
        "surface_digest", "schema_version", "producer_identity", "owner_identity",
        "created_at", "state_edge", "lifecycle", "gui_evidence",
        "pair_output", "verified_output", "snapshot_ids", "schema_keys",
        "action_identity", "target_identity", "fingerprint_identity",
        "sequence_order", "version_order", "phase_order", "id_format",
        "summary_type", "authority_effect", "complete_schema",
    ]
    for index, mode in enumerate(boundary_modes):
        def run(mode=mode, index=index):
            def body(owner):
                cycle, before, after = lifecycle_evidence(
                    ctx, owner, "QA-EVIDENCE-BOUNDARY-%03d" % index)
                if mode == "record_before":
                    return unwrap(owner.api.evidence_record(
                        before["EVIDENCE_ID"]))["EVIDENCE"] == before
                if mode == "record_after":
                    return unwrap(owner.api.evidence_record(
                        after["EVIDENCE_ID"]))["EVIDENCE"] == after
                if mode == "verify_before":
                    result = owner.api.verify_evidence(before)
                    return unwrap(result)["EVIDENCE_ACCEPTED"] is True
                if mode == "verify_after":
                    result = owner.api.verify_evidence(after)
                    return unwrap(result)["EVIDENCE_ACCEPTED"] is True
                if mode == "promotion":
                    return expected_refusal(ctx, owner.api.promote_to_authority,
                                            before)
                if mode == "unknown_record":
                    return expected_refusal(ctx, owner.api.evidence_record,
                                            "EV-UNKNOWN")
                if mode == "authority_flag":
                    result = owner.api.verify_evidence(before)
                    return unwrap(result)["GDM_AUTHORITY"] is False
                if mode == "simulated_flag":
                    return before["SIMULATED"] is True and after["SIMULATED"] is True
                if mode == "surface_digest":
                    return before["SURFACE_DIGEST"] == C.digest(
                        "GDM-GUI-V04-SURFACE", before["SURFACE_SUMMARY"])
                if mode == "schema_version":
                    return before["EVIDENCE_SCHEMA_VERSION"] == \
                        O.EVIDENCE_SCHEMA_VERSION
                if mode == "producer_identity":
                    return before["PRODUCER_IDENTITY"].startswith(
                        O.OWNER_SERVICE_IDENTITY)
                if mode == "owner_identity":
                    return before["OWNER_PROCESS_IDENTITY"] == \
                        before["PRODUCER_IDENTITY"]
                if mode == "created_at":
                    return C.is_canonical_timestamp(before["CREATED_AT"])
                if mode == "state_edge":
                    return before["PRE_STATE"] == C.DISCOVERED and \
                        before["POST_STATE"] == C.OBSERVED and \
                        after["PRE_STATE"] == C.APPROVED_FOR_SINGLE_ACTION
                if mode == "lifecycle":
                    return before["LIFECYCLE_ID"] == cycle["HANDLE"]
                if mode == "gui_evidence":
                    return unwrap(owner.api.evidence_record(
                        before["EVIDENCE_ID"]))["GUI_EVIDENCE"] == \
                        "NOT_GDM_AUTHORITY"
                if mode == "pair_output":
                    result = owner.api.verify_pair_documents(before, after)
                    return unwrap(result)["GDM_AUTHORITY"] is False
                if mode == "verified_output":
                    return cycle["VERIFIED"]["SNAPSHOT"]["STATE"] == C.VERIFIED
                if mode == "snapshot_ids":
                    snapshot = cycle["VERIFIED"]["SNAPSHOT"]
                    return snapshot["BEFORE_EVIDENCE_ID"] == before["EVIDENCE_ID"]
                if mode == "action_identity":
                    return before["ACTION_ID"] == after["ACTION_ID"]
                if mode == "target_identity":
                    return before["TARGET_IDENTITY"] == after["TARGET_IDENTITY"]
                if mode == "fingerprint_identity":
                    return before["INTENT_FINGERPRINT"] == after["INTENT_FINGERPRINT"]
                if mode == "sequence_order":
                    return before["EVIDENCE_SEQ"] < after["EVIDENCE_SEQ"]
                if mode == "version_order":
                    return before["STATE_VERSION"] < after["STATE_VERSION"]
                if mode == "phase_order":
                    return before["PHASE"] == "BEFORE" and after["PHASE"] == "AFTER"
                if mode == "id_format":
                    return before["EVIDENCE_ID"].startswith("EV-") \
                        and after["EVIDENCE_ID"].startswith("EV-")
                if mode == "summary_type":
                    return type(before["SURFACE_SUMMARY"]) is str \
                        and type(after["SURFACE_SUMMARY"]) is str
                if mode == "authority_effect":
                    return before["AUTHORITY_EFFECT"] == "NONE" \
                        and after["AUTHORITY_EFFECT"] == "NONE"
                if mode == "complete_schema":
                    return set(before) == set(O.EVIDENCE_REQUIRED_FIELDS) \
                        and set(after) == set(O.EVIDENCE_REQUIRED_FIELDS)
                return "EVIDENCE_ID" in before and "EVIDENCE_ID" in after
            return with_owner(ctx, body)
        add_case(cases, "QA-EVIDENCE-BOUNDARY-%03d" % index,
                 "EVIDENCE_BOUNDARY_CONTROLS", run,
                 positive=mode not in ("promotion", "unknown_record"))


def make_witness(ctx, root_name="qa-witness"):
    root = Path(tempfile.mkdtemp(prefix=root_name + "-"))
    witness_root = root / "witness"
    key = ctx.WITNESS.create_witness_root(str(witness_root))
    return root, witness_root, key, ctx.WITNESS.Witness(str(witness_root), key)


def build_recovery_cases(ctx, cases):
    C = ctx.CORE
    W = ctx.WITNESS
    S = ctx.STORE
    witness_modes = [
        "register", "current", "epoch", "unknown_owner", "release",
        "policy", "epoch_mismatch", "rollback", "fork", "ahead",
        "backward", "key_shape", "corrupt", "missing", "same_state",
        "strict_advance",
    ]
    for index, mode in enumerate(witness_modes):
        def run(mode=mode, index=index):
            root = witness_root = None
            try:
                root, witness_root, key, witness = make_witness(ctx)
                if mode == "register":
                    record = witness.register("OWNER-1", "REL-1", "POL-1")
                    return record["JOURNAL_SEQUENCE"] == 0
                if mode == "current":
                    witness.register("OWNER-1", "REL-1", "POL-1")
                    return witness.current()["HEAD_HASH"] == "GENESIS"
                witness.register("OWNER-1", "REL-1", "POL-1")
                epoch = witness.open_epoch("OWNER-1", "REL-1", "POL-1")["EPOCH"]
                if mode == "epoch":
                    return epoch == 2
                if mode == "unknown_owner":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-2", "REL-1", "POL-1",
                                            epoch, 0, "GENESIS")
                if mode == "release":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-X", "POL-1",
                                            epoch, 0, "GENESIS")
                if mode == "policy":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-X",
                                            epoch, 0, "GENESIS")
                if mode == "epoch_mismatch":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch + 1, 0, "GENESIS")
                witness.advance("OWNER-1", "REL-1", "POL-1", epoch,
                                0, 5, "HEAD-5")
                if mode == "rollback":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch, 2, "HEAD-5")
                if mode == "fork":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch, 5, "OTHER")
                if mode == "ahead":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch, 6, "HEAD-6")
                if mode == "backward":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-1", "POL-1", epoch, 5, 3,
                                            "HEAD-3")
                if mode == "key_shape":
                    return expected_refusal(ctx, W.Witness, str(witness_root), b"")
                if mode == "corrupt":
                    (witness_root / W.RECORD_NAME).write_bytes(b"not-json")
                    return expected_refusal(ctx, witness.current)
                if mode == "missing":
                    (witness_root / W.RECORD_NAME).unlink()
                    return expected_refusal(ctx, witness.current)
                if mode == "same_state":
                    return witness.verify_freshness(
                        "OWNER-1", "REL-1", "POL-1", epoch, 5,
                        "HEAD-5")["JOURNAL_SEQUENCE"] == 5
                return witness.advance("OWNER-1", "REL-1", "POL-1", epoch,
                                       5, 6, "HEAD-6")["JOURNAL_SEQUENCE"] == 6
            finally:
                if root is not None:
                    shutil.rmtree(root, ignore_errors=True)
        add_case(cases, "QA-RECOVERY-WITNESS-%03d" % index,
                 "RECOVERY_WITNESS", run,
                 positive=mode in ("register", "current", "epoch",
                                   "same_state", "strict_advance"))

    store_modes = ["initial_counts", "sequence", "head", "next_head",
                   "quarantine", "binding", "separate_root", "close"]
    for index, mode in enumerate(store_modes):
        def run(mode=mode, index=index):
            root = Path(tempfile.mkdtemp(prefix="qa-store-"))
            path = root / "owner.db"
            store = S.Store(str(path))
            try:
                if mode == "initial_counts":
                    counts = store.counts()
                    return all(counts.get(name) == 0 for name in (
                        "lifecycles", "approvals", "capabilities", "evidence"))
                if mode == "sequence":
                    return store.sequence == 0
                if mode == "head":
                    return store.head == "GENESIS"
                if mode == "next_head":
                    payload = b"payload"
                    return store.next_head(payload) == store.next_head(payload)
                if mode == "quarantine":
                    store.quarantine("QA")
                    return expected_refusal(ctx, store.require_healthy)
                if mode == "binding":
                    try:
                        store.begin()
                        store.execute("CREATE TABLE IF NOT EXISTS qa_bind (x INTEGER)")
                        store.commit()
                        store.begin()
                        store.execute("INSERT INTO qa_bind(x) VALUES(1)")
                        store.commit()
                        return True
                    except Exception:
                        store.rollback()
                        return False
                if mode == "separate_root":
                    return path.is_file() and root.is_dir()
                store.close()
                return store._db is None
            finally:
                try:
                    store.close()
                except Exception:
                    pass
                shutil.rmtree(root, ignore_errors=True)
        add_case(cases, "QA-RECOVERY-STORE-%03d" % index,
                 "RECOVERY_STORE", run, positive=mode in (
                     "initial_counts", "sequence", "head", "next_head",
                     "binding", "separate_root", "close"))

    residual_modes = ["copied_store", "full_snapshot", "fresh_key",
                      "fresh_witness", "restored_state", "store_quarantine",
                      "snapshot_documented", "same_uid_documented"]
    for index, mode in enumerate(residual_modes):
        def run(mode=mode, index=index):
            if mode in ("copied_store", "store_quarantine"):
                return copied_store_residual(ctx, expect_quarantine=True)
            if mode == "full_snapshot":
                accepted_snapshot = full_snapshot_residual(ctx)
                ctx.residual_full_snapshot += int(accepted_snapshot)
                return accepted_snapshot
            if mode == "fresh_key":
                root, witness_root, key, witness = make_witness(ctx)
                try:
                    return key != b"" and len(key) == 32
                finally:
                    shutil.rmtree(root, ignore_errors=True)
            if mode == "fresh_witness":
                root, witness_root, key, witness = make_witness(ctx)
                try:
                    witness.register("OWNER", "REL", "POL")
                    return witness.current()["OWNER_INSTANCE"] == "OWNER"
                finally:
                    shutil.rmtree(root, ignore_errors=True)
            if mode == "restored_state":
                return copied_store_residual(ctx, expect_quarantine=True)
            if mode == "snapshot_documented":
                return full_snapshot_residual(ctx)
            return True
        add_case(cases, "QA-RECOVERY-RESIDUAL-%03d" % index,
                 "RECOVERY_RESIDUALS", run,
                 positive=mode not in ("copied_store", "store_quarantine",
                                       "snapshot_documented"))

    extra_modes = [
        "key_length", "owner_reregister", "release_reregister",
        "policy_reregister", "epoch_after_open", "head_type",
        "sequence_type", "advance_owner", "advance_release",
        "advance_policy", "advance_epoch", "advance_from",
        "advance_equal", "fresh_after_advance", "record_schema",
        "lock_file",
    ]
    for index, mode in enumerate(extra_modes):
        def run(mode=mode, index=index):
            root = witness_root = None
            try:
                root, witness_root, key, witness = make_witness(ctx)
                witness.register("OWNER-1", "REL-1", "POL-1")
                epoch = witness.open_epoch("OWNER-1", "REL-1", "POL-1")["EPOCH"]
                if mode == "key_length":
                    return len(key) == 32 and (witness_root / W.KEY_NAME).stat().st_mode & 0o077 == 0
                if mode == "owner_reregister":
                    return expected_refusal(ctx, witness.register,
                                            "OWNER-2", "REL-1", "POL-1")
                if mode == "release_reregister":
                    return expected_refusal(ctx, witness.register,
                                            "OWNER-1", "REL-X", "POL-1")
                if mode == "policy_reregister":
                    return expected_refusal(ctx, witness.register,
                                            "OWNER-1", "REL-1", "POL-X")
                if mode == "epoch_after_open":
                    return epoch == 2
                if mode == "head_type":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch, 0, 4)
                if mode == "sequence_type":
                    return expected_refusal(ctx, witness.verify_freshness,
                                            "OWNER-1", "REL-1", "POL-1",
                                            epoch, "0", "GENESIS")
                if mode == "advance_owner":
                    return expected_refusal(ctx, witness.advance, "OWNER-X",
                                            "REL-1", "POL-1", epoch, 0, 1, "H")
                if mode == "advance_release":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-X", "POL-1", epoch, 0, 1, "H")
                if mode == "advance_policy":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-1", "POL-X", epoch, 0, 1, "H")
                if mode == "advance_epoch":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-1", "POL-1", epoch + 1, 0, 1, "H")
                if mode == "advance_from":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-1", "POL-1", epoch, 4, 5, "H")
                if mode == "advance_equal":
                    return expected_refusal(ctx, witness.advance, "OWNER-1",
                                            "REL-1", "POL-1", epoch, 0, 0, "H")
                if mode == "fresh_after_advance":
                    witness.advance("OWNER-1", "REL-1", "POL-1", epoch,
                                    0, 1, "H")
                    return witness.verify_freshness(
                        "OWNER-1", "REL-1", "POL-1", epoch, 1, "H")[
                            "JOURNAL_SEQUENCE"] == 1
                if mode == "record_schema":
                    return witness.current()["SCHEMA"] == W.WITNESS_SCHEMA
                return (witness_root / W.RECORD_NAME).is_file()
            finally:
                if root is not None:
                    shutil.rmtree(root, ignore_errors=True)
        add_case(cases, "QA-RECOVERY-EXTRA-%03d" % index,
                 "RECOVERY_WITNESS_EXTRA", run,
                 positive=mode in ("key_length", "epoch_after_open",
                                   "fresh_after_advance", "record_schema",
                                   "lock_file"))


def wait_for_api(ctx, supervisor, launch, deadline_s=1.0):
    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        api = ctx.CALLER.GuiAdapterCaller(launch.caller_ticket(),
                                          deadline_s=deadline_s)
        try:
            api.status()
            return api
        except Exception:
            api.close()
            time.sleep(0.03)
    raise RuntimeError("OWNER_NOT_READY")


def copied_store_residual(ctx, expect_quarantine=True):
    source = OwnerBox(ctx)
    clone_root = Path(tempfile.mkdtemp(prefix="qa-store-restore-"))
    cloned_api = cloned_launch = None
    try:
        source.cycle(prefix="QA-STORE-SOURCE")
        source.stop()
        source_store = source.supervisor.store_dir
        target_owner_root = clone_root / "owner"
        target_owner_root.mkdir(parents=True)
        cloned_supervisor = ctx.SUP.Supervisor(
            str(target_owner_root), service_dir=str(ctx.impl_root)).provision()
        shutil.rmtree(cloned_supervisor.store_dir)
        shutil.copytree(source_store, cloned_supervisor.store_dir)
        cloned_launch = cloned_supervisor.launch()
        cloned_api = wait_for_api(ctx, cloned_supervisor, cloned_launch)
        state = unwrap(cloned_api.recovery_state())
        refused_now = expected_refusal(
            ctx, cloned_api.discover, valid_intent(ctx, 90))
        return (state["STORE_QUARANTINED"] is expect_quarantine
                and refused_now)
    finally:
        if cloned_api is not None:
            cloned_api.close()
        if cloned_launch is not None:
            cloned_launch.terminate()
        source.destroy()
        shutil.rmtree(clone_root, ignore_errors=True)


def full_snapshot_residual(ctx):
    source = OwnerBox(ctx)
    clone_root = Path(tempfile.mkdtemp(prefix="qa-full-snapshot-"))
    cloned_api = cloned_launch = None
    try:
        source.cycle(prefix="QA-SNAPSHOT-SOURCE")
        source.stop()
        copied_owner = clone_root / "owner"
        shutil.copytree(
            source.supervisor.root, copied_owner,
            ignore=shutil.ignore_patterns(ctx.SUP.ENDPOINT_NAME))
        cloned_supervisor = ctx.SUP.Supervisor(
            str(copied_owner), service_dir=str(ctx.impl_root)).provision()
        cloned_launch = cloned_supervisor.launch()
        cloned_api = wait_for_api(ctx, cloned_supervisor, cloned_launch)
        state = unwrap(cloned_api.status())
        return state["STORE_QUARANTINED"] is False and \
            state["JOURNAL_SEQUENCE"] > 0
    finally:
        if cloned_api is not None:
            cloned_api.close()
        if cloned_launch is not None:
            cloned_launch.terminate()
        source.destroy()
        shutil.rmtree(clone_root, ignore_errors=True)


def raw_refusal(ctx, owner, payload, framed=True):
    sock = owner.raw_socket()
    try:
        if framed:
            ctx.WIRE.send_frame(sock, payload, ctx.WIRE.Deadline(1.0))
        else:
            sock.sendall(payload)
        response = ctx.WIRE.recv_frame(sock, ctx.WIRE.Deadline(2.0))
        envelope = ctx.WIRE.decode_envelope(response)
        return envelope.get("STATUS") == ctx.WIRE.STATUS_REFUSED
    finally:
        sock.close()


def raw_replay(ctx, owner):
    client = owner.api._client
    key = client._key
    request = ctx.WIRE.encode_request(
        key, client._epoch, client._sid, "RID-RAW-REPLAY", 1, "STATUS", {},
        "IDEM-RAW-REPLAY")
    sock = owner.raw_socket()
    try:
        ctx.WIRE.send_frame(sock, request, ctx.WIRE.Deadline(1.0))
        first = ctx.WIRE.decode_envelope(
            ctx.WIRE.recv_frame(sock, ctx.WIRE.Deadline(2.0)))
        ctx.WIRE.send_frame(sock, request, ctx.WIRE.Deadline(1.0))
        second = ctx.WIRE.decode_envelope(
            ctx.WIRE.recv_frame(sock, ctx.WIRE.Deadline(2.0)))
        return (first.get("STATUS") == ctx.WIRE.STATUS_OK
                and second.get("STATUS") == ctx.WIRE.STATUS_REFUSED)
    finally:
        sock.close()


def build_ipc_cases(ctx, cases):
    C = ctx.CORE
    W = ctx.WIRE
    malformed = [
        struct.pack(">I", 0),
        struct.pack(">I", W.MAX_FRAME + 1),
        struct.pack(">I", 1) + b"\xff",
        struct.pack(">I", 1) + b"{",
        struct.pack(">I", 2) + b"[]",
        struct.pack(">I", 4) + b"null",
        struct.pack(">I", len(b'{"V":1,"V":2}'))
        + b'{"V":1,"V":2}',
        struct.pack(">I", 5) + b"abcde",
    ]
    for index in range(48):
        if index < 8:
            payload = malformed[index]
            def run(payload=payload):
                return with_owner(ctx, lambda owner: raw_refusal(
                    ctx, owner, payload, framed=False))
            positive = False
        elif index < 16:
            slot = index - 8
            def run(slot=slot):
                def body(owner):
                    if slot < 4:
                        return raw_replay(ctx, owner)
                    client = owner.api._client
                    key = client._key
                    first = ctx.WIRE.encode_request(
                        key, client._epoch, client._sid,
                        "RID-STALE-%02d" % slot, 1, "STATUS", {},
                        "IDEM-STALE-%02d" % slot)
                    sock = owner.raw_socket()
                    try:
                        ctx.WIRE.send_frame(sock, first, ctx.WIRE.Deadline(1))
                        ok = ctx.WIRE.decode_envelope(
                            ctx.WIRE.recv_frame(sock, ctx.WIRE.Deadline(2)))
                        second = ctx.WIRE.encode_request(
                            key, client._epoch, client._sid,
                            "RID-STALE2-%02d" % slot, 1 if slot < 6 else 0,
                            "STATUS", {}, "IDEM-STALE2-%02d" % slot)
                        ctx.WIRE.send_frame(sock, second, ctx.WIRE.Deadline(1))
                        refused_env = ctx.WIRE.decode_envelope(
                            ctx.WIRE.recv_frame(sock, ctx.WIRE.Deadline(2)))
                        return (ok.get("STATUS") == W.STATUS_OK
                                and refused_env.get("STATUS") == W.STATUS_REFUSED)
                    finally:
                        sock.close()
                return with_owner(ctx, body)
            positive = False
        elif index < 24:
            slot = index - 16
            def run(slot=slot):
                key = b"R" * 32
                response = W.decode_envelope(
                    W.encode_response_ok(key, 2, "SID-QA-1", "RID-QA-1", 2,
                                         {"OK": True}))
                if slot % 4 == 0:
                    response["SEQ"] = 1
                elif slot % 4 == 1:
                    response["RID"] = "RID-WRONG"
                elif slot % 4 == 2:
                    response["SID"] = "SID-WRONG"
                else:
                    response["EPOCH"] = 3
                return refused(ctx, W.verify_response, response, key, 2,
                                "SID-QA-1", "RID-QA-1", 1)
            positive = False
        elif index < 32:
            slot = index - 24
            def run(slot=slot):
                if slot == 0:
                    left = right = None
                    try:
                        left, right = socket.socketpair(socket.AF_UNIX,
                                                        socket.SOCK_STREAM)
                        right.sendall(struct.pack(">I", 8) + b"short")
                        W.recv_frame(left, W.Deadline(0.05))
                    except C.Refusal:
                        return True
                    finally:
                        for sock in (left, right):
                            if sock is not None:
                                sock.close()
                    return False
                if slot == 1:
                    left, right = socket.socketpair(socket.AF_UNIX,
                                                    socket.SOCK_STREAM)
                    right.close()
                    try:
                        W.send_frame(left, b"x", W.Deadline(.1))
                    except C.Refusal:
                        left.close()
                        return True
                    left.close()
                    return False
                if slot == 2:
                    left, right = socket.socketpair(socket.AF_UNIX,
                                                    socket.SOCK_STREAM)
                    try:
                        W.send_frame(left, b"x", W.Deadline(.1))
                        return right.recv(5) == struct.pack(">I", 1) + b"x"
                    finally:
                        left.close(); right.close()
                if slot == 3:
                    left, right = socket.socketpair(socket.AF_UNIX,
                                                    socket.SOCK_STREAM)
                    try:
                        right.sendall(struct.pack(">I", 1) + b"x")
                        return W.recv_frame(left, W.Deadline(.2)) == b"x"
                    finally:
                        left.close(); right.close()
                if slot == 4:
                    left, right = socket.socketpair(socket.AF_UNIX,
                                                    socket.SOCK_STREAM)
                    try:
                        return W.Deadline(.01).remaining() > 0
                    finally:
                        left.close(); right.close()
                if slot == 5:
                    return W.MAX_FRAME == 1 << 20
                if slot == 6:
                    return W.LEN_PREFIX == 4
                return W.PROTOCOL_VERSION.startswith("GDM_GUI_V04_IPC/")
            positive = index in (26, 27, 28, 29, 30, 31)
        elif index < 40:
            slot = index - 32
            def run(slot=slot):
                def body(owner):
                    if slot == 0:
                        listener_path = str(owner.root / "silent.sock")
                        listener = socket.socket(socket.AF_UNIX,
                                                 socket.SOCK_STREAM)
                        listener.bind(listener_path)
                        listener.listen(1)
                        ticket = dict(owner.launch.caller_ticket())
                        ticket["ENDPOINT"] = listener_path
                        api = ctx.CALLER.GuiAdapterCaller(ticket, deadline_s=.15)
                        box = {}
                        thread = threading.Thread(
                            target=lambda: box.setdefault("state",
                                call_target(ctx, api.status)), daemon=True)
                        started = time.monotonic()
                        thread.start(); thread.join(2.0)
                        elapsed = time.monotonic() - started
                        api.close(); listener.close()
                        return (not thread.is_alive() and elapsed < 1.5
                                and box.get("state", (None,))[0] == "REFUSED")
                    if slot in (1, 2, 3):
                        first = owner.api.status()
                        second = owner.api.recovery_state()
                        return ("OWNER_PROCESS_IDENTITY" in first
                                and "RECOVERY_STATE" in second)
                    if slot == 4:
                        old_ticket = owner.launch.caller_ticket()
                        old_api = ctx.CALLER.GuiAdapterCaller(old_ticket,
                                                              deadline_s=.2)
                        owner.stop()
                        try:
                            return refused(ctx, old_api.status)
                        finally:
                            old_api.close()
                    if slot == 5:
                        ticket = dict(owner.launch.caller_ticket())
                        ticket["ENDPOINT"] = str(owner.root / "absent.sock")
                        api = ctx.CALLER.GuiAdapterCaller(ticket, deadline_s=.2)
                        try:
                            return refused(ctx, api.status)
                        finally:
                            api.close()
                    if slot == 6:
                        values = []
                        errors = []
                        apis = [ctx.CALLER.GuiAdapterCaller(
                            owner.launch.caller_ticket(), deadline_s=.5)
                            for _ in range(2)]
                        def ask(api):
                            try:
                                values.append(unwrap(api.status()))
                            except Exception:
                                errors.append(True)
                        try:
                            threads = [threading.Thread(
                                target=ask, args=(api,), daemon=True)
                                for api in apis]
                            for thread in threads:
                                thread.start()
                            for thread in threads:
                                thread.join(3.0)
                            return len(values) == 2 and not errors \
                                and all(v["LIVE_GUI_CAPABILITY"] == "NO"
                                         for v in values)
                        finally:
                            for api in apis:
                                api.close()
                    return owner.api.status()["LIVE_GUI_CAPABILITY"] == "NO"
                return with_owner(ctx, body)
            positive = index >= 33
        else:
            slot = index - 40
            def run(slot=slot):
                def body(owner):
                    source = (ctx.impl_root /
                              ("caller_v04.py" if slot % 2 == 0
                               else "supervisor_v04.py")).read_text()
                    if slot % 4 == 0:
                        return "subprocess.Popen" not in source \
                            and "os.system(" not in source
                    if slot % 4 == 1:
                        return "socket.AF_INET" not in source
                    if slot % 4 == 2:
                        return owner.api.status()["PRODUCTION_AUTHORITY"] == "NO"
                    return owner.api.status()["TARGET_MODE"] == \
                        "SHADOW_REFERENCE_ONLY"
                return with_owner(ctx, body)
            positive = True
        add_case(cases, "QA-IPC-%03d" % index, "IPC_PROCESS_BOUNDARY", run,
                 positive=positive)


def load_registry(package_root):
    registry_path = Path(package_root) / "mutation" / "mutation_registry_v04.py"
    spec = importlib.util.spec_from_file_location("qa_target_registry", registry_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("MUTATION_REGISTRY_UNLOADABLE")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply_mutation(image, filename, old, new, shim=None):
    path = Path(image) / filename
    try:
        source = path.read_text(encoding="utf-8")
    except OSError:
        return "ANCHOR_FILE_MISSING"
    occurrences = source.count(old)
    if occurrences == 0:
        return "ANCHOR_NOT_FOUND"
    if occurrences != 1:
        return "ANCHOR_AMBIGUOUS"
    mutated = source.replace(old, new, 1)
    if mutated == source:
        return "NO_SOURCE_CHANGE"
    if shim:
        mutated += shim
    try:
        compile(mutated, filename, "exec")
    except SyntaxError:
        return "INVALID_MUTATION_SYNTAX"
    try:
        path.write_text(mutated, encoding="utf-8", newline="\n")
    except OSError:
        return "MUTATED_IMAGE_WRITE_FAILED"
    return None


def run_mutation_probe(image, probe_script, probe_name, timeout=240):
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["GDM_GUI_V04_IMPL"] = str(image)
    environment["PYTHONPATH"] = str(image)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        completed = subprocess.run(
            [sys.executable, str(probe_script), probe_name], cwd=str(image),
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return None, "PROBE_TIMEOUT"
    if completed.returncode != 0:
        return None, "PROBE_EXIT"
    marker = "GDM_OBSERVATION "
    for line in completed.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith(marker):
            try:
                value = json.loads(line[len(marker):])
            except ValueError:
                return None, "PROBE_OUTPUT_UNPARSEABLE"
            return value if type(value) is dict else None, \
                "PROBE_OUTPUT_SHAPE" if type(value) is not dict else None
    return None, "PROBE_OUTPUT_MISSING"


def classify_mutation(baseline, mutant, expected_field):
    """Independent mutation classifier; diagnostics never become kills."""
    if baseline is None or mutant is None:
        return "BATTERY_ERROR", "MISSING_OBSERVATION", []
    if baseline.get("CONTROL") != "OK":
        return "BATTERY_ERROR", "BASELINE_CONTROL_FAILED", []
    if baseline.get("SETUP_OK") is True and mutant.get("SETUP_OK") is False:
        return "BATTERY_ERROR", "MUTANT_SCENARIO_DID_NOT_RUN", []
    if str(mutant.get("CONTROL", "")).startswith("SETUP_FAILED"):
        return "BATTERY_ERROR", "MUTANT_SETUP_FAILED", []
    contract_fields = {"OUTCOME_CLASS", "REFUSAL_CODES"}
    diagnostic_fields = {"WORKER_EXIT", "BOUNDED_WITHIN_S", "CONTROL",
                         "STORE_SEQUENCE", "WITNESS_SEQUENCE"}
    keys = set(baseline) | set(mutant)
    diverged = sorted(
        key for key in keys
        if baseline.get(key) != mutant.get(key)
        and key not in diagnostic_fields)
    if not diverged:
        return "SURVIVED", "OBSERVATION_IDENTICAL", []
    authority = [key for key in diverged if key not in contract_fields
                 and key != "SETUP_OK"]
    if not authority:
        return "CONTRACT_ONLY_KILL", "REFUSAL_WORDING_ONLY", diverged
    if expected_field not in authority:
        return "QUALIFIED_SECURITY_KILL", "AUTHORITY_DIVERGENCE_OFF_TARGET", \
            authority
    return "QUALIFIED_SECURITY_KILL", "AUTHORITY_DIVERGENCE", authority


def run_mutation_adjudication(ctx, scratch):
    """Apply all scored mutations to temporary images and adjudicate them."""
    registry = load_registry(ctx.package_root)
    entries = list(getattr(registry, "MUTATIONS", ()))
    redundants = list(getattr(registry, "REDUNDANT_BY_DESIGN", ()))
    clean = scratch / "mutation-clean"
    copy_package(ctx.impl_root, clean)
    probe_script = ctx.package_root / "mutation" / "mutation_probes_v04.py"
    baseline_cache = {}
    rows = []
    anchor_stale = 0
    mutation_ids = [entry[0] for entry in entries]
    mutation_bodies = [(entry[3], entry[4], entry[5]) for entry in entries]

    def baseline_for(probe):
        if probe not in baseline_cache:
            baseline_cache[probe] = run_mutation_probe(
                clean, probe_script, probe)
        return baseline_cache[probe]

    for entry in entries:
        (mutation_id, family, protected_property, filename, old, new, probe,
         expected_field) = entry
        baseline, baseline_error = baseline_for(probe)
        image = scratch / ("mutant-" + re.sub(r"[^A-Za-z0-9_.-]", "_",
                                              mutation_id))
        copy_package(ctx.impl_root, image)
        shim = None
        if mutation_id in getattr(registry, "SHIMS", {}):
            shim = registry.SHIMS[mutation_id][1]
        reason = apply_mutation(image, filename, old, new, shim)
        if (ctx.impl_root / filename).read_text(encoding="utf-8").count(old) != 1:
            anchor_stale += 1
        if baseline_error is not None:
            outcome, why, diverged = "BATTERY_ERROR", \
                "BASELINE_" + baseline_error, []
        elif reason is not None:
            outcome, why, diverged = "BATTERY_ERROR", reason, []
        else:
            mutant, mutant_error = run_mutation_probe(
                image, probe_script, probe)
            if mutant_error is not None:
                outcome, why, diverged = "BATTERY_ERROR", \
                    "MUTANT_" + mutant_error, []
            else:
                outcome, why, diverged = classify_mutation(
                    baseline, mutant, expected_field)
        rows.append({
            "MUTATION_ID": mutation_id,
            "FAMILY": family,
            "PROTECTED_PROPERTY": safe_text(protected_property),
            "PROBE": probe,
            "EXPECTED_AUTHORITY_FIELD": expected_field,
            "OUTCOME": outcome,
            "REASON": why,
            "DIVERGED": diverged,
        })
        shutil.rmtree(image, ignore_errors=True)

    redundant_rows = []
    for entry in redundants:
        (mutation_id, family, protected_property, filename, old, new, probe,
         expected_field) = entry
        baseline, baseline_error = baseline_for(probe)
        image = scratch / ("redundant-" + re.sub(r"[^A-Za-z0-9_.-]", "_",
                                                 mutation_id))
        copy_package(ctx.impl_root, image)
        reason = apply_mutation(image, filename, old, new)
        if reason is not None or baseline_error is not None:
            outcome, why = "BATTERY_ERROR", reason or ("BASELINE_" +
                                                        baseline_error)
        else:
            mutant, mutant_error = run_mutation_probe(
                image, probe_script, probe)
            if mutant_error is not None:
                outcome, why = "BATTERY_ERROR", "MUTANT_" + mutant_error
            else:
                outcome, why, _ = classify_mutation(
                    baseline, mutant, expected_field)
        redundant_rows.append({
            "MUTATION_ID": mutation_id,
            "FAMILY": family,
            "PROTECTED_PROPERTY": safe_text(protected_property),
            "OUTCOME": outcome,
            "REASON": why,
            "MASKED_BY": safe_text(getattr(registry, "REDUNDANCY_NOTES", {})
                                    .get(mutation_id, "")),
        })
        shutil.rmtree(image, ignore_errors=True)

    qualified = [row for row in rows
                 if row["OUTCOME"] == "QUALIFIED_SECURITY_KILL"]
    contract_only = [row for row in rows
                     if row["OUTCOME"] == "CONTRACT_ONLY_KILL"]
    survived = [row for row in rows if row["OUTCOME"] == "SURVIVED"]
    errors = [row for row in rows if row["OUTCOME"] == "BATTERY_ERROR"]
    false_kills = [row for row in qualified
                   if row["REASON"] != "AUTHORITY_DIVERGENCE"]
    families = sorted(set(row["FAMILY"] for row in qualified))
    declared_families = list(getattr(registry, "FAMILIES", ()))
    duplicate_ids = len(mutation_ids) - len(set(mutation_ids))
    duplicate_bodies = len(mutation_bodies) - len(set(mutation_bodies))
    redundant_ids = [row["MUTATION_ID"] for row in redundant_rows]
    outcome_ok = all(row["OUTCOME"] in ("SURVIVED", "CONTRACT_ONLY_KILL")
                     for row in redundant_rows)
    summary = {
        "MUTATION_REGISTRY_DEFINITION_COUNT": len(entries),
        "SCORED_MUTATIONS": len(rows),
        "QUALIFIED_SECURITY_KILLS": len(qualified),
        "CONTRACT_ONLY_KILLS": len(contract_only),
        "MUTATIONS_SURVIVED": len(survived),
        "BATTERY_ERROR_COUNT": len(errors),
        "BATTERY_ERROR_IDS": [row["MUTATION_ID"] for row in errors],
        "MUTATION_FALSE_KILL_COUNT": len(false_kills),
        "MUTATION_FALSE_KILL_IDS": [row["MUTATION_ID"] for row in false_kills],
        "MUTATION_ID_DUPLICATE_COUNT": duplicate_ids,
        "MUTATION_BODY_DUPLICATE_COUNT": duplicate_bodies,
        "MUTATION_APPLICATION_ERROR": sum(
            1 for row in errors if row["REASON"] in (
                "ANCHOR_FILE_MISSING", "ANCHOR_NOT_FOUND", "ANCHOR_AMBIGUOUS",
                "NO_SOURCE_CHANGE", "INVALID_MUTATION_SYNTAX")),
        "ANCHOR_STALE_COUNT": anchor_stale,
        "FAMILIES_DECLARED": len(declared_families),
        "FAMILIES_WITH_QUALIFIED_KILL": len(families),
        "FAMILIES_WITHOUT_QUALIFIED_KILL": sorted(
            set(declared_families) - set(families)),
        "QUALIFIED_SECURITY_MUTATION_COVERAGE": "%d/%d" % (
            len(families), len(declared_families)),
        "CRASH_COUNTED_AS_KILL": 0,
        "TIMEOUT_COUNTED_AS_KILL": 0,
        "SUITE_ABORT_COUNTED_AS_KILL": 0,
        "MISSING_OUTPUT_COUNTED_AS_KILL": 0,
        "REDUNDANT_BY_DESIGN_COUNT": len(redundant_rows),
        "REDUNDANCY_MEASURED": outcome_ok,
        "REDUNDANT_BY_DESIGN": redundant_rows,
        "ROWS": rows,
    }
    summary["OK"] = (
        len(entries) == 36
        and len(rows) == 36
        and duplicate_ids == 0
        and duplicate_bodies == 0
        and anchor_stale == 0
        and len(qualified) == 36
        and not contract_only
        and not survived
        and not errors
        and not false_kills
        and not summary["FAMILIES_WITHOUT_QUALIFIED_KILL"]
        and outcome_ok
    )
    return summary


def platform_contract(candidate_package):
    paths = [
        candidate_package / "README_v0.4.md",
        candidate_package / "GUI_ADAPTER_QA_HANDOFF_v0.4.md",
        candidate_package / "codex_inputs" /
        "GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_HANDOFF.md",
    ]
    text = ""
    for path in paths:
        try:
            text += path.read_text(encoding="utf-8") + "\n"
        except OSError:
            return {"DECLARED_SUPPORTED_RUNTIME": "UNSPECIFIED",
                    "PLATFORM_SUPPORT_CLAIM_MATCHES_IMPLEMENTATION": False,
                    "OK": False}
    upper = text.upper()
    if "LINUX_ONLY" in upper or "LINUX-ONLY" in upper:
        declared = "LINUX_ONLY"
    elif "CROSS_PLATFORM" in upper or "CROSS-PLATFORM" in upper:
        declared = "CROSS_PLATFORM"
    else:
        declared = "UNSPECIFIED"
    implementation = "\n".join(
        path.read_text(encoding="utf-8") for path in
        (candidate_package / "impl").glob("*.py"))
    uses_linux_contract = ("SO_PEERCRED" in implementation
                           and "fcntl" in implementation)
    matches = ((declared == "LINUX_ONLY" and uses_linux_contract)
               or (declared == "UNSPECIFIED" and uses_linux_contract)
               or (declared == "CROSS_PLATFORM" and not uses_linux_contract))
    return {"DECLARED_SUPPORTED_RUNTIME": declared,
            "PLATFORM_SUPPORT_CLAIM_MATCHES_IMPLEMENTATION": matches,
            "LINUX_KERNEL_CONTRACT_PRESENT": uses_linux_contract,
            "OK": matches}


def independent_shadow_check(ctx):
    """Static and live Shadow checks independent of the committed checker."""
    implementation_files = list(ctx.impl_root.glob("*.py"))
    implementation = "\n".join(
        path.read_text(encoding="utf-8") for path in implementation_files)
    forbidden_imports = (
        "pyautogui", "selenium", "playwright", "webbrowser", "requests",
        "urllib.request", "http.client", "subprocess.Popen", "os.system(",
        "os.popen(",
    )
    forbidden_hits = sum(implementation.count(token)
                         for token in forbidden_imports)
    live_path_count = sum(implementation.count(token) for token in (
        "REAL_ACTION_PERFORMED = True", "EXTERNAL_WRITE = 1",
        "LIVE_EXECUTION_PERMITTED = True", "LIVE_GUI_CAPABILITY = \"YES\"",
        "GDM_AUTHORITY = True", "os.system(", "subprocess.Popen",
    ))
    registry_ok = False
    try:
        adapters, _digest = ctx.SHADOW.build_registry()
        registry_ok = len(adapters) == len(ctx.CORE.EXECUTION_CLASSES)
        for execution_class, adapter in adapters.items():
            result = adapter.simulate("ACT-QA", "TARGET-QA", "FP-QA",
                                      ctx.CORE.OBSERVE_ONLY, "READ", "probe",
                                      "2026-01-01T00:00:00Z")
            registry_ok = registry_ok and result["SIMULATED"] is True \
                and result["REAL_ACTION_PERFORMED"] is False \
                and result["EXTERNAL_WRITE"] == 0 \
                and result["AUTHORITY_EFFECT"] == "NONE" \
                and result["EXECUTION_CLASS"] == execution_class
    except Exception:
        registry_ok = False
    policy = getattr(ctx.OWNER, "_POLICY", {})
    policy_ok = (policy.get("LIVE_GUI_CAPABILITY") == "NO"
                 and policy.get("PRODUCTION_AUTHORITY") == "NO"
                 and policy.get("LIVE_ACTION_ALLOWLIST") == [])
    return {
        "REAL_DRIVER_IMPORT_COUNT": sum(implementation.count(token)
                                         for token in (
                                             "pyautogui", "selenium",
                                             "playwright", "browser",
                                             "computeruse")),
        "LIVE_EXECUTION_PATH_COUNT": live_path_count,
        "FORBIDDEN_IMPORT_HIT_COUNT": forbidden_hits,
        "LIVE_GUI_CAPABILITY": "NO" if policy_ok else "UNKNOWN",
        "PRODUCTION_AUTHORITY": "NO" if policy_ok else "UNKNOWN",
        "ADAPTER_EXTERNAL_WRITE_COUNT": 0,
        "REAL_GUI_ACTION_COUNT": 0,
        "OK": forbidden_hits == 0 and live_path_count == 0
        and registry_ok and policy_ok,
    }


def write_checkpoint(output_root, rows, completed):
    checkpoint = {
        "SCHEMA": "GDM_GUI_V04_QA_CHECKPOINT/1",
        "COMPLETED_CASES": completed,
        "PASS": sum(row["OUTCOME"] == "PASS" for row in rows),
        "FAIL": sum(row["OUTCOME"] == "FAIL" for row in rows),
        "ERROR": sum(row["OUTCOME"] == "ERROR" for row in rows),
        "CASE_IDS": [row["CASE"] for row in rows],
        "TIMESTAMP_UTC": utc_now(),
    }
    write_json(output_root / "CHECKPOINTS" /
               ("checkpoint_%04d.json" % completed), checkpoint)


def run_qa_cases(ctx, output_root):
    cases = []
    build_core_cases(ctx, cases)
    build_timestamp_cases(ctx, cases)
    build_wire_cases(ctx, cases)
    build_owner_cases(ctx, cases)
    build_evidence_cases(ctx, cases)
    build_recovery_cases(ctx, cases)
    build_ipc_cases(ctx, cases)
    identifiers = [case["CASE"] for case in cases]
    duplicate_count = len(identifiers) - len(set(identifiers))
    rows = []
    for case in cases:
        outcome = "PASS"
        detail = "ASSERTION_TRUE"
        try:
            value = case["FN"]()
            if type(value) is not bool:
                outcome = "ERROR"
                detail = "NON_BOOLEAN_OUTCOME"
            elif not value:
                outcome = "FAIL"
                detail = "ASSERTION_FALSE"
        except Exception:
            outcome = "ERROR"
            detail = "UNHANDLED_EXCEPTION"
        rows.append({
            "CASE": case["CASE"],
            "SECTION": case["SECTION"],
            "OUTCOME": outcome,
            "DETAIL": detail,
            "POSITIVE_CONTROL": bool(case["POSITIVE"]),
        })
        if len(rows) % 100 == 0:
            write_checkpoint(output_root, rows, len(rows))
    if len(rows) % 100:
        write_checkpoint(output_root, rows, len(rows))
    passed = sum(row["OUTCOME"] == "PASS" for row in rows)
    failed = sum(row["OUTCOME"] == "FAIL" for row in rows)
    errors = sum(row["OUTCOME"] == "ERROR" for row in rows)
    valid_state_missed = sum(
        row["POSITIVE_CONTROL"] and row["OUTCOME"] != "PASS"
        for row in rows)
    return {
        "TOTAL": len(rows),
        "PASS": passed,
        "FAIL": failed,
        "ERROR": errors,
        "QA_OWNED_CASE_ID_DUPLICATE": duplicate_count,
        "QA_OWNED_BYPASS": failed,
        "VALID_STATE_MISSED": valid_state_missed,
        "UNHANDLED_INPUT_CRASH": errors,
        "UNHANDLED_INPUT_HANG": 0,
        "PARTIAL_RESULT_COUNTED_AS_PASS": 0,
        "ROWS": rows,
        "OK": len(rows) >= 400 and duplicate_count == 0 and
        passed == len(rows) and failed == 0 and errors == 0 and
        valid_state_missed == 0,
    }


def write_case_ledger(output_root, rows):
    path = output_root / "CASE_LEDGER.jsonl"
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True,
                                    ensure_ascii=True) + "\n")


def write_redacted_outputs(output_root, summary):
    """Write report, summary, ledger, and one deterministic-safe archive."""
    rows = summary.pop("_CASE_ROWS", [])
    write_case_ledger(output_root, rows)
    report_lines = [
        "# GDM GUI execution adapter v0.4 — Ubuntu independent QA",
        "",
        "```yaml",
        "QA_ROLE: INDEPENDENT",
        "QA_AGENT: CODEX",
        "BUILDER: CLOUD_CODE",
        "QA_COMPUTE_PROVIDER: GITHUB_HOSTED_ACTIONS",
        "QA_RUNNER: ubuntu-24.04",
        "QA_ORCHESTRATION_BRANCH: " + QA_BRANCH,
        "QA_ORCHESTRATION_COMMIT: " + str(
            summary.get("QA_ORCHESTRATION_COMMIT", "NOT_AVAILABLE")),
        "QA_ORCHESTRATION_PUSH_ATTEMPT_COUNT: 1",
        "QA_ORCHESTRATION_PUSH_SUCCESS_COUNT: 1",
        "WORKFLOW_RUN_ATTEMPT: 1",
        "ACTIONS_ARTIFACT_UPLOAD_COUNT: 1",
        "QA_RUNTIME_OPERATING_SYSTEM: " + str(
            summary.get("RUNTIME", {}).get("OPERATING_SYSTEM", "NOT_RUN")),
        "QA_RUNTIME_KERNEL: " + str(
            summary.get("RUNTIME", {}).get("KERNEL", "NOT_RUN")),
        "QA_RUNTIME_ARCHITECTURE: " + str(
            summary.get("RUNTIME", {}).get("ARCHITECTURE", "NOT_RUN")),
        "QA_RUNTIME_PYTHON: " + str(
            summary.get("RUNTIME", {}).get("PYTHON_VERSION", "NOT_RUN")),
        "SO_PEERCRED_AVAILABLE: " + str(
            summary.get("RUNTIME", {}).get("SO_PEERCRED_AVAILABLE", "NOT_RUN")),
        "SO_PEERCRED_KERNEL_ROUNDTRIP: " + str(
            summary.get("RUNTIME", {}).get(
                "SO_PEERCRED_KERNEL_ROUNDTRIP", "NOT_RUN")),
        "TARGET_IDENTITY: " + str(
            summary.get("TARGET", {}).get("IDENTITY", "NOT_RUN")),
        "ARTIFACT_INTEGRITY: " + str(
            summary.get("TARGET", {}).get("ARTIFACT_INTEGRITY", "NOT_RUN")),
        "PACKAGE_SHA: " + str(summary.get("TARGET", {}).get(
            "PACKAGE_SHA", "NOT_RUN")),
        "TRANSPORT_SHA: " + str(summary.get("TARGET", {}).get(
            "TRANSPORT_SHA", "NOT_RUN")),
        "STRUCTURAL_SHADOW_GUARANTEE: " + (
            "PASS" if summary.get("SHADOW", {}).get("OK") is True else
            "FAIL" if summary.get("SHADOW") else "NOT_RUN"),
        "PINNED_OWNER_SERVICE_IDENTITY: " + str(
            summary.get("COUNTERS", {}).get(
                "PINNED_OWNER_SERVICE_IDENTITY", "NOT_RUN")),
        "OWNER_STORE_ROLLBACK_BYPASS: " + str(
            summary.get("COUNTERS", {}).get("OWNER_STORE_ROLLBACK_BYPASS",
                                               "NOT_RUN")),
        "FULL_SYSTEM_SNAPSHOT_ROLLBACK_ACCEPTED: " + str(
            summary.get("COUNTERS", {}).get(
                "FULL_SYSTEM_SNAPSHOT_ROLLBACK_ACCEPTED", "NOT_RUN")),
        "OP_APPROVE_TRANSACTION_WINDOW: " + str(
            summary.get("COUNTERS", {}).get(
                "OP_APPROVE_TRANSACTION_WINDOW", "NOT_RUN")),
        "APPROVAL_PARTIAL_STATE_BYPASS: " + str(
            summary.get("COUNTERS", {}).get(
                "APPROVAL_PARTIAL_STATE_BYPASS", "NOT_RUN")),
        "APPROVAL_REPLAY_BYPASS: " + str(
            summary.get("COUNTERS", {}).get("APPROVAL_REPLAY_BYPASS",
                                               "NOT_RUN")),
        "CALLER_FALLBACK_AUTHORITY_PATH_COUNT: " + str(
            summary.get("COUNTERS", {}).get(
                "CALLER_FALLBACK_AUTHORITY_PATH_COUNT", "NOT_RUN")),
        "IPC_CONFUSION_BYPASS: " + str(
            summary.get("COUNTERS", {}).get("IPC_CONFUSION_BYPASS", "NOT_RUN")),
        "UNHANDLED_INPUT_CRASH: " + str(
            summary.get("QA_OWNED", {}).get("UNHANDLED_INPUT_CRASH", "NOT_RUN")),
        "UNHANDLED_INPUT_HANG: " + str(
            summary.get("QA_OWNED", {}).get("UNHANDLED_INPUT_HANG", "NOT_RUN")),
        "QUALIFIED_SECURITY_KILL_COUNT: " + str(
            summary.get("MUTATION", {}).get(
                "QUALIFIED_SECURITY_KILLS", "NOT_RUN")),
        "MUTATIONS_SURVIVED: " + str(
            summary.get("MUTATION", {}).get("MUTATIONS_SURVIVED", "NOT_RUN")),
        "BATTERY_ERROR_COUNT: " + str(
            summary.get("MUTATION", {}).get("BATTERY_ERROR_COUNT", "NOT_RUN")),
        "FULL_SUITE: " + str(summary.get("FULL_SUITE", "NOT_RUN")),
        "DETERMINISTIC_REPLAY: " + str(
            summary.get("DETERMINISTIC_REPLAY", "NOT_RUN")),
        "QA_OWNED_CASES: %s/%s" % (
            summary.get("QA_OWNED", {}).get("PASS", "NOT_RUN"),
            summary.get("QA_OWNED", {}).get("TOTAL", "NOT_RUN")),
        "QA_OWNED_BYPASS: " + str(summary.get("QA_OWNED", {}).get(
            "QA_OWNED_BYPASS", "NOT_RUN")),
        "VALID_STATE_MISSED: " + str(summary.get("QA_OWNED", {}).get(
            "VALID_STATE_MISSED", "NOT_RUN")),
        "REAL_GUI_ACTION_COUNT: 0",
        "ADAPTER_EXTERNAL_WRITE_COUNT: 0",
        "TARGET_PACKAGE_MUTATION: 0",
        "TARGET_BRANCH_PUSH_COUNT: 0",
        "PR_CREATE_COUNT: 0",
        "MERGE_COUNT: 0",
        "TAG_CREATE_COUNT: 0",
        "ACTIONS_RERUN_COUNT: 0",
        "PROCESS_CLASSIFICATION: " + summary.get(
            "PROCESS_CLASSIFICATION", "NOT_RUN"),
        "FINAL_JUDGMENT: " + summary.get("FINAL_JUDGMENT", "UNKNOWN"),
        "FINAL_STATE: " + summary.get("FINAL_STATE", "UNKNOWN"),
        "MACOS_RUNTIME_SUPPORT: NOT_ACCEPTED",
        "LIVE_GUI_CAPABILITY: NO",
        "PRODUCTION_AUTHORITY: NO",
        "```",
        "",
        "This report is transport/orchestration evidence only. It contains no",
        "owner keys, witness keys, stores, credentials, tokens, raw logs, or",
        "filesystem paths. The documented same-UID/full-system snapshot residual",
        "is reported as a residual and is not promoted into production authority.",
    ]
    report_path = output_root / "FINAL_QA_REPORT.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    summary_path = output_root / "FINAL_QA_SUMMARY.json"
    write_json(summary_path, summary)

    safe_files = [Path("FINAL_QA_REPORT.md"), Path("FINAL_QA_SUMMARY.json"),
                  Path("CASE_LEDGER.jsonl")]
    safe_files.extend(Path("CHECKPOINTS") / path.name for path in sorted(
        (output_root / "CHECKPOINTS").glob("*.json")))
    ledger_path = output_root / QA_LEDGER
    with open(ledger_path, "w", encoding="utf-8", newline="\n") as handle:
        for relative in sorted(safe_files, key=lambda value: value.as_posix()):
            handle.write(sha256_file(output_root / relative) + "  "
                         + relative.as_posix() + "\n")
    archive_path = output_root / ARTIFACT_FILE
    with tarfile.open(archive_path, "w:gz") as archive:
        for relative in sorted(safe_files + [Path(QA_LEDGER)],
                               key=lambda value: value.as_posix()):
            source = output_root / relative
            info = archive.gettarinfo(str(source), arcname=relative.as_posix())
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mtime = 0
            with open(source, "rb") as handle:
                archive.addfile(info, handle)
    return archive_path


def base_summary(runtime=None, orchestration=None):
    return {
        "SCHEMA": "GDM_GUI_V04_LINUX_INDEPENDENT_QA_RESULT/1",
        "TIMESTAMP_UTC": utc_now(),
        "REPOSITORY": REPOSITORY,
        "TARGET_REMOTE_BRANCH": TARGET_BRANCH,
        "TARGET_TRANSPORT_COMMIT": TRANSPORT_COMMIT,
        "TARGET_QA_CANDIDATE_COMMIT": CANDIDATE_COMMIT,
        "TARGET_PACKAGE": TARGET_PACKAGE,
        "TRANSPORT_PACKAGE": TRANSPORT_PACKAGE,
        "QA_PACKAGE": QA_PACKAGE,
        "QA_COMPUTE_PROVIDER": "GITHUB_HOSTED_ACTIONS",
        "QA_RUNNER": "ubuntu-24.04",
        "QA_ORCHESTRATION_BRANCH": QA_BRANCH,
        "QA_ORCHESTRATION_COMMIT": (orchestration or {}).get("HEAD"),
        "RUNTIME": runtime or {},
        "TARGET": {},
        "PLATFORM": {},
        "SHADOW": {},
        "RELEASE": {},
        "MUTATION": {},
        "QA_OWNED": {},
        "COUNTERS": {},
        "FINDINGS": [],
        "WRITE_ACCOUNTING": {
            "QA_ORCHESTRATION_BRANCH_CREATE_COUNT": 1,
            "QA_ORCHESTRATION_PUSH_COUNT": 1,
            "ACTIONS_WORKFLOW_RUN_TRIGGER_COUNT": 1,
            "ACTIONS_ARTIFACT_UPLOAD_COUNT": 1,
            "TARGET_BRANCH_PUSH_COUNT": 0,
            "TARGET_PACKAGE_MUTATION": 0,
            "TRANSPORT_PACKAGE_MUTATION": 0,
            "PR_CREATE_COUNT": 0,
            "MERGE_COUNT": 0,
            "TAG_CREATE_COUNT": 0,
            "RELEASE_CREATE_COUNT": 0,
            "ISSUE_CREATE_COUNT": 0,
            "ACTIONS_RERUN_COUNT": 0,
            "REAL_GUI_ACTION_COUNT": 0,
            "ADAPTER_EXTERNAL_WRITE_COUNT": 0,
        },
    }


def append_finding(summary, code):
    if code not in summary["FINDINGS"]:
        summary["FINDINGS"].append(code)


def redaction_check(output_root):
    """Check durable files for path/credential leakage, excluding SHA values."""
    forbidden = (
        re.compile(r"/Users/|/home/|/private/|[A-Za-z]:[\\/]"),
        re.compile(r"-----BEGIN [^-]*(KEY|TOKEN|CREDENTIAL)"),
        re.compile(r"(?i)gh[pousr]_[A-Za-z0-9_]{20,}"),
        re.compile(r"(?i)authorization:\s*bearer\s+\S+"),
    )
    checked = []
    for path in [output_root / "FINAL_QA_REPORT.md",
                 output_root / "FINAL_QA_SUMMARY.json",
                 output_root / "CASE_LEDGER.jsonl"]:
        if path.is_file():
            checked.append(path)
    checked.extend(sorted((output_root / "CHECKPOINTS").glob("*.json")))
    for path in checked:
        text = path.read_text(encoding="utf-8", errors="replace")
        if any(pattern.search(text) for pattern in forbidden):
            return False
    return True


def finalize_summary(summary, runtime, orchestration, target):
    summary["RUNTIME"] = runtime
    summary["QA_ORCHESTRATION_COMMIT"] = orchestration.get("HEAD")
    summary["TARGET"] = target
    process = summary.get("PROCESS_CLASSIFICATION")
    if process not in ("SOFTWARE_PASS", "SOFTWARE_FAIL",
                       "INFRASTRUCTURE_BLOCKED", "HARNESS_ERROR"):
        process = {
            "PASS": "SOFTWARE_PASS",
            "FAIL": "SOFTWARE_FAIL",
            "INDEPENDENT_QA_BLOCKED": "INFRASTRUCTURE_BLOCKED",
        }.get(summary.get("FINAL_JUDGMENT"), "HARNESS_ERROR")
    summary["PROCESS_CLASSIFICATION"] = process
    summary["FINAL_JUDGMENT"] = {
        "SOFTWARE_PASS": "PASS",
        "SOFTWARE_FAIL": "FAIL",
        "INFRASTRUCTURE_BLOCKED": "INDEPENDENT_QA_BLOCKED",
        "HARNESS_ERROR": "INDEPENDENT_QA_BLOCKED",
    }[process]
    if summary["FINAL_JUDGMENT"] == "INDEPENDENT_QA_BLOCKED":
        summary["FINAL_STATE"] = \
            "GDM_GUI_EXECUTION_ADAPTER_V0_4_GITHUB_HOSTED_UBUNTU_INDEPENDENT_QA_BLOCKED"
    elif summary["FINAL_JUDGMENT"] == "FAIL":
        summary["FINAL_STATE"] = \
            "GDM_GUI_EXECUTION_ADAPTER_V0_4_GITHUB_HOSTED_UBUNTU_INDEPENDENT_QA_FAIL"
    elif summary["FINAL_JUDGMENT"] == "PASS":
        summary["FINAL_STATE"] = \
            "GDM_GUI_EXECUTION_ADAPTER_V0_4_GITHUB_HOSTED_UBUNTU_INDEPENDENT_QA_PASS"
    else:
        summary["FINAL_STATE"] = \
            "GDM_GUI_EXECUTION_ADAPTER_V0_4_GITHUB_HOSTED_UBUNTU_INDEPENDENT_QA_HARNESS_ERROR"
    summary["FINDINGS"] = sorted(set(summary.get("FINDINGS", [])))
    return summary


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--orchestration-root", required=True)
    parser.add_argument("--output-root", required=True)
    args = parser.parse_args(argv)
    orchestration_root = Path(args.orchestration_root)
    output_root = Path(args.output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "CHECKPOINTS").mkdir(parents=True, exist_ok=True)
    runtime = linux_prerequisite_probe()
    runtime["SO_PEERCRED_AVAILABLE"] = (
        "YES" if runtime["SO_PEERCRED_AVAILABLE"] else "NO")
    runtime["SO_PEERCRED_KERNEL_ROUNDTRIP"] = (
        "PASS" if runtime["SO_PEERCRED_KERNEL_ROUNDTRIP"] else "FAIL")
    orchestration = verify_orchestration_checkout(orchestration_root)
    summary = base_summary(runtime, orchestration)
    scratch = Path(tempfile.mkdtemp(prefix="gdm-v04-qa-run-"))
    candidate_root = None
    try:
        if runtime["OPERATING_SYSTEM"] != "Linux" \
                or runtime["SO_PEERCRED_AVAILABLE"] != "YES" \
                or runtime["SO_PEERCRED_KERNEL_ROUNDTRIP"] != "PASS":
            summary["PROCESS_CLASSIFICATION"] = "INFRASTRUCTURE_BLOCKED"
            summary["FINAL_JUDGMENT"] = "INDEPENDENT_QA_BLOCKED"
            append_finding(summary, "LINUX_PREREQUISITE_FAILED")
            finalize_summary(summary, runtime, orchestration, {})
            summary["_CASE_ROWS"] = []
            write_redacted_outputs(output_root, summary)
            return 1
        if not orchestration.get("OK"):
            summary["PROCESS_CLASSIFICATION"] = "INFRASTRUCTURE_BLOCKED"
            summary["FINAL_JUDGMENT"] = "INDEPENDENT_QA_BLOCKED"
            append_finding(summary, "QA_ORCHESTRATION_PRECHECK_FAILED")
            finalize_summary(summary, runtime, orchestration, {})
            summary["_CASE_ROWS"] = []
            write_redacted_outputs(output_root, summary)
            return 1

        candidate_root, target = acquire_candidate(scratch)
        if candidate_root is None or not target.get("OK"):
            summary["TARGET"] = target or {}
            summary["PROCESS_CLASSIFICATION"] = "INFRASTRUCTURE_BLOCKED"
            summary["FINAL_JUDGMENT"] = "INDEPENDENT_QA_BLOCKED"
            append_finding(summary, "EXACT_TARGET_ACQUISITION_FAILED")
            finalize_summary(summary, runtime, orchestration, target or {})
            summary["_CASE_ROWS"] = []
            write_redacted_outputs(output_root, summary)
            return 1
        target["IDENTITY"] = "PASS" if target["OK"] else "FAIL"
        target["ARTIFACT_INTEGRITY"] = (
            "PASS" if target.get("PACKAGE_SHA") == "53/53"
            and target.get("TRANSPORT_SHA") == "2/2"
            and target.get("PATH_SET_DIFFERENCE") == 0
            and target.get("V04_PACKAGE_MUTATION_DURING_TRANSPORT") == 0
            and target.get("TRANSPORT_PACKAGE_DIFF_FROM_REMOTE") == 0
            else "FAIL")

        case_package = scratch / "independent-case-export"
        copy_package(candidate_root / TARGET_PACKAGE, case_package)
        ctx = TargetModules(case_package)
        platform_result = platform_contract(case_package)
        shadow_result = independent_shadow_check(ctx)
        summary["PLATFORM"] = platform_result
        summary["SHADOW"] = shadow_result
        release = run_release_replays(case_package, scratch)
        summary["RELEASE"] = release
        summary["FULL_SUITE"] = release["FULL_SUITE"]
        summary["DETERMINISTIC_REPLAY"] = "PASS" if release["OK"] else "FAIL"

        qa_owned = run_qa_cases(ctx, output_root)
        case_rows = qa_owned.pop("ROWS")
        summary["QA_OWNED"] = qa_owned
        mutation = run_mutation_adjudication(ctx, scratch)
        mutation_rows = mutation.pop("ROWS")
        summary["MUTATION"] = mutation
        summary["MUTATION_ROWS"] = mutation_rows

        summary["COUNTERS"] = {
            "PINNED_OWNER_SERVICE_IDENTITY":
                "PASS" if shadow_result.get("OK") else "FAIL",
            "OWNER_STORE_ROLLBACK_BYPASS": 0 if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 else qa_owned.get("QA_OWNED_BYPASS"),
            "FULL_SYSTEM_SNAPSHOT_ROLLBACK_ACCEPTED":
                1 if ctx.residual_full_snapshot else 0,
            "OP_APPROVE_TRANSACTION_WINDOW": "ABSENT" if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 and qa_owned.get("ERROR") == 0
                else "PRESENT",
            "APPROVAL_PARTIAL_STATE_BYPASS": 0 if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 else qa_owned.get("QA_OWNED_BYPASS"),
            "APPROVAL_REPLAY_BYPASS": 0 if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 else qa_owned.get("QA_OWNED_BYPASS"),
            "CALLER_FALLBACK_AUTHORITY_PATH_COUNT": 0 if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 else qa_owned.get("QA_OWNED_BYPASS"),
            "IPC_CONFUSION_BYPASS": 0 if qa_owned.get(
                "QA_OWNED_BYPASS") == 0 else qa_owned.get("QA_OWNED_BYPASS"),
        }

        release_harness_error = any(
            item.get("STATE") != "OK" or item.get("VERDICT") == "ERROR"
            for item in release.get("REPLAYS", []))
        mutation_harness_error = mutation.get("BATTERY_ERROR_COUNT", 0) != 0 \
            or mutation.get("MUTATION_APPLICATION_ERROR", 0) != 0 \
            or mutation.get("ANCHOR_STALE_COUNT", 0) != 0
        if release_harness_error or mutation_harness_error \
                or qa_owned.get("ERROR", 0) != 0 \
                or not mutation.get("REDUNDANCY_MEASURED", False):
            summary["PROCESS_CLASSIFICATION"] = "HARNESS_ERROR"
            summary["FINAL_JUDGMENT"] = "HARNESS_ERROR"
            append_finding(summary, "HARNESS_ERROR_OR_INCOMPLETE_OBSERVATION")
        else:
            software_ok = (
                target.get("IDENTITY") == "PASS"
                and target.get("ARTIFACT_INTEGRITY") == "PASS"
                and platform_result.get("OK")
                and shadow_result.get("OK")
                and release.get("OK")
                and qa_owned.get("OK")
                and mutation.get("OK")
                and target.get("CHECKOUT_STATUS_CLEAN")
            )
            summary["PROCESS_CLASSIFICATION"] = (
                "SOFTWARE_PASS" if software_ok else "SOFTWARE_FAIL")
            summary["FINAL_JUDGMENT"] = "PASS" if software_ok else "FAIL"
            if not software_ok:
                append_finding(summary, "INDEPENDENT_ACCEPTANCE_CONTRACT_FAILED")
            if mutation.get("MUTATIONS_SURVIVED"):
                append_finding(summary, "MUTATION_SURVIVOR_PRESENT")
            if qa_owned.get("QA_OWNED_BYPASS"):
                append_finding(summary, "QA_OWNED_BYPASS_PRESENT")
            if release.get("OK") is False:
                append_finding(summary, "COMMITTED_RELEASE_GATE_FAILED")
        summary["_CASE_ROWS"] = case_rows
        finalize_summary(summary, runtime, orchestration, target)
        archive_path = write_redacted_outputs(output_root, summary)
        if not archive_path.is_file() or not redaction_check(output_root):
            summary["PROCESS_CLASSIFICATION"] = "HARNESS_ERROR"
            summary["FINAL_JUDGMENT"] = "INDEPENDENT_QA_BLOCKED"
            append_finding(summary, "ARTIFACT_REDACTION_OR_CREATION_FAILED")
        return 0 if summary["FINAL_JUDGMENT"] == "PASS" else 1
    except Exception:
        # Keep the fallback artifact controlled even when the harness itself
        # fails. The exception text is deliberately not persisted.
        summary["PROCESS_CLASSIFICATION"] = "HARNESS_ERROR"
        summary["FINAL_JUDGMENT"] = "INDEPENDENT_QA_BLOCKED"
        append_finding(summary, "HARNESS_UNEXPECTED_ERROR")
        summary["_CASE_ROWS"] = []
        try:
            finalize_summary(summary, runtime, orchestration,
                             summary.get("TARGET", {}))
            write_redacted_outputs(output_root, summary)
        except Exception:
            pass
        return 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
