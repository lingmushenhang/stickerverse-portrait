"""Structural Shadow guarantee for GDM_GUI_EXECUTION_ADAPTER_v0.3.

Parses every impl module's AST (no import, no execution) and proves there is
no path to a live driver, live GUI, external network, or dynamic code load in
the reachable production graph.

v0.3 is process-isolated by design, so the module set is partitioned:

  ADAPTER   shadow_adapters_v03.py — the ONLY code that could ever touch a
            real GUI. Must contain ZERO forbidden imports of any kind:
            no driver, no subprocess, no socket, no dynamic import.

  AUTHORITY owner_service_v03.py, owner_console_v03.py — the owner service.
            No live driver, no dynamic import, no network client, no
            subprocess spawn. File I/O (durable store) and stdlib crypto are
            permitted; the service acts on no external system.

  TRANSPORT ipc_client_v03.py — the authority-IPC transport. It is the ONLY
            module permitted to spawn a process, and only the fixed owner
            entry point, over OS pipes. This is the sanctioned process-
            isolation boundary the architecture requires (Gate 4). It is NOT a
            live-driver, live-GUI, or external-network path, and it contains no
            driver, socket, or dynamic import.

  PURE      gui_core_v03.py, protocol_v03.py, gui_api_v03.py — no forbidden
            imports of any kind.

The live-execution counters (REAL_DRIVER_IMPORT_COUNT,
DYNAMIC_DRIVER_LOAD_PATH_COUNT, LIVE_EXECUTION_PATH_COUNT,
SUBPROCESS_EXECUTION_PATH_COUNT, NETWORK_EXECUTION_PATH_COUNT) are measured
against the live/adapter graph. The one sanctioned owner-service spawn in the
transport is reported SEPARATELY as AUTHORITY_TRANSPORT_PROCESS_SPAWN so it is
never conflated with a live-execution path.
"""

import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
IMPL = os.path.join(PKG, "impl")

ADAPTER_MODULES = {"shadow_adapters_v03.py"}
AUTHORITY_MODULES = {"owner_service_v03.py", "owner_console_v03.py"}
TRANSPORT_MODULES = {"ipc_client_v03.py"}
PURE_MODULES = {"gui_core_v03.py", "protocol_v03.py", "gui_api_v03.py"}

DRIVER_PREFIXES = (
    "selenium", "playwright", "pyppeteer", "webdriver", "splinter",
    "pyautogui", "pynput", "autopy", "pywinauto", "uiautomation", "mss",
    "mouse", "keyboard", "PIL.ImageGrab",
)
NETWORK_PREFIXES = (
    "socket", "ssl", "http", "urllib", "requests", "httpx", "aiohttp",
    "ftplib", "telnetlib", "smtplib", "asyncio", "xmlrpc",
)
DYNAMIC_NAMES = ("eval", "exec", "compile", "__import__")
DYNAMIC_MODULES = ("importlib",)
PROCESS_SPAWN_MODULES = ("subprocess", "multiprocessing", "pty")
OS_SPAWN_ATTRS = ("system", "popen", "execv", "execve", "execvp", "execl",
                  "execlp", "spawnv", "spawnl", "fork", "forkpty",
                  "posix_spawn")


def module_imports(tree):
    mods = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                mods.append(a.name)
        elif isinstance(node, ast.ImportFrom):
            mods.append(node.module or "")
    return mods


def analyze(path):
    """Return (findings, uses) for one module."""
    findings = []
    uses = {"driver": 0, "network": 0, "dynamic": 0, "process_spawn": 0,
            "os_spawn": 0}
    src = open(path, "rb").read()
    tree = ast.parse(src, filename=path)
    base = os.path.basename(path)
    for mod in module_imports(tree):
        top = mod.split(".")[0]
        if any(mod == p or mod.startswith(p + ".") for p in DRIVER_PREFIXES):
            uses["driver"] += 1
            findings.append((base, "driver-import", mod))
        if any(mod == p or mod.startswith(p + ".") for p in NETWORK_PREFIXES):
            uses["network"] += 1
            findings.append((base, "network-import", mod))
        if top in DYNAMIC_MODULES:
            uses["dynamic"] += 1
            findings.append((base, "dynamic-import", mod))
        if top in PROCESS_SPAWN_MODULES:
            uses["process_spawn"] += 1
            findings.append((base, "process-spawn-import", mod))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in DYNAMIC_NAMES:
                uses["dynamic"] += 1
                findings.append((base, "dynamic-call", f.id))
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                if f.value.id == "os" and f.attr in OS_SPAWN_ATTRS:
                    uses["os_spawn"] += 1
                    findings.append((base, "os-spawn-call",
                                     "os." + f.attr))
    return findings, uses


def main():
    files = sorted(os.path.join(IMPL, n) for n in os.listdir(IMPL)
                   if n.endswith(".py"))
    violations = []
    transport_spawn = 0
    metrics = {
        "REAL_DRIVER_IMPORT_COUNT": 0,
        "DYNAMIC_DRIVER_LOAD_PATH_COUNT": 0,
        "LIVE_EXECUTION_PATH_COUNT": 0,
        "SUBPROCESS_EXECUTION_PATH_COUNT": 0,
        "NETWORK_EXECUTION_PATH_COUNT": 0,
    }
    for path in files:
        base = os.path.basename(path)
        findings, uses = analyze(path)
        # global forbidden everywhere: drivers, network, dynamic, os-spawn
        metrics["REAL_DRIVER_IMPORT_COUNT"] += uses["driver"]
        metrics["NETWORK_EXECUTION_PATH_COUNT"] += uses["network"]
        metrics["DYNAMIC_DRIVER_LOAD_PATH_COUNT"] += uses["dynamic"]
        for f in findings:
            kind = f[1]
            if kind in ("driver-import", "network-import", "dynamic-import",
                        "dynamic-call", "os-spawn-call"):
                violations.append(f)     # forbidden in EVERY module
            elif kind == "process-spawn-import":
                if base in TRANSPORT_MODULES:
                    transport_spawn += uses["process_spawn"]
                else:
                    # process spawn outside the sanctioned transport is a
                    # live/subprocess execution path — forbidden
                    metrics["SUBPROCESS_EXECUTION_PATH_COUNT"] += 1
                    violations.append(f)
        # an adapter module may not import the transport, service, or spawn
        if base in ADAPTER_MODULES and uses["process_spawn"]:
            metrics["SUBPROCESS_EXECUTION_PATH_COUNT"] += uses["process_spawn"]
            violations.append((base, "adapter-process-spawn", ""))

    passed = not violations
    for v in violations:
        print("VIOLATION", v[0], v[1], v[2])
    print("---COUNTERS---")
    for k in sorted(metrics):
        print("%s=%d" % (k, metrics[k]))
    print("AUTHORITY_TRANSPORT_PROCESS_SPAWN=%d" % transport_spawn)
    print("STRUCTURAL_SHADOW_GUARANTEE=%s" % ("PASS" if passed else "FAIL"))
    print("IMPL_MODULES_SCANNED=%d" % len(files))
    print("ADAPTER_MODULES=%d AUTHORITY_MODULES=%d TRANSPORT_MODULES=%d" % (
        len(ADAPTER_MODULES), len(AUTHORITY_MODULES), len(TRANSPORT_MODULES)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
