"""Reproducible offline demo using a temporary synthetic Git repository."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from aegis_engine import run_contract, verify_contract
from aegis_protocol import canonical_digest
from aegis_replay import seal, replay

def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        subprocess.run(["git","init","-q",str(root)],check=True)
        (root/"src").mkdir()
        app=root/"src/app.py"
        app.write_text("print('fixture')\n",encoding="utf-8")
        subprocess.run(["git","-C",str(root),"add","src"],check=True)
        contract={"version":"1.0","task_id":"demo","source_scope":["src"],"checks":[{"id":"unit","argv":["python","src/app.py"],"cwd":".","timeout_seconds":5}],"criteria":[{"id":"behavior","description":"Synthetic check passes.","required_checks":["unit"]}]}
        approved=canonical_digest(contract)
        bundle=run_contract(root,contract,approved)
        envelope=seal(bundle)
        fresh=replay(root,contract,approved,envelope,strict_output=True)
        app.write_text("print('changed')\n",encoding="utf-8")
        stale=verify_contract(root,contract,approved,bundle["receipts"])
        result={"initial":bundle["report"]["status"],"replay":fresh["status"],"after_source_change":stale["status"]}
        print(json.dumps(result,indent=2))
        return 0 if result=={"initial":"PASS","replay":"PASS","after_source_change":"BLOCKED"} else 1
if __name__=="__main__":
    raise SystemExit(main())
