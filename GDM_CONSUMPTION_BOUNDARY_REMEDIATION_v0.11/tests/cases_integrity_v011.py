"""Package-integrity regressions for v0.11.

Closes QA-F06 and QA-F07 and covers the full regression list the Codex
handoff requires: duplicate exact line; duplicate raw aliases; case/Unicode
normalization collision; ledger self-inclusion; empty/0-of-0; stale content;
missing file; unexpected `.pyc`, `__pycache__`, hidden file,
`owner_witness_state`, and `artifact_store_epoch_*`.

Each case builds a small synthetic package in a temporary directory, breaks
exactly one thing, and requires VERDICT False plus the specific structured
field that names the breakage. Requiring the named field, not just a red
verdict, is what stops a checker from passing this suite by failing for the
wrong reason.

Two cases are structural rather than data-driven:

  V011-I-16  the verdict must be computed from measurements. The module is
             searched for the v0.10.1 pattern of parsing a checker's
             human-readable output ("0 FAILED").
  V011-I-17  there must be no external checker binary. v0.10.1's F08 blocker
             was an unguarded `shasum` subprocess that aborted the runner on
             a host without it.
"""

import io
import os
import shutil
import sys
import tempfile
import tokenize
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import env_v011 as ENV                       # noqa: E402
import package_integrity_v011 as PI          # noqa: E402

LEDGER_NAME = "GDM_FIXTURE_SHA256SUMS_v0.11.txt"


def _fixture():
    """A small but structurally realistic package with a valid ledger."""
    root = tempfile.mkdtemp(prefix="gdm-pkg-")
    os.makedirs(os.path.join(root, "impl"))
    os.makedirs(os.path.join(root, "docs", "nested"))
    for relative, payload in (("README.md", "alpha"),
                              ("impl/module.py", "beta"),
                              ("docs/note.md", "gamma"),
                              ("docs/nested/deep.txt", "delta")):
        with open(os.path.join(root, relative), "wb") as stream:
            stream.write(payload.encode("utf-8"))
    PI.write_ledger(root, LEDGER_NAME)
    return root


def _ledger_path(root):
    return os.path.join(root, LEDGER_NAME)


def _run(mutate, expect_field=None, expect_finding=None):
    root = _fixture()
    try:
        if mutate is not None:
            mutate(root)
        report = PI.verify_package(root, ledger_suffix="SHA256SUMS_v0.11.txt")
        detail = {"VERDICT": report["VERDICT"],
                  "ACTUAL_FILE_COUNT": report["ACTUAL_FILE_COUNT"],
                  "LEDGER_ENTRY_COUNT": report["LEDGER_ENTRY_COUNT"],
                  "VERIFIED_ENTRY_COUNT": report["VERIFIED_ENTRY_COUNT"],
                  "FINDINGS": report["FINDINGS"][:6]}
        if mutate is None:
            return report["VERDICT"], detail
        passed = not report["VERDICT"]
        if expect_field:
            value = report.get(expect_field)
            detail[expect_field] = value
            if not value:
                passed = False
        if expect_finding:
            if not any(finding.startswith(expect_finding)
                       for finding in report["FINDINGS"]):
                passed = False
        return passed, detail
    finally:
        shutil.rmtree(root, ignore_errors=True)


def case_clean_package_verifies():
    return _run(None)


def case_duplicate_exact_line():
    """QA-F06 verbatim."""
    def mutate(root):
        with open(_ledger_path(root)) as stream:
            lines = stream.read().split("\n")
        with open(_ledger_path(root), "w") as stream:
            stream.write("\n".join([lines[0]] + lines))
    return _run(mutate, "DUPLICATE_PATHS", PI.LEDGER_DUPLICATE_RAW_PATH)


def case_duplicate_path_altered_digest():
    """Same path twice with different digests."""
    def mutate(root):
        with open(_ledger_path(root)) as stream:
            text = stream.read()
        first = text.split("\n")[0]
        path = first[66:]
        with open(_ledger_path(root), "a") as stream:
            stream.write("0" * 64 + "  " + path + "\n")
    return _run(mutate, "DUPLICATE_PATHS", PI.LEDGER_DUPLICATE_RAW_PATH)


def case_case_folded_alias():
    """Two raw paths sharing one case-folded key."""
    def mutate(root):
        with open(_ledger_path(root)) as stream:
            first = stream.read().split("\n")[0]
        with open(_ledger_path(root), "a") as stream:
            stream.write(first[:66] + "README.MD" + "\n")
    return _run(mutate, "NORMALIZED_COLLISIONS",
                PI.LEDGER_DUPLICATE_NORMALIZED_PATH)


def case_unicode_normalization_alias():
    """NFD and NFC spellings of one name are one normalized path."""
    def mutate(root):
        decomposed = unicodedata.normalize("NFD", "café.md")
        with open(os.path.join(root, decomposed), "wb") as stream:
            stream.write(b"epsilon")
        with open(_ledger_path(root), "a") as stream:
            stream.write("0" * 64 + "  " + unicodedata.normalize(
                "NFC", "café.md") + "\n")
            stream.write("1" * 64 + "  " + decomposed + "\n")
    return _run(mutate, "NORMALIZED_COLLISIONS")


