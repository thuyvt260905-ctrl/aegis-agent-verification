"""Create a narrow, test-backed build manifest for a reviewed CI workflow."""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REPO=re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
SHA=re.compile(r"[0-9a-f]{40}")

def main():
    if os.environ.get("GITHUB_ACTIONS")!="true":
        raise ValueError("run in the designated CI workflow")
    repo=os.environ["GITHUB_REPOSITORY"]
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if not REPO.fullmatch(repo) or not SHA.fullmatch(revision) or revision!=os.environ["GITHUB_SHA"]:
        raise ValueError("CI source identity mismatch")
    # This workflow tests a single Linux/Python environment, not the matrix.
    os.chdir(ROOT)
    sys.path.insert(0,str(ROOT))
    before=subprocess.check_output(["git","status","--porcelain"],text=True)
    if before:
        raise ValueError("CI checkout must be clean")
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.discover("tests"))
    skipped=len(result.skipped)
    passed=result.testsRun-skipped
    if not result.wasSuccessful() or result.expectedFailures or result.unexpectedSuccesses or passed<=0:
        raise ValueError("required test suite did not pass")
    subprocess.run([sys.executable,"tools/validate_skill.py","--all"],check=True)
    subprocess.run([sys.executable,"tools/demo.py"],check=True)
    target=ROOT/"dist"/"trusted-ci"
    target.mkdir(parents=True,exist_ok=False)
    archive=target/"aegis.pyz"
    subprocess.run([sys.executable,"tools/build_zipapp.py","--output",str(archive)],check=True)
    subprocess.run([sys.executable,str(archive),"--version"],check=True)
    if subprocess.check_output(["git","status","--porcelain"],text=True)!=before:
        raise ValueError("worktree changed during CI")
    data=archive.read_bytes()
    manifest={"version":"1.0","repository":repo,"revision":revision,
              "source_ref":os.environ["GITHUB_REF"],"run_id":int(os.environ["GITHUB_RUN_ID"]),
              "build_attempt":int(os.environ["GITHUB_RUN_ATTEMPT"]),
              "platform":platform.system(),"python":platform.python_version(),
              "tests":{"run":result.testsRun,"passed":passed,"skipped":skipped},
              "skill_validator":"PASS","demo":"PASS","archive":{"name":"aegis.pyz",
              "bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}}
    (target/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("CI manifest created; signing is a separate job.")

if __name__=="__main__":
    main()
