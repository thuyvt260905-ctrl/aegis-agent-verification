"""Build a dependency-free local CLI archive."""
import argparse
import shutil
import tempfile
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("aegis_protocol.py","aegis_engine.py","aegis_cli.py","aegis_process.py","aegis_replay.py","aegis_dx.py")

def build(target):
    target = Path(target).resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        for name in MODULES:
            shutil.copyfile(ROOT/name,stage/name)
        shutil.copytree(ROOT/"schemas",stage/"schemas")
        (stage/"__main__.py").write_text("from aegis_cli import main\nraise SystemExit(main())\n",encoding="utf-8")
        zipapp.create_archive(stage,target,interpreter="/usr/bin/env python3",compressed=True)
    return target

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default=str(ROOT/"dist"/"aegis.pyz"))
    print(build(parser.parse_args().output))
