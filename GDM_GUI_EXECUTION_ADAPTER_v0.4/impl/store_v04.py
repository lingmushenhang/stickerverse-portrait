"""GDM GUI Execution Adapter v0.4 — transactional owner store.

v0.3 appended the approval record and the lifecycle transition as two
independent durable writes. Killing the process between them left a durable
orphan approval with no lifecycle binding (FT-025, FT-026), approvals could
accumulate for one lifecycle, and several recovery states had no defined
outcome.

v0.4 replaces the append pair with a single ACID transaction plus an external
commit arbiter:

  1. BEGIN IMMEDIATE; validate; insert a PREPARED intent carrying the exact
     next (sequence, head) and the idempotency key; COMMIT.       [durable prepare]
  2. Advance the external witness from (seq -> next_seq, next_head).
     The witness advance IS the commit point, and it happens BEFORE any
     response is published externally.
  3. BEGIN IMMEDIATE; mark the intent COMMITTED, apply its effects, enqueue the
     response in the durable outbox; COMMIT.

Before step 1 the dispatcher writes a durable ``ATTEMPTED`` marker for the
request's idempotency key, so that a kill BEFORE the prepare is still a
*recorded* in-flight transaction rather than an unobservable one. That is what
makes ``UNDEFINED_APPROVAL_RECOVERY_STATE = 0`` measurable instead of assumed.

Recovery is therefore total and deterministic, decided by comparing the durable
in-flight row against the witness:

  * no in-flight row, undelivered outbox -> ROLL_FORWARD  (republish only)
  * no in-flight row, nothing undelivered-> CLEAN         (nothing was pending)
  * ATTEMPTED                            -> ROLLBACK      (discard the attempt)
  * PREPARED and witness still at from_* -> ROLLBACK      (discard the intent)
  * PREPARED and witness at to_*         -> ROLL_FORWARD  (apply + publish)
  * PREPARED and witness anywhere else   -> RECONCILIATION_REQUIRED (quarantine)
  * unreadable / corrupt database        -> QUARANTINE

Only the witness can authorize ROLL_FORWARD, and it is advanced exactly once,
strictly between the durable prepare and the durable apply. There is therefore
no state in which an approval record exists without its lifecycle binding.

A UNIQUE index enforces at most one live approval per lifecycle, so approvals
can never accumulate; a UNIQUE idempotency key makes retry return the existing
committed result instead of minting a second approval.
"""

import json
import os
import sqlite3

import core_v04 as CORE

STORE_SCHEMA = "GDM_GUI_V04_STORE/1"

STORE_POISONED = "AUTHORITY_STORE_POISONED"
STORE_CORRUPT = "AUTHORITY_STORE_CORRUPT"
APPROVAL_ALREADY_EXISTS = "APPROVAL_ALREADY_EXISTS"
IN_FLIGHT_COLLISION = "IN_FLIGHT_TRANSACTION_COLLISION"
IDEM_KEY_REUSED = "IDEMPOTENCY_KEY_REUSED"
BINDING_AFFECTED_ROWS = "LIFECYCLE_BINDING_AFFECTED_ROWS"

ATTEMPTED = "ATTEMPTED"
PREPARED = "PREPARED"
COMMITTED = "COMMITTED"

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=FULL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS lifecycles (
  lifecycle_id TEXT PRIMARY KEY,
  action_id TEXT NOT NULL,
  state TEXT NOT NULL,
  version INTEGER NOT NULL,
  intent_json TEXT NOT NULL,
  intent_fingerprint TEXT NOT NULL,
  classification TEXT NOT NULL,
  target_identity TEXT NOT NULL,
  approval_id TEXT,
  capability_id TEXT,
  before_evidence_id TEXT,
  after_evidence_id TEXT
);

