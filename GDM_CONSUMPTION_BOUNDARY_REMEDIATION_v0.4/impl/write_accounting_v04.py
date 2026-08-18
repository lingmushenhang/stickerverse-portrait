"""GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.4 reference implementation.

RC-06 / F-TRAN-01 / X58 remediation: transport event dimensions are
normalized and compared like-for-like. The v0.3 validator added
REMOTE_PUSH_COUNT + REMOTE_BRANCH_CREATE_COUNT and compared the sum with
EXTERNAL_WRITE_COUNT, so the truthful v0.3 transport tuple
(push=1, branch=1, external=1) was wrongly flagged REMOTE_PUSH_UNDERCOUNT.

v0.4 dimension model (each defined once, never added together blindly):

- REMOTE_PUSH_ATTEMPT_COUNT (optional): authorized push attempts; must be
  >= REMOTE_PUSH_COUNT (an evidenced successful push implies an attempt).
- REMOTE_PUSH_COUNT: successful remote push operations. Each one IS one
  external write event.
- REMOTE_BRANCH_CREATE_COUNT: remote branches created. A branch created BY
  an authorized push is a dimension of that same single push operation and
  is NOT a second external write. Only branches created beyond the push
  count (e.g. via a separate API call) are their own external writes.
- EXTERNAL_WRITE_COUNT: actual external write events in the declared scope.
  Required: >= REMOTE_PUSH_COUNT + max(0, REMOTE_BRANCH_CREATE_COUNT -
  REMOTE_PUSH_COUNT). The truthful v0.3 tuple therefore validates, and a
  push counted as zero external writes is still REMOTE_PUSH_UNDERCOUNT.

The scope constant, UNKNOWN preservation, and all v0.2/v0.3 accounting
behavior are otherwise carried forward unchanged. Pure and deterministic.
The prior transport evidence is never rewritten.
"""

CANONICAL_EXTERNAL_WRITE_SCOPE = (
    "ANY_BYTES_LEAVING_THE_LOCAL_CONTAINER:"
    "REMOTE_PUSH|REMOTE_BRANCH_CREATE|UPLOAD|API_WRITE|MESSAGE_SEND|"
    "PUBLICATION"
)

REQUIRED_METRICS = ("LOCAL_FILE_WRITE_COUNT", "LOCAL_COMMIT_COUNT",
                    "REMOTE_PUSH_COUNT", "REMOTE_BRANCH_CREATE_COUNT",
                    "EXTERNAL_WRITE_COUNT", "EXTERNAL_WRITE_SCOPE")
OPTIONAL_COUNT_METRICS = ("REMOTE_PUSH_ATTEMPT_COUNT",)

AUTHORIZATION_STATES = ("YES", "NO", "UNKNOWN")


def _is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and \
        value >= 0


def validate_metrics(metrics):
    """Validate one write-accounting report. Returns a list of violation
    codes (empty list = valid). Never mutates the input, never rewrites the
    declared evidence."""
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
        if not _is_count(metrics[key]):
            violations.append("MALFORMED_METRIC:" + key)
    for key in OPTIONAL_COUNT_METRICS:
        if key in metrics and not _is_count(metrics[key]):
            violations.append("MALFORMED_METRIC:" + key)
    if violations:
        return violations
    push = metrics["REMOTE_PUSH_COUNT"]
    branch = metrics["REMOTE_BRANCH_CREATE_COUNT"]
    external = metrics["EXTERNAL_WRITE_COUNT"]
    # Attempt dimension: successful pushes imply attempts.
    if "REMOTE_PUSH_ATTEMPT_COUNT" in metrics and \
            metrics["REMOTE_PUSH_ATTEMPT_COUNT"] < push:
        violations.append("PUSH_ATTEMPT_UNDERCOUNT")
    # Normalized external-write floor: one per successful push operation,
    # plus one per branch created OUTSIDE any push operation.
    branch_only_writes = max(0, branch - push)
    if external < push + branch_only_writes:
        violations.append("REMOTE_PUSH_UNDERCOUNT")
    if metrics["EXTERNAL_WRITE_SCOPE"] != CANONICAL_EXTERNAL_WRITE_SCOPE and \
            metrics["EXTERNAL_WRITE_SCOPE"] != "QA_TRANSPORT_ONLY":
        # QA_TRANSPORT_ONLY is the one named authorized sub-scope used by
        # Human CEO transport decisions; every other rewording is ambiguous.
        violations.append("COUNTER_SCOPE_AMBIGUITY")
    return violations


def normalize_authorization(state):
    """Authorization is YES / NO / UNKNOWN and is PRESERVED. Invalid input
    normalizes to UNKNOWN — toward uncertainty, never toward permission."""
    if state in AUTHORIZATION_STATES:
        return state
    return "UNKNOWN"
