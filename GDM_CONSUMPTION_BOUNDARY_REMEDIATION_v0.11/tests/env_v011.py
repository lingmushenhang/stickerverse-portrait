"""Shared fixture for the v0.11 regression suites.

Every environment gets its own temporary root OUTSIDE the package tree. That
is not tidiness: QA-F07 is the finding that runtime scratch inside the package
was silently excluded from integrity measurement, so v0.11 keeps the package
byte-stable at rest and writes nothing into it. The integrity suite then does
not need an ignore list at all.

Each environment starts its OWN trust-root process. Suites that need a fresh
authority boundary (module-substitution attacks, epoch replay) get one per
case, so no case can be contaminated by another's state.
"""

import os
import shutil
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE_ROOT = os.path.dirname(_HERE)
for _path in (os.path.join(PACKAGE_ROOT, "impl"),
              os.path.join(PACKAGE_ROOT, "shared")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import bundle_store_v011 as STORE            # noqa: E402
import evidence_writer_v011 as WRITER        # noqa: E402
import trust_root_client_v011 as TRC         # noqa: E402
import txn_journal_v011 as TXN               # noqa: E402

_UNSET = object()

LEDGER_ID = "GDM-V011-REFERENCE-LEDGER"
TARGET_TUPLE = "stickerverse-portrait|gdm/consumption-boundary-remediation-v11"
ACTION_SCOPE = "APPEND_EVIDENCE_EVENT"


class Environment(object):
    """One caller process view of one external trust root."""

    def __init__(self, root=None, epoch=1):
        self.root = root or tempfile.mkdtemp(prefix="gdm-v011-")
        self.trust_root_state = os.path.join(self.root, "trust_root_state")
        self.store_root = os.path.join(self.root, "bundle_store")
        self.journal_root = os.path.join(self.root, "journal")
        self.client = TRC.TrustRootClient(self.trust_root_state)
        self.store = STORE.BundleStore(self.store_root)
        self.journal = TXN.TransactionJournal(self.journal_root)
        self.writer = WRITER.EvidenceWriter(
            self.client, self.store, self.journal, LEDGER_ID, epoch)

    def reopen(self, epoch=1):
        """Simulate a caller restart: new store/journal handles and a new
        writer with EMPTY memory, against the same durable state and the same
        still-running trust root."""
        self.store = STORE.BundleStore(self.store_root)
        self.journal = TXN.TransactionJournal(self.journal_root)
        self.writer = WRITER.EvidenceWriter(
            self.client, self.store, self.journal, LEDGER_ID, epoch)
        return self.writer

    def append(self, index=1, fault=None, event_id=_UNSET, request_id=_UNSET,
               target_tuple=_UNSET, payload=_UNSET, action_scope=_UNSET):
        # `_UNSET` rather than None/falsy defaults: the totality suite passes
        # "" and None deliberately, and `x or default` would silently repair
        # exactly the inputs under test.
        return self.writer.append_event(
            event_type="PUSH_SUCCESS",
            event_id=("EV-%04d" % index) if event_id is _UNSET else event_id,
            actor_id="reference-builder",
            actor_role="BUILDER",
            at="2026-08-22T00:00:0%dZ" % (index % 10),
            recorded_at="2026-08-22T00:00:0%dZ" % (index % 10),
            request_id=("RQ-%04d" % index) if request_id is _UNSET
            else request_id,
            action_scope=ACTION_SCOPE if action_scope is _UNSET
            else action_scope,
            target_tuple=TARGET_TUPLE if target_tuple is _UNSET
            else target_tuple,
            payload={"REMOTE_REF":
                     "refs/heads/gdm/consumption-boundary-remediation-v11",
                     "SEQ": index} if payload is _UNSET else payload,
            fault=fault)

    def readout(self):
        return TRC.independent_readout(self.trust_root_state)

    def close(self, remove=True):
        try:
            self.client.close()
        except Exception:
            pass
        if remove:
            shutil.rmtree(self.root, ignore_errors=True)
