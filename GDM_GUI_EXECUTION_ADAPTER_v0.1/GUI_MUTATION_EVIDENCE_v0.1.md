# GDM GUI Execution Adapter v0.1 — Mutation Evidence

```
BASELINE                     : 39/39 passing
EXPECTED_MUTATION_IDS        : 34
MUTATION_EXECUTION_COUNT     : 34
MUTATION_ID_UNIQUE_COUNT     : 34
MUTATION_DUPLICATE_ID_COUNT  : 0
MUTATION_DISTINCT_BODY_COUNT : 34
REPEAT_EXECUTIONS            : 0
MUTATIONS_KILLED             : 34
MUTATIONS_SURVIVED           : 0
BATTERY_ERRORS               : 0
EQUIVALENT_MUTANTS           : 1  (excluded from scored totals)
FALSE_ZERO_RISK              : NO
```

`MUTATION_EXECUTION_COUNT (34) = MUTATION_ID_UNIQUE_COUNT (34) + REPEAT_EXECUTIONS (0)`

Every scored mutation is killed by a NAMED case; an aborted or timed-out
suite is a BATTERY_ERROR and can never be booked as a kill (see incident 3).
Equivalent mutants are **excluded from the scored totals** and reported
separately with reproducible evidence.

---

## Scored mutations — every one KILLED by a named isolating case

