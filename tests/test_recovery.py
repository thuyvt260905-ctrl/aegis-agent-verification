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
from aegis_protocol import canonical_digest
from aegis_replay import seal
from aegis_recovery import capture,resume,seal_checkpoint

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        self.source=self.root/"app.py"
        self.source.write_text("print('fixture')",encoding="utf-8")
        self.git("add","app.py")
        self.git("-c","user.name=Fixture","-c","user.email=fixture.invalid","commit","-qm","fixture")
        self.contract={"version":"1.0","task_id":"handoff","source_scope":["app.py"],"checks":[{"id":"check","argv":["python","app.py"],"cwd":".","timeout_seconds":5}],"criteria":[{"id":"behavior","description":"Fixture succeeds.","required_checks":["check"]}]}
        self.approved=canonical_digest(self.contract)
    def git(self,*args):
        subprocess.run(["git","-C",str(self.root),*args],check=True,capture_output=True)
    def capture(self,evidence=None):
        return capture(self.root,self.contract,self.approved,["Implemented"],["Review"],"Review results",evidence,evidence["bundle_digest"] if evidence else None)
    def resume(self,c,evidence=None):
        e=c["envelope"]
        return resume(self.root,self.contract,self.approved,e,e["checkpoint_digest"],evidence,evidence["bundle_digest"] if evidence else None)
    def evidence(self):
        return seal(run_contract(self.root,self.contract,self.approved))
    def test_no_evidence(self):
        c=self.capture()
        self.assertEqual(c["status"],"CAPTURED")
        self.assertEqual(c["gate"]["status"],"BLOCKED")
        self.assertEqual(self.resume(c)["status"],"BLOCKED")
    def test_current_pass(self):
        e=self.evidence()
        c=self.capture(e)
        r=self.resume(c,e)
        self.assertEqual(r["status"],"PASS")
        self.assertTrue(r["checkpoint_current"])
        self.assertFalse(r["authorization_transferred"])
        self.assertFalse(r["handoff_trusted"])
    def test_changed_source(self):
        e=self.evidence()
        c=self.capture(e)
        self.source.write_text("print('changed')")
        r=self.resume(c,e)
        self.assertEqual(r["status"],"BLOCKED")
        self.assertFalse(r["checkpoint_current"])
    def test_changed_revision_same_source(self):
        e=self.evidence()
        c=self.capture(e)
        self.git("-c","user.name=Fixture","-c","user.email=fixture.invalid","commit","--allow-empty","-qm","new revision")
        self.assertEqual(self.resume(c,e)["status"],"BLOCKED")
    def test_tamper_and_reseal(self):
        c=self.capture()
        old=c["envelope"]["checkpoint_digest"]
        c["envelope"]["checkpoint"]["next_action"]="different"
        with self.assertRaises(ValueError): self.resume(c)
        forged=seal_checkpoint(c["envelope"]["checkpoint"])
        with self.assertRaises(ValueError): resume(self.root,self.contract,self.approved,forged,old)
    def test_missing_evidence(self):
        e=self.evidence()
        with self.assertRaises(ValueError): self.resume(self.capture(e))
    def test_wrong_approval(self):
        with self.assertRaises(ValueError): capture(self.root,self.contract,"0"*64,[],[],"Review")
    def test_failed_evidence(self):
        self.source.write_text("raise SystemExit(1)")
        e=self.evidence()
        self.assertEqual(self.resume(self.capture(e),e)["status"],"FAIL")
    def test_saved_report_not_trusted(self):
        e=self.evidence()
        e["bundle"]["report"]["status"]="FAIL"
        e=seal(e["bundle"])
        self.assertEqual(self.resume(self.capture(e),e)["status"],"PASS")
    def test_invalid_notes(self):
        for note in ("x"*513,"x\ncommand"," "):
            with self.assertRaises(ValueError): capture(self.root,self.contract,self.approved,[],[],note)
    def test_unknown_field(self):
        c=self.capture()
        c["envelope"]["checkpoint"]["command"]=["python"]
        with self.assertRaises(ValueError): self.resume(c)
    def test_resume_does_not_execute(self):
        e=self.evidence()
        c=self.capture(e)
        with patch("aegis_engine.run_contract",side_effect=AssertionError("execution prohibited")),patch("aegis_engine.execute",side_effect=AssertionError("execution prohibited")):
            self.assertEqual(self.resume(c,e)["status"],"PASS")
    def test_cli_roundtrip(self):
        contract=self.root/"contract.json"
        contract.write_text(json.dumps(self.contract),encoding="utf-8")
        evidence=self.root/"evidence.json"
        e=self.evidence()
        evidence.write_text(json.dumps(e),encoding="utf-8")
        common=["--root",str(self.root),"--contract",str(contract),"--approved-digest",self.approved,"--evidence",str(evidence),"--evidence-digest",e["bundle_digest"]]
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["checkpoint",*common,"--next-action","Review"]),0)
        c=json.loads(out.getvalue())
        path=self.root/"handoff.json"
        path.write_text(out.getvalue(),encoding="utf-8")
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["resume",*common,"--checkpoint",str(path),"--checkpoint-digest",c["envelope"]["checkpoint_digest"]]),0)
        self.assertEqual(json.loads(out.getvalue())["status"],"PASS")
