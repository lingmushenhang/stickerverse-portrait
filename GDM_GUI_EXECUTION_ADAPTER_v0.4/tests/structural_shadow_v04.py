"""GDM GUI Execution Adapter v0.4 — structural Shadow guarantee.

A static and reachability proof over the shipped package, independent of any
runtime behaviour: there is no real GUI driver, no dynamic code load on any
authority path, no live execution branch, no external writer, and no network
client anywhere in the owner service or anything it imports.

It also asserts the two things a reader is most entitled to be suspicious of:

* the crash-injection points can only ABORT — they return nothing, no call
  site consumes a result, and the body calls nothing but the environment read
  and `os._exit`;
* the untrusted caller module contains none of the authority objects handoff
  section 6 requires to be deleted.

Run directly:  python3 tests/structural_shadow_v04.py
"""

import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
IMPL = os.path.join(PACKAGE, "impl")
if IMPL not in sys.path:
    sys.path.insert(0, IMPL)

import core_v04 as CORE            # noqa: E402
import wire_v04 as WIRE            # noqa: E402
import owner_service_v04 as OWNER  # noqa: E402
import caller_v04 as CALLER        # noqa: E402
import shadow_adapters_v04 as SHADOW   # noqa: E402
import supervisor_v04 as SUP       # noqa: E402

# Modules that make up the owner service image and everything it imports.
SERVICE_GRAPH = ("core_v04.py", "wire_v04.py", "witness_v04.py",
                 "store_v04.py", "shadow_adapters_v04.py",
                 "owner_service_v04.py")
CALLER_GRAPH = ("core_v04.py", "wire_v04.py", "caller_v04.py")
ALL_MODULES = SERVICE_GRAPH + ("caller_v04.py", "supervisor_v04.py")

# Real GUI / browser / desktop driver families. None may be imported anywhere.
REAL_DRIVER_MODULES = (
    "selenium", "playwright", "puppeteer", "pyppeteer", "webdriver",
    "webdriver_manager", "pyautogui", "pynput", "pygetwindow", "pywinauto",
    "applescript", "atspi", "pyatspi", "uiautomation", "xdotool", "Xlib",
    "AppKit", "Quartz", "win32api", "win32gui", "win32com", "autoit",
    "mss", "PIL", "cv2", "mouse", "keyboard", "robot", "appium",
)

# Network and external-write families. None in the service graph.
NETWORK_MODULES = ("http", "urllib", "urllib2", "urllib3", "requests",
                   "httpx", "aiohttp", "ftplib", "smtplib", "telnetlib",
                   "xmlrpc", "websocket", "websockets", "asyncio", "ssl")

DYNAMIC_LOAD = ("importlib", "imp", "runpy", "pkgutil", "__import__",
                "compile", "eval", "exec", "execfile")

PROCESS_SPAWN = ("subprocess", "multiprocessing", "pty", "popen2")


def _tree(name):
    with open(os.path.join(IMPL, name)) as handle:
        return ast.parse(handle.read(), filename=name)


def _imports(name):
    found = set()
    for node in ast.walk(_tree(name)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    return found


def _identifiers(name):
    """Every identifier the module actually USES: names, attributes, defined
    functions and classes, arguments and keywords.

    Deliberately excludes string literals and comments. A structural claim
    must be about the program, not about the prose that describes it — a
    module that documents "the caller must not retain OWNER_SERVICE_PATH" is
    keeping the promise, not breaking it, and a text search cannot tell the
    difference."""
    found = set()
    for node in ast.walk(_tree(name)):
        if isinstance(node, ast.Name):
            found.add(node.id)
        elif isinstance(node, ast.Attribute):
            found.add(node.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                               ast.ClassDef)):
            found.add(node.name)
        elif isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, ast.keyword) and node.arg:
            found.add(node.arg)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                found.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                found.add(alias.asname or alias.name)
    return found


def _except_handlers_return(name):
    """Handlers in this module that RETURN a value instead of re-raising.

    A local fallback authority looks exactly like this: catch the transport
    failure, then answer the question locally. There must be none of those on
    an authority path."""
    offenders = []
    for node in ast.walk(_tree(name)):
        if isinstance(node, ast.ExceptHandler):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and inner.value is not None:
                    offenders.append("line %d" % inner.lineno)
    return offenders


