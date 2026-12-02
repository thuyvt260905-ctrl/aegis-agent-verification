"""Verify a CI build manifest using a trusted external GitHub CLI."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

SHA=re.compile(r"[0-9a-f]{40}")
DIGEST=re.compile(r"[0-9a-f]{64}")
REPO=re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
FIELDS={"version","repository","revision","source_ref","run_id","build_attempt","platform","python","tests","skill_validator","demo","archive"}
WORKFLOW=".github/workflows/trusted-ci.yml"

def read_bounded(path,limit):
    with Path(path).open("rb") as f:
        value=f.read(limit+1)
    if len(value)>limit:
        raise ValueError("input exceeds size limit")
    return value

def pairs(items):
    result={}
    for k,v in items:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k]=v
    return result

def positive(value):
    return type(value) is int and value>0

def parse_manifest(raw,repo,revision,source_ref,minimum_tests):
    m=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)
    if not isinstance(m,dict) or set(m)!=FIELDS or m["version"]!="1.0":
        raise ValueError("invalid manifest schema")
    if m["repository"]!=repo or m["revision"]!=revision or m["source_ref"]!=source_ref:
        raise ValueError("manifest source identity mismatch")
    if not positive(m["run_id"]) or not positive(m["build_attempt"]):
        raise ValueError("invalid CI run identity")
    if m["platform"]!="Linux" or not isinstance(m["python"],str) or not re.fullmatch(r"3\.12\.\d+",m["python"]):
        raise ValueError("unexpected CI environment")
    t=m["tests"]
    if not isinstance(t,dict) or set(t)!={"run","passed","skipped"} or not all(type(v) is int and v>=0 for v in t.values()):
        raise ValueError("invalid test counts")
    if t["run"]!=t["passed"]+t["skipped"] or t["passed"]<minimum_tests:
        raise ValueError("insufficient passing tests")
    if m["skill_validator"]!="PASS" or m["demo"]!="PASS":
        raise ValueError("required CI check did not pass")
    a=m["archive"]
    if not isinstance(a,dict) or set(a)!={"name","bytes","sha256"} or a["name"]!="aegis.pyz" or not positive(a["bytes"]) or not isinstance(a["sha256"],str) or not DIGEST.fullmatch(a["sha256"]):
        raise ValueError("invalid archive identity")
    return m

def verify(manifest,archive,repo,revision,source_ref,gh,minimum_tests):
    if not REPO.fullmatch(repo) or not SHA.fullmatch(revision) or not source_ref.startswith("refs/heads/") or not positive(minimum_tests):
        raise ValueError("invalid externally trusted policy")
    gh=Path(gh)
    if not gh.is_absolute() or not gh.is_file() or gh.suffix.lower() in {".cmd",".bat",".ps1",".sh"}:
        raise ValueError("supply an absolute trusted GitHub CLI executable path")
    raw=read_bounded(manifest,65536)
    m=parse_manifest(raw,repo,revision,source_ref,minimum_tests)
    artifact=read_bounded(archive,16*1024*1024)
    a=m["archive"]
    if len(artifact)!=a["bytes"] or hashlib.sha256(artifact).hexdigest()!=a["sha256"]:
        raise ValueError("archive digest or size mismatch")
    # Verify the identical bytes parsed above, not a potentially changed file.
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/"manifest.json"
        target.write_bytes(raw)
        command=[str(gh.resolve()),"attestation","verify",str(target),"--hostname","github.com",
                 "--repo",repo,"--signer-workflow",repo+"/"+WORKFLOW,
                 "--signer-digest",revision,"--source-digest",revision,"--source-ref",source_ref,
                 "--deny-self-hosted-runners","--predicate-type","https://slsa.dev/provenance/v1"]
        p=subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90,check=False)
        if p.returncode!=0:
            raise ValueError("cryptographic provenance verification failed or unavailable")
    return {"status":"PASS","scope":"authenticated CI build manifest and matching archive bytes",
            "repository":repo,"revision":revision,"source_ref":source_ref,"run_id":m["run_id"],
            "tests":m["tests"],"archive_sha256":a["sha256"],"manifest_sha256":hashlib.sha256(raw).hexdigest(),
            "local_task_gate_verified":False}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","archive","repo","revision","source-ref","gh"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--minimum-tests",type=int,required=True)
    a=p.parse_args(argv)
    try:
        result=verify(a.manifest,a.archive,a.repo,a.revision,a.source_ref,a.gh,a.minimum_tests)
        print(json.dumps(result,indent=2))
        return 0
    except (ValueError,TypeError,KeyError,OSError,RecursionError,subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
