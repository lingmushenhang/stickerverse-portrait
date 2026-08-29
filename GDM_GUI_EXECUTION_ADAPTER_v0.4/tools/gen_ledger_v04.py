"""Generate the v0.4 SHA-256 ledger.

GATE 11 REQUIREMENT: this runs LAST. Every other artifact — implementation,
specs, reports, tests, mutation evidence, matrix, inventory — must already be
final, because the ledger's whole value is that it covers the bytes that were
shipped. Regenerating any covered file after the ledger invalidates it, and the
verifier below will say so.

    python3 tools/gen_ledger_v04.py            # write the ledger
    python3 tools/gen_ledger_v04.py --verify   # re-verify it, read-only
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
LEDGER_NAME = "GDM_GUI_ADAPTER_V04_SHA256SUMS.txt"
LEDGER_PATH = os.path.join(PACKAGE, LEDGER_NAME)

SKIP_DIRS = ("__pycache__", ".git")
SKIP_SUFFIX = (".pyc", ".pyo")


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def covered():
    """Every shipped file except the ledger itself, in a stable order."""
    rows = []
    for root, dirs, files in os.walk(PACKAGE):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name.endswith(SKIP_SUFFIX) or name == LEDGER_NAME:
                continue
            path = os.path.join(root, name)
            rows.append(os.path.relpath(path, PACKAGE))
    return sorted(rows)


def write():
    rows = covered()
    lines = []
    for relative in rows:
        lines.append("%s  %s" % (digest(os.path.join(PACKAGE, relative)),
                                 relative))
    with open(LEDGER_PATH, "w") as handle:
        handle.write("\n".join(lines) + "\n")
    print("wrote %s" % LEDGER_NAME)
    print("PACKAGE_SHA_ENTRIES = %d" % len(rows))
    return 0


RUNTIME_SCRATCH_PATTERNS = (
    "__pycache__", ".pyc", ".pyo", ".log", ".pid", ".sock", ".db", ".db-wal",
    ".db-shm", ".tmp", ".swp", "witness.json", "witness_key.bin",
    "owner_key.bin", "supervisor.json", ".witness.lock", ".DS_Store",
)


def runtime_scratch():
    """Any runtime artifact that must never ship in the package: cached
    bytecode, logs, PID files, sockets, owner-state databases, witness
    records, approval journals, evidence registries, temporary QA output, or
    temporary mutation copies."""
    found = []
    for root, dirs, files in os.walk(PACKAGE):
        for name in list(dirs):
            if name in ("__pycache__",) or name.startswith("gdm-v04-"):
                found.append(os.path.relpath(os.path.join(root, name),
                                             PACKAGE))
        dirs[:] = sorted(d for d in dirs if d not in (".git",))
        for name in sorted(files):
            relative = os.path.relpath(os.path.join(root, name), PACKAGE)
            for pattern in RUNTIME_SCRATCH_PATTERNS:
                if name.endswith(pattern) or name == pattern \
                        or pattern in relative.split(os.sep):
                    found.append(relative)
                    break
    return sorted(set(found))


def collisions(paths):
    """Distinct paths that would collide on a case-insensitive or
    Unicode-normalizing filesystem. Either would make the ledger ambiguous
    about which bytes it authenticated."""
    import unicodedata
    case_map = {}
    norm_map = {}
    case_hits = []
    norm_hits = []
    for path in paths:
        folded = path.lower()
        if folded in case_map and case_map[folded] != path:
            case_hits.append((case_map[folded], path))
        case_map.setdefault(folded, path)
        normalized = unicodedata.normalize("NFC", path)
        if normalized in norm_map and norm_map[normalized] != path:
            norm_hits.append((norm_map[normalized], path))
        norm_map.setdefault(normalized, path)
    return case_hits, norm_hits


def verify():
    if not os.path.exists(LEDGER_PATH):
        print("LEDGER_ABSENT")
        return 1
    recorded = {}
    order = []
    with open(LEDGER_PATH) as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line:
                continue
            value, relative = line.split("  ", 1)
            recorded[relative] = value
            order.append(relative)
    duplicate_entries = len(order) - len(set(order))
    self_inclusion = 1 if LEDGER_NAME in recorded else 0
    present = set(covered())
    case_hits, norm_hits = collisions(sorted(set(order) | present))
    scratch = runtime_scratch()
    actual_files = sum(1 for _root, _dirs, files in os.walk(PACKAGE)
                       for _f in files)
    mismatched = []
    missing = sorted(set(recorded) - present)
    unlisted = sorted(present - set(recorded))
    for relative in sorted(present & set(recorded)):
        if digest(os.path.join(PACKAGE, relative)) != recorded[relative]:
            mismatched.append(relative)
    inventory_entries = 0
    inventory_path = os.path.join(PACKAGE,
                                  "GUI_ADAPTER_ARTIFACT_INVENTORY_v0.4.txt")
    if os.path.exists(inventory_path):
        with open(inventory_path) as handle:
            for line in handle:
                if line.startswith("  ") and " bytes" in line:
                    inventory_entries += 1

    print("ACTUAL_PACKAGE_FILE_COUNT = %d" % actual_files)
    print("SHA_LEDGER_ENTRY_COUNT = %d" % len(recorded))
    print("ARTIFACT_INVENTORY_ENTRY_COUNT = %d" % inventory_entries)
    print("PACKAGE_FILES_COVERABLE = %d" % len(present))
    print("MISMATCH = %d %s" % (len(mismatched), mismatched or ""))
    print("MISSING = %d %s" % (len(missing), missing or ""))
    print("UNEXPECTED = %d %s" % (len(unlisted), unlisted or ""))
    print("PATH_SET_DIFFERENCE = %d" % (len(missing) + len(unlisted)))
    print("DUPLICATE_SHA_ENTRY_COUNT = %d" % duplicate_entries)
    print("LEDGER_SELF_INCLUSION = %d" % self_inclusion)
    print("CASE_FOLD_COLLISION_COUNT = %d %s" % (len(case_hits),
                                                 case_hits or ""))
    print("NORMALIZED_PATH_COLLISION_COUNT = %d %s" % (len(norm_hits),
                                                       norm_hits or ""))
    print("RUNTIME_SCRATCH_PRESENT = %d %s" % (len(scratch), scratch or ""))
    ok = not (mismatched or missing or unlisted or duplicate_entries
              or self_inclusion or case_hits or norm_hits or scratch)
    # the inventory covers every file except itself and the ledger
    inventory_consistent = (inventory_entries == 0
                            or inventory_entries == actual_files - 1)
    print("INVENTORY_CONSISTENT = %s (%d entries vs %d files - 1)"
          % ("YES" if inventory_consistent else "NO", inventory_entries,
             actual_files))
    ok = ok and inventory_consistent
    print("PACKAGE_SHA = %s" % ("%d/%d" % (len(recorded), len(present))
                                if ok else "MISMATCH"))
    print("ARTIFACT_INTEGRITY = " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv):
    if "--verify" in argv:
        return verify()
    return write()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
