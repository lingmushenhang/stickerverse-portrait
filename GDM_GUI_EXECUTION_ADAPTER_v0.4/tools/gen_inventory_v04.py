"""Generate the v0.4 artifact inventory by walking the package."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
PACKAGE_NAME = os.path.basename(PACKAGE)

SKIP_DIRS = ("__pycache__", ".git")
SKIP_SUFFIX = (".pyc", ".pyo")
LEDGER_NAME = "GDM_GUI_ADAPTER_V04_SHA256SUMS.txt"
INVENTORY_NAME = "GUI_ADAPTER_ARTIFACT_INVENTORY_v0.4.txt"

ROLES = {
    "impl": "implementation (owner service image, supervisor, caller)",
    "specs": "architecture specifications",
    "reports": "builder evidence reports",
    "tests": "QA harness, structural guarantee, release gate",
    "mutation": "mutation registry, probes and battery",
    "tools": "generators (matrix, inventory, ledger, failure map)",
    "codex_inputs": "SHA-verified authority inputs (read-only)",
}


def entries():
    found = []
    for root, dirs, files in os.walk(PACKAGE):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name.endswith(SKIP_SUFFIX):
                continue
            path = os.path.join(root, name)
            relative = os.path.relpath(path, PACKAGE)
            if relative in (INVENTORY_NAME,):
                continue
            found.append((relative, os.path.getsize(path)))
    return sorted(found)


def main(argv):
    rows = entries()
    lines = []
    lines.append("GDM GUI EXECUTION ADAPTER v0.4 - ARTIFACT INVENTORY")
    lines.append("PACKAGE: " + PACKAGE_NAME)
    lines.append("ARCHITECTURE_DECISION: COMBINED_PINNED_OWNER_SERVICE_"
                 "ANTI_ROLLBACK_TRANSACTION_IPC_REDESIGN")
    lines.append("TARGET_MODE: SHADOW_REFERENCE_ONLY")
    lines.append("EXECUTION_MODE: SHADOW_MODE_ONLY")
    lines.append("STATUS: REFERENCE_PROCESS_ONLY")
    lines.append("PRODUCTION_AUTHORITY: NO")
    lines.append("LIVE_GUI_CAPABILITY: NO")
    lines.append("")
    lines.append("DIRECTORY ROLES")
    for directory in sorted(ROLES):
        lines.append("  %-14s %s" % (directory, ROLES[directory]))
    lines.append("")
    lines.append("FILES (%d, excluding this inventory and cached bytecode)"
                 % len(rows))
    lines.append("")
    current = None
    for relative, size in rows:
        top = relative.split(os.sep)[0] if os.sep in relative else "(root)"
        if top != current:
            lines.append("[%s]" % top)
            current = top
        lines.append("  %-62s %8d bytes" % (relative, size))
    lines.append("")
    lines.append("This inventory does not list itself (its own size would "
                 "change as it did so); its digest is in the ledger.")
    lines.append("The SHA-256 ledger `%s` is generated LAST, after every other "
                 "artifact is final, and covers every file in the package "
                 "except itself." % LEDGER_NAME)
    lines.append("")
    lines.append("Stop for Human CEO.")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(PACKAGE, INVENTORY_NAME), "w") as handle:
        handle.write(text)
    print("wrote %s (%d entries)" % (INVENTORY_NAME, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
