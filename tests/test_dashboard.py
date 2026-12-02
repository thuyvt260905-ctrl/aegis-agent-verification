import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from aegis_cli import main
from aegis_dashboard import report_data,render,write_report
from aegis_engine import run_contract,snapshot
from aegis_protocol import canonical_digest
from aegis_replay import seal
from aegis_recovery import capture

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name).resolve()
        self.root=self.base/"repo"
        self.root.mkdir()
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        self.source=self.root/"app.py"
        self.source.write_text("print('fixture-output')",encoding="utf-8")
        subprocess.run(["git","-C",str(self.root),"add","app.py"],check=True)
        subprocess.run(["git","-C",str(self.root),"-c","user.name=Fixture","-c","user.email=fixture.invalid","commit","-qm","fixture"],check=True)
        self.contract={"version":"1.0","task_id":"fixture","source_scope":["app.py"],"checks":[{"id":"unit","argv":["python","app.py"],"cwd":".","timeout_seconds":5}],"criteria":[{"id":"behavior","description":"private-description-marker","required_checks":["unit"]}]}
        self.approved=canonical_digest(self.contract)
    def evidence(self):
        return seal(run_contract(self.root,self.contract,self.approved))
    def data(self,e,**kw):
        return report_data(self.root,self.contract,self.approved,e,e["bundle_digest"],**kw)
    def test_current_pass_and_minimal_export(self):
        h=render(self.data(self.evidence()))
        self.assertIn('class="status pass">PASS',h)
        self.assertIn("Content-Security-Policy",h)
        for hidden in ("private-description-marker","fixture-output","app.py","<script","https://"):
            self.assertNotIn(hidden,h)
    def test_saved_report_ignored(self):
        e=self.evidence()
        e["bundle"]["report"]["status"]="FAIL"
        self.assertEqual(self.data(seal(e["bundle"]))["current"]["status"],"PASS")
    def test_current_failure(self):
        self.source.write_text("raise SystemExit(1)")
        self.assertEqual(self.data(self.evidence())["current"]["status"],"FAIL")
    def test_stale_and_baseline(self):
        old=self.evidence()
        old_source=snapshot(self.root,self.contract)
        self.source.write_text("print('changed')")
        data=self.data(old,baseline=(old,old["bundle_digest"],old_source))
        self.assertEqual(data["current"]["status"],"BLOCKED")
        self.assertEqual(data["baseline"]["status"],"PASS")
        self.assertIn("Historical baseline",render(data))
    def test_bad_digest(self):
        with self.assertRaises(ValueError):
            report_data(self.root,self.contract,self.approved,self.evidence(),"0"*64)
    def test_escapes_untrusted_reasons(self):
        data=self.data(self.evidence())
        data["current"]["reasons"]=["<script>alert(1)</script>"]
        html=render(data)
        self.assertNotIn("<script>",html)
        self.assertIn("&lt;script&gt;",html)
    def test_checkpoint_notes_omitted(self):
        e=self.evidence()
        c=capture(self.root,self.contract,self.approved,["private-note-marker"],["review"],"private-next-marker",e,e["bundle_digest"])
        data=self.data(e,checkpoint=(c,c["envelope"]["checkpoint_digest"]))
        h=render(data)
        self.assertIn("Checkpoint",h)
        self.assertIn("Completed notes: 1",h)
        self.assertNotIn("private-note-marker",h)
        self.assertNotIn("private-next-marker",h)
    def test_output_no_overwrite_or_source_write(self):
        h=render(self.data(self.evidence()))
        dest=self.base/"report.html"
        write_report(self.root,dest,h)
        self.assertEqual(dest.read_text(encoding="utf-8"),h)
        with self.assertRaises(OSError): write_report(self.root,dest,"other")
        with self.assertRaises(ValueError): write_report(self.root,self.root/"report.html",h)
        self.assertFalse((self.root/"report.html").exists())
    def test_cli_html(self):
        e=self.evidence()
        cf=self.base/"contract.json"; cf.write_text(json.dumps(self.contract),encoding="utf-8")
        ef=self.base/"evidence.json"; ef.write_text(json.dumps(e),encoding="utf-8")
        args=["report","--root",str(self.root),"--contract",str(cf),"--approved-digest",self.approved,"--evidence",str(ef),"--expected-digest",e["bundle_digest"],"--format","html"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([*args,"--output",str(self.base/"pass.html")]),0)
            self.source.write_text("print('changed')")
            self.assertEqual(main([*args,"--output",str(self.base/"stale.html")]),2)
        self.assertIn("BLOCKED",(self.base/"stale.html").read_text(encoding="utf-8"))

    def test_partial_baseline_and_checkpoint_rejected(self):
        e=self.evidence()
        cf=self.base/"contract.json"
        cf.write_text(json.dumps(self.contract),encoding="utf-8")
        ef=self.base/"evidence.json"
        ef.write_text(json.dumps(e),encoding="utf-8")
        args=["report","--root",str(self.root),"--contract",str(cf),"--approved-digest",self.approved,"--evidence",str(ef),"--expected-digest",e["bundle_digest"],"--format","html","--output",str(self.base/"report.html")]
        with contextlib.redirect_stdout(io.StringIO()):
            for option in ("--baseline-evidence","--checkpoint"):
                self.assertEqual(main([*args,option,str(ef)]),2)
        self.assertFalse((self.base/"report.html").exists())
