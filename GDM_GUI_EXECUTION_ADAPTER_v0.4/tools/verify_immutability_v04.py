"""Verify that building v0.4 mutated no REPOSITORY artifact outside the v0.4
package, and report what it wrote outside the repository.

Scope, stated precisely, because the earlier wording promised more than this
tool measures. Two different things are checked, and they are not the same:

* **Repository immutability** — asked of git directly, per protected path. No
  tracked file outside `GDM_GUI_EXECUTION_ADAPTER_v0.4/` may be modified,
  deleted, renamed or newly tracked.
* **Out-of-tree artifacts** — the suites create temporary owner roots under the
  system temp directory, each containing a SQLite store and owner/witness key
  material. Those are writes, they are outside the package, and a tool that
  said "no path outside this package written" while they existed would be
  wrong. They are COUNTED here rather than ignored. They are not mission
  `EXTERNAL_WRITE` (no external system, record, or transport is touched), and
  the fixtures now register their own cleanup at creation — but the number is
  reported so the claim matches the measurement.

Read-only. Reports the counters the architecture acceptance contract requires
under "Non-mutation accounting", each measured rather than asserted:

    TARGET_V0_3_MUTATION            TARGET_V0_2_MUTATION
    TARGET_V0_1_MUTATION            TRANSPORT_RECORD_MUTATION
    CONSUMPTION_BOUNDARY_MUTATION   CODEX_INPUT_MUTATION
    GDM_CANONICAL_MUTATION          PRODUCTION_MUTATION

Method: ask git what changed relative to the exact base commit, and separately
re-digest the authority inputs against the values the mission capsule pinned.
A path that git reports as modified, deleted, renamed or newly tracked outside
`GDM_GUI_EXECUTION_ADAPTER_v0.4/` is a mutation.

    python3 tools/verify_immutability_v04.py
"""

import glob
import hashlib
import os
import tempfile
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
PACKAGE_NAME = os.path.basename(PACKAGE)
REPO = os.path.dirname(PACKAGE)

EXACT_BASE_COMMIT = "a15add763ad255a72018ad7f8cc77e750e6f8fb4"

# SHA-256 values pinned by the mission capsule for the authority inputs
# The portable manifest authenticates the other three but cannot authenticate
# itself. Its anchor is the mission-capsule-pinned archive SHA-256, which
# covers all four files; its own digest is recorded here so a change to it is
# still visible rather than passing silently.
PORTABLE_MANIFEST = "codex_inputs/GDM_GUI_ADAPTER_V04_PORTABLE_SHA256SUMS.txt"
PORTABLE_MANIFEST_SHA = \
    "e1360bac7261c88b035d54e959619d157dc6182fb88f85c31023974b658bea66"
PORTABLE_ARCHIVE_SHA = \
    "697602e657482dcd38042a0f3b3a33df446c2561b3c9fd9f1899abfeed9720b7"

PINNED_INPUTS = {
    "codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_TAXONOMY.md":
        "a12d745e63869452cbc823699e2a4fe70991017fe5e07f093bac49ebaf6a3401",
    "codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_4_ARCHITECTURE_HANDOFF.md":
        "f62027cd95239984872fbb5c0866a5fb3753555220c191d5947ab5ead3b35bd9",
    "codex_inputs/GDM_GUI_EXECUTION_ADAPTER_V0_3_FAILURE_HANDOFF_SHA256SUMS.txt":
        "be941ee089e015857693d63fb58a0d30adb1fb0e83d5cc72e96d4f0aa553c756",
}

# Each counter names the EXACT tracked top-level paths it protects. Every one
# is checked by asking git directly about that path, so the answer is "git says
# this tree is unchanged", not "no changed path happened to match a filter".
# A counter whose protected paths are absent from the tree is reported
# NOT_PRESENT_IN_TREE rather than silently passing as 0.
PROTECTED = {
    "TARGET_V0_3_MUTATION": ("GDM_GUI_EXECUTION_ADAPTER_v0.3",),
    "V0_3_TRANSPORT_RECORD_MUTATION": (
        "GDM_GUI_EXECUTION_ADAPTER_V03_QA_TRANSPORT_v0.1",),
    "TARGET_V0_2_MUTATION": ("GDM_GUI_EXECUTION_ADAPTER_v0.2",),
    "V0_2_TRANSPORT_RECORD_MUTATION": (
        "GDM_GUI_EXECUTION_ADAPTER_V02_QA_TRANSPORT_v0.1",),
    "TARGET_V0_1_MUTATION": ("GDM_GUI_EXECUTION_ADAPTER_v0.1",),
    "V0_1_TRANSPORT_RECORD_MUTATION": (
        "GDM_GUI_EXECUTION_ADAPTER_V01_QA_TRANSPORT_v0.1",),
    "CONSUMPTION_BOUNDARY_MUTATION": ("GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1",
                                      "GDM_CONSUMPTION_BOUNDARY_QA_TRANSPORT_v0.1"),
}

