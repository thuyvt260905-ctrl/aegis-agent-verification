import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.install_skill import install, TARGETS, NAME, sha
from tools.validate_skill import validate

ROOT=Path(__file__).resolve().parents[1]
class SkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()

    def test_source_validation(self):
        self.assertEqual(validate(ROOT/"skills"/NAME)["status"],"PASS")

    def test_dry_run(self):
        report=install(self.root,list(TARGETS),dry_run=True)
        self.assertEqual(len(report["destinations"]),3)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_all_agents_and_idempotence(self):
        report=install(self.root,list(TARGETS))
        self.assertEqual(len(report["destinations"]),3)
        for path in set(TARGETS.values()):
            dest=self.root/path/NAME
            self.assertEqual(validate(dest)["status"],"PASS")
        self.assertTrue(all(x["status"]=="unchanged" for x in install(self.root,list(TARGETS))["destinations"]))

    def test_conflict_preserves_existing(self):
        dest=self.root/".claude/skills"/NAME
        dest.mkdir(parents=True)
        p=dest/"SKILL.md"
        p.write_text("existing")
        with self.assertRaises(ValueError): install(self.root,list(TARGETS))
        self.assertEqual(p.read_text(),"existing")
        self.assertFalse((self.root/".agents").exists())

    def test_extra_file_refuses_overwrite(self):
        install(self.root,["cursor"])
        dest=self.root/".cursor/skills"/NAME
        (dest/"extra.txt").write_text("existing")
        with self.assertRaises(ValueError): install(self.root,["cursor"])

    def test_bad_agent(self):
        with self.assertRaises(ValueError): install(self.root,["invalid"])

    def test_reparse_destination(self):
        outside=self.root/"outside"
        outside.mkdir()
        if os.name=="nt":
            p=subprocess.run(["cmd.exe","/c","mklink","/J",str(self.root/".agents"),str(outside)],capture_output=True)
            if p.returncode: self.skipTest("junction unavailable")
        else:
            (self.root/".agents").symlink_to(outside,target_is_directory=True)
        try:
            with self.assertRaises(ValueError): install(self.root,["codex"])
            self.assertEqual(list(outside.iterdir()),[])
        finally:
            if os.name=="nt": os.rmdir(self.root/".agents")
            else: (self.root/".agents").unlink()

    def test_bundled_cli_all_layouts(self):
        if not (ROOT/"dist/aegis.pyz").exists():
            subprocess.run([sys.executable,str(ROOT/"tools/build_zipapp.py")],check=True,capture_output=True)
        install(self.root,list(TARGETS),bundle=True)
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/"src").mkdir()
        (self.root/"src/app.py").write_text("print('fixture')",encoding="utf-8")
        subprocess.run(["git","-C",str(self.root),"add","src/app.py"],check=True)
        contract={"version":"1.0","task_id":"skill","source_scope":["src"],"checks":[{"id":"unit","argv":["python","src/app.py"],"cwd":".","timeout_seconds":5}],"criteria":[{"id":"behavior","description":"Fixture passes.","required_checks":["unit"]}]}
        cf=self.root/"contract.json"
        cf.write_text(json.dumps(contract),encoding="utf-8")
        for base in sorted(set(TARGETS.values())):
            with self.subTest(base=base):
                assets=self.root/base/NAME/"assets"
                archive=assets/"aegis.pyz"
                self.assertEqual(sha(archive),(assets/"aegis.pyz.sha256").read_text().strip())
                cmd=[sys.executable,str(archive)]
                digest=subprocess.check_output(cmd+["digest","--contract",str(cf)],text=True).strip()
                args=["--root",str(self.root),"--contract",str(cf),"--approved-digest",digest]
                result=subprocess.run(cmd+["run",*args,"--seal"],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                envelope=json.loads(result.stdout)
                ef=self.root/"evidence.json"
                ef.write_text(result.stdout,encoding="utf-8")
                verify=subprocess.run(cmd+["verify",*args,"--evidence",str(ef),"--expected-digest",envelope["bundle_digest"]],capture_output=True,text=True)
                self.assertEqual(verify.returncode,0,verify.stdout+verify.stderr)
                self.assertEqual(json.loads(verify.stdout)["status"],"PASS")

    def test_invalid_metadata(self):
        dest=self.root/NAME
        dest.mkdir()
        (dest/"SKILL.md").write_text("---\nname: wrong\ndescription: test\n---\nbody",encoding="utf-8")
        with self.assertRaises(ValueError): validate(dest)
