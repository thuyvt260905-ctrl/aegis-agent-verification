import tempfile
import unittest
from pathlib import Path
from tools.install_skill import install, SKILLS, TARGETS, NAME
from tools.validate_skill import validate
from tools.prepare_public import PUBLIC_FILES

ROOT=Path(__file__).resolve().parents[1]

class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()

    def test_six_valid_skills(self):
        self.assertEqual(len(SKILLS),6)
        for name in SKILLS:
            self.assertEqual(validate(ROOT/"skills"/name)["status"],"PASS")
            self.assertIn("skills/"+name+"/SKILL.md",PUBLIC_FILES)

    def test_full_suite_dry_run(self):
        report=install(self.root,list(TARGETS),dry_run=True,skills=list(SKILLS))
        self.assertEqual(len(report["destinations"]),18)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_full_suite_install(self):
        report=install(self.root,list(TARGETS),skills=list(SKILLS))
        self.assertEqual(len(report["destinations"]),18)
        for base in set(TARGETS.values()):
            for skill in SKILLS:
                dest=self.root/base/skill
                self.assertEqual(validate(dest)["status"],"PASS")
                self.assertFalse((dest/"assets/aegis.pyz").exists())
        self.assertTrue(all(x["status"]=="unchanged" for x in install(self.root,list(TARGETS),skills=list(SKILLS))["destinations"]))

    def test_selected_skills(self):
        report=install(self.root,["codex","antigravity"],skills=["aegis-contract","aegis-recovery"])
        self.assertEqual(len(report["destinations"]),2)
        self.assertFalse((self.root/".agents/skills"/NAME).exists())

    def test_conflict_preflight(self):
        dest=self.root/".cursor/skills/aegis-release"
        dest.mkdir(parents=True)
        (dest/"SKILL.md").write_text("existing")
        with self.assertRaises(ValueError):
            install(self.root,list(TARGETS),skills=list(SKILLS))
        self.assertFalse((self.root/".agents").exists())
        self.assertEqual((dest/"SKILL.md").read_text(),"existing")

    def test_bundle_and_unknown_rejected(self):
        for options in ({"skills":["unknown"]},{"skills":[]},{"skills":["aegis-release"],"bundle":True}):
            with self.assertRaises(ValueError):
                install(self.root,["codex"],**options)
        self.assertEqual(list(self.root.iterdir()),[])
