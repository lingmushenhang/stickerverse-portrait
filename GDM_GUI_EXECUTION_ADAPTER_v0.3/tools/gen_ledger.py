"""Generate the v0.3 artifact inventory and the SHA-256 ledger.

Run LAST, after every other package file is final and all runtime scratch
(__pycache__, *.pyc, last_*.json) has been removed.

Two products, both over the same described set = every package file EXCEPT the
ledger itself (the inventory includes itself; the ledger includes the inventory
but excludes itself, exactly as the v0.2 package did):

  1. GUI_ADAPTER_ARTIFACT_INVENTORY_v0.3.txt — sorted POSIX relpaths, one per
     line, of the described set.
  2. GDM_GUI_ADAPTER_V03_SHA256SUMS.txt — `<sha256>  <relpath>` lines, sorted,
     over the described set (standard sha256sum format).

Integrity: ARTIFACT_INVENTORY_ENTRY_COUNT == SHA_LEDGER_ENTRY_COUNT, the two
path sets are identical (PATH_SET_DIFFERENCE == 0), and
ACTUAL_PACKAGE_FILE_COUNT == entry_count + 1 (the ledger).
"""

import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)

INVENTORY_NAME = "GUI_ADAPTER_ARTIFACT_INVENTORY_v0.3.txt"
LEDGER_NAME = "GDM_GUI_ADAPTER_V03_SHA256SUMS.txt"

SCRATCH = ("__pycache__",)


def all_files():
    files = []
    for root, dirs, names in os.walk(PKG):
        dirs[:] = [d for d in dirs if d not in SCRATCH]
        for n in names:
            if n.endswith(".pyc") or n.startswith("last_"):
                continue
            rel = os.path.relpath(os.path.join(root, n), PKG)
            files.append(rel.replace(os.sep, "/"))
    return sorted(files)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    # described set = everything except the ledger (which does not exist yet,
    # or is being regenerated). The inventory is part of the described set.
    present = [f for f in all_files() if f != LEDGER_NAME]
    described = sorted(set(present) | {INVENTORY_NAME})

    # 1. write the inventory (now it exists on disk and is part of described)
    inv_path = os.path.join(PKG, INVENTORY_NAME)
    with open(inv_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(described) + "\n")

    # 2. hash the described set (all now on disk) and write the ledger
    lines = []
    for rel in described:
        lines.append("%s  %s" % (sha256(os.path.join(PKG, rel)), rel))
    led_path = os.path.join(PKG, LEDGER_NAME)
    with open(led_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # 3. integrity self-check
    on_disk = [f for f in all_files()]                 # includes ledger now
    actual_count = len(on_disk)
    inv_entries = described
    led_entries = [ln.split("  ", 1)[1] for ln in lines]
    path_diff = set(inv_entries) ^ set(led_entries)
    print("ACTUAL_PACKAGE_FILE_COUNT=%d" % actual_count)
    print("ARTIFACT_INVENTORY_ENTRY_COUNT=%d" % len(inv_entries))
    print("SHA_LEDGER_ENTRY_COUNT=%d" % len(led_entries))
    print("PATH_SET_DIFFERENCE=%d" % len(path_diff))
    print("LEDGER_EXCLUDES_SELF=%s" % ("YES" if LEDGER_NAME not in led_entries
                                       else "NO"))
    ok = (len(inv_entries) == len(led_entries)
          and len(path_diff) == 0
          and actual_count == len(led_entries) + 1
          and LEDGER_NAME not in led_entries)
    print("LEDGER_INTEGRITY=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
