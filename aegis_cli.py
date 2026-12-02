"""CLI for the local AEGIS prototype."""
import argparse
import json
import subprocess
from pathlib import Path

from aegis_dx import add_commands, dispatch
import aegis_recovery
import aegis_gate
from aegis_protocol import canonical_digest, strict_loads, validate_contract
from aegis_replay import seal, unseal, replay
from aegis_engine import run_contract, snapshot, verify_contract

MAX_JSON_BYTES = 4 * 1024 * 1024

def load(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_JSON_BYTES + 1)
    if len(data) > MAX_JSON_BYTES:
        raise ValueError("JSON input exceeds size limit")
    try:
        return strict_loads(data.decode("utf-8"))
    except RecursionError as exc:
        raise ValueError("JSON nesting exceeds parser limit") from exc

def main(argv=None):
    parser = argparse.ArgumentParser(prog="aegis", description="Local completion verification")
    parser.add_argument("--version", action="version", version="aegis 0.1.0-alpha.2")
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("digest", "fingerprint", "run", "verify", "replay"):
        p = subs.add_parser(action)
        p.add_argument("--contract", required=True)
        if action != "digest":
            p.add_argument("--root", required=True)
        if action in {"run", "verify", "replay"}:
            p.add_argument("--approved-digest", required=True)
        if action in {"verify", "replay"}:
            p.add_argument("--evidence", required=True)
            p.add_argument("--expected-digest")
        if action == "run":
            p.add_argument("--seal", action="store_true")
        if action == "replay":
            p.add_argument("--strict-output", action="store_true")
    add_commands(subs)
    aegis_recovery.add_commands(subs)
    aegis_gate.add_command(subs)
    args = parser.parse_args(argv)
    try:
        if args.action == "gate":
            return aegis_gate.dispatch(args, load)
        if args.action in {"checkpoint", "resume"}:
            return aegis_recovery.dispatch(args, load)
        if args.action in {"init", "doctor", "check", "report"}:
            return dispatch(args, load)
        contract = load(args.contract)
        validate_contract(contract)
        if args.action == "digest":
            print(canonical_digest(contract))
            return 0
        if args.action == "fingerprint":
            print(snapshot(args.root, contract))
            return 0
        if args.action == "run":
            result = run_contract(args.root, contract, args.approved_digest)
            status = result["report"]["status"]
            if args.seal:
                result = seal(result)
        elif args.action == "replay":
            result = replay(args.root, contract, args.approved_digest, load(args.evidence), args.strict_output, args.expected_digest)
            status = result["status"]
        else:
            bundle = load(args.evidence)
            if isinstance(bundle, dict) and "bundle" in bundle:
                bundle = unseal(bundle, args.expected_digest)
            elif args.expected_digest is not None:
                raise ValueError("expected digest requires sealed evidence")
            if not isinstance(bundle, dict) or "receipts" not in bundle:
                raise ValueError("invalid evidence bundle")
            result = verify_contract(args.root, contract, args.approved_digest, bundle["receipts"])
            status = result["status"]
        print(json.dumps(result, indent=2))
        return {"PASS":0, "FAIL":1, "BLOCKED":2}[status]
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED", "reasons":[str(exc)]}))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
