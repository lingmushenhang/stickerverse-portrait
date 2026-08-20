#!/usr/bin/env python3
"""Run the ORIGINAL Codex v0.4 141-case fixture against the v0.6 engine.

The Codex original (sha256 a000b2d8...) is executed unmodified; only its
module imports are redirected to the v0.6 implementation. Running the Codex
original rather than an in-package port is what the v0.5 QA handoff asked
Independent QA to do, so the Builder does it here too.
"""

import importlib.util
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve()
IMPL = HERE.parent.parent / "impl"
CODEX_FIXTURE = Path(
    "/Users/suzukishingo/Documents/Codex/2026-08-19/"
    "mission-codex-gdm-consumption-boundary-v04/qa_owned_adversarial_v04.py"
)


def load_as(alias, source):
    spec = importlib.util.spec_from_file_location(alias, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


load_as("consumption_boundary_v04", IMPL / "consumption_boundary_v06.py")
load_as("write_accounting_v04", IMPL / "write_accounting_v06.py")

runpy.run_path(str(CODEX_FIXTURE), run_name="__main__")
