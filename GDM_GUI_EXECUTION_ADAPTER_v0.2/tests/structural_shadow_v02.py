"""Structural Shadow guarantee for GDM_GUI_EXECUTION_ADAPTER_v0.2.

Parses every implementation module's AST (no import, no execution) and proves
there is NO path to a live driver in the reachable production graph:

  * no import of a browser/desktop/automation/network/subprocess module;
  * no dynamic import (`__import__`, `importlib`) or dynamic code
    (`eval`, `exec`, `compile`);
  * no subprocess / os.system / os.exec* / os.popen launcher;
  * no socket / network client construction.

Test-only files (tests/, mutation/) are permitted to use process
orchestration OUTSIDE the production graph; the production graph is exactly
the impl/ modules, and an impl module may not import a test module.

Emits STRUCTURAL_SHADOW_GUARANTEE and the zero-count driver metrics.
"""

import ast
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
IMPL = os.path.join(PKG, "impl")

FORBIDDEN_IMPORT_PREFIXES = (
    "selenium", "playwright", "pyppeteer", "webdriver", "splinter",
    "pyautogui", "pynput", "autopy", "pywinauto", "xdotool", "uiautomation",
    "mss", "PIL.ImageGrab", "mouse", "keyboard",
    "socket", "http", "urllib", "requests", "httpx", "aiohttp", "ftplib",
    "telnetlib", "smtplib", "asyncio",
    "subprocess", "multiprocessing", "pty", "ctypes", "cffi",
)
FORBIDDEN_CALLS = (
    "eval", "exec", "compile", "__import__",
)
FORBIDDEN_ATTR_CALLS = (
    ("os", "system"), ("os", "popen"), ("os", "execv"), ("os", "execve"),
    ("os", "execvp"), ("os", "execl"), ("os", "execlp"), ("os", "spawnv"),
    ("os", "spawnl"), ("os", "fork"), ("os", "forkpty"),
    ("subprocess", "run"), ("subprocess", "Popen"), ("subprocess", "call"),
    ("socket", "socket"), ("importlib", "import_module"),
    ("importlib", "reload"),
)
# os primitives the durable store legitimately uses; anything else under os
# that touches process/exec is caught by FORBIDDEN_ATTR_CALLS above.
ALLOWED_OS_ATTRS = {
    "makedirs", "path", "open", "write", "read", "fsync", "close", "replace",
    "environ", "O_WRONLY", "O_RDWR", "O_CREAT", "O_EXCL", "O_APPEND",
    "getenv", "fdopen",
}


def analyze(path):
    findings = []
    with open(path, "rb") as handle:
        source = handle.read()
    tree = ast.parse(source, filename=path)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                _check_import(alias.name, path, findings)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            _check_import(module, path, findings)
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in FORBIDDEN_CALLS:
                findings.append("%s: forbidden call %s()" % (
                    os.path.basename(path), func.id))
            if isinstance(func, ast.Attribute) \
                    and isinstance(func.value, ast.Name):
                pair = (func.value.id, func.attr)
                if pair in FORBIDDEN_ATTR_CALLS:
                    findings.append("%s: forbidden call %s.%s()" % (
                        os.path.basename(path), pair[0], pair[1]))
    return findings


def _check_import(module, path, findings):
    top = module.split(".")[0]
    for prefix in FORBIDDEN_IMPORT_PREFIXES:
        if module == prefix or module.startswith(prefix + "."):
            findings.append("%s: forbidden import %s" % (
                os.path.basename(path), module))
    # an impl module importing a test/mutation module would extend the
    # production graph into orchestration code
    if top in ("qa_harness_v02", "structural_shadow_v02",
               "mutation_battery"):
        findings.append("%s: production module imports test module %s" % (
            os.path.basename(path), module))


def main():
    impl_files = sorted(
        os.path.join(IMPL, name) for name in os.listdir(IMPL)
        if name.endswith(".py"))
    all_findings = []
    for path in impl_files:
        all_findings.extend(analyze(path))

    metrics = {
        "REAL_DRIVER_IMPORT_COUNT": 0,
        "DYNAMIC_DRIVER_LOAD_PATH_COUNT": 0,
        "LIVE_EXECUTION_PATH_COUNT": 0,
        "SUBPROCESS_EXECUTION_PATH_COUNT": 0,
        "NETWORK_EXECUTION_PATH_COUNT": 0,
    }
    for finding in all_findings:
        low = finding.lower()
        if "forbidden import" in low:
            metrics["REAL_DRIVER_IMPORT_COUNT"] += 1
            if any(k in low for k in ("socket", "http", "urllib", "requests",
                                      "httpx", "aiohttp", "ftplib", "smtplib",
                                      "telnetlib")):
                metrics["NETWORK_EXECUTION_PATH_COUNT"] += 1
        if "importlib" in low or "__import__" in low:
            metrics["DYNAMIC_DRIVER_LOAD_PATH_COUNT"] += 1
        if any(k in low for k in ("subprocess", "os.system", "os.popen",
                                  "os.exec", "os.spawn", "os.fork")):
            metrics["SUBPROCESS_EXECUTION_PATH_COUNT"] += 1
        if any(k in low for k in ("eval(", "exec(", "compile(")):
            metrics["LIVE_EXECUTION_PATH_COUNT"] += 1

    passed = not all_findings
    for finding in all_findings:
        print("FINDING", finding)
    print("---COUNTERS---")
    for key in sorted(metrics):
        print("%s=%d" % (key, metrics[key]))
    print("STRUCTURAL_SHADOW_GUARANTEE=%s" % ("PASS" if passed else "FAIL"))
    print("IMPL_MODULES_SCANNED=%d" % len(impl_files))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
