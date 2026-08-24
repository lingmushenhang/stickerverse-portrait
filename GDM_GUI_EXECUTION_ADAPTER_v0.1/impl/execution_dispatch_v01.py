"""Execution-class dispatch for API, MCP, CLI, BROWSER, COMPUTER_GUI.

Every class maps to a SIMULATION function. There is no live branch to enable:
the table has one column, not two. A class the table does not know is refused
rather than defaulted (rule 5's disposition applied to execution classes).
"""

import browser_adapter_shadow_v01 as BROWSER_ADAPTER
import computer_adapter_shadow_v01 as COMPUTER_ADAPTER
import gui_capability_v01 as C

_SEALED = C.sealed_interface()

EXECUTION_CLASS_UNKNOWN = "EXECUTION_CLASS_UNKNOWN"
ADAPTER_UNAVAILABLE = "ADAPTER_UNAVAILABLE"


class _NonGuiShadowAdapter(object):
    """API / MCP / CLI shadow adapter.

    These classes are in scope for the adapter contract, but v0.1 implements
    them as shadow only, exactly like the GUI classes. Nothing here issues a
    request, spawns a process, or calls a tool."""

    def __init__(self, execution_class):
        self.execution_class = execution_class
        self.adapter_id = "%s_ADAPTER_SHADOW_v0.1" % execution_class
        self.real_driver = None

    def capabilities(self):
        return {"ADAPTER_ID": self.adapter_id,
                "EXECUTION_CLASS": self.execution_class,
                "MODE": "SHADOW_ONLY", "REAL_DRIVER_BOUND": False,
                "LIVE_CAPABILITIES_IMPLEMENTED": ()}

    def observe(self, surface_summary):
        if not _SEALED.shadow_only():
            return None, [C.SHADOW_MODE_VIOLATION]
        if type(surface_summary) is not str:
            return None, [ADAPTER_UNAVAILABLE + ":SURFACE_SUMMARY"]
        return {"ADAPTER_ID": self.adapter_id, "SIMULATED": True,
                "SURFACE_DIGEST": C.digest(C.EVIDENCE_DOMAIN,
                                           surface_summary)}, []

    def simulate(self, intent, at, surface_summary_after):
        try:
            if not _SEALED.intact():
                return None, [C.BOUNDARY_TAMPERED]
            if not _SEALED.shadow_only():
                return None, [C.SHADOW_MODE_VIOLATION]
            if _SEALED.live_permitted():
                return None, [C.LIVE_EXECUTION_REFUSED]
            if type(intent) is not dict:
                return None, [ADAPTER_UNAVAILABLE + ":INTENT"]
            if intent.get("EXECUTION_CLASS") != self.execution_class:
                return None, [ADAPTER_UNAVAILABLE + ":EXECUTION_CLASS"]
            return {"ADAPTER_ID": self.adapter_id,
                    "EXECUTION_CLASS": self.execution_class,
                    "SIMULATED": True, "REAL_ACTION_PERFORMED": False,
                    "EXTERNAL_WRITE": 0,
                    "WOULD_HAVE": {"VERB": intent.get("VERB"),
                                   "TARGET_ID": intent.get("TARGET_ID")},
                    "AT": at, "AUTHORITY_EFFECT": "NONE"}, []
        except Exception:
            return None, [ADAPTER_UNAVAILABLE + ":CONTAINED"]


def adapter_for(execution_class):
    """Total. Returns (adapter, findings). Unknown class -> refused."""
    try:
        if execution_class == C.BROWSER:
            return BROWSER_ADAPTER.BrowserShadowAdapter(), []
        if execution_class == C.COMPUTER_GUI:
            return COMPUTER_ADAPTER.ComputerShadowAdapter(), []
        if execution_class in (C.API, C.MCP, C.CLI):
            return _NonGuiShadowAdapter(execution_class), []
        return None, [EXECUTION_CLASS_UNKNOWN + ":" + str(execution_class)]
    except Exception:
        return None, [EXECUTION_CLASS_UNKNOWN + ":CONTAINED"]


def supported_classes():
    return tuple(C.EXECUTION_CLASSES)
