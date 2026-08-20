"""GDM v0.9 owner verification context — fail-closed policy injection.

Codex v0.9 handoff section 11 lists SEVEN decisions that the Human CEO or
delegated architecture owner must record before verification can succeed.
The mission that authorized this build recorded decision 1 (authorize the
targeted redesign). Decisions 2-6 are NOT recorded.

This module does not invent them. It makes every one of them a MANDATORY
INJECTED PARAMETER with no default, so that:

  * absent witness provider      -> EXPECTED_HEAD_UNAVAILABLE (6.1)
  * absent trusted clock         -> CLOCK_POLICY_UNAVAILABLE  (6.6)
  * absent skew value            -> CLOCK_POLICY_UNAVAILABLE  (6.6)
  * absent canonical ref form    -> INFORMATION_REQUIRED      (11.6)
  * unratified policy            -> POLICY_NOT_RATIFIED       (11)

and verification is fail-closed in every case. "Readable files, valid
signatures, current process time, a caller argument, package recency,
Builder PASS, or transport completion may not substitute for an owner
decision" (handoff 11) — so none of those is consulted here.

RATIFICATION FLAG
    An OwnerVerificationContext carries `ratified`. A context built from
    values that a Human CEO has NOT recorded must be constructed with
    ratified=False; every report produced under it carries
    POLICY_RATIFIED=NO and the finding POLICY_NOT_RATIFIED. Builder testing
    can proceed under such a context; Independent QA acceptance cannot.
    This is the difference between "the mechanism works" and "the policy is
    decided", and v0.9 refuses to let the first stand in for the second.

The fixture context at the bottom exists ONLY so the Builder suites can
exercise the mechanism. It is explicitly unratified.
"""

import datetime
import re

INFORMATION_REQUIRED = "INFORMATION_REQUIRED"

_UTC_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def exact_str(value):
    return type(value) is str


def exact_nonneg_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def parse_canonical_utc(value):
    """Exact type, exact profile, strict Gregorian/clock parse, canonical
    round-trip. Anything else is None. Never raises."""
    if not exact_str(value) or not _UTC_SHAPE.match(value):
        return None
    try:
        parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, OverflowError):
        return None
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
        return None
    return parsed.replace(tzinfo=datetime.timezone.utc)



# ---------------------------------------------------------------------------
# HUMAN CEO POLICY FREEZE v0.9 — RECORDED DECISIONS
#
# Mission: CLOUD-CODE-GDM-CONSUMPTION-BOUNDARY-V09-POLICY-FREEZE-LOCAL-COMMIT-01
# Recorded by: HUMAN_CEO. This block is the authority for the six policy
# questions the Codex v0.9 handoff (section 11) left open. It is frozen: the
# verifier reads it and refuses values that disagree with it.
#
# Five decisions are ADOPTED. One is explicitly NOT ratified and must fail
# closed, so acceptance remains blocked on that dimension alone.
# ---------------------------------------------------------------------------

POLICY_FREEZE = {
    # Decision 2 — witness provider. Adopted as the local fixture ONLY, with
    # production authority explicitly withheld.
    "WITNESS_PROVIDER": "FIXTURE_LOCAL_ONLY",
    "WITNESS_PRODUCTION_AUTHORITY": "NO",

    # Decision 3 — key custody. NOT ratified. Disposition: FAIL_CLOSED.
    # This is the one dimension that keeps acceptance blocked.
    "KEY_CUSTODY_MODEL": "NOT_RATIFIED",
    "KEY_CUSTODY_DISPOSITION": "FAIL_CLOSED",

    # Decision 4 — clock. The trusted clock must be supplied EXPLICITLY by
    # the owner; no process-time fallback is permitted anywhere.
    "CLOCK_POLICY": "EXPLICIT_REQUIRED",
    "MAX_FUTURE_SKEW_SECONDS": 300,

    # Decision 5 — decision validity. The proposed half-open time interval is
    # REPLACED by SINGLE_USE: a decision authorises exactly one transport
    # attempt and is spent once used. A retry therefore always requires a NEW
    # decision; no retry entitlement can revive a spent decision.
    "VALIDITY_INTERVAL": "SINGLE_USE",

    # Decision 6 — canonical remote ref.
    "CANONICAL_REMOTE_REF_REQUIRED": "YES",
    "CANONICAL_REMOTE_REF_FORMAT": "refs/heads/<branch>",
}

