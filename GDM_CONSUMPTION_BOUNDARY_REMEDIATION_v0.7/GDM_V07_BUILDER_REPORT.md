# GDM_V07_BUILDER_REPORT

REQUIRED_HANDOFF_OUTPUT: 6 of 7 — facts, hypotheses and unknowns, labelled.
PREPARED_AT: 2026-08-20T10:58:17Z
ROLE: BUILDER. This report promotes no authority and approves nothing.

## FACTS (measured, reproducible)

1. All five Codex v0.7 failures reproduced against v0.6 before any v0.7
   code was written (replay accepted with 0 findings; "UNLIMITED" accepted;
   2026-99-99T99:99:99Z stored verbatim; sink.clear() erased evidence after
   ALLOW; no persist/load surface and no ledger files in the transport
   package).
2. All five are closed in v0.7 with dedicated regressions (5/5) plus a
   27-case red team over the Codex attack matrix (27/27).
3. Every preserved suite passes against v0.7: 108/108, 11/11, 21/21, 16/16,
   42/42, 27/27, 25/25, 317/317 (bypass 0), 141/141.
4. Both known transport histories are persisted as durable ledger artifacts
   and verify by fresh-process readback. The v0.5 incident retains its
   measured defects (unauthorized retry; absent attempt timestamps as
   UNKNOWN). Nothing was repaired or backdated.
5. The v0.6 QA FAIL judgment is preserved in the audit record
   (codex_inputs/ carries the handoff that records it). v0.7 does not
   rewrite it as a success.

## HYPOTHESES (believed true, not independently proven)

1. The tag-based MANDATORY_AUDIT_SINK_BYPASS=1 in the Codex 317 fresh
   harness remains the STATE-014 artifact analysed in the v0.6 conformance
   report (REJECT:BOUNDARY_STATE_TAMPERED with a boundary-owned sink and
   exactly one event). Builder measurement supports it; only Independent QA
   can confirm the reading.
2. The commitment store's unbounded in-process growth is acceptable for a
   reference contract (records are small; a process lifetime bounds it).
   If QA disagrees, a sealed rotation-with-hash-carry design is the
   candidate remedy — not a clear operation.
3. MAX_ATTEMPT_LIMIT=100 is a reasonable bound for "strict, bounded schema
   value". The handoff requires bounded but names no number; 100 is a
   Builder choice, explicitly open to QA revision.

## UNKNOWNS (cannot be established by the Builder)

1. Whether Independent QA's own attack matrix finds vectors this red team
   missed — that is the point of QA.
2. Whether the caller-sink courtesy copy (kept for preserved-suite
   compatibility) should eventually be removed entirely; removal would
   break the closed 317/141 fixtures, so it is a QA/CEO decision.
3. The v0.5 incident's missing attempt timestamps: permanently UNKNOWN.
   No source exists from which to recover them, and inventing them is
   prohibited.

## FRESH BUILDER-DISCOVERED DEFECTS DURING v0.7

One test-code defect (duplicate keyword argument crash in the red-team
case V7ADV-BIND-01) was found on first run and fixed; it was a bug in the
attack harness, not in the boundary. No fresh boundary defect was found in
v0.7 by this red team. That statement is a FACT about this red team's
coverage, and a HYPOTHESIS about the boundary.
