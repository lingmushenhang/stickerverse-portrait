"""Package integrity measurement for v0.11. REFERENCE_PROCESS_ONLY.

Closes QA-F06, QA-F07 and RC-05 (INCOMPLETE_FILESYSTEM_INTEGRITY_MEASUREMENT),
and implements the eight-step algorithm the Codex handoff specifies verbatim
in "Task 5 -- Integrity-guard correction contract".

The two v0.10.1 false greens came from the same mistake in different clothes:
the guard measured a CURATED VIEW of the package instead of the package.

  * QA-F06: an exact duplicate ledger line verified the same file twice and
    the count still read 29/29 OK, 0 FAILED. Counting verifications is not
    counting files.
  * QA-F07: `__pycache__/x.pyc` appeared in the package and the verdict stayed
    green, because the walk removed `__pycache__` from `os.walk` before
    comparing path sets. `.gitignore` is a convenience for humans, never an
    authorization to omit evidence.

So this module:

  * walks the real filesystem, consulting neither Git nor `.gitignore`;
  * parses the ledger strictly BEFORE hashing anything, and rejects duplicate
    raw paths and duplicate normalized/case-folded paths;
  * compares two complete SETS for exact equality and one-to-one cardinality,
    rather than counting successful checks;
  * computes every digest with `hashlib` -- there is no `shasum` subprocess to
    be missing (the v0.10.1 F08 blocker) and no human-readable checker output
    to substring-match;
  * returns a boolean VERDICT derived from structured measurements, never
    from a string such as "0 FAILED".

`0/0` is never green. An empty ledger, an unparsable ledger, or a package with
no files is a FAIL with a named reason.
"""

import hashlib
import os
import unicodedata

LEDGER_ABSENT = "LEDGER_ABSENT"
LEDGER_MULTIPLE_CANDIDATES = "LEDGER_MULTIPLE_CANDIDATES"
LEDGER_IS_SYMLINK = "LEDGER_IS_SYMLINK"
LEDGER_UNREADABLE = "LEDGER_UNREADABLE"
LEDGER_EMPTY = "LEDGER_EMPTY"
LEDGER_LINE_MALFORMED = "LEDGER_LINE_MALFORMED"
LEDGER_DUPLICATE_RAW_PATH = "LEDGER_DUPLICATE_RAW_PATH"
LEDGER_DUPLICATE_NORMALIZED_PATH = "LEDGER_DUPLICATE_NORMALIZED_PATH"
LEDGER_SELF_INCLUSION = "LEDGER_SELF_INCLUSION"
LEDGER_PATH_ESCAPES_ROOT = "LEDGER_PATH_ESCAPES_ROOT"
LEDGER_PATH_INVALID = "LEDGER_PATH_INVALID"
PACKAGE_ROOT_ABSENT = "PACKAGE_ROOT_ABSENT"
PACKAGE_EMPTY = "PACKAGE_EMPTY"
SYMLINK_PRESENT = "SYMLINK_PRESENT"
UNEXPECTED_DIRECTORY = "UNEXPECTED_DIRECTORY"
MISSING_PATH = "MISSING_PATH"
ADDED_PATH = "ADDED_PATH"
DIGEST_MISMATCH = "DIGEST_MISMATCH"
NORMALIZED_COLLISION = "NORMALIZED_COLLISION"
VERIFIED_COUNT_MISMATCH = "VERIFIED_COUNT_MISMATCH"
ZERO_OF_ZERO = "ZERO_OF_ZERO_IS_NEVER_GREEN"
UNEXPECTED_IGNORED_FILE = "UNEXPECTED_IGNORED_FILE"

LEDGER_SUFFIX = "SHA256SUMS_v0.11.txt"

# Names a .gitignore-style policy would conventionally hide. v0.11 does not
# hide them; it reports any that appear so the false green of QA-F07 shows up
# as a NAMED finding rather than as silence.
CONVENTIONALLY_IGNORED = ("__pycache__", ".DS_Store", ".pytest_cache",
                          "owner_witness_state", "artifact_store_epoch_",
                          "reference_ledger", "transport_ledger", "owner_state")
CONVENTIONALLY_IGNORED_SUFFIXES = (".pyc", ".pyo", ".swp", ".orig", ".rej")


