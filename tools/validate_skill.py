"""Validate the portable AEGIS skill subset; not a general YAML parser."""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def validate(path):
    path=Path(path)
    text=(path/"SKILL.md").read_text(encoding="utf-8")
    lines=text.splitlines()
    if not lines or lines[0]!="---" or "---" not in lines[1:]:
        raise ValueError("frontmatter missing")
    end=lines.index("---",1)
    fields={}
    for line in lines[1:end]:
        k,sep,v=line.partition(": ")
        if not sep or k in fields or k not in {"name","description","compatibility"}:
            raise ValueError("unsupported or duplicate metadata")
        fields[k]=v
    name=fields.get("name","")
    if name!=path.name or len(name)>64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",name):
        raise ValueError("invalid skill name")
    if not 1<=len(fields.get("description",""))<=1024:
        raise ValueError("invalid description")
    if "compatibility" in fields and not 1<=len(fields["compatibility"])<=500:
        raise ValueError("invalid compatibility")
    if not end+1<len(lines)<=500:
        raise ValueError("invalid body length")
    links=re.findall(r"\]\(([^)]+)\)", "\n".join(lines[end+1:]))
    for link in links:
        p=(path/link).resolve()
        if not p.is_relative_to(path.resolve()) or not p.is_file():
            raise ValueError("missing or unsafe reference")
    return {"name":name,"lines":len(lines),"references":len(links),"status":"PASS"}

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--all",action="store_true")
    args=parser.parse_args()
    if args.all:
        from install_skill import SKILLS
        print(json.dumps([validate(ROOT/"skills"/name) for name in sorted(SKILLS)],indent=2))
    else:
        print(json.dumps(validate(ROOT/"skills/aegis-verification"),indent=2))
