"""GDM GUI Execution Adapter v0.4 — Shadow simulators (service-side only).

The ONLY adapter implementations, linked into the owner service image and
covered by the pinned release digest. Each is a pure function of primitives: it
opens no browser, drives no desktop, reads no screen, sends no packet, launches
no process and writes no file. There is no live capability behind any flag.

This module lives inside the owner service process. It is never reachable from
the caller, and the caller cannot select the directory it is imported from
(FT-030): the supervisor pins the whole service image by digest before launch.
"""

import core_v04 as CORE

_ADAPTER_IDS = {
    CORE.BROWSER: "BROWSER_ADAPTER_SHADOW_v0.4",
    CORE.COMPUTER_GUI: "COMPUTER_ADAPTER_SHADOW_v0.4",
    CORE.API: "API_ADAPTER_SHADOW_v0.4",
    CORE.MCP: "MCP_ADAPTER_SHADOW_v0.4",
    CORE.CLI: "CLI_ADAPTER_SHADOW_v0.4",
}

SHADOW_REFUSED = "SHADOW_ADAPTER_REFUSED"


class ShadowSimulator(object):
    """Final. One instance per execution class, owner-registered inside the
    service. ``simulate`` receives already-validated primitives and returns the
    closed Shadow record. It performs no external action of any kind."""

    __slots__ = ("_execution_class", "_adapter_id")

    def __init_subclass__(cls, **kwargs):
        raise TypeError("SHADOW_SIMULATOR_FINAL")

    def __init__(self, execution_class):
        if execution_class not in _ADAPTER_IDS:
            raise CORE.Refusal(SHADOW_REFUSED + ":EXECUTION_CLASS")
        object.__setattr__(self, "_execution_class", execution_class)
        object.__setattr__(self, "_adapter_id", _ADAPTER_IDS[execution_class])

    def __setattr__(self, name, value):
        raise AttributeError("SHADOW_SIMULATOR_IMMUTABLE")

    def __delattr__(self, name):
        raise AttributeError("SHADOW_SIMULATOR_IMMUTABLE")

    @property
    def adapter_id(self):
        return self._adapter_id

    @property
    def execution_class(self):
        return self._execution_class

    def simulate(self, action_id, target_identity, intent_fingerprint,
                 gui_mode, verb, payload_summary, created_at):
        for value in (action_id, target_identity, intent_fingerprint,
                      gui_mode, verb, payload_summary, created_at):
            if not CORE.exact_str(value):
                raise CORE.Refusal(SHADOW_REFUSED + ":INPUT_TYPE")
        would_have = ("SHADOW_WOULD_HAVE:" + verb + ":" +
                      payload_summary)[:CORE.MAX_STR_LEN]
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
            "WOULD_HAVE_SUMMARY": would_have,
            "CREATED_AT": created_at,
            "PRODUCER_IDENTITY": self._adapter_id,
            "SCHEMA_VERSION": CORE.SCHEMA_VERSION,
        }


def build_registry():
    """Owner-only. Called once inside the service at bootstrap. Returns an
    immutable mapping execution_class -> ShadowSimulator, plus a registry
    digest bound to each instance's identity."""
    adapters = {}
    for execution_class in CORE.EXECUTION_CLASSES:
        adapters[execution_class] = ShadowSimulator(execution_class)
    items = tuple(sorted(adapters.items()))
    registry_digest = CORE.digest(
        "GDM-GUI-V04-ADAPTER-REGISTRY",
        *[cls + ":" + inst.adapter_id for cls, inst in items])
    return adapters, registry_digest
