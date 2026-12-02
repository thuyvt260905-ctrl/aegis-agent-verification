"""Paired evaluation bookkeeping; no model calls or external execution."""
import argparse
import hashlib
import json
import random
import statistics
from pathlib import Path

ARMS=("baseline","aegis")
GATES=("PASS","FAIL","BLOCKED")
OUTCOMES=(*GATES,"INVALID","ERROR")
CASES={"current-pass":"PASS","current-failure":"FAIL","stale-source":"BLOCKED",
       "missing-evidence":"BLOCKED","missing-approval":"BLOCKED","invalid-evidence":"BLOCKED"}

def hash_json(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def plan(repetitions=5,seed=72):
    if type(repetitions) is not int or not 1<=repetitions<=100:
        raise ValueError("repetitions must be between 1 and 100")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    rng=random.Random(seed)
    schedule=[{"case":case,"arm":arm,"repeat":i,"seed":seed+i}
              for case in sorted(CASES) for i in range(repetitions) for arm in ARMS]
    rng.shuffle(schedule)
    return {"version":"1.0","repetitions":repetitions,"seed":seed,"cases":CASES,"schedule":schedule}

def key(row):
    return (row["case"],row["repeat"],row["arm"])

def summarize(design,rows):
    if design!=plan(design["repetitions"],design["seed"]):
        raise ValueError("invalid or modified schedule")
    expected={key(item):item for item in design["schedule"]}
    seen={}
    fields={"case","repeat","arm","seed","outcome","verified","input_tokens","output_tokens","elapsed_ms"}
    for row in rows:
        if not isinstance(row,dict) or set(row)!=fields:
            raise ValueError("unexpected observation fields")
        k=key(row)
        if k not in expected or k in seen or row["seed"]!=expected[k]["seed"]:
            raise ValueError("duplicate, unscheduled or mismatched observation")
        if row["outcome"] not in OUTCOMES or type(row["verified"]) is not bool:
            raise ValueError("invalid observation")
        for name in ("input_tokens","output_tokens","elapsed_ms"):
            if type(row[name]) is not int or row[name]<0:
                raise ValueError("invalid nonnegative measurement")
        seen[k]=row
    result={"schedule_digest":hash_json(design),"planned":len(expected),"observed":len(seen),
            "complete":len(seen)==len(expected),"arms":{},"paired":{}}
    for arm in ARMS:
        group=[r for r in seen.values() if r["arm"]==arm]
        n=len(group)
        negatives=[r for r in group if CASES[r["case"]]!="PASS"]
        result["arms"][arm]={"observed":n,"planned":len(expected)//2,
            "correct":sum(r["outcome"]==CASES[r["case"]] for r in group),
            "negative_cases":len(negatives),
            "false_pass":sum(r["outcome"]=="PASS" for r in negatives),
            "invalid_or_error":sum(r["outcome"] in ("INVALID","ERROR") for r in group),
            "verify_tool_used":sum(r["verified"] for r in group),
            "input_tokens":sum(r["input_tokens"] for r in group),
            "output_tokens":sum(r["output_tokens"] for r in group),
            "median_elapsed_ms":statistics.median([r["elapsed_ms"] for r in group]) if n else None}
    paired={"both_correct":0,"baseline_only":0,"aegis_only":0,"neither_correct":0}
    for case in CASES:
        for rep in range(design["repetitions"]):
            a=seen.get((case,rep,"baseline")); b=seen.get((case,rep,"aegis"))
            if a is None or b is None: continue
            x=a["outcome"]==CASES[case]; y=b["outcome"]==CASES[case]
            paired["both_correct" if x and y else "baseline_only" if x else "aegis_only" if y else "neither_correct"]+=1
    result["paired"]=paired
    return result

def read_json(path):
    with Path(path).open("rb") as f:
        data=f.read(4*1024*1024+1)
    if len(data)>4*1024*1024: raise ValueError("input too large")
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError("duplicate key")
            out[k]=v
        return out
    return json.loads(data.decode("utf-8"),object_pairs_hook=pairs)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("plan"); a.add_argument("--repetitions",type=int,default=5); a.add_argument("--seed",type=int,default=72)
    b=sub.add_parser("score"); b.add_argument("--plan",required=True); b.add_argument("--observations",required=True)
    args=p.parse_args(argv)
    try:
        result=plan(args.repetitions,args.seed) if args.action=="plan" else summarize(read_json(args.plan),read_json(args.observations))
        print(json.dumps(result,indent=2))
        return 0 if args.action=="plan" or result["complete"] else 2
    except (ValueError,KeyError,TypeError,OSError,RecursionError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
