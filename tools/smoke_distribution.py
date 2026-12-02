"""Install a reviewed wheel without network or dependencies; exercise its entry point."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

def smoke(wheel):
    wheel=Path(wheel).resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        envdir=base/"venv"; venv.EnvBuilder(with_pip=True).create(envdir)
        bin=envdir/("Scripts" if os.name=="nt" else "bin")
        python=bin/("python.exe" if os.name=="nt" else "python")
        cli=bin/("aegis.exe" if os.name=="nt" else "aegis")
        alias=bin/("aegis-verify.exe" if os.name=="nt" else "aegis-verify")
        repo=base/"repo";repo.mkdir()
        env=dict(os.environ);env.pop("PYTHONPATH",None);env.pop("PYTHONHOME",None)
        env["PATH"]=str(bin)+os.pathsep+env.get("PATH","")
        subprocess.run([str(python),"-m","pip","--isolated","install","--no-index","--no-deps",str(wheel)],cwd=base,env=env,check=True)
        subprocess.run(["git","init","-q",str(repo)],check=True)
        (repo/"tests").mkdir()
        test=repo/"tests/test_fixture.py"
        test.write_text("import unittest\nclass T(unittest.TestCase):\n def test_ok(self): self.assertTrue(True)\n",encoding="utf-8")
        subprocess.run(["git","-C",str(repo),"add","tests"],check=True)
        def call(*args):
            p=subprocess.run([str(cli),*args],cwd=repo,env=env,capture_output=True,text=True,timeout=30)
            return p.returncode,p.stdout
        subprocess.run([str(alias),"--version"],cwd=repo,env=env,check=True)
        code,version=call("--version");assert code==0 and version.strip()=="aegis 0.1.0-alpha.2",version
        def dx(action,*args):
            code,raw=call(action,"--root",str(repo),"--format","json",*args)
            return code,json.loads(raw)
        code,proposal=dx("init");assert code==0 and proposal["status"]=="PROPOSED",proposal
        assert dx("check")[0]==2
        approved=proposal["contract_digest"]
        code,result=dx("check","--approved-digest",approved);assert code==0 and result["status"]=="PASS",result
        args=["--approved-digest",approved,"--evidence",result["evidence"],"--expected-digest",result["bundle_digest"]]
        assert dx("report",*args)[0]==0
        test.write_text("changed",encoding="utf-8")
        assert dx("report",*args)[0]==2
        return {"version":version.strip(),"install":"PASS","contract":"PROPOSED","unapproved":"BLOCKED","check":"PASS","report":"PASS","stale":"BLOCKED"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("wheel")
    print(json.dumps(smoke(p.parse_args().wheel),indent=2))
