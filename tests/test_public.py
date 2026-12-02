import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.prepare_public import scan_text, stage

class PublicPreviewTests(unittest.TestCase):
    def test_synthetic_secret(self):
        self.assertIn("github-token",scan_text("gh"+"p_"+"x"*36))
    def test_synthetic_path(self):
        self.assertIn("private-address",scan_text("C:"+"/"+"Users"+"/sample/file"))
    def test_clean_text(self):
        self.assertEqual(scan_text("An open-source verification tool."),[])
    def test_allowlist(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"source"
            root.mkdir()
            (root/"README.md").write_text("Clean")
            (root/"private.txt").write_text("Excluded")
            output=Path(temp)/"preview"
            with patch("tools.prepare_public.PUBLIC_FILES",("README.md",)):
                report=stage(root,output)
            self.assertEqual(report["files"],1)
            self.assertEqual(sorted(p.name for p in output.iterdir()),["README.md"])
    def test_scan_blocks_before_write(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"source"
            root.mkdir()
            (root/"README.md").write_text("gh"+"p_"+"x"*36)
            output=Path(temp)/"preview"
            with patch("tools.prepare_public.PUBLIC_FILES",("README.md",)):
                with self.assertRaises(ValueError): stage(root,output)
            self.assertFalse(output.exists())
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with self.assertRaises(ValueError): stage(root,root)
