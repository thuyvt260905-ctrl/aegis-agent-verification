"""Build and inspect Python distributions from a minimal explicit staging tree."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path

try:
    from .build_zipapp import MODULES, ROOT
except ImportError:
    from build_zipapp import MODULES, ROOT

PACKAGE_FILES=(*MODULES,"schemas/__init__.py","schemas/contract-v1.schema.json",
               "schemas/receipt-v1.schema.json","README.md","LICENSE","pyproject.toml","MANIFEST.in")
SCHEMAS=("__init__.py","contract-v1.schema.json","receipt-v1.schema.json")

def expected_wheel():
    return {**{p:p for p in MODULES},**{"aegis_schema_data/"+p:"schemas/"+p for p in SCHEMAS}}

def inspect(wheel,sdist,source=ROOT):
    version=tomllib.loads((source/"pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    prefix="aegis_agent_verification-"+version
    payload=expected_wheel()
    metadata={prefix+".dist-info/"+p for p in ("METADATA","WHEEL","entry_points.txt","top_level.txt","RECORD","licenses/LICENSE")}
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or set(names)!=set(payload)|metadata:
            raise ValueError("unexpected wheel members")
        for name,p in payload.items():
            if z.read(name)!=(source/p).read_bytes():
                raise ValueError("wheel payload mismatch")
        if z.read(prefix+".dist-info/licenses/LICENSE")!=(source/"LICENSE").read_bytes():
            raise ValueError("license mismatch")
        meta=BytesParser().parsebytes(z.read(prefix+".dist-info/METADATA"))
        if meta["Name"]!="aegis-agent-verification" or meta["Version"]!=version or meta.get_all("Requires-Dist"):
            raise ValueError("unexpected package metadata")
        if z.testzip() is not None: raise ValueError("invalid wheel ZIP")
    with tarfile.open(sdist,"r:gz") as t:
        files={}
        for member in t.getmembers():
            path=Path(member.name)
            if path.is_absolute() or ".." in path.parts or path.parts[0]!=prefix or not (member.isdir() or member.isfile()):
                raise ValueError("unsafe source distribution member")
            if member.isfile():
                name="/".join(path.parts[1:])
                if name in files:raise ValueError("duplicate source distribution member")
                files[name]=t.extractfile(member).read()
        extra={"PKG-INFO","setup.cfg",*("aegis_agent_verification.egg-info/"+p for p in ("PKG-INFO","SOURCES.txt","dependency_links.txt","entry_points.txt","top_level.txt"))}
        if not set(PACKAGE_FILES)<=set(files) or set(files)-set(PACKAGE_FILES)-extra:
            raise ValueError("unexpected source distribution members")
        for p in PACKAGE_FILES:
            if files[p]!=(source/p).read_bytes():
                raise ValueError("source distribution payload mismatch")
    return {"version":version,"wheel":wheel.name,"sdist":sdist.name,
            "wheel_sha256":hashlib.sha256(wheel.read_bytes()).hexdigest(),
            "sdist_sha256":hashlib.sha256(sdist.read_bytes()).hexdigest(),
            "runtime_dependencies":0}

def build(output):
    output=Path(output).absolute()
    if output.exists():raise ValueError("output must not already exist")
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)/"source";stage.mkdir()
        for name in PACKAGE_FILES:
            source=ROOT/name
            if source.is_symlink() or not source.is_file():raise ValueError("unsafe package input")
            dest=stage/name;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,dest)
        dist=Path(tmp)/"packages"
        subprocess.run([sys.executable,"-m","build","--no-isolation","--outdir",str(dist),str(stage)],check=True)
        wheel,=dist.glob("*.whl");sdist,=dist.glob("*.tar.gz")
        result=inspect(wheel,sdist,stage)
        output.mkdir(parents=True,exist_ok=False)
        for p in (wheel,sdist):shutil.copyfile(p,output/p.name)
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True)
    print(json.dumps(build(p.parse_args().output),indent=2))
