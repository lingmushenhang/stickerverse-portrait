# GDM_IMMUTABILITY_REPORT_v0.8

REPORTED_AT: 2026-08-20T11:49:51Z
METHOD: git status per package; v0.5/v0.6/v0.7 ledgers re-verified;
Codex input re-hashed at source and in package.

```
V0_1_MUTATION = 0   V0_2_MUTATION = 0   V0_3_MUTATION = 0   V0_4_MUTATION = 0
V0_5_MUTATION = 0   V0_6_MUTATION = 0   V0_7_MUTATION = 0
QA_TRANSPORT_PACKAGES_MUTATION = 0
CODEX_INPUT_MUTATION = 0
GDM_CANONICAL_MUTATION = 0   PRODUCTION_MUTATION = 0
REAL_EXTERNAL_WRITE = 0   REMOTE_PUSH = 0   MERGE = 0
```

Evidence: git reports 0 changes for every earlier package directory; the only
worktree change is the new GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8/. The
v0.7 package ledger re-verifies OK and v0.5/v0.6 ledgers re-verify byte-for-
byte. The Codex v0.8 handoff hashes identically at source and in
codex_inputs/ (9673d3cc...). The three external QA fixtures ran in place and
unmodified (sys.modules redirection only). No network operation occurred;
adversarial persistence tests write only to system temp directories, never
into any package. v0.8 is additive: every file is new. The v0.7 transport
trust core (transport_events_v07.py etc.) is carried UNMODIFIED as a legacy
regression target, headed as superseded, never patched in place.
