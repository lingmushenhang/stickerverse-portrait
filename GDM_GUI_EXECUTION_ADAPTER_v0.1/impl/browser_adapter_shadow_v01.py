"""BROWSER_ADAPTER_SHADOW v0.1.

SHADOW. This adapter never opens a browser, never navigates, never clicks,
never types, and never reads a real page. It accepts a description of a
surface and returns a SIMULATED result plus the material for evidence.

There is deliberately no driver handle, no navigate(), no click(), no
type() and no screenshot() that touches anything real. `V01-B14` parses this
module's imports and asserts none of them can reach a browser, so the claim is
checked mechanically rather than asserted in a docstring.

If a future version needs live capability, that is NEW CODE under a NEW Human
CEO decision -- not a flag flipped in this file.
"""

import gui_capability_v01 as C

_SEALED = C.sealed_interface()

ADAPTER_ID = "BROWSER_ADAPTER_SHADOW_v0.1"
EXECUTION_CLASS = C.BROWSER

SHADOW_REFUSED = "BROWSER_SHADOW_REFUSED"

# The set of things a LIVE browser adapter would be able to do. Enumerated
# here ONLY so the shadow adapter can name precisely what it is refusing --
# there is no implementation behind any of them.
LIVE_CAPABILITIES_NOT_IMPLEMENTED = (
    "navigate", "click", "type_text", "submit_form", "upload_file",
    "download_file", "accept_dialog", "execute_script", "set_cookie",
)


class BrowserShadowAdapter(object):

    execution_class = EXECUTION_CLASS
    adapter_id = ADAPTER_ID

    def __init__(self):
        # There is no driver. This attribute exists so that its value is
        # observable by a test, not because anything reads it to decide.
        self.real_driver = None

    def capabilities(self):
        return {
            "ADAPTER_ID": ADAPTER_ID,
            "EXECUTION_CLASS": EXECUTION_CLASS,
            "MODE": "SHADOW_ONLY",
            "REAL_DRIVER_BOUND": False,
            "LIVE_CAPABILITIES_IMPLEMENTED": (),
            "LIVE_CAPABILITIES_NOT_IMPLEMENTED":
                LIVE_CAPABILITIES_NOT_IMPLEMENTED,
        }

    def observe(self, surface_summary):
        """A simulated read of a described surface. Total."""
        try:
            if not _SEALED.shadow_only():
                return None, [C.SHADOW_MODE_VIOLATION]
            if type(surface_summary) is not str:
                return None, [SHADOW_REFUSED + ":SURFACE_SUMMARY"]
            return {"ADAPTER_ID": ADAPTER_ID, "SIMULATED": True,
                    "SURFACE_DIGEST": C.digest(C.EVIDENCE_DOMAIN,
                                               surface_summary)}, []
        except Exception:
            return None, [SHADOW_REFUSED + ":CONTAINED"]

    def simulate(self, intent, at, surface_summary_after):
        """The ONLY execution path. It returns a description of what a live
        adapter WOULD have done. Nothing outside this process changes."""
        try:
            if not _SEALED.intact():
                return None, [C.BOUNDARY_TAMPERED]
            if not _SEALED.shadow_only():
                return None, [C.SHADOW_MODE_VIOLATION]
            if _SEALED.live_permitted():
                return None, [C.LIVE_EXECUTION_REFUSED]
            if type(intent) is not dict:
                return None, [SHADOW_REFUSED + ":INTENT"]
            if intent.get("EXECUTION_CLASS") != EXECUTION_CLASS:
                return None, [SHADOW_REFUSED + ":EXECUTION_CLASS"]
            if type(surface_summary_after) is not str:
                return None, [SHADOW_REFUSED + ":SURFACE_SUMMARY"]
            return {
                "ADAPTER_ID": ADAPTER_ID,
                "EXECUTION_CLASS": EXECUTION_CLASS,
                "SIMULATED": True,
                "REAL_ACTION_PERFORMED": False,
                "EXTERNAL_WRITE": 0,
                "WOULD_HAVE": {
                    "VERB": intent.get("VERB"),
                    "TARGET_ID": intent.get("TARGET_ID"),
                    "PAYLOAD_SUMMARY": intent.get("PAYLOAD_SUMMARY"),
                },
                "AT": at,
                "AUTHORITY_EFFECT": "NONE",
            }, []
        except Exception:
            return None, [SHADOW_REFUSED + ":CONTAINED"]
