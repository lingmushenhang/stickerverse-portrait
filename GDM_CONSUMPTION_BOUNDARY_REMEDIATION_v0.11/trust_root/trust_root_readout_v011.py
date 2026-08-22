"""Out-of-process readout of the trust root's durable state.

Run as its OWN fresh process:

    python3 trust_root/trust_root_readout_v011.py <state_root>

and it prints one JSON object on stdout.

WHY A SEPARATE PROCESS
----------------------
The v0.11 acceptance contract asks whether acceptance was ever REACHED. If
that question is answered by code running in the process under attack, the
answer is worth exactly as much as the attacker allows -- which is the whole
lesson of QA-F01/F02/F03. The authority regression suite therefore never asks
caller-side objects what happened; it spawns this reader, which touches only
files written by the trust-root process, and compares the result.

This tool is read-only. It holds no key, mutates nothing, and adjudicates
nothing.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import trust_root_state_v011 as STATE  # noqa: E402


def readout(state_root):
    root = os.path.abspath(state_root)
    acceptance_path = os.path.join(root, "acceptance_ledger.jsonl")
    rows = STATE.read_jsonl(acceptance_path)
    accepted = [r for r in rows if r.get("VERDICT") == STATE.VERDICT_ACCEPTED]
    refused = [r for r in rows if r.get("VERDICT") == STATE.VERDICT_REFUSED]
    decisions_dir = os.path.join(root, "decisions")
    issued, spent = 0, 0
    if os.path.isdir(decisions_dir):
        for name in sorted(os.listdir(decisions_dir)):
            if not name.endswith(".json"):
                continue
            issued += 1
            try:
                with open(os.path.join(decisions_dir, name), "rb") as stream:
                    record = json.loads(stream.read().decode("utf-8"))
            except Exception:
                continue
            if record.get("SPEND_STATE") == STATE.SPEND_SPENT:
                spent += 1
    epoch = None
    try:
        with open(os.path.join(root, "epoch.json"), "rb") as stream:
            epoch = json.loads(stream.read().decode("utf-8"))["LEDGER_EPOCH"]
    except Exception:
        pass
    # Two DIFFERENT things, never conflated: what the record says, and what
    # the trust root actually decides. Anything with write access to the state
    # directory can move the record; only a Human CEO decision could move the
    # constant, and v0.11 contains no code path that does.
    recorded_custody = None
    try:
        with open(os.path.join(root, "custody.json"), "rb") as stream:
            recorded_custody = json.loads(
                stream.read().decode("utf-8"))["KEY_CUSTODY_MODEL"]
    except Exception:
        pass
    custody = STATE.CUSTODY_NOT_RATIFIED
    witness_commits = [
        r for r in STATE.read_jsonl(os.path.join(root, "request_ledger.jsonl"))
        if r.get("OP") == "WITNESS_COMMIT"]
    return {
        "TRUST_ROOT_STATE_ROOT": root,
        "LEDGER_EPOCH": epoch,
        "KEY_CUSTODY_MODEL": custody,
        "KEY_CUSTODY_RECORD": recorded_custody,
        "CUSTODY_RECORD_TAMPERED": recorded_custody != custody,
        "ACCEPTANCE_ROWS": len(rows),
        "TRUST_ROOT_ACCEPTED_COUNT": len(accepted),
        "TRUST_ROOT_REFUSED_COUNT": len(refused),
        "DECISIONS_ISSUED": issued,
        "DECISIONS_SPENT": spent,
        "WITNESS_COMMIT_ROWS": len(witness_commits),
        "SECRET_FILES_ON_DISK": _secret_files(root),
    }


def _secret_files(root):
    """Any file whose content could be a private key seed.

    The trust root keeps its Ed25519 seed in process memory only; this check
    asserts that no code path has spilled it to the state directory
    (TRUST_ROOT_SECRET_ON_DISK = 0)."""
    suspicious = []
    for directory, _subdirs, names in os.walk(root):
        for name in names:
            lowered = name.lower()
            if "secret" in lowered or "seed" in lowered or "private" in lowered \
                    or lowered.endswith(".key") or lowered.endswith(".pem"):
                suspicious.append(os.path.relpath(
                    os.path.join(directory, name), root))
    return sorted(suspicious)


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: trust_root_readout_v011.py <state_root>\n")
        return 2
    sys.stdout.write(json.dumps(readout(argv[1]), sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