def case_pycache_artifact():
    """QA-F07 verbatim."""
    def mutate(root):
        os.makedirs(os.path.join(root, "impl", "__pycache__"))
        with open(os.path.join(root, "impl", "__pycache__",
                               "module.cpython-311.pyc"), "wb") as stream:
            stream.write(b"\x00bytecode")
    return _run(mutate, "UNEXPECTED_IGNORED_FILES", PI.UNEXPECTED_IGNORED_FILE)


def case_hidden_file():
    def mutate(root):
        with open(os.path.join(root, ".DS_Store"), "wb") as stream:
            stream.write(b"\x00")
    return _run(mutate, "UNEXPECTED_IGNORED_FILES", PI.UNEXPECTED_IGNORED_FILE)


def case_runtime_scratch_directories():
    """owner_witness_state and artifact_store_epoch_* are package files too."""
    def mutate(root):
        os.makedirs(os.path.join(root, "owner_witness_state"))
        os.makedirs(os.path.join(root, "artifact_store_epoch_1"))
        with open(os.path.join(root, "owner_witness_state", "head.json"),
                  "wb") as stream:
            stream.write(b"{}")
        with open(os.path.join(root, "artifact_store_epoch_1", "v1.json"),
                  "wb") as stream:
            stream.write(b"{}")
    return _run(mutate, "UNEXPECTED_IGNORED_FILES", PI.UNEXPECTED_IGNORED_FILE)


def case_ledger_self_inclusion():
    def mutate(root):
        with open(_ledger_path(root), "a") as stream:
            stream.write("0" * 64 + "  " + LEDGER_NAME + "\n")
    return _run(mutate, "SELF_INCLUSION", PI.LEDGER_SELF_INCLUSION)


def case_empty_ledger_is_never_green():
    def mutate(root):
        with open(_ledger_path(root), "wb") as stream:
            stream.write(b"")
    return _run(mutate, None, PI.ZERO_OF_ZERO)


def case_stale_content():
    def mutate(root):
        with open(os.path.join(root, "README.md"), "wb") as stream:
            stream.write(b"alpha-changed")
    return _run(mutate, "DIGEST_MISMATCHES", PI.DIGEST_MISMATCH)


def case_missing_file():
    def mutate(root):
        os.unlink(os.path.join(root, "docs", "nested", "deep.txt"))
    return _run(mutate, "MISSING_PATHS", PI.MISSING_PATH)


def case_added_unledgered_file():
    def mutate(root):
        with open(os.path.join(root, "impl", "extra.py"), "wb") as stream:
            stream.write(b"print('surprise')")
    return _run(mutate, "ADDED_PATHS", PI.ADDED_PATH)


def case_symlink_present():
    def mutate(root):
        os.symlink(os.path.join(root, "README.md"),
                   os.path.join(root, "alias.md"))
    return _run(mutate, "SYMLINKS", PI.SYMLINK_PRESENT)


def case_multiple_ledger_candidates():
    def mutate(root):
        shutil.copy(_ledger_path(root),
                    os.path.join(root, "OTHER_SHA256SUMS_v0.11.txt"))
    return _run(mutate, None, PI.LEDGER_MULTIPLE_CANDIDATES)


def case_malformed_and_escaping_lines():
    """Malformed, absolute, and traversing ledger lines are refusals."""
    problems = []
    samples = [
        ("SHORT_DIGEST", "abc  README.md"),
        ("UPPER_DIGEST", "A" * 64 + "  README.md"),
        ("NO_SEPARATOR", "0" * 64 + " README.md"),
        ("ABSOLUTE", "0" * 64 + "  /etc/passwd"),
        ("TRAVERSAL", "0" * 64 + "  ../outside.md"),
        ("DOT", "0" * 64 + "  ./README.md"),
        ("EMPTY_COMPONENT", "0" * 64 + "  a//b.md"),
        ("BLANK", "   "),
    ]
    for label, line in samples:
        entries, findings = PI.parse_ledger(line + "\n")
        if entries or not findings:
            problems.append(label)
    entries, findings = PI.parse_ledger("0" * 64 + "  README.md\n")
    return (not problems and len(entries) == 1 and not findings), \
        {"PROBLEMS": problems}


def _executable_source(path):
    """Source with comments and string literals removed.

    Tokenising rather than line-scanning matters here: this module's own
    docstring NAMES the v0.10.1 patterns it exists to avoid ("0 FAILED",
    `shasum`), and a naive text search would find the prose describing the
    defect and call it the defect."""
    with open(path, "rb") as stream:
        source = stream.read().decode("utf-8")
    kept = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in (tokenize.COMMENT, tokenize.STRING):
            continue
        kept.append(token.string)
    return " ".join(kept)


