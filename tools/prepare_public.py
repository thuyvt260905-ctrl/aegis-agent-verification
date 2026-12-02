"""Stage an allowlisted public preview. Never publish or modify Git history."""
import argparse
import hashlib
import json
import re
import shutil
import stat
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
# Explicit allowlist: no internal checkpoints, local reports, raw logs or binaries.
PUBLIC_FILES=(
    "README.md","LICENSE","CODE_OF_CONDUCT.md","assets/brand/aegis.svg","assets/brand/mark.svg","assets/demo/verification.svg","docs/brand.md","docs/README.md",".github/ISSUE_TEMPLATE/bug.yml",".github/ISSUE_TEMPLATE/feature.yml",".github/PULL_REQUEST_TEMPLATE.md","SECURITY.md","CONTRIBUTING.md","CHANGELOG.md",".gitignore",".gitattributes",".github/workflows/ci.yml",".github/workflows/trusted-ci.yml",".github/workflows/package-ci.yml","pyproject.toml","MANIFEST.in",
    "aegis_protocol.py","aegis_engine.py","aegis_process.py","aegis_replay.py","aegis_cli.py","aegis_dx.py","aegis_recovery.py","aegis_dashboard.py","aegis_gate.py",
    "schemas/__init__.py","schemas/contract-v1.schema.json","schemas/receipt-v1.schema.json","examples/contract.json",
    "skills/aegis-verification/SKILL.md","skills/aegis-verification/references/cli.md",
    "skills/aegis-verification/references/reporting.md","skills/aegis-verification/assets/contract.json",
    "tests/test_protocol.py","tests/test_engine.py","tests/test_replay.py","tests/test_skill.py","tests/test_security.py","tests/test_public.py","tests/test_dx.py","tests/test_release.py",
    "tools/build_zipapp.py","tools/demo.py","tools/install_skill.py","tools/validate_skill.py","tools/benchmark_engine.py","tools/benchmark_agent.py","tools/ci_evidence.py","tools/verify_ci_evidence.py","tools/build_distribution.py","tools/smoke_distribution.py","tools/release_gate.py","tools/prepare_public.py",
    "docs/protocol-v1.md","docs/runner.md","docs/verification.md","docs/agent-compatibility.md",
    "docs/security-review.md","docs/comparison.md","docs/release-policy.md","docs/engine-benchmark.json","docs/developer-experience.md","docs/alpha-readiness.md",
    "evals/agent-cases.json","evals/pilot-001-results.json","evals/pilot-002-results.json","tests/test_suite.py","tests/test_recovery.py","tests/test_dashboard.py","tests/test_agent_benchmark.py","tests/test_gate.py","tests/test_ci_evidence.py","tests/test_distribution.py","tests/test_release_gate.py","docs/skills-suite.md","docs/context-recovery.md","docs/evidence-dashboard.md","docs/agent-benchmark.md","docs/completion-gate.md","docs/trusted-ci-evidence.md","docs/distribution.md","docs/release-readiness.md",
    "skills/aegis-contract/SKILL.md","skills/aegis-baseline/SKILL.md",
    "skills/aegis-regression/SKILL.md","skills/aegis-recovery/SKILL.md","skills/aegis-release/SKILL.md"
)
RULES={
    "private-address":re.compile(r"(?i)[A-Z]:[/\\](?:Users|UTB-[A-Za-z]+)[/\\]"),
    "private-register":re.compile("\u0068o\u00e0ng th\u01b0\u1ee3ng|\u0076i th\u1ea7n",re.I),
    "private-key":re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "github-token":re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "aws-access-id":re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "generic-token":re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    "email":re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
}
def scan_text(text):
    return sorted(name for name,pattern in RULES.items() if pattern.search(text))

def safe_file(root,name):
    path=root
    for part in name.split("/"):
        path=path/part
        st=path.lstat()
        if stat.S_ISLNK(st.st_mode) or getattr(st,"st_file_attributes",0)&0x400:
            raise ValueError("unsafe source entry: "+name)
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("invalid source entry: "+name)
    return path

def stage(root,dest):
    root=Path(root).resolve(strict=True)
    dest=Path(dest).absolute()
    if dest.exists() or dest.is_symlink():
        raise ValueError("destination already exists; refusing overwrite")
    for parent in reversed(dest.parents):
        if parent.exists():
            st=parent.lstat()
            if stat.S_ISLNK(st.st_mode) or getattr(st,"st_file_attributes",0)&0x400:
                raise ValueError("unsafe destination ancestor")
    payload={}
    for name in PUBLIC_FILES:
        data=safe_file(root,name).read_bytes()
        if len(data)>2*1024*1024:
            raise ValueError("file exceeds scan limit: "+name)
        findings=scan_text(data.decode("utf-8"))
        if findings:
            raise ValueError("review required: "+name+" ("+", ".join(findings)+")")
        payload[name]=data
    dest.mkdir(parents=True,exist_ok=False)
    for name,data in payload.items():
        target=dest/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:
            f.write(data)
    return {"status":"PREVIEW_ONLY","files":len(payload),"sha256":{name:hashlib.sha256(data).hexdigest() for name,data in sorted(payload.items())},
            "limitations":"Heuristic scan only; manual review, external scanner, license approval and publication authorization still required."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",required=True)
    p.add_argument("--manifest",required=True)
    a=p.parse_args()
    manifest=Path(a.manifest).absolute()
    if manifest.exists() or manifest.is_symlink():
        p.error("manifest already exists")
    if manifest.is_relative_to(Path(a.output).absolute()):
        p.error("manifest must be outside preview")
    try:
        report=stage(ROOT,a.output)
        with manifest.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2)
            f.write("\n")
        print(json.dumps({"status":report["status"],"files":report["files"]}))
        return 0
    except (ValueError,OSError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
