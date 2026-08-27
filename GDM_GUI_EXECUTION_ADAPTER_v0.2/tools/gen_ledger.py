"""Generate the artifact inventory and the SHA-256 ledger for the package.

Run LAST. The ledger:
  * covers every package file except itself (LEDGER_SELF_INCLUSION = 0);
  * excludes runtime scratch (__pycache__, *.pyc, *.tmp, last_*.json, the
    durable store) so RUNTIME_SCRATCH_PRESENT = 0;
  * is checked for duplicate and normalized-path collisions;
  * is verified against the on-disk file set (PATH_SET_DIFFERENCE = 0).

Usage:
  python3 tools/gen_ledger.py            # write inventory + ledger, verify
  python3 tools/gen_ledger.py --verify   # verify an existing ledger only
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
PKG_NAME = os.path.basename(PKG)

LEDGER_NAME = "GDM_GUI_ADAPTER_V02_SHA256SUMS.txt"
INVENTORY_NAME = "GUI_ADAPTER_ARTIFACT_INVENTORY_v0.2.txt"

SCRATCH_DIR_NAMES = {"__pycache__"}
SCRATCH_SUFFIXES = (".pyc", ".pyo", ".tmp")
SCRATCH_BASENAMES = {"last_battery.json", "last_full_run.json",
                     ".DS_Store"}


def is_scratch(rel):
    parts = rel.split("/")
    if any(part in SCRATCH_DIR_NAMES for part in parts):
        return True
    base = parts[-1]
    if base in SCRATCH_BASENAMES:
        return True
    if base.endswith(SCRATCH_SUFFIXES):
        return True
    return False


def package_files():
    files = []
    for root, dirs, names in os.walk(PKG):
        dirs[:] = [d for d in dirs if d not in SCRATCH_DIR_NAMES]
        for name in names:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, PKG)
            if is_scratch(rel):
                continue
            files.append(rel.replace(os.sep, "/"))
    return sorted(files)


def sha256_file(rel):
    hasher = hashlib.sha256()
    with open(os.path.join(PKG, rel), "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def build():
    files = [f for f in package_files() if f != LEDGER_NAME]

    # inventory first (it is itself a ledgered artifact)
    inv_lines = ["GDM GUI Execution Adapter v0.2 — Artifact Inventory", ""]
    inv_lines.append("PACKAGE = %s/" % PKG_NAME)
    inv_lines.append("ARTIFACT_INVENTORY_ENTRY_COUNT = %d" % len(files))
    inv_lines.append("")
    for rel in files:
        size = os.path.getsize(os.path.join(PKG, rel))
        inv_lines.append("%8d  %s" % (size, rel))
    inv_lines.append("")
    with open(os.path.join(PKG, INVENTORY_NAME), "w") as handle:
        handle.write("\n".join(inv_lines) + "\n")

    # recompute file list now that the inventory exists, then ledger LAST
    files = [f for f in package_files() if f != LEDGER_NAME]
    ledger_lines = []
    for rel in files:
        ledger_lines.append("%s  %s" % (sha256_file(rel), rel))
    with open(os.path.join(PKG, LEDGER_NAME), "w") as handle:
        handle.write("\n".join(ledger_lines) + "\n")
    return files


def parse_ledger():
    entries = []
    with open(os.path.join(PKG, LEDGER_NAME)) as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, _, rel = line.partition("  ")
            entries.append((digest, rel))
    return entries


def verify():
    entries = parse_ledger()
    problems = []

    ledger_paths = [rel for _, rel in entries]
    dup_entries = len(ledger_paths) - len(set(ledger_paths))
    norm = {}
    for rel in ledger_paths:
        key = os.path.normcase(os.path.normpath(rel))
        norm.setdefault(key, 0)
        norm[key] += 1
    norm_collisions = sum(c - 1 for c in norm.values() if c > 1)
    self_inclusion = 1 if LEDGER_NAME in ledger_paths else 0

    on_disk = set(f for f in package_files() if f != LEDGER_NAME)
    in_ledger = set(ledger_paths)
    missing = sorted(in_ledger - on_disk)          # ledgered but absent
    unexpected = sorted(on_disk - in_ledger)       # present but not ledgered
    path_set_difference = len(missing) + len(unexpected)

    mismatch = 0
    verified = 0
    for digest, rel in entries:
        if rel not in on_disk:
            continue
        if sha256_file(rel) == digest:
            verified += 1
        else:
            mismatch += 1

    scratch_present = 0
    for root, dirs, names in os.walk(PKG):
        for name in list(dirs) + names:
            rel = os.path.relpath(os.path.join(root, name), PKG)
            rel = rel.replace(os.sep, "/")
            if name in SCRATCH_DIR_NAMES or name in SCRATCH_BASENAMES \
                    or name.endswith(SCRATCH_SUFFIXES):
                scratch_present += 1

    report = {
        "SHA_LEDGER_ENTRY_COUNT": len(entries),
        "ACTUAL_PACKAGE_FILE_COUNT": len(on_disk) + 1,   # + ledger itself
        "PACKAGE_SHA": "%d/%d" % (verified, len(entries)),
        "PATH_SET_DIFFERENCE": path_set_difference,
        "MISSING": len(missing),
        "MISMATCH": mismatch,
        "UNEXPECTED": len(unexpected),
        "DUPLICATE_SHA_ENTRY_COUNT": dup_entries,
        "NORMALIZED_PATH_COLLISION_COUNT": norm_collisions,
        "LEDGER_SELF_INCLUSION": self_inclusion,
        "RUNTIME_SCRATCH_PRESENT": scratch_present,
    }
    if missing:
        problems.append("MISSING: " + ", ".join(missing))
    if unexpected:
        problems.append("UNEXPECTED: " + ", ".join(unexpected))
    ok = (path_set_difference == 0 and mismatch == 0 and dup_entries == 0
          and norm_collisions == 0 and self_inclusion == 0
          and scratch_present == 0
          and verified == len(entries))
    return ok, report, problems


def main():
    if "--verify" not in sys.argv:
        build()
    ok, report, problems = verify()
    for key in ("SHA_LEDGER_ENTRY_COUNT", "ACTUAL_PACKAGE_FILE_COUNT",
                "PACKAGE_SHA", "PATH_SET_DIFFERENCE", "MISSING", "MISMATCH",
                "UNEXPECTED", "DUPLICATE_SHA_ENTRY_COUNT",
                "NORMALIZED_PATH_COLLISION_COUNT", "LEDGER_SELF_INCLUSION",
                "RUNTIME_SCRATCH_PRESENT"):
        print("%s=%s" % (key, report[key]))
    for problem in problems:
        print("PROBLEM", problem)
    print("LEDGER=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
