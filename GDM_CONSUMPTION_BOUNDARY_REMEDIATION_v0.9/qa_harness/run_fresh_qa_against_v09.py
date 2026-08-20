#!/usr/bin/env python3
"""Replay the Codex 317-case fresh QA-owned suite against the v0.9 engine.

The Codex fixture is loaded UNMODIFIED from its original location. Only the
module resolution is redirected: the fixture's `import consumption_boundary_v05`
(and the temporal/accounting imports) are pre-bound to the v0.9 modules via
sys.modules before the fixture body executes. No case, predicate, hostile
object, counter or bucket in the fixture is touched.

This is Builder evidence, not Independent QA.
"""

import importlib.util
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve()
IMPL = HERE.parent.parent / "impl"

FRESH_FIXTURE = Path(
    "/Users/suzukishingo/Documents/Codex/2026-08-20/"
    "files-pasted-by-the-user-mission-2/work/qa-harness/qa_owned_v05_fresh.py"
)


def load_as(alias, source):
    spec = importlib.util.spec_from_file_location(alias, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


# Pre-bind the v0.5 module names the Codex fixture imports to the v0.9
# implementation. The fixture is then executed verbatim.
load_as("consumption_boundary_v05", IMPL / "consumption_boundary_v09.py")
load_as("write_accounting_v05", IMPL / "write_accounting_v09.py")
load_as("temporal_provenance_v05", IMPL / "temporal_provenance_v09.py")

runpy.run_path(str(FRESH_FIXTURE), run_name="__main__")