def normalize_path(raw):
    """One documented normalization routine. Returns (normalized, key, finding).

    NFC, POSIX separators, no absolute path, no empty component, no `.`/`..`,
    no NUL. `key` is the case-folded form used to catch collisions on
    case-insensitive filesystems."""
    if type(raw) is not str or not raw:
        return None, None, LEDGER_PATH_INVALID + ":EMPTY"
    if "\x00" in raw:
        return None, None, LEDGER_PATH_INVALID + ":NUL"
    text = unicodedata.normalize("NFC", raw)
    text = text.replace("\\", "/")
    if text.startswith("/"):
        return None, None, LEDGER_PATH_INVALID + ":ABSOLUTE"
    components = text.split("/")
    for component in components:
        if component == "":
            return None, None, LEDGER_PATH_INVALID + ":EMPTY_COMPONENT"
        if component == "." or component == "..":
            return None, None, LEDGER_PATH_ESCAPES_ROOT
    return text, text.casefold(), None


def parse_ledger(text):
    """Strict SHA-256 ledger parse. Returns (entries, findings).

    One entry per line: 64 lowercase hex digits, a separator, one relative
    POSIX path. Anything else is a malformed line, not a skipped line."""
    entries = []
    findings = []
    raw_paths = {}
    normalized_keys = {}
    if text is None:
        return [], [LEDGER_UNREADABLE]
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line == "" and index == len(lines) - 1:
            continue                       # exactly one trailing newline
        if not line.strip():
            findings.append(LEDGER_LINE_MALFORMED + ":BLANK:" + str(index + 1))
            continue
        digest = line[:64]
        separator = line[64:66]
        remainder = line[66:]
        if len(line) < 67 or separator not in ("  ", " *") \
                or len(digest) != 64 \
                or any(c not in "0123456789abcdef" for c in digest):
            findings.append(LEDGER_LINE_MALFORMED + ":" + str(index + 1))
            continue
        normalized, key, path_finding = normalize_path(remainder)
        if path_finding:
            findings.append(path_finding + ":" + str(index + 1))
            continue
        if remainder in raw_paths:
            findings.append(LEDGER_DUPLICATE_RAW_PATH + ":" + remainder)
            continue
        if key in normalized_keys:
            findings.append(LEDGER_DUPLICATE_NORMALIZED_PATH + ":" + normalized
                            + "~" + normalized_keys[key])
            continue
        raw_paths[remainder] = index
        normalized_keys[key] = normalized
        entries.append({"DIGEST": digest, "RAW_PATH": remainder,
                        "PATH": normalized, "KEY": key, "LINE": index + 1})
    return entries, findings


def _sha256_file(path):
    hasher = hashlib.sha256()
    with open(path, "rb") as stream:
        while True:
            chunk = stream.read(1 << 20)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def _is_conventionally_ignored(relative_path):
    parts = relative_path.split("/")
    for part in parts:
        for name in CONVENTIONALLY_IGNORED:
            if part == name or part.startswith(name):
                return True
    for suffix in CONVENTIONALLY_IGNORED_SUFFIXES:
        if relative_path.endswith(suffix):
            return True
    return False


def inventory(package_root):
    """Complete filesystem inventory. Returns (files, symlinks, dirs, findings).

    Consults NOTHING but the filesystem. Hidden files, `__pycache__`, `.pyc`,
    runtime scratch, and empty directories are all included -- the whole point
    of QA-F07 is that a curated walk is not a measurement."""
    files, symlinks, directories, findings = {}, [], [], []
    root = os.path.abspath(package_root)
    for current, subdirs, names in os.walk(root, followlinks=False):
        subdirs.sort()
        for name in sorted(subdirs):
            full = os.path.join(current, name)
            relative = os.path.relpath(full, root).replace(os.sep, "/")
            if os.path.islink(full):
                symlinks.append(relative)
            directories.append(relative)
        for name in sorted(names):
            full = os.path.join(current, name)
            relative = os.path.relpath(full, root).replace(os.sep, "/")
            normalized, key, path_finding = normalize_path(relative)
            if path_finding:
                findings.append(path_finding + ":" + relative)
                continue
            if os.path.islink(full):
                # Recorded, never silently followed.
                symlinks.append(normalized)
                continue
            if not os.path.isfile(full):
                findings.append(UNEXPECTED_DIRECTORY + ":" + normalized)
                continue
            files[normalized] = {"KEY": key, "FULL": full}
    return files, symlinks, directories, findings


