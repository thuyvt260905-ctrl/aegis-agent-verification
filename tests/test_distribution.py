import io
import tarfile
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path
from tools.build_distribution import PACKAGE_FILES, expected_wheel, inspect, ROOT
from tools.prepare_public import PUBLIC_FILES

class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.version=tomllib.loads((ROOT/"pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        self.prefix="aegis_agent_verification-"+self.version
        self.wheel=self.root/(self.prefix+"-py3-none-any.whl")
        self.sdist=self.root/(self.prefix+".tar.gz")

    def archive(self,extra=None,modified=False,dependency=False,tar_extra=False):
        dist=self.prefix+".dist-info/"
        with zipfile.ZipFile(self.wheel,"w") as z:
            for name,p in expected_wheel().items():
                z.writestr(name,b"changed" if modified and name=="aegis_cli.py" else (ROOT/p).read_bytes())
            meta="Name: aegis-agent-verification\nVersion: "+self.version+"\n"
            if dependency:meta+="Requires-Dist: sample\n"
            z.writestr(dist+"METADATA",meta)
            for p in ("WHEEL","entry_points.txt","top_level.txt","RECORD"):z.writestr(dist+p,"fixture")
            z.writestr(dist+"licenses/LICENSE",(ROOT/"LICENSE").read_bytes())
            if extra:z.writestr(extra,"fixture")
        with tarfile.open(self.sdist,"w:gz") as t:
            def add(name,data):
                info=tarfile.TarInfo(self.prefix+"/"+name);info.size=len(data)
                t.addfile(info,io.BytesIO(data))
            for p in PACKAGE_FILES:add(p,(ROOT/p).read_bytes())
            if tar_extra:add("internal.json",b"fixture")

    def test_minimal_manifest(self):
        self.assertTrue(set(PACKAGE_FILES)<=set(PUBLIC_FILES))
        self.archive()
        self.assertEqual(inspect(self.wheel,self.sdist)["runtime_dependencies"],0)

    def test_unexpected_wheel_member(self):
        self.archive(extra="internal.json")
        with self.assertRaisesRegex(ValueError,"unexpected wheel"):inspect(self.wheel,self.sdist)

    def test_modified_wheel_payload(self):
        self.archive(modified=True)
        with self.assertRaisesRegex(ValueError,"payload mismatch"):inspect(self.wheel,self.sdist)

    def test_unexpected_runtime_dependency(self):
        self.archive(dependency=True)
        with self.assertRaisesRegex(ValueError,"package metadata"):inspect(self.wheel,self.sdist)

    def test_unexpected_sdist_member(self):
        self.archive(tar_extra=True)
        with self.assertRaisesRegex(ValueError,"source distribution members"):inspect(self.wheel,self.sdist)

    def test_cli_metadata_version_alignment(self):
        cli=(ROOT/"aegis_cli.py").read_text(encoding="utf-8")
        self.assertIn("aegis "+self.version.replace("a","-alpha."),cli)
