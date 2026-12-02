import copy
import json
import unittest
from pathlib import Path
from aegis_protocol import canonical_digest, evaluate, strict_loads, validate_contract

ROOT = Path(__file__).resolve().parents[1]
class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.contract = json.loads((ROOT / "examples/contract.json").read_text(encoding="utf-8"))
        self.source = "a" * 64
        self.approved = canonical_digest(self.contract)
        self.r = dict(version="1.0", check_id="unit", contract_digest=self.approved, source_before=self.source, source_after=self.source, status="passed", exit_code=0, duration_ms=20, output_digest="b"*64)

    def gate(self, receipts=None, contract=None, source=None, approved=None):
        return evaluate(self.contract if contract is None else contract, [self.r] if receipts is None else receipts, self.source if source is None else source, self.approved if approved is None else approved)["status"]

    def test_pass(self): self.assertEqual(self.gate(), "PASS")
    def test_failed(self):
        self.r.update(status="failed", exit_code=1)
        self.assertEqual(self.gate(), "FAIL")
    def test_missing(self): self.assertEqual(self.gate([]), "BLOCKED")
    def test_duplicate(self): self.assertEqual(self.gate([self.r, self.r]), "BLOCKED")
    def test_stale_source(self): self.assertEqual(self.gate(source="c"*64), "BLOCKED")
    def test_changed_during_check(self):
        self.r["source_after"] = "c"*64
        self.assertEqual(self.gate(), "BLOCKED")
    def test_stale_contract(self):
        self.r["contract_digest"] = "c"*64
        self.assertEqual(self.gate(), "BLOCKED")
    def test_approval_mismatch(self): self.assertEqual(self.gate(approved="c"*64), "BLOCKED")
    def test_timeout_error_skipped(self):
        for status in ("timeout", "error", "skipped"):
            with self.subTest(status=status):
                self.r.update(status=status, exit_code=None)
                self.assertEqual(self.gate(), "BLOCKED")
    def test_false_pass(self):
        self.r["exit_code"] = 1
        self.assertEqual(self.gate(), "BLOCKED")
    def test_bool_exit(self):
        self.r["exit_code"] = False
        self.assertEqual(self.gate(), "BLOCKED")
    def test_bad_output_digest(self):
        self.r["output_digest"] = "x"
        self.assertEqual(self.gate(), "BLOCKED")
    def test_unknown_check(self):
        other = dict(self.r, check_id="other")
        self.assertEqual(self.gate([self.r, other]), "BLOCKED")
    def test_empty_checks(self):
        self.contract["checks"] = []
        self.assertEqual(self.gate(approved=canonical_digest(self.contract)), "BLOCKED")
    def test_unknown_criterion_reference(self):
        self.contract["criteria"][0]["required_checks"] = ["other"]
        with self.assertRaises(ValueError): validate_contract(self.contract)
    def test_invalid_paths(self):
        for path in ("../src", "C:/src", "/src", "src\\test", "src/.git", "src/CON", "src//test", "src/../tests"):
            with self.subTest(path=path):
                self.contract["source_scope"] = [path]
                with self.assertRaises(ValueError): validate_contract(self.contract)
    def test_unknown_fields(self):
        self.contract["extra"] = True
        with self.assertRaises(ValueError): validate_contract(self.contract)
    def test_duplicate_keys(self):
        with self.assertRaises(ValueError): strict_loads('{"a":1,"a":2}')
    def test_nonstandard_number(self):
        for s in ("NaN", "1.0", "Infinity"):
            with self.assertRaises(ValueError): strict_loads(s)
    def test_digest_order(self):
        self.assertEqual(canonical_digest({"b": 2,"a": 1}), canonical_digest({"a": 1,"b": 2}))
    def test_fail_precedence(self):
        self.contract["checks"].append(dict(self.contract["checks"][0], id="other"))
        self.contract["criteria"][0]["required_checks"].append("other")
        self.approved = canonical_digest(self.contract)
        self.r.update(status="failed", exit_code=1, contract_digest=self.approved)
        self.assertEqual(self.gate(), "FAIL")
    def test_scope_duplicates(self):
        self.contract["source_scope"] = ["src", "SRC"]
        with self.assertRaises(ValueError): validate_contract(self.contract)
    def test_malformed_receipt(self): self.assertEqual(self.gate([None]), "BLOCKED")
