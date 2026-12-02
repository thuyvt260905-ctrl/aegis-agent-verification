"""Install a project-scoped skill without changing global agent settings."""
import argparse
import hashlib
import json
import shutil
import stat
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "aegis-verification"
TARGETS = {"codex":".agents/skills","antigravity":".agents/skills",
           "claude":".claude/skills","cursor":".cursor/skills"}
FILES = ("SKILL.md","references/cli.md","references/reporting.md","assets/contract.json")
SKILLS = {NAME: FILES, **{name: ("SKILL.md",) for name in ("aegis-contract","aegis-baseline","aegis-regression","aegis-recovery","aegis-release")}}
OPTIONAL = ("assets/aegis.pyz","assets/aegis.pyz.sha256")

def safe_component(path):
    try:
        st=path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(st.st_mode) or getattr(st,"st_file_attributes",0)&0x400:
        raise ValueError("symlink or reparse point in destination")

def project_root(path):
    p=Path(path).absolute()
    for ancestor in reversed(p.parents):
        safe_component(ancestor)
    safe_component(p)
    if not p.is_dir():
        raise ValueError("project directory must exist")
    return p.resolve(strict=True)

def destination(root, relative):
    path=root
    for part in relative.split("/"):
        path=path/part
        safe_component(path)
    if not path.resolve().is_relative_to(root):
        raise ValueError("destination escapes project")
    return path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def payload(stage, bundle, skill=NAME):
    source=ROOT/"skills"/skill
    safe_component(source)
    for name in SKILLS[skill]:
        src=source/name
        safe_component(src)
        dest=stage/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dest)
    if bundle:
        archive=ROOT/"dist/aegis.pyz"
        if not archive.is_file():
            raise ValueError("build the reviewed CLI archive first")
        shutil.copyfile(archive,stage/OPTIONAL[0])
        (stage/OPTIONAL[1]).write_text(sha(archive)+"\n",encoding="ascii")

def matches(stage, dest):
    if not dest.is_dir():
        return False
    paths=[]
    for p in dest.rglob("*"):
        safe_component(p)
        if p.is_file():
            paths.append(p.relative_to(dest).as_posix())
        elif not p.is_dir():
            return False
    expected=sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    return sorted(paths)==expected and all(sha(stage/p)==sha(dest/p) for p in expected)

def install(project, agents, bundle=False, dry_run=False, skills=None):
    root=project_root(project)
    if not agents or set(agents)-TARGETS.keys():
        raise ValueError("unknown or empty agent selection")
    selected=[NAME] if skills is None else sorted(set(skills))
    if not selected or set(selected)-SKILLS.keys():
        raise ValueError("unknown or empty skill selection")
    if bundle and selected != [NAME]:
        raise ValueError("experimental CLI bundling supports verification skill only")
    rels=sorted({TARGETS[a]+"/"+skill for a in agents for skill in selected})
    result=[]
    with tempfile.TemporaryDirectory() as tmp:
        stages={}
        for skill in selected:
            stage=Path(tmp)/skill
            stage.mkdir()
            payload(stage,bundle,skill)
            stages[skill]=stage
        for rel in rels:
            stage=stages[rel.rsplit("/",1)[1]]
            dest=destination(root,rel)
            if dest.exists():
                if not matches(stage,dest):
                    raise ValueError("existing skill differs; refusing overwrite: "+rel)
                result.append({"path":rel,"status":"unchanged"})
            else:
                result.append({"path":rel,"status":"planned" if dry_run else "installed"})
        if not dry_run:
            for item in result:
                if item["status"]=="installed":
                    stage=stages[item["path"].rsplit("/",1)[1]]
                    dest=destination(root,item["path"])
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.mkdir(exist_ok=False)
                    try:
                        for p in stage.rglob("*"):
                            target=dest/p.relative_to(stage)
                            if p.is_dir():
                                target.mkdir(exist_ok=True)
                            else:
                                target.parent.mkdir(parents=True,exist_ok=True)
                                with target.open("xb") as f:
                                    f.write(p.read_bytes())
                    except Exception:
                        # Preserve partial files for diagnosis; never delete existing user files.
                        raise
    return {"agents":sorted(set(agents)),"skills":selected,"bundle_cli":bundle,"dry_run":dry_run,"destinations":result}

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--project",required=True)
    p.add_argument("--agent",action="append",choices=sorted(TARGETS)+["all"],required=True)
    p.add_argument("--skill",action="append",choices=sorted(SKILLS)+["all"],help="Select skills; defaults to verification")
    p.add_argument("--bundle-cli",action="store_true",help="Experimental local development only; not approved for distribution")
    p.add_argument("--dry-run",action="store_true")
    a=p.parse_args(argv)
    try:
        print(json.dumps(install(a.project,list(TARGETS) if "all" in a.agent else a.agent,a.bundle_cli,a.dry_run, list(SKILLS) if a.skill and "all" in a.skill else a.skill),indent=2))
        return 0
    except (ValueError,OSError) as e:
        print(json.dumps({"status":"BLOCKED","reason":str(e)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
