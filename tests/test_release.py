import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools.build_zipapp import build, FILES

class ReleaseTests(unittest.TestCase):
    def test_reproducible_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=build(root/"a.pyz")
            b=build(root/"b.pyz")
            self.assertEqual(hashlib.sha256(a.read_bytes()).digest(),hashlib.sha256(b.read_bytes()).digest())
            with zipfile.ZipFile(a) as z:
                self.assertEqual(z.namelist(),sorted([*FILES,"__main__.py"]))
                self.assertIsNone(z.testzip())
                self.assertIn(b"Apache License",z.read("LICENSE"))
                self.assertTrue(all(i.date_time==(1980,1,1,0,0,0) for i in z.infolist()))

    def test_archive_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=build(Path(tmp)/"aegis.pyz")
            run=subprocess.run([sys.executable,str(p),"--version"],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(run.stdout.strip(),"aegis 0.1.0-alpha.2")

    def test_archive_cli_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            archive=build(root/"aegis.pyz")
            repo=root/"fixture"
            repo.mkdir()
            subprocess.run(["git","init","-q",str(repo)],check=True)
            (repo/"tests").mkdir()
            test=repo/"tests/test_example.py"
            test.write_text("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n",encoding="utf-8")
            subprocess.run(["git","-C",str(repo),"add","tests"],check=True)
            def cli(action,*args):
                run=subprocess.run([sys.executable,str(archive),action,"--root",str(repo),"--format","json",*args],capture_output=True,text=True)
                return run.returncode,json.loads(run.stdout)
            self.assertEqual(cli("doctor")[0],0)
            code,proposal=cli("init")
            self.assertEqual(code,0)
            self.assertEqual(cli("check")[0],2)
            code,result=cli("check","--approved-digest",proposal["contract_digest"])
            self.assertEqual(code,0,result)
            args=["--approved-digest",proposal["contract_digest"],"--evidence",result["evidence"],"--expected-digest",result["bundle_digest"]]
            self.assertEqual(cli("report",*args)[0],0)
            test.write_text("changed",encoding="utf-8")
            self.assertEqual(cli("report",*args)[0],2)
