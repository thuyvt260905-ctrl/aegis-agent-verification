"""Evidence sealing and local re-execution. Digests are not signatures."""
from aegis_protocol import canonical_digest
from aegis_engine import assert_approved, run_contract, snapshot, verify_contract

def seal(bundle):
    if not isinstance(bundle, dict) or set(bundle) != {"receipts", "report"}:
        raise ValueError("invalid run bundle")
    return {"version": "1.0", "bundle": bundle, "bundle_digest": canonical_digest(bundle)}

def unseal(envelope, expected_digest=None):
    if not isinstance(envelope, dict) or set(envelope) != {"version", "bundle", "bundle_digest"} or envelope["version"] != "1.0":
        raise ValueError("invalid evidence envelope")
    bundle = envelope["bundle"]
    actual = seal(bundle)["bundle_digest"]
    if actual != envelope["bundle_digest"] or (expected_digest is not None and actual != expected_digest):
        raise ValueError("evidence digest mismatch")
    return bundle

def replay(root, contract, approved_digest, envelope, strict_output=False, expected_digest=None):
    assert_approved(contract, approved_digest)
    bundle = unseal(envelope, expected_digest)
    original = verify_contract(root, contract, approved_digest, bundle["receipts"])
    if original["status"] != "PASS":
        return {"status": "BLOCKED", "reason": "original evidence is not a current PASS", "original": original}
    before = snapshot(root, contract)
    fresh = run_contract(root, contract, approved_digest)
    fresh_report = fresh["report"]
    if snapshot(root, contract) != before:
        return {"status": "BLOCKED", "reason": "source changed during replay", "fresh": fresh}
    if fresh_report["status"] != "PASS":
        return {"status": fresh_report["status"], "reason": "re-execution did not pass", "fresh": fresh}
    old = {r["check_id"]: r for r in bundle["receipts"]}
    comparisons = []
    for receipt in fresh["receipts"]:
        prior = old[receipt["check_id"]]
        if receipt["source_before"] != before or receipt["source_after"] != before or prior["source_before"] != before or prior["source_after"] != before:
            return {"status": "BLOCKED", "reason": "source mismatch across replay", "fresh": fresh}
        comparisons.append({"check_id": receipt["check_id"], "output_matches": receipt["output_digest"] == prior["output_digest"]})
    mismatch = any(not c["output_matches"] for c in comparisons)
    return {"status": "BLOCKED" if strict_output and mismatch else "PASS",
            "reason": "output differs in strict mode" if strict_output and mismatch else "approved checks passed again",
            "comparisons": comparisons, "fresh": fresh}
