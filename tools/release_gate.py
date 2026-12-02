"""Read-only release evidence review; never publishes, tags, or grants approval."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

try:
    from .verify_ci_evidence import REPO, SHA, read_bounded
    from .build_distribution import inspect
except ImportError:
    from verify_ci_evidence import REPO, SHA, read_bounded
    from build_distribution import inspect

MATRIX={f"test ({os}, {py})" for os in ("ubuntu-latest","windows-latest","macos-latest")
        for py in ("3.11","3.12","3.13","3.14")}
PACKAGE_JOBS={"package","attest"}
VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+a[1-9][0-9]*")

def assess_run(run,jobs,repo,revision,branch,workflow,expected_jobs):
    if (run.get("head_sha")!=revision or run.get("head_branch")!=branch
        or run.get("path")!=workflow or run.get("event") not in {"push","workflow_dispatch"}
        or (run.get("head_repository") or {}).get("full_name")!=repo
        or (run.get("repository") or {}).get("full_name")!=repo):
        raise ValueError("workflow source or identity mismatch")
    names=[job.get("name") for job in jobs]
    if len(names)!=len(expected_jobs) or set(names)!=expected_jobs:
        raise ValueError("unexpected or incomplete job matrix")
    passed=sum(j.get("status")=="completed" and j.get("conclusion")=="success" for j in jobs)
    status="PASS" if run.get("status")=="completed" and run.get("conclusion")=="success" and passed==len(expected_jobs) else "BLOCKED"
    return {"status":status,"passed":passed,"required":len(expected_jobs),
            "run_status":run.get("status"),"conclusion":run.get("conclusion")}

def query(gh,endpoint):
    p=subprocess.run([gh,"api","--hostname","github.com",endpoint],capture_output=True,timeout=30,check=True)
    return json.loads(p.stdout)

def workflow_check(gh,repo,run_id,revision,branch,path,names):
    endpoint=f"repos/{repo}/actions/runs/{run_id}"
    run=query(gh,endpoint)
    if run.get("id")!=run_id:
        raise ValueError("unexpected workflow run")
    job_data=query(gh,endpoint+"/jobs?filter=latest&per_page=100")
    jobs=job_data["jobs"]
    if job_data["total_count"]!=len(jobs):
        raise ValueError("incomplete job response")
    return assess_run(run,jobs,repo,revision,branch,path,names)

def verify_package(gh,path,repo,revision,branch):
    # Verify exactly the byte sequence subsequently hashed, not a mutable path.
    data=read_bounded(path,16*1024*1024)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/path.name
        target.write_bytes(data)
        args=[gh,"attestation","verify",str(target),"--hostname","github.com","--repo",repo,
              "--signer-workflow",repo+"/.github/workflows/package-ci.yml",
              "--signer-digest",revision,"--source-digest",revision,"--source-ref","refs/heads/"+branch,
              "--deny-self-hosted-runners","--predicate-type","https://slsa.dev/provenance/v1"]
        p=subprocess.run(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=90)
        if p.returncode:
            raise ValueError("package attestation failed or unavailable")
    return {"name":path.name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"status":"PASS"}

def review(gh,repo,revision,branch,matrix_run,package_run,source,packages,version):
    if not REPO.fullmatch(repo) or not SHA.fullmatch(revision) or not VERSION.fullmatch(version):
        raise ValueError("invalid release policy")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}",branch) or ".." in branch:
        raise ValueError("invalid branch")
    if any(type(i) is not int or i<=0 for i in (matrix_run,package_run)):
        raise ValueError("invalid run identifier")
    executable=Path(gh)
    if not executable.is_absolute() or not executable.is_file() or executable.suffix.lower() in {".cmd",".bat",".ps1",".sh"}:
        raise ValueError("trusted absolute gh executable required")
    gh=str(executable.resolve())
    source=Path(source).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git","-C",str(source),*args],text=True,timeout=15).strip()
    if git("rev-parse","HEAD")!=revision or git("status","--porcelain"):
        raise ValueError("reviewed source must be a clean checkout of the expected revision")
    matrix=workflow_check(gh,repo,matrix_run,revision,branch,".github/workflows/ci.yml",MATRIX)
    package=workflow_check(gh,repo,package_run,revision,branch,".github/workflows/package-ci.yml",PACKAGE_JOBS)
    prefix="aegis_agent_verification-"+version
    root=Path(packages)
    wheel=root/(prefix+"-py3-none-any.whl")
    sdist=root/(prefix+".tar.gz")
    if {p.name for p in root.iterdir()}!={wheel.name,sdist.name}:
        raise ValueError("unexpected distribution directory contents")
    # Inspect the same copies that will be cryptographically verified.
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)
        for path in (wheel,sdist):
            (dst/path.name).write_bytes(read_bounded(path,16*1024*1024))
        details=inspect(dst/wheel.name,dst/sdist.name,source)
        if details["version"]!=version:
            raise ValueError("package version mismatch")
        artifacts=[verify_package(gh,dst/p.name,repo,revision,branch) for p in (wheel,sdist)]
    if git("rev-parse","HEAD")!=revision or git("status","--porcelain"):
        raise ValueError("reviewed source changed during verification")
    return {"status":"PASS" if matrix["status"]==package["status"]=="PASS" else "BLOCKED",
            "scope":"alpha package provenance and cross-platform CI review",
            "repository":repo,"revision":revision,"version":version,
            "matrix":matrix,"package_workflow":package,"artifacts":artifacts,
            "publication_authorized":False,"stable_release_ready":False,
            "remaining_review":["manual privacy and license review","explicit publication approval",
                                "independent security review and full coding-agent benchmark for stable"]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("gh","repo","revision","branch","source","packages","version"):
        p.add_argument("--"+name,required=True)
    for name in ("matrix-run","package-run"):
        p.add_argument("--"+name,required=True,type=int)
    a=p.parse_args(argv)
    try:
        result=review(a.gh,a.repo,a.revision,a.branch,a.matrix_run,a.package_run,a.source,a.packages,a.version)
        print(json.dumps(result,indent=2))
        return 0 if result["status"]=="PASS" else 2
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc),"publication_authorized":False}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
