"""GDM GUI Execution Adapter v0.2 — Shadow simulators.

The ONLY adapter implementations in the reachable production graph. Each is a
pure function of primitives: it opens no browser, drives no desktop, reads no
screen, sends no packet, launches no process and writes no file. The owner
boundary registers exactly one instance of each at bootstrap, by exact object
identity and exact class; nothing else can be dispatched.

A live capability is not a flag here — there is no code behind one. Adding
live capability would be new code under a new Human CEO decision.
"""

import gui_core_v02 as CORE

BROWSER = "BROWSER"
COMPUTER_GUI = "COMPUTER_GUI"
API = "API"
MCP = "MCP"
CLI = "CLI"

_ADAPTER_IDS = {
    BROWSER: "BROWSER_ADAPTER_SHADOW_v0.2",
    COMPUTER_GUI: "COMPUTER_ADAPTER_SHADOW_v0.2",
    API: "API_ADAPTER_SHADOW_v0.2",
    MCP: "MCP_ADAPTER_SHADOW_v0.2",
    CLI: "CLI_ADAPTER_SHADOW_v0.2",
}

SHADOW_REFUSED = "SHADOW_ADAPTER_REFUSED"


class ShadowSimulator(object):
    """Final. One instance per execution class, owner-registered. The
    ``simulate`` method receives already-validated primitives from the owner
    boundary and returns the closed Shadow result record. It performs no
    external action of any kind."""

    __slots__ = ("_execution_class", "_adapter_id")

    def __init_subclass__(cls, **kwargs):
        raise TypeError("SHADOW_SIMULATOR_FINAL")

    def __init__(self, execution_class):
        if execution_class not in _ADAPTER_IDS:
            raise CORE.Refusal(SHADOW_REFUSED + ":EXECUTION_CLASS")
        object.__setattr__(self, "_execution_class", execution_class)
        object.__setattr__(self, "_adapter_id",
                           _ADAPTER_IDS[execution_class])

    def __setattr__(self, name, value):
        raise AttributeError("SHADOW_SIMULATOR_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SHADOW_SIMULATOR_IMMUTABLE")

    def __copy__(self):
        raise CORE.Refusal(SHADOW_REFUSED + ":COPY")

    def __deepcopy__(self, memo):
        raise CORE.Refusal(SHADOW_REFUSED + ":COPY")

    def __reduce__(self):
        raise CORE.Refusal(SHADOW_REFUSED + ":SERIALIZE")

    def __reduce_ex__(self, protocol):
        raise CORE.Refusal(SHADOW_REFUSED + ":SERIALIZE")

    @property
    def adapter_id(self):
        return self._adapter_id

    @property
    def execution_class(self):
        return self._execution_class

    def simulate(self, action_id, target_identity, intent_fingerprint,
                 gui_mode, verb, payload_summary, created_at):
        """Pure simulation. Inputs are validated again defensively; the
        result is the closed Shadow record the owner re-validates."""
        for value in (action_id, target_identity, intent_fingerprint,
                      gui_mode, verb, payload_summary, created_at):
            if not CORE.exact_str(value):
                raise CORE.Refusal(SHADOW_REFUSED + ":INPUT_TYPE")
        would_have = "SHADOW_WOULD_HAVE:" + verb + ":" + payload_summary
        return {
            "ADAPTER_ID": self._adapter_id,
            "ACTION_ID": action_id,
            "TARGET_IDENTITY": target_identity,
            "INTENT_FINGERPRINT": intent_fingerprint,
            "EXECUTION_CLASS": self._execution_class,
            "GUI_MODE": gui_mode,
            "SIMULATED": True,
            "REAL_ACTION_PERFORMED": False,
            "EXTERNAL_WRITE": 0,
            "AUTHORITY_EFFECT": "NONE",
            "WOULD_HAVE_SUMMARY": would_have[:CORE.MAX_STR_LEN],
            "CREATED_AT": created_at,
            "PRODUCER_IDENTITY": self._adapter_id,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }
