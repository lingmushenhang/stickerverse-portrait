"""Subprocess entry point for one mutation kill case.

Usage: python3 kill_runner_v03.py <impl_dir> <case_id>

Imports the owner service and its siblings from <impl_dir> (a clean or mutant
copy) and the kill cases from this directory, runs the named case, and prints
exactly one line: OUTCOME:<string>. Isolated in a subprocess so a mutant that
crashes the interpreter is a BATTERY_ERROR, never a false kill.
"""

import os
import sys

MUT_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) != 3:
        print("OUTCOME:RUNNER_ERROR:ARGS")
        return 2
    impl_dir, case_id = sys.argv[1], sys.argv[2]
    sys.path.insert(0, MUT_DIR)
    sys.path.insert(0, impl_dir)
    try:
        import owner_service_v03 as OS
        import gui_core_v03 as CORE
        import protocol_v03 as P
        import shadow_adapters_v03 as SH
        import kill_cases_v03 as K
    except Exception as exc:
        print("OUTCOME:IMPORT_ERROR:" + type(exc).__name__)
        return 0
    case = K.KILL_CASES.get(case_id)
    if case is None:
        print("OUTCOME:RUNNER_ERROR:UNKNOWN_CASE")
        return 0
    try:
        outcome = case(OS, CORE, P, SH)
        print("OUTCOME:" + str(outcome))
    except Exception as exc:
        print("OUTCOME:RUNNER_ERROR:" + type(exc).__name__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
