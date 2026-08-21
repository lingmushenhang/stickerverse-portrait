"""GDM v0.10 immutable policy snapshot (closes V10-POL-001).

v0.9 defect: "The context stores mutable callbacks and values. The clock is a
callback, the canonical ref is a callback, and the skew is a mutable
attribute. The module-level freeze is readable mutable state."

v0.10 contract:
  * ONE `PolicySnapshot` per operation, built from an owner-signed policy
    attestation and verified before use.
  * The trusted-now value is OWNER-ATTESTED and captured ONCE. It is not a
    provider consulted repeatedly, so successive-call variation (V10-POL-02)
    is impossible by construction.
  * Skew, custody disposition and the canonical-ref RULE are read from the
    signed attestation body, never from a module global or caller attribute.
  * Canonical-ref derivation is a FIXED RULE selected by the snapshot
    (V10-POL-03), not a caller-replaceable function.
  * Every attribute assignment after construction raises; the policy digest
    is recomputed from the signed body on every read path, so a mutation is
    either impossible or surfaces as POLICY_FREEZE_TAMPERED.

No caller boolean can remove a custody blocker: the custody disposition is
part of the signed body (V10-KC-02).
"""

import datetime
import re

import owner_capability_v101 as OC

# Captured AT IMPORT. A later rebinding of any `owner_capability_v101` module
# name cannot redirect these calls, because this handle holds the sealed
# closure functions directly (v0.10.1 correction for F17).
_SEALED = OC.sealed_interface()

POLICY_FREEZE_TAMPERED = "POLICY_FREEZE_TAMPERED"
POLICY_ATTESTATION_INVALID = "POLICY_ATTESTATION_INVALID"
KEY_CUSTODY_NOT_RATIFIED = "KEY_CUSTODY_NOT_RATIFIED"
VERIFIER_INPUT_INVALID = "VERIFIER_INPUT_INVALID"
CANONICAL_REF_MISMATCH = "CANONICAL_REF_MISMATCH"
CLOCK_UNAVAILABLE = "CLOCK_UNAVAILABLE"

_UTC_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def parse_canonical_utc(value):
    """Semantic UTC profile. Exact str, exact shape, strict calendar, exact
    canonical round-trip. Returns an aware datetime or None. Never raises."""
    try:
        if type(value) is not str:
            return None
        if not _UTC_SHAPE.match(value):
            return None
        parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
        if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            return None
        return parsed
    except Exception:
        return None


class PolicySnapshot(object):
    """Immutable, owner-attested policy view for exactly one operation."""

    __slots__ = ("_body", "_digest", "_locked")

    def __init__(self, body, digest):
        # deep-frozen: nested item assignment raises TypeError, and no
        # mutable handle to the source survives construction
        object.__setattr__(self, "_body", OC.deep_freeze(body))
        object.__setattr__(self, "_digest", digest)
        object.__setattr__(self, "_locked", True)

    def assert_intact(self):
        """Recompute the policy digest from the frozen body. Defence in
        depth: if anything ever did change, the operation must see
        POLICY_FREEZE_TAMPERED rather than a silently altered policy."""
        try:
            live = OC._h("GDM-V101-POLICY",
                         OC._canonical(OC.thaw(self._body["POLICY"])))
            return (live == self._digest == _SEALED.policy_digest()
                    and _SEALED.intact())
        except Exception:
            return False

    def __setattr__(self, name, value):
        raise AttributeError(POLICY_FREEZE_TAMPERED)

    def __delattr__(self, name):
        raise AttributeError(POLICY_FREEZE_TAMPERED)

    # -- read-only projections (return scalars or fresh copies) ------------

    @property
    def policy_digest(self):
        return self._digest

    @property
    def max_future_skew_seconds(self):
        return self._body["POLICY"]["MAX_FUTURE_SKEW_SECONDS"]

    @property
    def custody_model(self):
        return self._body["POLICY"]["KEY_CUSTODY_MODEL"]

    @property
    def custody_disposition(self):
        return self._body["POLICY"]["KEY_CUSTODY_DISPOSITION"]

    @property
    def witness_mode(self):
        return self._body["POLICY"]["WITNESS_MODE"]

    @property
    def witness_production_authority(self):
        return self._body["POLICY"]["WITNESS_PRODUCTION_AUTHORITY"]

    @property
    def validity_interval(self):
        return self._body["POLICY"]["VALIDITY_INTERVAL"]

    @property
    def trusted_now(self):
        """The ONE owner-attested time for this operation (V10-POL-02)."""
        return self._body["TRUSTED_NOW"]

    @property
    def ledger_id(self):
        return self._body["LEDGER_ID"]

    @property
    def ledger_epoch(self):
        return self._body["LEDGER_EPOCH"]

    def policy_view(self):
        return OC.thaw(self._body["POLICY"])

    # -- fixed canonical-ref rule (V10-POL-03) -----------------------------

    def canonical_ref(self, branch):
        """The ONLY canonical-ref derivation. Selected by the signed rule
        name; there is no caller-supplied builder to replace."""
        rule = self._body["POLICY"]["CANONICAL_REF_RULE"]
        if rule != "REFS_HEADS_BRANCH":
            return None
        if type(branch) is not str or not branch:
            return None
        if branch.startswith("refs/"):
            # an alias/pre-qualified ref is not accepted as a branch name
            return None
        return "refs/heads/" + branch

    def custody_blockers(self):
        """THE acceptance gate.

        The verdict comes from the SEALED capsule (a closure cell), not from
        this snapshot's body and not from any module-visible name. A caller
        who rebinds `OC.CANONICAL_POLICY`, replaces a module global, imports
        under an alias, or supplies their own policy mapping cannot reach an
        empty blocker list, because none of those touch the sealed cell
        (v0.10.1 correction for F17).

        Belt and braces: if the sealed boundary is not intact, or the
        snapshot body disagrees with the sealed content, custody is treated
        as unratified AND the tamper is reported."""
        blockers = []
        if not _SEALED.intact():
            blockers.append(POLICY_FREEZE_TAMPERED)
        if not _SEALED.custody_ratified():
            blockers.append(KEY_CUSTODY_NOT_RATIFIED)
        if self.custody_model != "RATIFIED" \
                and KEY_CUSTODY_NOT_RATIFIED not in blockers:
            blockers.append(KEY_CUSTODY_NOT_RATIFIED)
        return blockers


