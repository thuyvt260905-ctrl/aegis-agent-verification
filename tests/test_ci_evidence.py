import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.verify_ci_evidence import verify, main

class CIEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.manifest=self.root/"manifest.json"
        self.archive=self.root/"aegis.pyz"
        self.archive.write_bytes(b"synthetic archive")
        self.repo="example/project"
        self.sha="a"*40
        self.ref="refs/heads/main"
        self.m={"version":"1.0","repository":self.repo,"revision":self.sha,"source_ref":self.ref,
                "run_id":123,"build_attempt":1,"platform":"Linux","python":"3.12.10",
                "tests":{"run":12,"passed":11,"skipped":1},"skill_validator":"PASS","demo":"PASS",
                "archive":{"name":"aegis.pyz","bytes":self.archive.stat().st_size,
                "sha256":hashlib.sha256(self.archive.read_bytes()).hexdigest()}}
        self.save()
    def save(self):
        self.manifest.write_text(json.dumps(self.m),encoding="utf-8")
    def call(self,**overrides):
        args=dict(manifest=self.manifest,archive=self.archive,repo=self.repo,revision=self.sha,
                  source_ref=self.ref,gh=sys.executable,minimum_tests=10)
        args.update(overrides)
        return verify(**args)
    def test_policy_and_verified_bytes(self):
        def fake(command,**kw):
            self.assertEqual(command[1:3],["attestation","verify"])
            self.assertEqual(Path(command[3]).read_bytes(),self.manifest.read_bytes())
            for flag,value in [("--repo",self.repo),("--source-digest",self.sha),("--signer-digest",self.sha),
                               ("--source-ref",self.ref),("--signer-workflow",self.repo+"/.github/workflows/trusted-ci.yml")]:
                self.assertEqual(command[command.index(flag)+1],value)
            self.assertIn("--deny-self-hosted-runners",command)
            self.assertIn("--predicate-type",command)
            return subprocess.CompletedProcess(command,0)
        with patch("tools.verify_ci_evidence.subprocess.run",side_effect=fake):
            self.assertEqual(self.call()["status"],"PASS")
    def test_signature_rejected(self):
        with patch("tools.verify_ci_evidence.subprocess.run",return_value=subprocess.CompletedProcess([],1)):
            with self.assertRaises(ValueError): self.call()
    def test_modified_archive(self):
        self.archive.write_bytes(b"tampered")
        with patch("tools.verify_ci_evidence.subprocess.run") as proc:
            with self.assertRaises(ValueError): self.call()
            proc.assert_not_called()
    def test_wrong_identity(self):
        for kw in ({"repo":"example/other"},{"revision":"b"*40},{"source_ref":"refs/heads/other"}):
            with patch("tools.verify_ci_evidence.subprocess.run") as proc:
                with self.assertRaises(ValueError):self.call(**kw)
                proc.assert_not_called()
    def test_insufficient_tests(self):
        with self.assertRaises(ValueError):self.call(minimum_tests=12)
    def test_forged_counts(self):
        self.m["tests"]["passed"]=True
        self.save()
        with self.assertRaises(ValueError):self.call()
    def test_failed_required_check(self):
        self.m["demo"]="FAIL"
        self.save()
        with self.assertRaises(ValueError):self.call()
    def test_unknown_fields(self):
        self.m["extra"]="untrusted"
        self.save()
        with self.assertRaises(ValueError):self.call()
    def test_duplicate_keys(self):
        self.manifest.write_text('{"version":"1.0","version":"1.0"}',encoding="utf-8")
        with self.assertRaises(ValueError):self.call()
    def test_timeout(self):
        with patch("tools.verify_ci_evidence.subprocess.run",side_effect=subprocess.TimeoutExpired([],90)):
            with self.assertRaises(subprocess.TimeoutExpired):self.call()
    def test_untrusted_cli_path(self):
        with self.assertRaises(ValueError):self.call(gh="gh")