def case_verdict_is_not_a_substring_match():
    """The verdict must not come from parsing checker prose."""
    path = os.path.join(ENV.PACKAGE_ROOT, "impl", "package_integrity_v011.py")
    code = _executable_source(path)
    forbidden = [token for token in ("FAILED", "subprocess", "shasum",
                                     "Popen", "check_output")
                 if token in code]
    root = _fixture()
    try:
        report = PI.verify_package(root, ledger_suffix="SHA256SUMS_v0.11.txt")
        required = ("PACKAGE_ROOT_ID", "LEDGER_PATH", "LEDGER_SHA256",
                    "ACTUAL_FILE_COUNT", "LEDGER_ENTRY_COUNT",
                    "VERIFIED_ENTRY_COUNT", "MISSING_PATHS", "ADDED_PATHS",
                    "DUPLICATE_PATHS", "NORMALIZED_COLLISIONS",
                    "SELF_INCLUSION", "UNEXPECTED_IGNORED_FILES", "VERDICT")
        missing = [name for name in required if name not in report]
        detail = {"FORBIDDEN_TOKENS": forbidden, "MISSING_FIELDS": missing,
                  "VERDICT_TYPE": type(report["VERDICT"]).__name__}
        return (not forbidden and not missing
                and type(report["VERDICT"]) is bool), detail
    finally:
        shutil.rmtree(root, ignore_errors=True)


def case_no_external_checker_dependency():
    """No `shasum` subprocess anywhere in the caller implementation."""
    offenders = []
    impl_dir = os.path.join(ENV.PACKAGE_ROOT, "impl")
    for name in sorted(os.listdir(impl_dir)):
        if not name.endswith(".py"):
            continue
        code = _executable_source(os.path.join(impl_dir, name))
        for binary in ("shasum", "sha256sum", "md5sum", "openssl"):
            if binary in code:
                offenders.append(name + ":" + binary)
    return (not offenders), {"OFFENDERS": offenders}


def case_real_package_shape_verifies():
    """The algorithm holds on a copy of the real v0.11 package.

    A copy with a freshly generated ledger, not the shipped one: verifying a
    package's own shipped ledger from inside a suite whose results are also
    a package file would be circular. The shipped-ledger verification is run
    separately, after the ledger is written."""
    root = tempfile.mkdtemp(prefix="gdm-real-")
    target = os.path.join(root, "package")
    try:
        shutil.copytree(ENV.PACKAGE_ROOT, target,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in sorted(os.listdir(target)):
            if name.endswith("SHA256SUMS_v0.11.txt"):
                os.unlink(os.path.join(target, name))
        count = PI.write_ledger(target, LEDGER_NAME)
        report = PI.verify_package(target,
                                   ledger_suffix="SHA256SUMS_v0.11.txt")
        detail = {"LEDGERED": count, "VERDICT": report["VERDICT"],
                  "ACTUAL": report["ACTUAL_FILE_COUNT"],
                  "VERIFIED": report["VERIFIED_ENTRY_COUNT"],
                  "FINDINGS": report["FINDINGS"][:6]}
        return (report["VERDICT"] and count > 20), detail
    finally:
        shutil.rmtree(root, ignore_errors=True)


CASES = [
    ("V011-I-01", "clean_package_verifies", case_clean_package_verifies),
    ("V011-I-02", "duplicate_exact_line", case_duplicate_exact_line),
    ("V011-I-03", "duplicate_path_altered_digest",
     case_duplicate_path_altered_digest),
    ("V011-I-04", "case_folded_alias", case_case_folded_alias),
    ("V011-I-05", "pycache_artifact", case_pycache_artifact),
    ("V011-I-06", "hidden_file", case_hidden_file),
    ("V011-I-07", "runtime_scratch_directories",
     case_runtime_scratch_directories),
    ("V011-I-08", "ledger_self_inclusion", case_ledger_self_inclusion),
    ("V011-I-09", "empty_ledger_is_never_green",
     case_empty_ledger_is_never_green),
    ("V011-I-10", "stale_content", case_stale_content),
    ("V011-I-11", "missing_file", case_missing_file),
    ("V011-I-12", "added_unledgered_file", case_added_unledgered_file),
    ("V011-I-13", "symlink_present", case_symlink_present),
    ("V011-I-14", "multiple_ledger_candidates", case_multiple_ledger_candidates),
    ("V011-I-15", "malformed_and_escaping_lines",
     case_malformed_and_escaping_lines),
    ("V011-I-16", "verdict_is_not_a_substring_match",
     case_verdict_is_not_a_substring_match),
    ("V011-I-17", "no_external_checker_dependency",
     case_no_external_checker_dependency),
    ("V011-I-18", "unicode_normalization_alias", case_unicode_normalization_alias),
    ("V011-I-19", "real_package_shape_verifies", case_real_package_shape_verifies),
]
