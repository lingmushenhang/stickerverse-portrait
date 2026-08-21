# GDM v0.10.1 Immutability Report

Mission constraint: **do not modify v0.1 through v0.9**, and preserve the
v0.10 failed candidate (`f8acc0da…`) byte-for-byte.

## Method

v0.10.1 is a new directory with a new module namespace (`*_v101`). No v0.10 or
v0.9 module is imported by v0.10.1 code. The preserved suite replays the v0.9
suite from a **temporary copy**, so running the tests cannot write into any
prior package.

## Verification — each package's own SHA ledger

```
GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1           13 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2       14 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3       16 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4       13 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5       21 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6       30 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.7       36 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8       38 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9       43 OK, 0 FAILED
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10      25 OK, 0 FAILED
```

## Git-level confirmation — no working-tree change in any prior package

```
GDM_CONSUMPTION_BOUNDARY_CLOSURE_v0.1          working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.2      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.3      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.4      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.5      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.6      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.7      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.8      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.9      working-tree changes: 0
GDM_CONSUMPTION_BOUNDARY_REMEDIATION_v0.10     working-tree changes: 0
```

`V0_1..V0_10_MUTATION = 0` · `PRIOR_PACKAGES_UNMODIFIED = YES`

## What the guard does and does not detect

Stated precisely, because v0.10's report overstated this (finding F06/F31).

**Detects:** content tampering of any ledger-listed file; a file **added** to a
prior package (ledger path set vs directory path set); a file removed; an
unreadable or unresolvable ledger; an unavailable `shasum` binary; a package
directory that has gone missing. Each is an explicit non-PASS verdict.

**Does not detect:** a change made *together with* a regenerated ledger and a
regenerated inventory — that is a coordinated rewrite, which git history
(`git diff` against the parent commit) is the control for, not this guard.

v0.10's guard could report `"0/0 OK, 0 FAILED"` for a check that never ran and
the caller's substring test accepted it. That silent false-green is closed and
is covered by `V101-B13` and mutations `MUT-IMM-01/02/03`.
