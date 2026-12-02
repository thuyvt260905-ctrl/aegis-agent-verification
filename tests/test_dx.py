import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aegis_cli import main
from aegis_dx import discover, proposal
from aegis_protocol import canonical_digest

class DXTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/"tests").mkdir()
        (self.root/"tests/test_fixture.py").write_text("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n",encoding="utf-8")
        subprocess.run(["git","-C",str(self.root),"add","tests"],check=True)

    def cli(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            code=main([args[0],"--root",str(self.root),"--format","json",*args[1:]])
        return code,json.loads(out.getvalue())

    def test_discovery(self):
        result=discover(self.root)
        self.assertIn("python",result["stacks"])
        self.assertEqual(result["checks"][0]["id"],"python-tests")
        self.assertFalse((self.root/".aegis").exists())

    def test_js_fixed_argv(self):
        (self.root/"package.json").write_text(json.dumps({"scripts":{"test":"echo never execute during detection","build":"anything"}}))
        (self.root/"pnpm-lock.yaml").touch()
        result=discover(self.root)
        self.assertIn(["pnpm","run","test"],[x["argv"] for x in result["checks"]])

    def test_js_conflict(self):
        (self.root/"package.json").write_text('{"scripts":{"test":"test"}}')
        (self.root/"pnpm-lock.yaml").touch()
        (self.root/"yarn.lock").touch()
        self.assertFalse(any(c["id"].startswith("js-") for c in discover(self.root)["checks"]))

    def test_placeholder(self):
        (self.root/"package.json").write_text('{"scripts":{"test":"echo Error: no test specified"}}')
        self.assertFalse(any(c["id"]=="js-test" for c in discover(self.root)["checks"]))

    def test_multiple_stacks(self):
        for name in ("Cargo.toml","go.mod","pom.xml","build.gradle","fixture.csproj","CMakeLists.txt"):
            (self.root/name).touch()
        result=discover(self.root)
        for stack in ("rust","go","java-maven","java-gradle","dotnet","cmake","python"):
            self.assertIn(stack,result["stacks"])

    def test_dry_run(self):
        code,result=self.cli("init","--dry-run")
        self.assertEqual(code,0)
        self.assertEqual(result["status"],"PROPOSED")
        self.assertEqual(canonical_digest(result["contract"]),result["contract_digest"])
        self.assertFalse((self.root/".aegis").exists())

    def test_init_no_overwrite(self):
        self.assertEqual(self.cli("init")[0],0)
        before=(self.root/".aegis/contract.json").read_bytes()
        self.assertEqual(self.cli("init")[0],2)
        self.assertEqual((self.root/".aegis/contract.json").read_bytes(),before)

    def test_noninteractive_block(self):
        self.cli("init")
        self.assertEqual(self.cli("check")[0],2)
        self.assertFalse(list((self.root/".aegis").glob("evidence-*")))

    def test_wrong_digest_block(self):
        self.cli("init")
        self.assertEqual(self.cli("check","--approved-digest","0"*64)[0],2)

    def test_end_to_end_and_stale(self):
        _,init=self.cli("init")
        code,result=self.cli("check","--approved-digest",init["contract_digest"])
        self.assertEqual(code,0,result)
        self.assertEqual(result["status"],"PASS")
        args=["--evidence",result["evidence"],"--approved-digest",init["contract_digest"],"--expected-digest",result["bundle_digest"]]
        self.assertEqual(self.cli("report",*args)[0],0)
        (self.root/"tests/test_fixture.py").write_text("changed")
        code,report=self.cli("report",*args)
        self.assertEqual(code,2)
        self.assertEqual(report["status"],"BLOCKED")

    def test_report_bad_digest(self):
        _,init=self.cli("init")
        _,result=self.cli("check","--approved-digest",init["contract_digest"])
        self.assertEqual(self.cli("report","--evidence",result["evidence"],"--approved-digest",init["contract_digest"],"--expected-digest","0"*64)[0],2)

    def test_unknown_project(self):
        (self.root/"tests/test_fixture.py").unlink()
        with self.assertRaises(ValueError): proposal(self.root,"demo",["."])

    def test_doctor_no_writes(self):
        self.assertEqual(self.cli("doctor")[0],0)
        self.assertFalse((self.root/".aegis").exists())

    def test_empty_unittest_not_pass(self):
        (self.root/"tests/test_fixture.py").write_text("value=1")
        _,init=self.cli("init")
        code,result=self.cli("check","--approved-digest",init["contract_digest"])
        self.assertEqual(code,1,result)
        self.assertEqual(result["status"],"FAIL")

    def test_multiple_evidence_files(self):
        _,init=self.cli("init")
        first=self.cli("check","--approved-digest",init["contract_digest"])[1]
        second=self.cli("check","--approved-digest",init["contract_digest"])[1]
        self.assertNotEqual(first["evidence"],second["evidence"])
        self.assertTrue(Path(first["evidence"]).is_file())

    def test_interactive_cancel(self):
        self.cli("init")
        out=io.StringIO()
        with contextlib.redirect_stdout(out), patch("aegis_dx.sys.stdin.isatty",return_value=True), patch("aegis_dx.sys.stdout.isatty",return_value=True), patch("builtins.input",return_value=""):
            code=main(["check","--root",str(self.root)])
        self.assertEqual(code,2)
        self.assertFalse(list((self.root/".aegis").glob("evidence-*")))

    def test_interactive_confirm(self):
        _,init=self.cli("init")
        out=io.StringIO()
        with contextlib.redirect_stdout(out), patch("aegis_dx.sys.stdin.isatty",return_value=True), patch("aegis_dx.sys.stdout.isatty",return_value=True), patch("builtins.input",return_value=init["contract_digest"]):
            code=main(["check","--root",str(self.root)])
        self.assertEqual(code,0,out.getvalue())
        self.assertIn("AEGIS PASS",out.getvalue())

    def test_state_replaced_during_check_blocks_write(self):
        self.cli("init")
        contract_path=self.root/".aegis/contract.json"
        contract=json.loads(contract_path.read_text())
        def change_state(*args):
            state=self.root/".aegis"
            state.rename(self.root/"old-state")
            state.mkdir()
            return {"receipts":[],"report":{"status":"PASS","checks":{},"reasons":[]}}
        with patch("aegis_dx.run_contract",side_effect=change_state):
            code,report=self.cli("check","--approved-digest",canonical_digest(contract))
        self.assertEqual(code,2)
        self.assertFalse(list((self.root/".aegis").glob("evidence-*")))
