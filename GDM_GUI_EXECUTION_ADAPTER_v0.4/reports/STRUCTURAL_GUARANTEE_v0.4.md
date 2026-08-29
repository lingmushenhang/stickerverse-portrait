# GDM GUI Execution Adapter v0.4 — structural Shadow guarantee

A static and reachability proof over the shipped package, independent of runtime behaviour. Regenerate with `python3 tests/structural_shadow_v04.py`.

Checks are AST-based, not text searches: a module that documents "the caller must not retain `OWNER_SERVICE_PATH`" is keeping the promise, and a text search cannot tell the difference.

```text
PASS   NO_REAL_DRIVER_IMPORT                  []
PASS   NO_NETWORK_CLIENT_IN_SERVICE           []
PASS   NO_DYNAMIC_CODE_LOAD                   []
PASS   NO_SPAWN_IN_SERVICE_OR_CALLER          []
PASS   SUPERVISOR_IS_THE_ONLY_LAUNCHER        exactly 1 fork, exec'ing the pinned interpreter
PASS   ADAPTERS_ARE_SHADOW_ONLY               5 classes
PASS   ADAPTER_MODULE_HAS_NO_IO               no I/O primitive is named in the adapter module
PASS   LIVE_EXECUTION_PERMITTED_IS_FALSE      
PASS   LIVE_ALLOWLIST_IS_EMPTY                
PASS   LIVE_GUI_CAPABILITY_IS_NO              
PASS   PRODUCTION_AUTHORITY_IS_NO             
PASS   TARGET_MODE_IS_SHADOW_REFERENCE_ONLY   
PASS   GUI_EVIDENCE_IS_NOT_GDM_AUTHORITY      
PASS   NO_LIVE_PERMIT_RETURN                  ['Constant(value=False)']
PASS   KILL_INJECTOR_DEFINED                  
PASS   KILL_INJECTOR_CALLS_ONLY_ENV_AND_EXIT  calls only ['_exit', 'get']
PASS   KILL_INJECTOR_RETURNS_NO_VALUE         
PASS   KILL_INJECTOR_EXITS                    os._exit present
PASS   KILL_INJECTOR_RESULT_NEVER_CONSUMED    8 call sites, all bare statements
PASS   KILL_POINTS_ARE_DECLARED               8 declared kill points
PASS   KILL_ENV_NOT_CALLER_REACHABLE          the caller cannot name a kill point
PASS   KILL_ENV_NOT_SMUGGLABLE_VIA_EXTRA_ENV  extra_env cannot install a kill selector
PASS   CALLER_HOLDS_NO_AUTHORITY              15 authority objects absent
PASS   CALLER_IMPORTS_ONLY_PURE_MODULES       ['core_v04', 'secrets', 'socket', 'wire_v04']
PASS   CALLER_TICKET_IS_MINIMAL               ['ENDPOINT', 'EPOCH', 'OWNER_PROCESS_IDENTITY', 'PROTOCOL_VERSION', 'RELEASE_DIGEST', 'SESSION_ID', 'SESSION_KEY_HEX']
PASS   CALLER_HAS_NO_FALLBACK                 every caller except-handler raises a typed refusal; none returns an answer
PASS   CALLER_DECLARES_ITS_ABSENCES           14 declared absences
PASS   OPS_ARE_CLOSED                         16 operations
PASS   EVERY_OP_HAS_ONE_HANDLER               16 handlers
PASS   OPS_PARTITIONED                        8 read-only + 8 mutating
PASS   RECOVERY_VOCABULARY_CLOSED             ['FATAL_STOP', 'QUARANTINE', 'RECONCILIATION_REQUIRED', 'ROLLBACK', 'ROLL_FORWARD']
PASS   RELEASE_MANIFEST_COVERS_SERVICE        6 image files
PASS   RELEASE_IMAGE_SELF_MEASURES            dd86c5fee97b7e8e
PASS   LIVE_GUI_CAPABILITY_VALUE              NO
PASS   PRODUCTION_AUTHORITY_VALUE             NO
PASS   GUI_EVIDENCE_VALUE                     NOT_GDM_AUTHORITY
PASS   NO_P4_IDENTIFIER_IN_PACKAGE            no P4 name is defined or referenced
PASS   P4_DENIED_BY_POLICY                    

ADAPTER_EXTERNAL_WRITE_COUNT = 0
AUTHORITY_TRANSPORT_PROCESS_SPAWN = 1
DYNAMIC_DRIVER_LOAD_PATH_COUNT = 0
GUI_EVIDENCE = NOT_GDM_AUTHORITY
KILL_POINT_CALL_SITES = 8
LIVE_EXECUTION_PATH_COUNT = 0
LIVE_GUI_CAPABILITY = NO
NETWORK_EXECUTION_PATH_COUNT = 0
P4_OPEN = NO
PRODUCTION_AUTHORITY = NO
REAL_DRIVER_IMPORT_COUNT = 0
REAL_GUI_ACTION_COUNT = 0
SUBPROCESS_EXECUTION_PATH_COUNT = 0

STRUCTURAL_SHADOW_GUARANTEE = PASS
```

**Stop for Human CEO.**
