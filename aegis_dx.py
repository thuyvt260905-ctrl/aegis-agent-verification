"""Project discovery and explicit-approval developer workflow."""
import argparse
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from aegis_engine import repo_root, safe_path, resolve_command, run_contract, verify_contract
from aegis_protocol import canonical_digest, strict_loads, validate_contract
from aegis_replay import seal, unseal

MAX_CONFIG = 1024 * 1024
EXIT = {"PASS":0,"FAIL":1,"BLOCKED":2}

def marker(root, name):
    path = safe_path(root, name, missing=True)
    return path if path.is_file() else None

def read_config(path):
    with path.open("rb") as f:
        data = f.read(MAX_CONFIG+1)
    if len(data)>MAX_CONFIG:
        raise ValueError("project configuration exceeds size limit")
    # Package manifests can legitimately contain floating-point values.
    from aegis_protocol import enforce_json_depth
    text = data.decode("utf-8")
    enforce_json_depth(text)
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:
                raise ValueError("duplicate project configuration key")
            result[k]=v
        return result
    return json.loads(text,object_pairs_hook=pairs)

def discover(root):
    root=repo_root(root)
    stacks=[]
    checks=[]
    notes=[]
    def add(id, argv, description):
        checks.append({"id":id,"argv":argv,"cwd":".","timeout_seconds":120,
                       "description":description})
    pkg=marker(root,"package.json")
    if pkg:
        stacks.append("javascript")
        data=read_config(pkg)
        if not isinstance(data,dict):
            raise ValueError("package.json must contain an object")
        scripts=data.get("scripts",{})
        if not isinstance(scripts,dict):
            raise ValueError("package scripts must be an object")
        locks=[(name,tool) for name,tool in (
            ("pnpm-lock.yaml","pnpm"),("yarn.lock","yarn"),("bun.lock","bun"),
            ("bun.lockb","bun"),("package-lock.json","npm"),("npm-shrinkwrap.json","npm")) if marker(root,name)]
        managers={tool for _,tool in locks}
        declared=data.get("packageManager","")
        if isinstance(declared,str) and "@" in declared:
            manager=declared.split("@",1)[0]
            if manager not in {"npm","pnpm","yarn","bun"} or (managers and managers!={manager}):
                manager=None
        else:
            manager=next(iter(managers)) if len(managers)==1 else "npm" if not managers else None
        if manager is None:
            notes.append("Conflicting or unsupported JavaScript package manager; select checks manually.")
        else:
            for script in ("test","lint","typecheck","build"):
                value=scripts.get(script)
                if isinstance(value,str) and value.strip() and "no test specified" not in value.lower():
                    add("js-"+script,[manager,"run",script],"Declared "+script+" script exits successfully.")
    py_markers=any(marker(root,x) for x in ("pyproject.toml","setup.py","setup.cfg","requirements.txt"))
    tests=safe_path(root,"tests",missing=True)
    if py_markers or tests.is_dir():
        if py_markers or any(tests.glob("test_*.py")):
            stacks.append("python")
            if tests.is_dir() and any(tests.glob("test_*.py")):
                add("python-tests",["python","-c","import unittest,sys; suite=unittest.defaultTestLoader.discover('tests'); sys.exit(1 if suite.countTestCases()==0 else int(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful()))"],"Unittest discovers at least one test and passes.")
                notes.append("Confirm the test framework; this proposed unittest check rejects zero discovered tests.")
            else:
                notes.append("No top-level unittest fixture detected; configure Python tests manually.")
    if marker(root,"Cargo.toml"):
        stacks.append("rust")
        add("rust-tests",["cargo","test","--locked","--offline"],"Cargo test exits successfully.")
    if marker(root,"go.mod"):
        stacks.append("go")
        add("go-tests",["go","test","./..."],"Go test exits successfully.")
        notes.append("Go may fetch dependencies; review network and cache policy before approval.")
    if marker(root,"pom.xml"):
        stacks.append("java-maven")
        add("maven-tests",["mvn","-o","test"],"Maven test exits successfully.")
    if marker(root,"build.gradle") or marker(root,"build.gradle.kts"):
        stacks.append("java-gradle")
        add("gradle-tests",["gradle","--offline","test"],"Gradle test exits successfully.")
    if any(root.glob("*.sln")) or any(root.glob("*.csproj")) or any(root.glob("*.slnx")):
        stacks.append("dotnet")
        add("dotnet-tests",["dotnet","test","--no-restore"],".NET test exits successfully.")
    if marker(root,"CMakeLists.txt"):
        stacks.append("cmake")
        if marker(root,"build/CTestTestfile.cmake"):
            add("cmake-tests",["ctest","--test-dir","build","--output-on-failure","--no-tests=error"],"CTest exits successfully.")
        else:
            notes.append("CMake build directory not configured; add reviewed configure/build/test checks manually.")
    for check in checks:
        try:
            resolve_command(check["argv"])
            check["available"]=True
        except (ValueError,OSError):
            check["available"]=False
    notes.append("Discovery is heuristic and root-only. Review source scope, actual test collection, dependencies, side effects and acceptance coverage. No project command was executed.")
    return {"stacks":stacks,"checks":checks,"notes":notes}

def proposal(root, task_id, scopes):
    result=discover(root)
    if not result["checks"]:
        raise ValueError("no supported checks detected; create a contract manually")
    contract={"version":"1.0","task_id":task_id,"source_scope":scopes,"checks":[],"criteria":[]}
    for item in result["checks"]:
        contract["checks"].append({k:item[k] for k in ("id","argv","cwd","timeout_seconds")})
        contract["criteria"].append({"id":item["id"],"description":item["description"],"required_checks":[item["id"]]})
    validate_contract(contract)
    return contract,result