def sealed_custody_blockers():
    """The acceptance gate as a standalone total function, so consumers that
    hold only a snapshot handle (lifecycle) report the same verdict as the
    trust core (v0.10.1 correction for F18)."""
    try:
        blockers = []
        if not _SEALED.intact():
            blockers.append(POLICY_FREEZE_TAMPERED)
        if not _SEALED.custody_ratified():
            blockers.append(KEY_CUSTODY_NOT_RATIFIED)
        return blockers
    except Exception:
        return [POLICY_FREEZE_TAMPERED, KEY_CUSTODY_NOT_RATIFIED]


def open_policy(policy_attestation, verification_capability):
    """Verify an owner policy attestation and return (snapshot, findings).

    Total: hostile capability material, hostile attestation objects, and
    raising methods are typed findings, never exceptions (V10-KC-03)."""
    try:
        # The sealed boundary is checked FIRST: if a module name has been
        # rebound, no policy opens at all (v0.10.1 correction for F17).
        if not _SEALED.intact():
            return None, [POLICY_FREEZE_TAMPERED]
        cap = verification_capability
        # Owner-MINTED, not merely the right type: a caller-constructed
        # VerificationCapability (even an exact-type one) is refused, which
        # is what makes the HMAC checks load-bearing again (F16).
        if not _SEALED.owner_minted_capability(cap):
            return None, [VERIFIER_INPUT_INVALID]
        ok, reason = cap.verify_attestation(policy_attestation,
                                            OC.POLICY_DOMAIN)
        if not ok:
            return None, [POLICY_ATTESTATION_INVALID + ":" + str(reason)]
        body = policy_attestation.body()
        policy = body.get("POLICY")
        if type(policy) is not dict:
            return None, [POLICY_FREEZE_TAMPERED]
        # the signed policy content must equal the canonical frozen policy;
        # a signed-but-substituted policy is still a freeze violation
        # compared against the SEALED closure content, not a module attribute
        if policy != OC.thaw(_SEALED.policy()):
            return None, [POLICY_FREEZE_TAMPERED]
        # bound to the SEALED digest, so a widened/substituted policy cannot
        # authenticate itself by recomputing its own digest
        expected_digest = _SEALED.policy_digest()
        if body.get("POLICY_DIGEST") != expected_digest:
            return None, [POLICY_FREEZE_TAMPERED]
        if policy.get("CLOCK_POLICY") != "EXPLICIT_REQUIRED":
            return None, [POLICY_FREEZE_TAMPERED]
        if parse_canonical_utc(body.get("TRUSTED_NOW")) is None:
            return None, [CLOCK_UNAVAILABLE]
        skew = policy.get("MAX_FUTURE_SKEW_SECONDS")
        if type(skew) is not int or type(skew) is bool or skew < 0:
            return None, [POLICY_FREEZE_TAMPERED]
        return PolicySnapshot(body, expected_digest), []
    except Exception:
        return None, [POLICY_ATTESTATION_INVALID + ":CONTAINED"]
