# GDM v0.10 Immutability Report

Mission constraint: **do not modify v0.1 through v0.9**.

## Method

v0.10 is a new directory with a new module namespace. No v0.9 module is
imported by v0.10 code. The preserved suite is replayed from a **temporary
copy** of the v0.9 impl directory, so running the v0.10 tests cannot write
into, or leave scratch state in, the v0.9 package. (This is a direct
response to an earlier mission where a test runner left `reference_ledger/`
and `transport_ledger/` scratch directories inside the package it tested.)

## Verification — each prior package's own SHA ledger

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
```

`PRIOR_PACKAGES_UNMODIFIED = YES`

This is also asserted mechanically by section 5 of `impl/run_tests_v10.py`,
so a future edit to any prior package turns the v0.10 Builder suite red
rather than passing unnoticed.