def state_dir(root, create=False):
    path=root/".aegis"
    if path.is_symlink() or (path.exists() and getattr(path.lstat(),"st_file_attributes",0)&0x400):
        raise ValueError("unsafe .aegis directory")
    if create:
        path.mkdir(exist_ok=True)
    if path.exists() and not path.is_dir():
        raise ValueError(".aegis is not a directory")
    return path

def write_new(path, data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,ensure_ascii=True)
        f.write("\n")

def show(value, fmt):
    if fmt=="json":
        print(json.dumps(value,indent=2,ensure_ascii=True))
        return
    if "status" in value:
        print("AEGIS "+value["status"])
    if "stacks" in value:
        print("Detected: "+(", ".join(value["stacks"]) or "unknown"))
    for check in value.get("proposed_checks",[]):
        print("  "+check["id"]+"  "+json.dumps(check["argv"],ensure_ascii=True)+(" [available]" if check["available"] else " [unavailable]"))
    for check,status in sorted(value.get("checks",{}).items()) if isinstance(value.get("checks"),dict) else []:
        print("  "+json.dumps(check,ensure_ascii=True)+"  "+status)
    for reason in value.get("reasons",[]):
        print("  "+json.dumps(reason,ensure_ascii=True))
    for note in value.get("notes",[]):
        print("  Note: "+json.dumps(note,ensure_ascii=True))
    for key in ("contract","contract_digest","approved_digest","evidence","bundle_digest"):
        if key in value:
            print(key+": "+json.dumps(value[key],ensure_ascii=True))

def add_commands(subs):
    for action in ("init","doctor","check","report"):
        p=subs.add_parser(action)
        p.add_argument("--root",default=".")
        p.add_argument("--format",choices=("text","json","html") if action=="report" else ("text","json"),default="text")
        if action=="init":
            p.add_argument("--task-id",default="project-verification")
            p.add_argument("--scope",action="append")
            p.add_argument("--dry-run",action="store_true")
        if action in {"check","report"}:
            p.add_argument("--contract")
            p.add_argument("--approved-digest")
        if action=="report":
            p.add_argument("--evidence",required=True)
            p.add_argument("--expected-digest",required=True)
            for name in ("output","baseline-evidence","baseline-digest","baseline-source","checkpoint","checkpoint-digest"):
                p.add_argument("--"+name)

def dispatch(args, load):
    root=repo_root(args.root)
    if args.action=="doctor":
        result=discover(root)
        show({"stacks":result["stacks"],"proposed_checks":result["checks"],"notes":result["notes"]},args.format)
        return 0
    if args.action=="init":
        contract,info=proposal(root,args.task_id,args.scope or ["."])
        path=state_dir(root,create=not args.dry_run)/"contract.json"
        if not args.dry_run:
            write_new(path,contract)
        show({"status":"PROPOSED","stacks":info["stacks"],"proposed_checks":info["checks"],"notes":info["notes"],"contract":contract if args.dry_run else str(path),"contract_digest":canonical_digest(contract)},args.format)
        return 0
    contract_path=Path(args.contract) if args.contract else state_dir(root)/"contract.json"
    if args.contract is None and (contract_path.is_symlink() or (contract_path.exists() and getattr(contract_path.lstat(),"st_file_attributes",0)&0x400)):
        raise ValueError("unsafe default contract path")
    contract=load(contract_path)
    validate_contract(contract)
    digest=canonical_digest(contract)
    approved=args.approved_digest
    if args.action=="report":
        if approved!=digest:
            raise ValueError("explicit original approved digest required")
        if args.format=="html":
            from aegis_dashboard import dispatch_html
            return dispatch_html(args,load,root,contract,approved)
        if any(getattr(args,k) is not None for k in ("output","baseline_evidence","baseline_digest","baseline_source","checkpoint","checkpoint_digest")):
            raise ValueError("dashboard options require HTML format")
        bundle=unseal(load(args.evidence),args.expected_digest)
        result=verify_contract(root,contract,approved,bundle["receipts"])
        show(result,args.format)
        return EXIT[result["status"]]
    if approved is None:
        if args.format=="json" or not sys.stdin.isatty() or not sys.stdout.isatty():
            raise ValueError("explicit --approved-digest required in non-interactive mode")
        print("Review exact contract and source scope. Commands execute with your privileges.")
        print(json.dumps(contract,indent=2,ensure_ascii=True))
        print("Contract digest: "+digest)
        try:
            approved=input("Type the full digest to approve, or press Enter to cancel: ").strip()
        except (EOFError, KeyboardInterrupt) as exc:
            raise ValueError("approval cancelled") from exc
    if approved!=digest:
        raise ValueError("contract not approved")
    # Validate output destination before commands. Exclusive write prevents overwrite.
    state=state_dir(root,create=True)
    identity=state.stat()
    dest=state/("evidence-"+uuid.uuid4().hex+".json")
    result=run_contract(root,contract,approved)
    current=state_dir(root).stat()
    if (identity.st_dev,identity.st_ino)!=(current.st_dev,current.st_ino):
        raise ValueError("evidence directory changed during check")
    envelope=seal(result)
    write_new(dest,envelope)
    show({**result["report"],"approved_digest":digest,"evidence":str(dest),"bundle_digest":envelope["bundle_digest"]},args.format)
    return EXIT[result["report"]["status"]]
