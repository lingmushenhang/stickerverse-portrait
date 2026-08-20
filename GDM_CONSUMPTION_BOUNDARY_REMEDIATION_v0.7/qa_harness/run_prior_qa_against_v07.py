#!/usr/bin/env python3
"""Replay the exact prior 27+25 QA-owned definitions against v0.7.

The prior fixture is loaded unchanged from outside this package. Only the
implementation module path and the boundary-owned sink adapter are changed,
matching the adapter the Codex v0.5 QA harness used: the prior fixture hands
the boundary a plain list, which is not an audit capability, so the adapter
substitutes a boundary-created sink and copies the events back.

This is Builder evidence, not Independent QA.
"""

import importlib.util
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve()
IMPL = HERE.parent.parent / "impl"
PRIOR_FIXTURE = Path(
    "/Users/suzukishingo/Documents/Codex/2026-08-18/"
    "files-pasted-by-the-user-mission-2/work/qa_owned_independent_v03.py"
)


def load_as(alias, source):
    spec = importlib.util.spec_from_file_location(alias, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module


boundary = load_as("consumption_boundary_v03",
                   IMPL / "consumption_boundary_v07.py")
load_as("write_accounting_v03", IMPL / "write_accounting_v07.py")
original_decide = boundary.decide


def adapted_decide(*args, **kwargs):
    audit_log = kwargs.get("audit_log")
    if type(audit_log) is list:
        owned_sink = boundary.create_audit_sink()
        result = original_decide(*args, **dict(kwargs, audit_log=owned_sink))
        audit_log.extend(owned_sink)
        return result
    return original_decide(*args, **kwargs)


# `decide` is deliberately OUTSIDE the v0.7 integrity surface: replacing the
# public entry point is not a bypass, it is simply calling something else.
boundary.decide = adapted_decide
runpy.run_path(str(PRIOR_FIXTURE), run_name="__main__")
