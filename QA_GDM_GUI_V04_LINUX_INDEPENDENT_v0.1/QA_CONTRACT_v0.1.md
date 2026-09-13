# GDM GUI adapter v0.4 — GitHub-hosted Ubuntu independent QA

This package is a transport/orchestration package for one read-only
independent QA run. It is not GDM authority and must never be merged into the
software candidate.

## Exact target

- repository: `lingmushenhang/stickerverse-portrait`
- software branch: `gdm/gui-execution-adapter-v04-shadow`
- transport commit: `21888033d8e997241a4cc9f0cbc747a3a7be6f45`
- transport parent / QA candidate: `2a9dfd9caf7299caecb17027ee7b99ef0df8e291`
- target package: `GDM_GUI_EXECUTION_ADAPTER_v0.4`
- transport package: `GDM_GUI_EXECUTION_ADAPTER_V04_QA_TRANSPORT_v0.1`
- runner: `ubuntu-24.04`

The runner clones the public software branch into temporary runner storage,
checks the remote head and commit parent, and checks out the candidate
detached. It never executes the copy of the target package that lives on the
QA-orchestration branch.

## Orchestration boundaries

The only committed paths on the QA branch are the workflow and this package.
The candidate and transport packages are byte-checked against the transport
base and are never edited. The workflow has `contents: read` only, uses no
secrets or cache, has one push trigger, and uploads one redacted artifact with
three-day retention. There is no PR, merge, tag, release, issue, rerun, live
GUI action, or target-branch write.

## Independent measurements

The runner proves the Linux kernel and a real `AF_UNIX` peer-credential round
trip before target execution. It independently verifies the target and
transport ledgers, path sets, transport mutation, the platform contract, and
the QA-orchestration allowlist. It runs the committed release gate from three
fresh candidate exports, then executes a separate QA-owned case catalog and a
separate mutation adjudicator. A timeout, crash, missing output, partial case,
or setup failure is never a PASS or a mutation kill.

The QA-owned catalog deterministically generates 428 unique cases:

- 64 closed-document/core cases
- 48 timestamp and digest cases
- 64 wire/framing/deadline cases
- 84 owner/lifecycle/policy cases
- 72 evidence/binding cases
- 48 store/witness/recovery cases
- 48 IPC/process-boundary cases

The catalog checkpoints completed results at cases 100, 200, 300, and 400,
and writes a final checkpoint. Checkpoints contain only case identifiers,
outcomes, controlled detail codes, and aggregate counts.

## Artifact redaction and retention

The durable artifact contains only normalized QA results, case and mutation
identifiers, timestamps, commit identities, runner identity, redacted findings,
and its SHA ledger. It contains no keys, stores, databases, sockets, tokens,
credentials, environment dumps, raw logs, or filesystem paths. The artifact is
named `GDM_GUI_V04_LINUX_INDEPENDENT_QA_RESULT` and is retained for three days.

## Final classification

The runner records exactly one process classification:

- `SOFTWARE_PASS`
- `SOFTWARE_FAIL`
- `INFRASTRUCTURE_BLOCKED`
- `HARNESS_ERROR`

It separately records the final adjudication as `PASS`, `FAIL`, or
`INDEPENDENT_QA_BLOCKED`; an infrastructure block or harness error maps to
the last of those three because it cannot support a software acceptance
decision.

The workflow uploads the redacted artifact before returning the classification's
job status. `SOFTWARE_FAIL`, `INFRASTRUCTURE_BLOCKED`, and `HARNESS_ERROR` all
exit non-zero. A green workflow is therefore never used to represent a
software failure.

The package remains `LINUX_SHADOW_REFERENCE_ONLY`; a PASS cannot imply macOS
runtime support, live GUI capability, production authority, P4 opening, or
authority promotion.