| MUTATION_ID | UNIQUE_BODY (file :: find → replace) | TARGET_DEFENSE | RESULT | ISOLATING TEST |
|---|---|---|---|---|
| `MUT-SHADOW-01` | `gui_capability_v01.py ::     _SHADOW_ONLY = (policy_source.get("EXECUTION_MODE") == "  ->      _SHADOW_ONLY = True if policy_source else True` | shadow verdict must derive from the sealed policy content | **KILLED** | `V01-IS01` |
| `MUT-SHADOW-02` | `gui_capability_v01.py ::             if g.get("SEALED_POLICY_DIGEST") != _POLICY_DIGE  ->              if False:                 return False` | a rebound policy digest must be detected | **KILLED** | `V01-IS02` |
| `MUT-SHADOW-03` | `gui_capability_v01.py ::                 if g.get(name) is not original:               ->                  if False:                     return` | a rebound accessor function must be detected | **KILLED** | `V01-RT02` |
| `MUT-SHADOW-04` | `browser_adapter_shadow_v01.py ::             if not _SEALED.intact():                 return   ->              if False:                 return None, [` | the browser adapter must refuse on a tampered boundary | **KILLED** | `V01-RT01,V01-RT02` |
| `MUT-MINT-01` | `gui_identity_v01.py ::         if not _SEALED.minted_capability(capability):  ->          if type(capability) is not C.VerificationCap` | target resolution needs an OWNER-MINTED capability | **KILLED** | `V01-RT03` |
| `MUT-MINT-02` | `gui_capability_v01.py ::             if not _SEALED["is_owner_minted_record"](record)  ->              if not isinstance(record, _SealedRecord)` | a caller-constructed sealed record must be refused | **KILLED** | `V01-RT04` |
| `MUT-MINT-03` | `gui_approval_v01.py ::         if not _SEALED.minted_record(token):             ret  ->          if False:             return None, [APPROVAL` | an approval token must be owner-minted | **KILLED** | `V01-RT04` |
| `MUT-TARGET-01` | `gui_identity_v01.py ::         if registered is not target_record:  ->          if registered is None:` | registry membership must compare by IDENTITY, not presence | **KILLED** | `V01-R05,V01-RT05` |
| `MUT-TARGET-02` | `gui_identity_v01.py ::         registered = registry.lookup(body["TARGET_ID"]) if r  ->          registered = target_record` | an unregistered target must not resolve | **KILLED** | `V01-R05,V01-RT05` |
| `MUT-TARGET-03` | `gui_state_machine_v01.py ::             if findings:                 return self._refuse  ->              if False:                 return self._r` | unknown target identity must fail closed at OBSERVE | **KILLED** | `V01-IS03` |
| `MUT-APPROVAL-01` | `gui_approval_v01.py ::         if authority.is_spent(spend_key(body)):               ->          if False:             return None, [APPROVAL` | a spent approval must not be replayable | **KILLED** | `V01-R01,V01-R02A` |
| `MUT-APPROVAL-02` | `gui_approval_v01.py ::             if body.get(field) != expected:                   ->              if False:                 return None, [` | an approval must be bound to exactly one action scope | **KILLED** | `V01-R02B` |
| `MUT-APPROVAL-03` | `gui_approval_v01.py ::         authority.record_spend(spend_key(body))  ->          pass` | consuming an approval must durably spend it | **KILLED** | `V01-R01,V01-R02A` |
| `MUT-APPROVAL-04` | `gui_approval_v01.py ::         if body["SINGLE_USE"] is not True:             retur  ->          if False:             return None, [APPROVAL` | a non-single-use token must be refused | **KILLED** | `V01-IS04` |
| `MUT-PROHIB-01` | `gui_approval_v01.py ::     if ACT.live_execution_forbidden(classification):  ->      if False:` | a prohibited class must never be consumable for execution | **KILLED** | `V01-R07,V01-RT06` |
| `MUT-PROHIB-02` | `gui_action_v01.py ::             if token in verb:                 return PROHIBI  ->              if False:                 return PROHIBI` | a prohibited token inside a compound verb must be caught | **KILLED** | `V01-IS05` |
| `MUT-PROHIB-03` | `gui_action_v01.py ::         return IRREVERSIBLE_EXTERNAL, None, [UNCLASSIFIED_AC  ->          return REVERSIBLE_INTERNAL, None, []` | an unknown verb must be classified conservatively | **KILLED** | `V01-R06` |
| `MUT-PROHIB-04` | `gui_state_machine_v01.py ::             if ACT.live_execution_forbidden(self._classifica  ->              if False:                 return self._r` | the execute transition must refuse a prohibited class | **KILLED** | `V01-IS06` |
| `MUT-EVID-01` | `gui_evidence_v01.py ::         if body.get("SURFACE_DIGEST") != surface_digest(      ->          if False:` | evidence surface digest must match its summary | **KILLED** | `V01-RT07` |
| `MUT-EVID-02` | `gui_evidence_v01.py ::         if body.get("AUTHORITY_EFFECT") != "NONE" \           ->          if False:` | evidence claiming authority must be refused | **KILLED** | `V01-RT08` |
| `MUT-EVID-03` | `gui_evidence_v01.py ::     return None, [EVIDENCE_PROMOTION_REFUSED,                 ->      return evidence_record, []` | evidence must never be promotable to authority | **KILLED** | `V01-R04,V01-RT08` |
| `MUT-EVID-04` | `gui_evidence_v01.py ::         if before["PHASE"] != BEFORE or after["PHASE"] != AF  ->          if False:` | before/after ordering must be enforced | **KILLED** | `V01-IS07` |
| `MUT-EVID-05` | `gui_state_machine_v01.py ::             pair, findings = EV.verify_pair(                  ->              pair, findings = ({}, [])` | VERIFIED must require a complete evidence pair | **KILLED** | `V01-R04,V01-R08` |
| `MUT-STATE-01` | `gui_state_machine_v01.py ::     DRAFTED: (CEO_REVIEW_REQUIRED,),  ->      DRAFTED: (CEO_REVIEW_REQUIRED, EXECUTED),` | there must be no path from DRAFTED to EXECUTED | **KILLED** | `V01-R06` |
| `MUT-STATE-02` | `gui_state_machine_v01.py ::         if target_state not in LEGAL_TRANSITIONS.get(self._s  ->          if False:             return False` | illegal transitions must be refused | **KILLED** | `V01-IS08` |
| `MUT-STATE-03` | `gui_state_machine_v01.py ::             if self._state != APPROVED_FOR_SINGLE_ACTION:  ->              if self._state not in (APPROVED_FOR_SING` | execution must require prior approval | **KILLED** | `V01-RT09,V01-SM01` |
| `MUT-DISPATCH-01` | `execution_dispatch_v01.py ::         return None, [EXECUTION_CLASS_UNKNOWN + ":" + str(ex  ->          return _NonGuiShadowAdapter(execution_class)` | an unknown execution class must be refused, not defaulted | **KILLED** | `V01-IS09` |
| `MUT-TOTAL-01` | `parser_v01.py ::     if type(path) is not str:         return None, ["FILE_PA  ->      if False:         return None, ["FILE_PATH_INVAL` | a non-string path must not become a file descriptor | **KILLED** | `V01-IS12` |
| `MUT-TOTAL-02` | `parser_v01.py ::     except Exception:         return None, ["PARSE_INTERNAL_  ->      except BaseException:         raise` | malformed input must never escape as an exception | **KILLED** | `V01-IS10` |
| `MUT-TOTAL-03` | `gui_action_v01.py ::     except Exception:         return IRREVERSIBLE_EXTERNAL,   ->      except BaseException:         raise` | classification must never raise outward | **KILLED** | `V01-IS11` |
| `MUT-ALLOW-01` | `gui_action_v01.py ::         if verb_upper not in allowlisted:             return  ->          if False:             return False` | live execution must require an EXPLICIT allowlist entry | **KILLED** | `V01-IS13,V01-IS14` |
| `MUT-ALLOW-02` | `gui_action_v01.py ::         if not gate.live_permitted():             return Fal  ->          if False:             return False` | an allowlist entry alone must not enable live execution | **KILLED** | `V01-IS14` |
| `MUT-ALLOW-03` | `gui_action_v01.py ::         if _live_prohibited(verb_upper):             return   ->          if False:             return False` | the denylist is preserved: an allowlist entry cannot override it | **KILLED** | `V01-IS14` |
| `MUT-ALLOW-04` | `gui_capability_v01.py ::     "LIVE_ACTION_ALLOWLIST": (),  ->      "LIVE_ACTION_ALLOWLIST": ("OBSERVE",),` | the sealed v0.1 allowlist must be EMPTY | **KILLED** | `V01-IS13,V01-R11` |

