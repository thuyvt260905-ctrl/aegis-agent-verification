"""Build a reproducible, dependency-free CLI archive."""
import argparse
import os
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("aegis_protocol.py","aegis_engine.py","aegis_cli.py","aegis_process.py","aegis_replay.py","aegis_dx.py","aegis_recovery.py","aegis_dashboard.py","aegis_gate.py")
FILES = (*MODULES,"schemas/contract-v1.schema.json","schemas/receipt-v1.schema.json","LICENSE")

def build(target):
    target = Path(target).absolute()
    target.parent.mkdir(parents=True,exist_ok=True)
    payload={name:(ROOT/name).read_text(encoding="utf-8").encode("utf-8") for name in FILES}
    payload["__main__.py"]=b"from aegis_cli import main\nraise SystemExit(main())\n"
    fd,temp=tempfile.mkstemp(prefix=".aegis-build-",dir=target.parent)
    os.close(fd)
    try:
        with open(temp,"wb") as stream:
            stream.write(b"#!/usr/bin/env python3\n")
            # Store, rather than deflate, to eliminate zlib-version differences.
            with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_STORED) as archive:
                for name,data in sorted(payload.items()):
                    info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
                    info.create_system=3
                    info.external_attr=0o100644 << 16
                    info.compress_type=zipfile.ZIP_STORED
                    archive.writestr(info,data)
        if os.name != "nt":
            os.chmod(temp,0o755)
        os.replace(temp,target)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return target

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",default=str(ROOT/"dist"/"aegis.pyz"))
    print(build(parser.parse_args().output))