def find_ledger(package_root, suffix=LEDGER_SUFFIX):
    """Resolve exactly one ledger. Returns (relative_path, findings)."""
    root = os.path.abspath(package_root)
    candidates = []
    for current, _subdirs, names in os.walk(root, followlinks=False):
        for name in sorted(names):
            if name.endswith(suffix):
                full = os.path.join(current, name)
                candidates.append(os.path.relpath(full, root).replace(os.sep, "/"))
    if not candidates:
        return None, [LEDGER_ABSENT]
    if len(candidates) > 1:
        return None, [LEDGER_MULTIPLE_CANDIDATES + ":" + ",".join(sorted(candidates))]
    relative = candidates[0]
    if os.path.islink(os.path.join(root, relative)):
        return None, [LEDGER_IS_SYMLINK]
    return relative, []


def verify_package(package_root, ledger_relative_path=None,
                   ledger_suffix=LEDGER_SUFFIX):
    """The full eight-step measurement.

    Returns a report dict carrying every field the handoff requires, with a
    boolean VERDICT computed from those fields and nothing else."""
    report = {
        "PACKAGE_ROOT_ID": None, "LEDGER_PATH": None, "LEDGER_SHA256": None,
        "ACTUAL_FILE_COUNT": 0, "LEDGER_ENTRY_COUNT": 0,
        "VERIFIED_ENTRY_COUNT": 0, "MISSING_PATHS": [], "ADDED_PATHS": [],
        "DUPLICATE_PATHS": [], "NORMALIZED_COLLISIONS": [],
        "SELF_INCLUSION": False, "UNEXPECTED_IGNORED_FILES": [],
        "SYMLINKS": [], "DIGEST_MISMATCHES": [], "FINDINGS": [],
        "VERDICT": False,
    }
    root = os.path.abspath(package_root)
    if not os.path.isdir(root):
        report["FINDINGS"].append(PACKAGE_ROOT_ABSENT)
        return report
    report["PACKAGE_ROOT_ID"] = hashlib.sha256(
        root.encode("utf-8")).hexdigest()[:16]

    # --- 1 resolve exactly one root and one ledger -------------------------
    if ledger_relative_path is None:
        ledger_relative_path, findings = find_ledger(root, ledger_suffix)
        report["FINDINGS"].extend(findings)
        if ledger_relative_path is None:
            return report
    ledger_full = os.path.join(root, ledger_relative_path)
    if not os.path.isfile(ledger_full) or os.path.islink(ledger_full):
        report["FINDINGS"].append(LEDGER_ABSENT)
        return report
    report["LEDGER_PATH"] = ledger_relative_path
    try:
        report["LEDGER_SHA256"] = _sha256_file(ledger_full)
        with open(ledger_full, "rb") as stream:
            ledger_text = stream.read().decode("utf-8", "strict")
    except Exception:
        report["FINDINGS"].append(LEDGER_UNREADABLE)
        return report

    # --- 2/3 strict parse and normalization --------------------------------
    entries, parse_findings = parse_ledger(ledger_text)
    report["FINDINGS"].extend(parse_findings)
    report["LEDGER_ENTRY_COUNT"] = len(entries)
    report["DUPLICATE_PATHS"] = sorted(
        finding.split(":", 1)[1] for finding in parse_findings
        if finding.startswith(LEDGER_DUPLICATE_RAW_PATH))
    report["NORMALIZED_COLLISIONS"] = sorted(
        finding.split(":", 1)[1] for finding in parse_findings
        if finding.startswith(LEDGER_DUPLICATE_NORMALIZED_PATH))
    if not entries:
        report["FINDINGS"].append(LEDGER_EMPTY)

    ledger_normalized_path, _key, _finding = normalize_path(ledger_relative_path)
    for entry in entries:
        if entry["PATH"] == ledger_normalized_path:
            report["SELF_INCLUSION"] = True
            report["FINDINGS"].append(LEDGER_SELF_INCLUSION)

    # --- 4 complete filesystem inventory -----------------------------------
    files, symlinks, _directories, walk_findings = inventory(root)
    report["FINDINGS"].extend(walk_findings)
    report["SYMLINKS"] = sorted(symlinks)
    if symlinks:
        report["FINDINGS"].append(SYMLINK_PRESENT + ":" + ",".join(sorted(symlinks)))

    # --- 5 exclude exactly the ledger file itself --------------------------
    files.pop(ledger_normalized_path, None)
    report["ACTUAL_FILE_COUNT"] = len(files)
    if not files:
        report["FINDINGS"].append(PACKAGE_EMPTY)

    actual_keys = {}
    for path, record in files.items():
        actual_keys.setdefault(record["KEY"], []).append(path)
    for key, paths in sorted(actual_keys.items()):
        if len(paths) > 1:
            collision = "~".join(sorted(paths))
            report["NORMALIZED_COLLISIONS"].append(collision)
            report["FINDINGS"].append(NORMALIZED_COLLISION + ":" + collision)

    # --- 6 exact set comparison, one-to-one --------------------------------
    ledger_paths = set(entry["PATH"] for entry in entries)
    actual_paths = set(files)
    report["MISSING_PATHS"] = sorted(ledger_paths - actual_paths)
    report["ADDED_PATHS"] = sorted(actual_paths - ledger_paths)
    for path in report["MISSING_PATHS"]:
        report["FINDINGS"].append(MISSING_PATH + ":" + path)
    for path in report["ADDED_PATHS"]:
        report["FINDINGS"].append(ADDED_PATH + ":" + path)
        if _is_conventionally_ignored(path):
            report["UNEXPECTED_IGNORED_FILES"].append(path)
            report["FINDINGS"].append(UNEXPECTED_IGNORED_FILE + ":" + path)

    # --- 8 recompute every digest from actual bytes ------------------------
    verified = 0
    for entry in entries:
        record = files.get(entry["PATH"])
        if record is None:
            continue
        try:
            actual_digest = _sha256_file(record["FULL"])
        except Exception:
            report["DIGEST_MISMATCHES"].append(entry["PATH"])
            report["FINDINGS"].append(DIGEST_MISMATCH + ":" + entry["PATH"])
            continue
        if actual_digest != entry["DIGEST"]:
            report["DIGEST_MISMATCHES"].append(entry["PATH"])
            report["FINDINGS"].append(DIGEST_MISMATCH + ":" + entry["PATH"])
            continue
        verified += 1
    report["VERIFIED_ENTRY_COUNT"] = verified

    # --- 7 verdict from structured measurements only -----------------------
    if report["LEDGER_ENTRY_COUNT"] == 0 or report["ACTUAL_FILE_COUNT"] == 0:
        report["FINDINGS"].append(ZERO_OF_ZERO)
    if verified != report["LEDGER_ENTRY_COUNT"]:
        report["FINDINGS"].append(
            VERIFIED_COUNT_MISMATCH + ":%d/%d"
            % (verified, report["LEDGER_ENTRY_COUNT"]))

    report["VERDICT"] = bool(
        report["LEDGER_ENTRY_COUNT"] > 0
        and report["ACTUAL_FILE_COUNT"] > 0
        and report["LEDGER_ENTRY_COUNT"] == report["ACTUAL_FILE_COUNT"]
        and report["VERIFIED_ENTRY_COUNT"] == report["LEDGER_ENTRY_COUNT"]
        and not report["MISSING_PATHS"]
        and not report["ADDED_PATHS"]
        and not report["DUPLICATE_PATHS"]
        and not report["NORMALIZED_COLLISIONS"]
        and not report["SELF_INCLUSION"]
        and not report["UNEXPECTED_IGNORED_FILES"]
        and not report["SYMLINKS"]
        and not report["DIGEST_MISMATCHES"]
        and not parse_findings
        and not walk_findings)
    return report


def write_ledger(package_root, ledger_relative_path):
    """Generate the ledger for a package, excluding exactly the ledger itself."""
    root = os.path.abspath(package_root)
    files, _symlinks, _dirs, _findings = inventory(root)
    normalized, _key, _finding = normalize_path(ledger_relative_path)
    files.pop(normalized, None)
    lines = []
    for path in sorted(files):
        lines.append(_sha256_file(files[path]["FULL"]) + "  " + path)
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    with open(os.path.join(root, ledger_relative_path), "wb") as stream:
        stream.write(payload)
    return len(lines)
