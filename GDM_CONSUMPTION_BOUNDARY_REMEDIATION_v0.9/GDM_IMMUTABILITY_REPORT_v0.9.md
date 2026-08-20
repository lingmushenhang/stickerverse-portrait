# GDM_IMMUTABILITY_REPORT_v0.9

REPORTED_AT: 2026-08-20T13:24:19Z
METHOD: git status per package; v0.7/v0.8 ledgers re-verified; Codex input
re-hashed at source and in package.

```
V0_1_MUTATION = 0   V0_2_MUTATION = 0   V0_3_MUTATION = 0   V0_4_MUTATION = 0
V0_5_MUTATION = 0   V0_6_MUTATION = 0   V0_7_MUTATION = 0   V0_8_MUTATION = 0
QA_TRANSPORT_PACKAGES_MUTATION = 0
CODEX_INPUT_MUTATION = 0
GDM_CANONICAL_MUTATION = 0   PRODUCTION_MUTATION = 0
REAL_EXTERNAL_WRITE = 0   REMOTE_PUSH = 0   MERGE = 0
```

Evidence: git reports 0 changes for every earlier package; the only worktree
change is the new v0.9 directory. The v0.8 and v0.7 package ledgers
re-verify byte-for-byte. The Codex v0.9 handoff hashes identically at source
and in codex_inputs/ (99f1df48...). The three external QA fixtures ran in
place and unmodified. No network operation occurred; adversarial persistence
tests write only to system temp directories. v0.9 is additive: every file is
new. The v0.8 trust-core modules are carried UNMODIFIED as legacy regression
targets, headed as superseded, never patched in place.