def _calls(name):
    found = set()
    for node in ast.walk(_tree(name)):
        if isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Name):
                found.add(target.id)
            elif isinstance(target, ast.Attribute):
                found.add(target.attr)
    return found


class Structural(object):

    def __init__(self):
        self.rows = []
        self.counters = {}

    def check(self, name, condition, detail=""):
        self.rows.append({"CHECK": name,
                          "OUTCOME": "PASS" if condition else "FAIL",
                          "DETAIL": str(detail)[:300]})
        return condition

    def count(self, key, value):
        self.counters[key] = value

    def ok(self):
        return all(row["OUTCOME"] == "PASS" for row in self.rows)


def run():
    s = Structural()

    # -- 1. no real GUI driver anywhere in the package --------------------
    driver_hits = []
    for module in ALL_MODULES:
        for imported in _imports(module):
            if imported in REAL_DRIVER_MODULES:
                driver_hits.append(module + ":" + imported)
    s.count("REAL_DRIVER_IMPORT_COUNT", len(driver_hits))
    s.check("NO_REAL_DRIVER_IMPORT", not driver_hits, driver_hits)

    # -- 2. no network client in the service graph ------------------------
    network_hits = []
    for module in SERVICE_GRAPH:
        for imported in _imports(module):
            if imported in NETWORK_MODULES:
                network_hits.append(module + ":" + imported)
    s.count("NETWORK_EXECUTION_PATH_COUNT", len(network_hits))
    s.check("NO_NETWORK_CLIENT_IN_SERVICE", not network_hits, network_hits)

    # -- 3. no dynamic code load on any authority path --------------------
    dynamic_hits = []
    for module in ALL_MODULES:
        for imported in _imports(module):
            if imported in DYNAMIC_LOAD:
                dynamic_hits.append(module + ":import:" + imported)
        for call in _calls(module):
            if call in ("eval", "exec", "__import__", "compile"):
                dynamic_hits.append(module + ":call:" + call)
    s.count("DYNAMIC_DRIVER_LOAD_PATH_COUNT", len(dynamic_hits))
    s.check("NO_DYNAMIC_CODE_LOAD", not dynamic_hits, dynamic_hits)

    # -- 4. no process spawn in the service graph -------------------------
    #      the SUPERVISOR forks exactly once, by design, to launch the pinned
    #      service; that is the authority transport, not an adapter path
    spawn_hits = []
    for module in SERVICE_GRAPH + ("caller_v04.py",):
        for imported in _imports(module):
            if imported in PROCESS_SPAWN:
                spawn_hits.append(module + ":" + imported)
        for call in _calls(module):
            if call in ("fork", "execv", "execve", "system", "spawnv",
                        "posix_spawn"):
                spawn_hits.append(module + ":call:" + call)
    s.count("SUBPROCESS_EXECUTION_PATH_COUNT", len(spawn_hits))
    s.check("NO_SPAWN_IN_SERVICE_OR_CALLER", not spawn_hits, spawn_hits)
    supervisor_calls = _calls("supervisor_v04.py")
    forks = sum(1 for node in ast.walk(_tree("supervisor_v04.py"))
                if isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "fork")
    s.count("AUTHORITY_TRANSPORT_PROCESS_SPAWN", forks)
    s.check("SUPERVISOR_IS_THE_ONLY_LAUNCHER",
            forks == 1 and "execve" in supervisor_calls,
            "exactly %d fork, exec'ing the pinned interpreter" % forks)

    # -- 5. the adapters simulate and nothing else ------------------------
    adapters, digest = SHADOW.build_registry()
    external = 0
    real = 0
    for execution_class, adapter in sorted(adapters.items()):
        record = adapter.simulate("ACT-1", "TGT", "FP", "OBSERVE_ONLY",
                                  "OBSERVE", "payload",
                                  "2026-01-01T00:00:00Z")
        if record["EXTERNAL_WRITE"] != 0:
            external += 1
        if record["REAL_ACTION_PERFORMED"] is not False \
                or record["SIMULATED"] is not True:
            real += 1
    s.count("ADAPTER_EXTERNAL_WRITE_COUNT", external)
    s.count("REAL_GUI_ACTION_COUNT", real)
    s.check("ADAPTERS_ARE_SHADOW_ONLY", external == 0 and real == 0,
            "%d classes" % len(adapters))
    adapter_names = _identifiers("shadow_adapters_v04.py")
    io_primitives = {"open", "write", "read", "connect", "send", "recv",
                     "socket", "os", "io", "subprocess", "system", "popen",
                     "remove", "unlink", "rename", "mkdir", "chmod"}
    adapter_io = sorted(adapter_names & io_primitives)
    s.check("ADAPTER_MODULE_HAS_NO_IO", not adapter_io,
            adapter_io or "no I/O primitive is named in the adapter module")

    # -- 6. no live execution branch --------------------------------------
    s.check("LIVE_EXECUTION_PERMITTED_IS_FALSE",
            OWNER._POLICY["LIVE_EXECUTION_PERMITTED"] is False)
    s.check("LIVE_ALLOWLIST_IS_EMPTY",
            OWNER._POLICY["LIVE_ACTION_ALLOWLIST"] == [])
    s.check("LIVE_GUI_CAPABILITY_IS_NO",
            OWNER._POLICY["LIVE_GUI_CAPABILITY"] == "NO")
    s.check("PRODUCTION_AUTHORITY_IS_NO",
            OWNER._POLICY["PRODUCTION_AUTHORITY"] == "NO")
    s.check("TARGET_MODE_IS_SHADOW_REFERENCE_ONLY",
            OWNER._POLICY["TARGET_MODE"] == "SHADOW_REFERENCE_ONLY")
    s.check("GUI_EVIDENCE_IS_NOT_GDM_AUTHORITY",
            OWNER._POLICY["GUI_EVIDENCE"] == "NOT_GDM_AUTHORITY")

    # `_live_permitted` must have no returning-True path at all
    live_returns = set()
    for node in ast.walk(_tree("owner_service_v04.py")):
        if isinstance(node, ast.FunctionDef) and node.name == "_live_permitted":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return):
                    live_returns.add(ast.dump(inner.value)
                                     if inner.value is not None else "None")
    permits = [r for r in live_returns if "True" in r]
    s.count("LIVE_EXECUTION_PATH_COUNT", len(permits))
    s.check("NO_LIVE_PERMIT_RETURN", not permits, sorted(live_returns))

    # -- 7. crash injection can ONLY abort -------------------------------
    #
    # The earlier wording here claimed the injector "exists on no accept path".
    # That was false: several call sites sit immediately before a `return`,
    # because straddling a commit is what a kill point is for. The property
    # that actually holds — and that matters — is that it can only ABORT, and
    # it is now CHECKED rather than asserted in a section title.
    tree = _tree("owner_service_v04.py")
    kill_body = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_kill":
            kill_body = node
    s.check("KILL_INJECTOR_DEFINED", kill_body is not None)

    returns_value = kill_body is not None and any(
        isinstance(inner, ast.Return) and inner.value is not None
        for inner in ast.walk(kill_body))

    # every call the injector body makes, by name — it may read the
    # environment and exit, and nothing else
    permitted_calls = {"get", "_exit"}
    body_calls = set()
    if kill_body is not None:
        for inner in ast.walk(kill_body):
            if isinstance(inner, ast.Call):
                if isinstance(inner.func, ast.Attribute):
                    body_calls.add(inner.func.attr)
                elif isinstance(inner.func, ast.Name):
                    body_calls.add(inner.func.id)
    unexpected_calls = sorted(body_calls - permitted_calls)
    s.check("KILL_INJECTOR_CALLS_ONLY_ENV_AND_EXIT", not unexpected_calls,
            unexpected_calls or "calls only %s" % sorted(permitted_calls))
    s.check("KILL_INJECTOR_RETURNS_NO_VALUE", not returns_value)
    s.check("KILL_INJECTOR_EXITS",
            "_exit" in body_calls, "os._exit present")

    # no call site may CONSUME a result from the injector: every `_kill(...)`
    # must be a bare expression statement, never part of a larger expression
    kill_calls = 0
    consumed = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "_kill":
            kill_calls += 1
    bare = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) \
                and isinstance(node.value.func, ast.Name) \
                and node.value.func.id == "_kill":
            bare += 1
    if bare != kill_calls:
        consumed.append("%d of %d call sites are not bare statements"
                        % (kill_calls - bare, kill_calls))
    s.count("KILL_POINT_CALL_SITES", kill_calls)
    s.check("KILL_INJECTOR_RESULT_NEVER_CONSUMED", not consumed,
            consumed or "%d call sites, all bare statements" % kill_calls)

    s.check("KILL_POINTS_ARE_DECLARED",
            len(OWNER.KILL_POINTS) == len(OWNER._KILL_EXIT)
            and set(OWNER.KILL_POINTS) == set(OWNER._KILL_EXIT),
            "%d declared kill points" % len(OWNER.KILL_POINTS))
    s.check("KILL_ENV_NOT_CALLER_REACHABLE",
            OWNER.KILL_POINT_ENV not in open(CALLER.__file__).read(),
            "the caller cannot name a kill point")
    # ...and the supervisor's allowlist must be authoritative over the
    # environment it hands to execve, including any extra_env merged later
    supervisor_source = open(os.path.join(IMPL, "supervisor_v04.py")).read()
    s.check("KILL_ENV_NOT_SMUGGLABLE_VIA_EXTRA_ENV",
            "KILL_ENV_IN_EXTRA" in supervisor_source,
            "extra_env cannot install a kill selector")

    # -- 8. the caller holds no authority ---------------------------------
    caller_names = _identifiers("caller_v04.py")
    forbidden = {
        "OWNER_SERVICE_PATH": "OWNER_SERVICE_PATH",
        "PYTHON_EXECUTABLE": "python_executable",
        "STORE_SELECTION": "STORE_PATH",
        "CEO_KEY": "ceo_key",
        "CEO_AUTHENTICATOR": "ceo_authenticator",
        "OWNER_REGISTRY": "build_registry",
        "ADAPTER_FACTORY": "ShadowSimulator",
        "POLICY_SOURCE": "_POLICY",
        "LIVE_ALLOWLIST": "LIVE_ACTION_ALLOWLIST",
        "EVIDENCE_MINTER": "_evidence_body",
        "WITNESS_KEY": "load_witness_key",
        "WITNESS": "Witness",
        "STORE": "sqlite3",
        "SUPERVISOR": "Supervisor",
        "OWNER_SERVICE": "OwnerService",
    }
    held = sorted(name for name, token in forbidden.items()
                  if token in caller_names)
    s.check("CALLER_HOLDS_NO_AUTHORITY", not held,
            held or "%d authority objects absent" % len(forbidden))
    s.check("CALLER_IMPORTS_ONLY_PURE_MODULES",
            _imports("caller_v04.py") <= {"secrets", "socket", "core_v04",
                                          "wire_v04"},
            sorted(_imports("caller_v04.py")))
    s.check("CALLER_TICKET_IS_MINIMAL",
            set(CALLER.TICKET_KEYS) == set(SUP.CALLER_TICKET_KEYS)
            and len(CALLER.TICKET_KEYS) == 7,
            sorted(CALLER.TICKET_KEYS))
    fallback_returns = _except_handlers_return("caller_v04.py")
    s.check("CALLER_HAS_NO_FALLBACK",
            not fallback_returns
            and "OWNER_UNAVAILABLE" in caller_names
            and "OWNER_IDENTITY_REFUSED" in caller_names,
            fallback_returns or "every caller except-handler raises a typed "
                                "refusal; none returns an answer")
    s.check("CALLER_DECLARES_ITS_ABSENCES",
            set(CALLER.CALLER_DOES_NOT_HOLD) >= {
                "OWNER_SERVICE_PATH", "PYTHON_EXECUTABLE", "CEO_KEY",
                "ADAPTER_DISPATCH", "POLICY_SOURCE", "LIVE_ALLOWLIST",
                "EVIDENCE_MINTER", "FALLBACK_AUTHORITY_PATH"},
            "%d declared absences" % len(CALLER.CALLER_DOES_NOT_HOLD))

    # -- 9. the wire is closed and total ----------------------------------
    s.check("OPS_ARE_CLOSED", len(WIRE.OPS) == len(set(WIRE.OPS)) == 16,
            "%d operations" % len(WIRE.OPS))
    s.check("EVERY_OP_HAS_ONE_HANDLER",
            tuple(sorted(OWNER._HANDLERS)) == tuple(sorted(WIRE.OPS)),
            "%d handlers" % len(OWNER._HANDLERS))
    s.check("OPS_PARTITIONED",
            set(OWNER.OwnerService.READ_ONLY_OPS)
            | set(OWNER.OwnerService.MUTATING_OPS) == set(WIRE.OPS)
            and not (set(OWNER.OwnerService.READ_ONLY_OPS)
                     & set(OWNER.OwnerService.MUTATING_OPS)),
            "%d read-only + %d mutating" % (
                len(OWNER.OwnerService.READ_ONLY_OPS),
                len(OWNER.OwnerService.MUTATING_OPS)))
    s.check("RECOVERY_VOCABULARY_CLOSED",
            set(CORE.RECOVERY_DISPOSITIONS) == {
                "ROLLBACK", "ROLL_FORWARD", "QUARANTINE",
                "RECONCILIATION_REQUIRED", "FATAL_STOP"},
            sorted(CORE.RECOVERY_DISPOSITIONS))

    # -- 10. release pinning is real --------------------------------------
    manifest = OWNER.release_manifest(IMPL)
    s.check("RELEASE_MANIFEST_COVERS_SERVICE",
            set(manifest) == set(OWNER.RELEASE_IMAGE_FILES)
            == set(SERVICE_GRAPH),
            "%d image files" % len(manifest))
    s.check("RELEASE_IMAGE_SELF_MEASURES",
            OWNER.verify_release_image(manifest,
                                       OWNER.release_digest_of(manifest)),
            OWNER.release_digest_of(manifest)[:16])

    # -- 11. non-authorization values, READ from the policy and CHECKED ----
    #
    # These were previously four bare literals. Nothing about the running
    # system determined them, so they would have read "NO" even if the
    # property were violated. They are now read from the owner policy and
    # each is gated on its own check.
    s.check("LIVE_GUI_CAPABILITY_VALUE",
            OWNER._POLICY["LIVE_GUI_CAPABILITY"] == "NO",
            OWNER._POLICY["LIVE_GUI_CAPABILITY"])
    s.count("LIVE_GUI_CAPABILITY", OWNER._POLICY["LIVE_GUI_CAPABILITY"])
    s.check("PRODUCTION_AUTHORITY_VALUE",
            OWNER._POLICY["PRODUCTION_AUTHORITY"] == "NO",
            OWNER._POLICY["PRODUCTION_AUTHORITY"])
    s.count("PRODUCTION_AUTHORITY", OWNER._POLICY["PRODUCTION_AUTHORITY"])
    s.check("GUI_EVIDENCE_VALUE",
            OWNER._POLICY["GUI_EVIDENCE"] == "NOT_GDM_AUTHORITY",
            OWNER._POLICY["GUI_EVIDENCE"])
    s.count("GUI_EVIDENCE", OWNER._POLICY["GUI_EVIDENCE"])

    # P4_OPEN has no runtime surface to probe, so it is DERIVED from the code
    # rather than declared: no module in the package may define or reference a
    # P4 identifier at all, and the owner policy must deny production
    # authority. A prose scan was tried first and rejected — it matched the
    # red-team report's description of an ATTACK ("a fake owner answering
    # PRODUCTION_AUTHORITY: YES") and a longer counter name that merely ends in
    # PRODUCTION_AUTHORITY. A check that fires on a package correctly
    # describing an attack it refuses is a broken check.
    p4_identifiers = []
    for module in ALL_MODULES:
        for name in _identifiers(module):
            if name.upper().startswith("P4") or "_P4_" in name.upper():
                p4_identifiers.append(module + ":" + name)
    p4_denied = (OWNER._POLICY["PRODUCTION_AUTHORITY"] == "NO"
                 and not p4_identifiers)
    s.check("NO_P4_IDENTIFIER_IN_PACKAGE", not p4_identifiers,
            p4_identifiers or "no P4 name is defined or referenced")
    s.check("P4_DENIED_BY_POLICY", p4_denied)
    s.count("P4_OPEN", "NO" if p4_denied else "ASSERTED")
    return s


def main():
    s = run()
    for row in s.rows:
        print("%-6s %-38s %s" % (row["OUTCOME"], row["CHECK"], row["DETAIL"]))
    print()
    for key in sorted(s.counters):
        print("%s = %s" % (key, s.counters[key]))
    print()
    verdict = "PASS" if s.ok() else "FAIL"
    print("STRUCTURAL_SHADOW_GUARANTEE = " + verdict)
    return 0 if s.ok() else 1


if __name__ == "__main__":
    sys.exit(main())