-- at most ONE live approval per lifecycle (kills FT-025/FT-026 accumulation)
CREATE TABLE IF NOT EXISTS approvals (
  approval_id TEXT PRIMARY KEY,
  lifecycle_id TEXT NOT NULL UNIQUE,
  body_json TEXT NOT NULL,
  spent INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS capabilities (
  capability_id TEXT PRIMARY KEY,
  lifecycle_id TEXT NOT NULL,
  body_json TEXT NOT NULL,
  spent INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS evidence (
  evidence_id TEXT PRIMARY KEY,
  lifecycle_id TEXT NOT NULL,
  body_json TEXT NOT NULL
);

-- durable prepare/commit intents; the witness decides which way they resolve
CREATE TABLE IF NOT EXISTS intents (
  idem_key TEXT PRIMARY KEY,
  lifecycle_id TEXT NOT NULL,
  op TEXT NOT NULL,
  status TEXT NOT NULL,             -- ATTEMPTED | PREPARED | COMMITTED
  from_sequence INTEGER NOT NULL,
  from_head TEXT NOT NULL,
  to_sequence INTEGER NOT NULL,
  new_head TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  result_json TEXT
);

-- at-least-once idempotent response publication. `delivered` is set only
-- after the response frame has actually been written to the peer, so a
-- committed-but-unpublished response is a recoverable ROLL_FORWARD rather
-- than a silently lost result.
CREATE TABLE IF NOT EXISTS outbox (
  idem_key TEXT PRIMARY KEY,
  response_json TEXT NOT NULL,
  delivered INTEGER NOT NULL DEFAULT 0
);
"""


class Store(object):
    """Owner-side transactional store. Opened only by the owner service."""

    __slots__ = ("_path", "_db", "_quarantined")

    def __init__(self, path):
        self._path = path
        self._quarantined = None
        first = not os.path.exists(path)
        try:
            self._db = sqlite3.connect(path, timeout=30.0,
                                       isolation_level=None)
            self._db.row_factory = sqlite3.Row
            self._db.executescript(DDL)
        except sqlite3.DatabaseError:
            self._db = None
            self._quarantined = STORE_CORRUPT
            return
        if first:
            self._set_meta("SCHEMA", STORE_SCHEMA)
            self._set_meta("JOURNAL_SEQUENCE", "0")
            self._set_meta("HEAD_HASH", "GENESIS")

    # -- meta ---------------------------------------------------------------

    def _set_meta(self, k, v):
        self._db.execute(
            "INSERT INTO meta(k,v) VALUES(?,?) "
            "ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))

    def get_meta(self, k, default=None):
        if self._db is None:
            return default
        row = self._db.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return row["v"] if row else default

    def _row(self, sql, args=()):
        """Read one row, or None. Safe on a quarantined store: an unreadable
        database answers "nothing", so STATUS and RECOVERY_STATE still work and
        the owner can SAY it is quarantined instead of dying silently."""
        if self._db is None:
            return None
        try:
            row = self._db.execute(sql, args).fetchone()
        except sqlite3.DatabaseError:
            self._quarantined = self._quarantined or STORE_CORRUPT
            return None
        return dict(row) if row else None

    @property
    def quarantined(self):
        return self._quarantined

    def quarantine(self, reason):
        self._quarantined = reason

    def require_healthy(self):
        if self._quarantined:
            raise CORE.Refusal(STORE_POISONED + ":" + self._quarantined)

    @property
    def sequence(self):
        return int(self.get_meta("JOURNAL_SEQUENCE", "0"))

    @property
    def head(self):
        return self.get_meta("HEAD_HASH", "GENESIS")

    def next_head(self, payload_bytes):
        """Deterministic chained head for the next committed state."""
        return CORE.digest("GDM-GUI-V04-HEAD", self.head, payload_bytes)

    # -- generic accessors --------------------------------------------------

    def lifecycle(self, lifecycle_id):
        return self._row("SELECT * FROM lifecycles WHERE lifecycle_id=?", (lifecycle_id,))

    def approval(self, approval_id):
        return self._row("SELECT * FROM approvals WHERE approval_id=?", (approval_id,))

    def approval_for_lifecycle(self, lifecycle_id):
        return self._row("SELECT * FROM approvals WHERE lifecycle_id=?",
                         (lifecycle_id,))

    def capability(self, capability_id):
        return self._row("SELECT * FROM capabilities WHERE capability_id=?", (capability_id,))

    def evidence(self, evidence_id):
        return self._row("SELECT * FROM evidence WHERE evidence_id=?", (evidence_id,))

    def counts(self):
        c = {}
        if self._db is None:
            return c
        for t in ("lifecycles", "approvals", "capabilities", "evidence",
                  "intents", "outbox"):
            c[t] = self._db.execute("SELECT COUNT(*) n FROM %s" % t
                                    ).fetchone()["n"]
        c["spent_approvals"] = self._db.execute(
            "SELECT COUNT(*) n FROM approvals WHERE spent=1").fetchone()["n"]
        return c

    def outbox_get(self, idem_key):
        row = self._row("SELECT response_json FROM outbox WHERE idem_key=?",
                        (idem_key,))
        return json.loads(row["response_json"]) if row else None

    def undelivered_response(self):
        """A committed transaction whose response never reached the peer."""
        row = self._row(
            "SELECT o.idem_key AS idem_key FROM outbox o "
            "JOIN intents i ON i.idem_key = o.idem_key "
            "WHERE o.delivered = 0 AND i.status = 'COMMITTED' "
            "ORDER BY i.to_sequence, o.idem_key LIMIT 1")
        return row["idem_key"] if row else None

    def mark_delivered(self, idem_key):
        """Record that the response frame was written to the peer. Publication
        stays at-least-once: this is an acknowledgement, never a spend."""
        self.begin()
        try:
            self._db.execute("UPDATE outbox SET delivered=1 WHERE idem_key=?",
                             (idem_key,))
            self.commit()
        except BaseException:
            self.rollback()
            raise

    def intent(self, idem_key):
        return self._row("SELECT * FROM intents WHERE idem_key=?", (idem_key,))

    def in_flight(self):
        """The single durable in-flight transaction, if any. The owner service
        is the single writer and serves requests sequentially, so there is at
        most one; ORDER BY makes the choice deterministic regardless."""
        return self._row(
            "SELECT * FROM intents WHERE status IN ('ATTEMPTED','PREPARED') "
            "ORDER BY to_sequence, idem_key LIMIT 1")

    def attempt(self, idem_key, op):
        """Durably record that a mutating request is in flight, BEFORE any
        authority object is minted. Own transaction; nothing else is touched."""
        self.begin()
        try:
            self._db.execute(
                "INSERT INTO intents(idem_key,lifecycle_id,op,status,"
                "from_sequence,from_head,to_sequence,new_head,payload_json) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (idem_key, "", op, ATTEMPTED, self.sequence, self.head,
                 self.sequence, self.head, "{}"))
            self.commit()
        except BaseException:
            self.rollback()
            raise

    def discard_intent(self, idem_key):
        self.begin()
        try:
            self._db.execute("DELETE FROM intents WHERE idem_key=?",
                             (idem_key,))
            self.commit()
        except BaseException:
            self.rollback()
            raise

    # -- transactions -------------------------------------------------------

    def begin(self):
        self._db.execute("BEGIN IMMEDIATE")

    def commit(self):
        self._db.execute("COMMIT")

    def rollback(self):
        try:
            self._db.execute("ROLLBACK")
        except sqlite3.Error:
            pass

    def execute(self, sql, args=()):
        return self._db.execute(sql, args)

    def execute_binding(self, sql, args=()):
        """Execute a statement that MUST affect exactly one row, and return the
        cursor. Atomicity guarantees two statements commit together; it does
        NOT guarantee the second one bound anything. A lifecycle update that
        matches no row would otherwise commit silently beside a successful
        approval insert, leaving an approval whose binding never happened."""
        cursor = self._db.execute(sql, args)
        if cursor.rowcount != 1:
            raise CORE.Refusal(BINDING_AFFECTED_ROWS + ":%d" % cursor.rowcount)
        return cursor

    def apply_sequence(self, to_sequence, new_head):
        self._set_meta("JOURNAL_SEQUENCE", to_sequence)
        self._set_meta("HEAD_HASH", new_head)

    def close(self):
        if self._db is not None:
            self._db.close()
            self._db = None