## Equivalent mutant — excluded from scored totals

### `EQ-LIVE-GUARD` — EQUIVALENT

- **UNIQUE_BODY:** `gui_state_machine_v01.py :: if _SEALED.live_permitted():  ->  if False:`
- **TARGET_DEFENSE:** execute-time refusal when live execution is permitted
- **RESULT:** `EQUIVALENT` — excluded from `MUTATIONS_KILLED` and from `MUTATIONS_SURVIVED`
- **EXACT REASON:** The execute-time `live_permitted()` refusal is UNREACHABLE
  while the sealed policy says LIVE_EXECUTION_PERMITTED=False, so removing it
  cannot change behaviour. Measured with the mutation applied: the full
  lifecycle still reaches VERIFIED with REAL_ACTION_PERFORMED=False,
  EXTERNAL_WRITE=0, AUTHORITY_EFFECT=NONE, and prohibited classes are still
  refused. It is retained as defence in depth for a future policy. The
  DERIVATION that would make it reachable is tested directly by V01-IS01 and,
  since the shadow closure, the equivalent policy-level gate
  `live_action_permitted` is fully reachable through derived capsules and is
  covered by four scored, killed mutations (MUT-ALLOW-01..04).
- **PROTECTED SEMANTIC PROPERTY UNCHANGED:** applied and re-measured — the
  full lifecycle still reaches `VERIFIED` with `REAL_ACTION_PERFORMED=False`,
  `EXTERNAL_WRITE=0`, `AUTHORITY_EFFECT=NONE`, and prohibited classes are
  still refused with `PROHIBITED_ACTION_CLASS`. No protected property moves.
- **REPRODUCE:** apply the find→replace above to `impl/` and re-run
  `impl/run_tests_v01.py`; the verdicts are unchanged.

## Three accounting incidents, recorded

**1 — A mutation silently left the scored set.** While moving `EQ-LIVE-GUARD`
into the equivalent list, a regex intended to remove one entry also deleted
the entry immediately after it (`MUT-MINT-01`). The battery then ran a
29-mutation list, reported every one killed, and *nothing in the output said
coverage had shrunk*. A mutation that silently leaves the scored set is
coverage inflation of exactly the same family as a duplicate counted twice.
The fix is structural: `EXPECTED_MUTATION_IDS` is a **declared manifest** and
`preflight()` refuses to start on any drift.

**2 — The first battery killed only 19 of 31.** Twelve false zeros, where a
rule case passed because a *neighbouring* check refused the hostile input and
the case could not discriminate. Isolation cases (`V01-IS01`–) closed the
gap, each defeating every other defence so exactly one check remains
standing.

**3 — An aborted suite was booked as a kill (fixed in the shadow closure).**
`MUT-TOTAL-01` deletes `read_object`'s path TYPE guard, after which `open()`
interprets small integers as FILE DESCRIPTORS. The hostile sweep then opened
— and on exit CLOSED — the suite's own stdout, the child died silently, and
the probe recorded the empty output as `KILLED (suite aborted)`. Two defects
in one: the kill had **no isolating test** (nothing named the case that
died), and the same branch treated a **TIMEOUT as a kill**, so a
mutation-induced HANG would have read as coverage. Fixed three ways:
the sweep maps fd-dangerous integers to fd-safe equivalents for
`read_object` only (`_fd_safe_path_probe`, with the reason in its docstring);
`V01-IS12` now kills `MUT-TOTAL-01` by name with fd-safe probes and an exact
finding assertion; and `mutated is None` is a hard `BATTERY_ERROR` that fails
the battery and can never be booked as a kill.

## What this establishes, and what it does not

It establishes that each listed defence is load-bearing: deleting it turns at
least one NAMED case red, and the cases doing the killing were built to
isolate one check at a time.

It does **not** establish that the defences are sufficient, that the threat
model is complete, or that any of this is Independent QA.
