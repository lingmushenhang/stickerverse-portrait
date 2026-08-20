# GDM Consumption Boundary v0.2 Failure Handoff — Portable Packet

`PACKAGE_ID`: `GDM_CONSUMPTION_BOUNDARY_V02_FAILURE_HANDOFF_PORTABLE_v0.1`

This packet is a local, byte-preserving transport package for Cloud Code Gate 0.
It contains exactly the three Codex failure-handoff artifacts named by the
MISSION. It does not establish live GDM authority and must not be treated as a
canonical artifact.

## Cloud Code Gate 0 instructions

1. Extract the ZIP into `/mnt/user-data`.
2. From the extracted packet root, verify `PORTABLE_HANDOFF_SHA256SUMS_v0.1.txt`.
3. Verify the original Codex SHA ledger
   `GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_HANDOFF_SHA256SUMS.txt`.
4. Parse `GDM_CONSUMPTION_BOUNDARY_V0_2_FAILURE_TAXONOMY.md` and
   `GDM_CONSUMPTION_BOUNDARY_V0_3_REMEDIATION_HANDOFF.md`.
5. Do not use chat values as authority. Use only resolved bytes, paths, and SHA
   values from the packet and the required Gate 0 checks.
6. Resume v0.3 only after Gate 0 passes.

## Preserved state

- `LIVE_GDM_AUTHORITY_BINDING = BLOCKED`
- `ROOT_AUTHORITY_PROVENANCE_GAP = YES`
- `P4 = FROZEN`

This packet authorizes no push, authentication, merge, P4 action, canonical
mutation, production mutation, or external write.
