import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aegis_cli import main
from aegis_engine import run_contract
from aegis_gate import decide
from aegis_protocol import canonical_digest
from aegis_replay import seal


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.source = self.root / "app.py"
        self.source.write_text("print('fixture')", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", "app.py"], check=True)
        self.contract = {"version":"1.0","task_id":"fixture","source_scope":["app.py"],
                         "checks":[{"id":"test","argv":["python","app.py"],"cwd":".","timeout_seconds":5}],
                         "criteria":[{"id":"result","description":"Fixture passes","required_checks":["test"]}]}
        self.approved = canonical_digest(self.contract)

    def evidence(self):
        return seal(run_contract(self.root,self.contract,self.approved))

    def gate(self,e,claim="PASS",**kw):
        return decide(self.root,self.contract,kw.get("approved",self.approved),
                      e,kw.get("expected",e["bundle_digest"]),claim)

    def test_pass(self):
        r=self.gate(self.evidence())
        self.assertTrue(r["completion_allowed"])
        self.assertTrue(r["claim_matches_gate"])
        self.assertFalse(r["authorization_transferred"])

    def test_model_false_failure(self):
        r=self.gate(self.evidence(),"FAIL")
        self.assertEqual(r["status"],"PASS")
        self.assertFalse(r["claim_matches_gate"])

    def test_failure_overrides_pass(self):
        self.source.write_text("raise SystemExit(9)",encoding="utf-8")
        r=self.gate(self.evidence())
        self.assertEqual(r["status"],"FAIL")
        self.assertFalse(r["completion_allowed"])

    def test_stale_overrides_pass(self):
        e=self.evidence()
        self.source.write_text("print('changed')",encoding="utf-8")
        self.assertEqual(self.gate(e)["status"],"BLOCKED")

    def test_missing_receipt(self):
        self.assertEqual(self.gate(seal({"receipts":[],"report":{}}))["status"],"BLOCKED")

    def test_bad_approval(self):
        self.assertEqual(self.gate(self.evidence(),approved="0"*64)["status"],"BLOCKED")

    def test_tamper(self):
        e=self.evidence()
        e["bundle"]["report"]["status"]="FAIL"
        self.assertEqual(self.gate(e)["status"],"BLOCKED")

    def test_separately_retained_digest(self):
        e=self.evidence()
        old=e["bundle_digest"]
        e["bundle"]["report"]["status"]="FAIL"
        self.assertEqual(self.gate(seal(e["bundle"]),expected=old)["status"],"BLOCKED")

    def test_saved_status_not_authoritative(self):
        e=self.evidence()
        e["bundle"]["report"]["status"]="FAIL"
        self.assertEqual(self.gate(seal(e["bundle"]))["status"],"PASS")

    def test_never_runs_project_checks(self):
        e=self.evidence()
        with patch("aegis_engine.execute",side_effect=AssertionError("unexpected execution")):
            r=self.gate(e)
        self.assertFalse(r["project_checks_executed"])
        self.assertEqual(r["status"],"PASS")

    def test_cli_missing_evidence(self):
        p=self.root/"contract.json"
        p.write_text(json.dumps(self.contract),encoding="utf-8")
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            rc=main(["gate","--root",str(self.root),"--contract",str(p),
                     "--approved-digest",self.approved,"--evidence",str(self.root/"missing.json"),
                     "--expected-digest","0"*64,"--claimed-status","PASS"])
        self.assertEqual(rc,2)
        self.assertFalse(json.loads(out.getvalue())["completion_allowed"])
