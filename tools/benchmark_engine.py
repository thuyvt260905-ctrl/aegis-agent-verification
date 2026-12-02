"""Offline benchmark: deterministic fixture, no model calls or competitor timings."""
import argparse
import json
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from aegis_engine import snapshot, run_contract, verify_contract
from aegis_protocol import canonical_digest
from aegis_replay import seal, replay

def measure(fn,n):
    times=[]
    for _ in range(n):
        start=time.perf_counter()
        fn()
        times.append((time.perf_counter()-start)*1000)
    return {"samples":n,"median_ms":round(statistics.median(times),3),"min_ms":round(min(times),3),"max_ms":round(max(times),3)}

def benchmark(n):
    rows=[]
    for count in (10,100,500):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            subprocess.run(["git","init","-q",str(root)],check=True)
            src=root/"src"
            src.mkdir()
            for i in range(count):
                (src/f"fixture-{i:04}.txt").write_bytes(b"a"*1024)
            subprocess.run(["git","-C",str(root),"add","src"],check=True)
            contract={"version":"1.0","task_id":"benchmark","source_scope":["src"],"checks":[{"id":"unit","argv":["python","-c","print('fixture')"],"cwd":".","timeout_seconds":10}],"criteria":[{"id":"behavior","description":"Synthetic process exits zero.","required_checks":["unit"]}]}
            digest=canonical_digest(contract)
            evidence=run_contract(root,contract,digest)
            assert evidence["report"]["status"]=="PASS"
            envelope=seal(evidence)
            def run():
                assert run_contract(root,contract,digest)["report"]["status"]=="PASS"
            def verify():
                assert verify_contract(root,contract,digest,evidence["receipts"])["status"]=="PASS"
            def again():
                assert replay(root,contract,digest,envelope,True)["status"]=="PASS"
            rows.append({"files":count,"bytes":count*1024,"fingerprint":measure(lambda:snapshot(root,contract),n),"run":measure(run,n),"verify":measure(verify,n),"replay":measure(again,n)})
    return {"method":"synthetic tracked 1 KiB files, one Python print check, warmed filesystem; includes Git and process startup","platform":platform.system(),"python":platform.python_version(),"rows":rows,"limitations":"Not agent effectiveness, real application throughput, competitor comparison, or cold-cache benchmark."}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--samples",type=int,default=3)
    p.add_argument("--output",required=True)
    a=p.parse_args()
    if not 1<=a.samples<=30: p.error("samples must be 1..30")
    result=benchmark(a.samples)
    Path(a.output).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
