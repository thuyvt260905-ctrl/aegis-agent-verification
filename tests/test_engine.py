import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from aegis_protocol import canonical_digest
from aegis_engine import snapshot, run_contract, verify_contract, resolve_command
from aegis_cli import main

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "src").mkdir()
        self.source = self.root / "src" / "app.py"
        self.source.write_text("print('ok')\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.root), "add", "src/app.py"], check=True)
        self.contract = {"version":"1.0","task_id":"fixture","source_scope":["src"],
            "checks":[{"id":"unit","argv":["python","src/app.py"],"cwd":".","timeout_seconds":5}],
            "criteria":[{"id":"behavior","description":"Fixture runs.","required_checks":["unit"]}]}

    def run_gate(self):
        return run_contract(self.root, self.contract, canonical_digest(self.contract))

    def test_run_and_verify(self):
        result = self.run_gate()
        self.assertEqual(result["report"]["status"], "PASS")
        self.assertEqual(verify_contract(self.root,self.contract,canonical_digest(self.contract),result["receipts"])["status"],"PASS")
        self.assertNotIn("ok", json.dumps(result))

    def test_tracked_dirty(self):
        before = snapshot(self.root,self.contract)
        self.source.write_text("print('changed')", encoding="utf-8")
        self.assertNotEqual(before,snapshot(self.root,self.contract))

    def test_untracked(self):
        before = snapshot(self.root,self.contract)
        (self.root/"src"/"new.txt").write_text("new")
        self.assertNotEqual(before,snapshot(self.root,self.contract))

    def test_ignored(self):
        (self.root/".gitignore").write_text("*.tmp\n")
        before = snapshot(self.root,self.contract)
        (self.root/"src"/"cache.tmp").write_text("new")
        self.assertEqual(before,snapshot(self.root,self.contract))

    def test_deleted(self):
        before = snapshot(self.root,self.contract)
        self.source.unlink()
        self.assertNotEqual(before,snapshot(self.root,self.contract))

    def test_stale_receipt(self):
        result = self.run_gate()
        self.source.write_text("print('changed')")
        self.assertEqual(verify_contract(self.root,self.contract,canonical_digest(self.contract),result["receipts"])["status"],"BLOCKED")

    def test_failed(self):
        self.source.write_text("raise SystemExit(3)")
        self.assertEqual(self.run_gate()["report"]["status"],"FAIL")

    def test_timeout(self):
        self.source.write_text("import time; time.sleep(5)")
        self.contract["checks"][0]["timeout_seconds"] = 1
        result = self.run_gate()
        self.assertEqual(result["report"]["status"],"BLOCKED")
        self.assertEqual(result["receipts"][0]["status"],"timeout")

    def test_mutation(self):
        self.source.write_text("from pathlib import Path; Path('src/new.txt').write_text('new')")
        self.assertEqual(self.run_gate()["report"]["status"],"BLOCKED")

    def test_unapproved(self):
        self.source.write_text("from pathlib import Path; Path('marker').touch()")
        with self.assertRaises(ValueError):
            run_contract(self.root,self.contract,"0"*64)
        self.assertFalse((self.root/"marker").exists())

    def test_shell_rejected(self):
        with self.assertRaises(ValueError): resolve_command(["cmd.exe","/c","echo hi"])
        with self.assertRaises(ValueError): resolve_command(["../python"])

    def test_bad_scope(self):
        self.contract["source_scope"] = ["missing"]
        with self.assertRaises(ValueError): snapshot(self.root,self.contract)

    def test_cli_end_to_end(self):
        contract_file = self.root/"contract.json"
        evidence_file = self.root/"evidence.json"
        contract_file.write_text(json.dumps(self.contract),encoding="utf-8")
        args = ["--root",str(self.root),"--contract",str(contract_file),"--approved-digest",canonical_digest(self.contract)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(["run",*args]),0)
        evidence_file.write_text(out.getvalue(),encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["verify",*args,"--evidence",str(evidence_file)]),0)
            self.source.write_text("print('changed')")
            self.assertEqual(main(["verify",*args,"--evidence",str(evidence_file)]),2)

    def test_output_digest(self):
        import hashlib
        self.source.write_text("import sys; sys.stdout.buffer.write(b'fixture-output')", encoding="utf-8")
        result = self.run_gate()
        self.assertEqual(result["receipts"][0]["output_digest"], hashlib.sha256(b"fixture-output").hexdigest())
        self.assertNotIn("fixture-output", json.dumps(result))

    def test_output_limit(self):
        self.source.write_text("import sys; sys.stdout.buffer.write(b'x' * (9 * 1024 * 1024))", encoding="utf-8")
        result = self.run_gate()
        self.assertEqual(result["report"]["status"], "BLOCKED")
        self.assertEqual(result["receipts"][0]["status"], "error")

    def test_missing_executable(self):
        self.contract["checks"][0]["argv"] = ["aegis-fixture-nonexistent-executable"]
        self.assertEqual(self.run_gate()["report"]["status"], "BLOCKED")

    def test_verify_does_not_execute(self):
        self.source.write_text("from pathlib import Path; Path('marker').touch()", encoding="utf-8")
        result = self.run_gate()
        marker = self.root / "marker"
        marker.unlink()
        self.assertEqual(verify_contract(self.root,self.contract,canonical_digest(self.contract),result["receipts"])["status"],"PASS")
        self.assertFalse(marker.exists())

    def test_external_cli(self):
        import sys
        cli = Path(__file__).resolve().parents[1] / "aegis_cli.py"
        contract_file = self.root / "contract.json"
        evidence_file = self.root / "evidence.json"
        contract_file.write_text(json.dumps(self.contract), encoding="utf-8")
        cmd = [sys.executable,str(cli)]
        digest = subprocess.check_output(cmd+["digest","--contract",str(contract_file)], text=True).strip()
        args = ["--root",str(self.root),"--contract",str(contract_file),"--approved-digest",digest]
        run = subprocess.run(cmd+["run",*args], capture_output=True, text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual(json.loads(run.stdout)["report"]["status"],"PASS")
        evidence_file.write_text(run.stdout,encoding="utf-8")
        self.source.write_text("print('changed')",encoding="utf-8")
        result = subprocess.run(cmd+["verify",*args,"--evidence",str(evidence_file)],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertEqual(json.loads(result.stdout)["status"],"BLOCKED")
