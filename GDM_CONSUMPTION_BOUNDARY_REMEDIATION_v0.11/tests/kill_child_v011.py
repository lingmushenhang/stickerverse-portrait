"""Child process for the process-termination fault tests.

Usage:  kill_child_v011.py <env_root> <first_index> <second_index> <exit_at>

Builds an environment over an EXISTING durable root, appends `first_index`
normally, then appends `second_index` with a fault plan that calls
`os._exit` at the named trip point. Nothing unwinds: no finally block, no
atexit handler, no cleanup path runs.

That is the point. The v0.11 durability contract has to hold because the
durable records are correct at every instant, not because a shutdown handler
tidied up afterwards.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import env_v011 as ENV                    # noqa: E402
import evidence_writer_v011 as WRITER     # noqa: E402


def main(argv):
    if len(argv) != 5:
        return 2
    root, first, second, exit_at = argv[1], int(argv[2]), int(argv[3]), argv[4]
    environment = ENV.Environment(root=root)
    if first:
        environment.append(first)
    environment.append(second, fault=WRITER.FaultPlan(exit_at=exit_at))
    # Only reached if the trip point never fired.
    sys.stdout.write("EXIT_POINT_NOT_REACHED\n")
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