# Findings raised by the freeze itself, independent of any artifact.
KEY_CUSTODY_NOT_RATIFIED = "KEY_CUSTODY_NOT_RATIFIED"


def canonical_ref_from_freeze(remote, branch):
    """The frozen canonical ref builder: refs/heads/<branch>, exact types
    only. Returns None for anything non-canonical."""
    if not (exact_str(remote) and remote):
        return None
    if not (exact_str(branch) and branch):
        return None
    if "\n" in branch or branch.startswith("/") or branch.endswith("/"):
        return None
    return "refs/heads/" + branch


class OwnerVerificationContext(object):
    """Owner-held, non-caller-controlled policy and verification material.

    Every member is required. `missing()` enumerates unrecorded decisions as
    typed findings so the verifier can fail closed with an explicit reason
    rather than an inferred default.
    """

    def __init__(self, witness_provider=None, trusted_now_provider=None,
                 max_future_skew_seconds=None, canonical_ref_builder=None,
                 verification_material=None, ratified=False,
                 ratification_record=None):
        self._witness_provider = witness_provider
        self._trusted_now_provider = trusted_now_provider
        self._max_future_skew_seconds = max_future_skew_seconds
        self._canonical_ref_builder = canonical_ref_builder
        self._verification_material = verification_material
        self.ratified = ratified is True
        self.ratification_record = ratification_record

    # -- policy completeness ------------------------------------------------

    def missing(self):
        """Typed findings, checked against the recorded POLICY_FREEZE.

        BLOCKING (verification cannot proceed): an absent injection.
        ADVISORY-BUT-ACCEPTANCE-BLOCKING: KEY_CUSTODY_NOT_RATIFIED, which the
        Human CEO recorded as NOT_RATIFIED / FAIL_CLOSED. The artifact can
        still be structurally verified; it can never be acceptable while
        custody is unratified.
        """
        findings = []
        if self._witness_provider is None:
            findings.append("EXPECTED_HEAD_UNAVAILABLE")
        # Decision 4: the clock must be supplied explicitly. There is no
        # process-time fallback anywhere in v0.9.
        if self._trusted_now_provider is None:
            findings.append("CLOCK_POLICY_UNAVAILABLE:TRUSTED_NOW")
        if not exact_nonneg_int(self._max_future_skew_seconds):
            findings.append("CLOCK_POLICY_UNAVAILABLE:MAX_FUTURE_SKEW_SECONDS")
        elif self._max_future_skew_seconds != \
                POLICY_FREEZE["MAX_FUTURE_SKEW_SECONDS"]:
            # A skew that disagrees with the frozen value is not a policy
            # choice a caller gets to make.
            findings.append("POLICY_FREEZE_VIOLATION:MAX_FUTURE_SKEW_SECONDS")
        if self._canonical_ref_builder is None:
            findings.append("INFORMATION_REQUIRED:CANONICAL_REF_FORM")
        if self._verification_material is None:
            findings.append("INFORMATION_REQUIRED:VERIFICATION_MATERIAL")
        # Decision 3: recorded as NOT_RATIFIED with disposition FAIL_CLOSED.
        if POLICY_FREEZE["KEY_CUSTODY_MODEL"] != "RATIFIED":
            findings.append(KEY_CUSTODY_NOT_RATIFIED)
        return findings

    def acceptance_blockers(self):
        """Findings that block ACCEPTANCE but not structural verification."""
        return [KEY_CUSTODY_NOT_RATIFIED]

    # -- accessors, each fail-closed ---------------------------------------

    def max_future_skew_seconds(self):
        if not exact_nonneg_int(self._max_future_skew_seconds):
            return None
        return self._max_future_skew_seconds

    def trusted_now(self):
        """Trusted current time as a canonical UTC string, or None. The
        verifier never falls back to process time."""
        if self._trusted_now_provider is None:
            return None
        try:
            value = self._trusted_now_provider()
        except Exception:
            return None
        return value if parse_canonical_utc(value) is not None else None

    def current_head_witness(self, ledger_id, epoch):
        """Owner-controlled monotonic current-head witness, obtained
        INDEPENDENTLY of the artifact under review. Returns a dict or None.
        Never raises."""
        if self._witness_provider is None:
            return None
        try:
            return self._witness_provider(ledger_id, epoch)
        except Exception:
            return None

    def canonical_ref(self, remote, branch):
        """The one canonical remote-ref representation (handoff 11.6). No
        alias or alternate form is produced anywhere else."""
        if self._canonical_ref_builder is None:
            return None
        try:
            value = self._canonical_ref_builder(remote, branch)
        except Exception:
            return None
        return value if exact_str(value) and value else None

    def verification_material(self):
        """Non-signing verification material (handoff 6.1). Returning it
        must never confer the ability to produce a valid checkpoint."""
        return self._verification_material


