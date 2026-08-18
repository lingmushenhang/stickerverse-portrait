"""GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.3 reference implementation.

Remediates REMOTE_PUSH_UNDERCOUNT and COUNTER_SCOPE_AMBIGUITY (Gate 8):

- A remote push may be authorized, but it may NEVER be counted as zero
  external writes. If REMOTE_PUSH_COUNT > 0 (or a remote branch was created),
  EXTERNAL_WRITE_COUNT must be >= that activity.
- EXTERNAL_WRITE_SCOPE is a single canonical constant. Any narrowed,
  re-worded, or "mission-scope-only" scope string fails validation as
  COUNTER_SCOPE_AMBIGUITY. Scope is not negotiable per mission.
- Authorization state is YES / NO / UNKNOWN and must be PRESERVED: the
  validator never coerces UNKNOWN into YES or NO.

Pure and deterministic. Part of the v0.3 remediation package.
"""

CANONICAL_EXTERNAL_WRITE_SCOPE = (
    "ANY_BYTES_LEAVING_THE_LOCAL_CONTAINER:"
    "REMOTE_PUSH|REMOTE_BRANCH_CREATE|UPLOAD|API_WRITE|MESSAGE_SEND|"
    "PUBLICATION"
)

REQUIRED_METRICS = ("LOCAL_FILE_WRITE_COUNT", "LOCAL_COMMIT_COUNT",
                    "REMOTE_PUSH_COUNT", "REMOTE_BRANCH_CREATE_COUNT",
                    "EXTERNAL_WRITE_COUNT", "EXTERNAL_WRITE_SCOPE")

AUTHORIZATION_STATES = ("YES", "NO", "UNKNOWN")


def validate_metrics(metrics):
    """Validate one write-accounting report. Returns a list of violation
    codes (empty list = valid). Never mutates the input.
    """
    violations = []
    if not isinstance(metrics, dict):
        return ["MALFORMED_METRICS"]
    for key in REQUIRED_METRICS:
        if key not in metrics:
            violations.append("MISSING_METRIC:" + key)
    if violations:
        return violations
    for key in REQUIRED_METRICS:
        if key == "EXTERNAL_WRITE_SCOPE":
            continue
        value = metrics[key]
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            violations.append("MALFORMED_METRIC:" + key)
    if violations:
        return violations
    remote_activity = (metrics["REMOTE_PUSH_COUNT"]
                       + metrics["REMOTE_BRANCH_CREATE_COUNT"])
    if remote_activity > 0 and \
            metrics["EXTERNAL_WRITE_COUNT"] < remote_activity:
        violations.append("REMOTE_PUSH_UNDERCOUNT")
    if metrics["EXTERNAL_WRITE_SCOPE"] != CANONICAL_EXTERNAL_WRITE_SCOPE:
        violations.append("COUNTER_SCOPE_AMBIGUITY")
    return violations


def normalize_authorization(state):
    """Return the authorization state unchanged if valid; UNKNOWN is a real,
    preservable state and is never coerced. Invalid input -> "UNKNOWN"
    (fail closed toward uncertainty, never toward YES).
    """
    if state in AUTHORIZATION_STATES:
        return state
    return "UNKNOWN"
