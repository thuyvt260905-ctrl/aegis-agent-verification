"""Read-only completion gate for integration with agent hosts."""
import json
import subprocess

from aegis_engine import assert_approved, verify_contract
from aegis_recovery import digest
from aegis_replay import unseal

EXIT = {"PASS": 0, "FAIL": 1, "BLOCKED": 2}


def decide(root, contract, approved, evidence, expected, claimed=None):
    """Recompute the gate; a model claim never authorizes or overrides it."""
    if claimed is not None and claimed not in EXIT:
        raise ValueError("invalid claimed status")
    try:
        assert_approved(contract, approved)
        digest(expected)
        bundle = unseal(evidence, expected)
        report = verify_contract(root, contract, approved, bundle["receipts"])
    except (ValueError, TypeError, KeyError, OSError, subprocess.SubprocessError):
        report = {"status": "BLOCKED", "checks": {},
                  "reasons": ["missing or invalid approval, evidence or source"]}
    status = report["status"]
    return {"status": status, "gate": report, "claimed_status": claimed,
            "claim_matches_gate": None if claimed is None else claimed == status,
            "completion_allowed": status == "PASS",
            "project_checks_executed": False, "authorization_transferred": False}


def add_command(subs):
    p = subs.add_parser("gate", help="Evaluate sealed evidence before accepting completion")
    for name in ("root", "contract", "approved-digest", "evidence", "expected-digest"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--claimed-status", choices=tuple(EXIT))


def dispatch(args, load):
    try:
        result = decide(args.root, load(args.contract), args.approved_digest,
                        load(args.evidence), args.expected_digest, args.claimed_status)
    except (ValueError, OSError):
        result = {"status": "BLOCKED", "gate": {"status": "BLOCKED", "checks": {},
                  "reasons": ["contract or evidence unavailable or invalid"]},
                  "claimed_status": args.claimed_status,
                  "claim_matches_gate": None if args.claimed_status is None else args.claimed_status == "BLOCKED",
                  "completion_allowed": False, "project_checks_executed": False,
                  "authorization_transferred": False}
    print(json.dumps(result, indent=2))
    return EXIT[result["status"]]
