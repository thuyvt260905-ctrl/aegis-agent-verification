import copy
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from aegis_engine import run_contract
from aegis_protocol import canonical_digest
from aegis_replay import seal, unseal, replay
from aegis_process import execute

ROOT = Path(__file__).resolve().parents[1]

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/"src").mkdir()
        self.source = self.root/"src"/"app.py"
        self.source.write_text("print('ok')",encoding="utf-8")
        subprocess.run(["git","-C",str(self.root),"add","src/app.py"],check=True)
        self.contract={"version":"1.0","task_id":"replay","source_scope":["src"],
            "checks":[{"id":"unit","argv":["python","src/app.py"],"cwd":".","timeout_seconds":5}],
            "criteria":[{"id":"behavior","description":"Fixture passes.","required_checks":["unit"]}]}
        self.approved=canonical_digest(self.contract)

    def envelope(self):
        return seal(run_contract(self.root,self.contract,self.approved))

    def test_replay_pass(self):
        result=replay(self.root,self.contract,self.approved,self.envelope(),strict_output=True)
        self.assertEqual(result["status"],"PASS")
        self.assertTrue(result["comparisons"][0]["output_matches"])

    def test_tampered_envelope(self):
        envelope=self.envelope()
        envelope["bundle"]["receipts"][0]["duration_ms"]+=1
        with self.assertRaises(ValueError): unseal(envelope)

    def test_resealed_with_external_digest(self):
        envelope=self.envelope()
        old=envelope["bundle_digest"]
        envelope["bundle"]["receipts"][0]["duration_ms"]+=1
        forged=seal(envelope["bundle"])
        with self.assertRaises(ValueError): unseal(forged,old)

    def test_stale_replay(self):
        envelope=self.envelope()
        self.source.write_text("print('changed')")
        self.assertEqual(replay(self.root,self.contract,self.approved,envelope)["status"],"BLOCKED")

    def test_replay_detects_failed_check(self):
        self.source.write_text("from pathlib import Path; raise SystemExit(1 if Path('fail').exists() else 0)")
        envelope=self.envelope()
        (self.root/"fail").touch()
        self.assertEqual(replay(self.root,self.contract,self.approved,envelope)["status"],"FAIL")

    def test_strict_output(self):
        self.source.write_text("from pathlib import Path; print(Path('value').read_text())")
        (self.root/"value").write_text("first")
        envelope=self.envelope()
        (self.root/"value").write_text("second")
        self.assertEqual(replay(self.root,self.contract,self.approved,envelope,strict_output=True)["status"],"BLOCKED")
        result=replay(self.root,self.contract,self.approved,envelope)
        self.assertEqual(result["status"],"PASS")
        self.assertFalse(result["comparisons"][0]["output_matches"])

    def test_zipapp_replay_exit_codes(self):
        archive=self.root/"aegis.pyz"
        subprocess.run([sys.executable,str(ROOT/"tools/build_zipapp.py"),"--output",str(archive)],check=True,capture_output=True)
        contract=self.root/"contract.json"
        evidence=self.root/"evidence.json"
        contract.write_text(json.dumps(self.contract),encoding="utf-8")
        args=["--root",str(self.root),"--contract",str(contract),"--approved-digest",self.approved]
        cmd=[sys.executable,str(archive)]
        run=subprocess.run(cmd+["run",*args,"--seal"],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        envelope=json.loads(run.stdout)
        evidence.write_text(run.stdout,encoding="utf-8")
        base=cmd+["replay",*args,"--evidence",str(evidence),"--expected-digest",envelope["bundle_digest"]]
        result=subprocess.run(base,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.source.write_text("print('changed')")
        result=subprocess.run(base,capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stdout+result.stderr)

class ProcessTests(unittest.TestCase):
    def test_env_allowlist(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ,{"AEGIS_FIXTURE_SECRET":"synthetic"}):
            status,code,_=execute([sys.executable,"-c","import os; raise SystemExit(int('AEGIS_FIXTURE_SECRET' in os.environ))"],root,5,1024)
            self.assertEqual((status,code),("passed",0))

    def test_bounded_stream(self):
        with tempfile.TemporaryDirectory() as root:
            status,code,_=execute([sys.executable,"-c","import sys; sys.stdout.buffer.write(b'x'*1000000)"],root,5,1024)
            self.assertEqual((status,code),("error",None))

    def test_descendant_timeout(self):
        with tempfile.TemporaryDirectory() as root:
            child="import time; from pathlib import Path; time.sleep(2.5); Path('escaped').touch()"
            parent="import time,subprocess,sys; subprocess.Popen([sys.executable,'-c',"+repr(child)+"]); time.sleep(10)"
            status,_,_=execute([sys.executable,"-c",parent],root,1,1024)
            self.assertEqual(status,"timeout")
            time.sleep(2.2)
            self.assertFalse((Path(root)/"escaped").exists())
