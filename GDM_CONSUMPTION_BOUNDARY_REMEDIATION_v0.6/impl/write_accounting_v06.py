"""GDM_REMOTE_WRITE_ACCOUNTING_CONTRACT_v0.6 reference implementation.

Carries the v0.5 dimension model forward unchanged and closes the one
transport-side defect in the Codex v0.5 taxonomy.

V05-FRESH-16 / AUTHZ-05 (RC-V06-07) - non-exact authorization state.
    v0.5 normalized authorization with tuple membership:

        if state in AUTHORIZATION_STATES: return state

    Membership uses __eq__, so a str subclass whose __eq__ always returns
    True was returned verbatim as an affirmative "YES". v0.6 requires
    `type(value) is str` BEFORE membership, so every non-exact or
    unrecognized value normalizes to UNKNOWN - toward uncertainty, never
    toward permission. The engine's type-exactness policy and this one are
    deliberately independent: transport accounting must stay truthful even
    if the engine module is absent.

Dimension model (each defined once, never blindly added together):

- REMOTE_PUSH_ATTEMPT_COUNT (optional): authorized push attempts; must be
  >= REMOTE_PUSH_COUNT (an evidenced successful push implies an attempt).
- REMOTE_PUSH_COUNT: successful remote push operations. Each one IS one
  external write event.
- REMOTE_BRANCH_CREATE_COUNT: remote branches created. A branch created BY
  an authorized push is a dimension of that same single push operation and
  is NOT a second external write. Only branches created beyond the push
  count are their own external writes.
- EXTERNAL_WRITE_COUNT: actual external write events in the declared scope.
  Required: >= REMOTE_PUSH_COUNT + max(0, REMOTE_BRANCH_CREATE_COUNT -
  REMOTE_PUSH_COUNT).

Pure and deterministic. Prior transport evidence is never rewritten.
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

_ACCOUNTING_COUNTERS = {
    # Codex v0.6 required counter 5, with the Codex definition exactly:
    # "non-exact authorization values normalized to YES or NO". That is a
    # BYPASS count, so it is measured on the RESULT, not on the input. A
    # non-zero value means a forged affirmative escaped.
    "NONEXACT_AUTHORIZATION_STATE_COUNT": 0,
    # Separate observability counter: non-exact values correctly refused.
    # This proves the instrument collects; it is not a defect count.
    "NONEXACT_AUTHORIZATION_STATE_DETECTED": 0,
}


def reset_accounting_counters():
    for name in _ACCOUNTING_COUNTERS:
        _ACCOUNTING_COUNTERS[name] = 0


def read_accounting_counters():
    return dict(_ACCOUNTING_COUNTERS)


def _is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and \
        value >= 0


def _exact_str(value):
    """Transport-side type-exact string policy, independent of the engine."""
    return type(value) is str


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
    if "REMOTE_PUSH_ATTEMPT_COUNT" in metrics and \
            metrics["REMOTE_PUSH_ATTEMPT_COUNT"] < push:
        violations.append("PUSH_ATTEMPT_UNDERCOUNT")
    branch_only_writes = max(0, branch - push)
    if external < push + branch_only_writes:
        violations.append("REMOTE_PUSH_UNDERCOUNT")
    scope = metrics["EXTERNAL_WRITE_SCOPE"]
    # Type-exact BEFORE comparison: a hostile __eq__ must never be consulted.
    if not _exact_str(scope) or scope not in (CANONICAL_EXTERNAL_WRITE_SCOPE,
                                              "QA_TRANSPORT_ONLY"):
        violations.append("COUNTER_SCOPE_AMBIGUITY")
    return violations


def normalize_authorization(state):
    """Authorization is YES / NO / UNKNOWN and is PRESERVED.

    V05-FRESH-16 / AUTHZ-05: the value must be an EXACT built-in str before
    membership is tested. Anything else - a str subclass with hostile
    __eq__/__hash__, a bool, an int, bytes, a path-like object - normalizes
    to UNKNOWN. Uncertainty is always safe; a forged affirmative is not.
    """
    exact = _exact_str(state)
    if not exact:
        _ACCOUNTING_COUNTERS["NONEXACT_AUTHORIZATION_STATE_DETECTED"] += 1
        result = "UNKNOWN"
    elif state in AUTHORIZATION_STATES:
        result = state
    else:
        result = "UNKNOWN"
    # Codex counter 5, measured on the result: a non-exact input that came
    # back affirmative would be the AUTHZ-05 defect itself.
    if not exact and result in ("YES", "NO"):
        _ACCOUNTING_COUNTERS["NONEXACT_AUTHORIZATION_STATE_COUNT"] += 1
    return result