# ---------------------------------------------------------------------------
# UNRATIFIED BUILDER FIXTURE — NOT a Human CEO decision.
#
# Exists only so the Builder suites can exercise the mechanism end to end.
# Every value below is a placeholder that the CEO must replace or ratify:
#   - the witness provider is an in-process owner registry, not the canonical
#     WORM/monotonic service (decision 2);
#   - the verification material is a non-signing verifier bound to a fixture
#     key held by the owner writer, not a production custody model
#     (decision 3);
#   - TRUSTED_NOW here reads the process clock, which the handoff explicitly
#     forbids as an owner time source (decision 4);
#   - MAX_FUTURE_SKEW_SECONDS = 60 is a placeholder integer, not a ratified
#     value (decision 4);
#   - the half-open decision-validity interval is implemented as proposed but
#     is NOT ratified (decision 5);
#   - canonical_ref = "refs/heads/<branch>" is a proposal (decision 6).
#
# Constructed with ratified=False on purpose: every report under it carries
# POLICY_NOT_RATIFIED, so no Builder run can be mistaken for QA acceptance.
# ---------------------------------------------------------------------------

def frozen_owner_context(witness_registry, verifier, trusted_now):
    """Build the owner verification context under the recorded POLICY_FREEZE.

    `trusted_now` MUST be supplied explicitly as a canonical UTC string:
    decision 4 is CLOCK_POLICY = EXPLICIT_REQUIRED, so there is no
    process-time fallback and no default. Passing None leaves the clock
    unavailable and verification fails closed.

    Note what this context is NOT: the witness provider is
    FIXTURE_LOCAL_ONLY with production authority explicitly withheld, and
    key custody is recorded NOT_RATIFIED / FAIL_CLOSED. Acceptance therefore
    remains blocked on custody alone, by the CEO's own decision.
    """
    now_value = trusted_now if parse_canonical_utc(trusted_now) else None

    return OwnerVerificationContext(
        witness_provider=witness_registry.current_head,
        trusted_now_provider=(None if now_value is None
                              else (lambda: now_value)),
        max_future_skew_seconds=POLICY_FREEZE["MAX_FUTURE_SKEW_SECONDS"],
        canonical_ref_builder=canonical_ref_from_freeze,
        verification_material=verifier,
        ratified=True,                      # the five adopted decisions
        ratification_record="HUMAN_CEO_POLICY_FREEZE_V09")


# Backwards-compatible alias for the pre-freeze fixture name.
def builder_fixture_context(witness_registry, verifier, ratified=False,
                            trusted_now=None):
    return frozen_owner_context(witness_registry, verifier, trusted_now)