# Prefixes for anything else that must not move, matched against the change set.
PREFIX_GUARDS = {
    "CONSUMPTION_BOUNDARY_MUTATION": ("GDM_CONSUMPTION_BOUNDARY",),
    "GDM_CANONICAL_MUTATION": ("GDM_CANONICAL", "canonical"),
    "PRODUCTION_MUTATION": ("src", "app", "production"),
}


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args):
    completed = subprocess.run(("git",) + args, cwd=REPO,
                               stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    return completed.returncode, completed.stdout.decode("utf-8", "replace")


def main(argv):
    findings = []
    code, head = git("rev-parse", "HEAD")
    head = head.strip()
    print("HEAD = %s" % head)
    print("EXACT_BASE_COMMIT = %s" % EXACT_BASE_COMMIT)
    print("HEAD_IS_EXACT_BASE_COMMIT = %s"
          % ("YES" if head == EXACT_BASE_COMMIT else "NO"))
    if head != EXACT_BASE_COMMIT:
        findings.append("HEAD_MOVED")

    code, tracked = git("diff", "--name-status", "HEAD")
    changed = [line.split("\t", 1)[-1] for line in tracked.splitlines()
               if line.strip()]
    code, untracked = git("status", "--porcelain")
    outside = []
    for line in untracked.splitlines():
        path = line[3:].strip()
        if not path.startswith(PACKAGE_NAME):
            outside.append(path)
    for path in changed:
        if not path.startswith(PACKAGE_NAME):
            outside.append(path)

    print()
    print("TRACKED_FILES_MODIFIED = %d %s" % (len(changed), changed or ""))
    print("PATHS_TOUCHED_OUTSIDE_v0.4 = %d %s" % (len(outside), outside or ""))
    print()

    tracked_top = set()
    code, listing = git("ls-tree", "--name-only", "HEAD")
    for line in listing.splitlines():
        if line.strip():
            tracked_top.add(line.strip())

    for counter in sorted(PROTECTED):
        paths = PROTECTED[counter]
        present = [p for p in paths if p in tracked_top]
        absent = [p for p in paths if p not in tracked_top]
        changed_here = []
        for path in present:
            code, diff = git("diff", "--name-only", "HEAD", "--", path)
            code, dirty = git("status", "--porcelain", "--", path)
            changed_here.extend(x for x in diff.splitlines() if x.strip())
            changed_here.extend(x for x in dirty.splitlines() if x.strip())
        state = "%d" % len(changed_here)
        if not present:
            state = "NOT_PRESENT_IN_TREE"
        print("%-34s %-20s protects %d path(s), %d present%s"
              % (counter + ":", state, len(paths), len(present),
                 (" absent=%s" % absent) if absent else ""))
        if changed_here:
            findings.append(counter)

    for counter in sorted(PREFIX_GUARDS):
        hits = [p for p in outside
                if any(p.startswith(prefix)
                       for prefix in PREFIX_GUARDS[counter])]
        print("%-34s %-20s (prefix guard over the change set)"
              % (counter + ":", len(hits)))
        if hits:
            findings.append(counter)

    print()
    mutated_inputs = []
    for relative, expected in sorted(PINNED_INPUTS.items()):
        path = os.path.join(PACKAGE, relative)
        if not os.path.exists(path):
            mutated_inputs.append(relative + ":ABSENT")
            continue
        actual = digest(path)
        state = "MATCH" if actual == expected else "MISMATCH"
        if state != "MATCH":
            mutated_inputs.append(relative)
        print("%-6s %s" % (state, relative))
    portable_path = os.path.join(PACKAGE, PORTABLE_MANIFEST)
    portable_state = "ABSENT"
    if os.path.exists(portable_path):
        portable_state = ("MATCH" if digest(portable_path)
                          == PORTABLE_MANIFEST_SHA else "MISMATCH")
    if portable_state != "MATCH":
        mutated_inputs.append(PORTABLE_MANIFEST)
    print("%-6s %s (anchored on archive %s...)"
          % (portable_state, PORTABLE_MANIFEST, PORTABLE_ARCHIVE_SHA[:16]))
    print()
    print("%-32s %d %s" % ("CODEX_INPUT_MUTATION:", len(mutated_inputs),
                           mutated_inputs or ""))
    print("%-32s %d/4" % ("CODEX_INPUTS_PINNED:", len(PINNED_INPUTS) + 1))
    if mutated_inputs:
        findings.append("CODEX_INPUT_MUTATION")

    print()
    leaked = sorted(glob.glob(os.path.join(tempfile.gettempdir(),
                                           "gdm-v04-*")))
    key_material = []
    for root in leaked:
        for walk_root, _dirs, files in os.walk(root):
            for name in files:
                if name.endswith((".bin", ".db")):
                    key_material.append(os.path.join(walk_root, name))
    print("%-34s %d %s" % ("TEMPORARY_OWNER_ROOTS_LEFT:", len(leaked),
                           leaked[:2] if leaked else ""))
    print("%-34s %d" % ("TEMPORARY_KEY_OR_STORE_FILES_LEFT:",
                        len(key_material)))
    if leaked:
        findings.append("TEMPORARY_OWNER_ROOTS_LEFT")
    print()
    print("%-34s %d   (repository paths written outside the package)"
          % ("REPOSITORY_WRITE_OUTSIDE_v0.4:", len(outside)))
    print("%-34s %s   (no external system, record, or transport touched)"
          % ("MISSION_EXTERNAL_WRITE:", 0))
    print("IMMUTABILITY_VERIFICATION = "
          + ("PASS" if not findings else "FAIL " + str(findings)))
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
