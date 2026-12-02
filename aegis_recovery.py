"""Explicit, local engineering handoff; never execute a recovered instruction."""
import json
import re

from aegis_engine import assert_approved, git, repo_root, snapshot
from aegis_protocol import canonical_digest, evaluate
from aegis_replay import unseal

DIGEST=re.compile(r"[a-f0-9]{64}")
REVISION=re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
FIELDS={"version","task_id","contract_digest","source_fingerprint","revision",
        "evidence_digest","completed","remaining","next_action"}
EXIT={"PASS":0,"FAIL":1,"BLOCKED":2}

def digest(value):
    if not isinstance(value,str) or not DIGEST.fullmatch(value):
        raise ValueError("invalid SHA-256 digest")
    return value

def text_field(value,limit):
    if not isinstance(value,str) or not 1<=len(value)<=limit or not value.strip() or any(ord(c)<32 or 127<=ord(c)<=159 for c in value):
        raise ValueError("invalid handoff text")
    return value

def notes(values):
    if not isinstance(values,list) or len(values)>32:
        raise ValueError("handoff lists are limited to 32 entries")
    return [text_field(v,512) for v in values]

def validate(payload):
    if not isinstance(payload,dict) or set(payload)!=FIELDS or payload["version"]!="1.0":
        raise ValueError("invalid checkpoint format")
    text_field(payload["task_id"],128)
    digest(payload["contract_digest"])
    digest(payload["source_fingerprint"])
    if not isinstance(payload["revision"],str) or not REVISION.fullmatch(payload["revision"]):
        raise ValueError("invalid Git revision")
    if payload["evidence_digest"] is not None:
        digest(payload["evidence_digest"])
    notes(payload["completed"])
    notes(payload["remaining"])
    text_field(payload["next_action"],512)

def seal_checkpoint(payload):
    validate(payload)
    return {"checkpoint":payload,"checkpoint_digest":canonical_digest(payload)}

def open_checkpoint(envelope,expected):
    digest(expected)
    if not isinstance(envelope,dict) or set(envelope)!={"checkpoint","checkpoint_digest"}:
        raise ValueError("invalid checkpoint envelope")
    actual=seal_checkpoint(envelope["checkpoint"])["checkpoint_digest"]
    if actual!=envelope["checkpoint_digest"] or actual!=expected:
        raise ValueError("checkpoint digest mismatch")
    return envelope["checkpoint"]

def identity(root,contract):
    revision=git(root,"rev-parse","--verify","HEAD").decode("ascii").strip()
    if not REVISION.fullmatch(revision):
        raise ValueError("invalid Git revision")
    return revision,snapshot(root,contract)

def evidence_report(contract,approved,source,envelope,expected):
    if envelope is None:
        if expected is not None:
            raise ValueError("evidence digest supplied without evidence")
        return evaluate(contract,[],source,approved)
    digest(expected)
    bundle=unseal(envelope,expected)
    # Do not trust the saved report. Re-evaluate receipt shape and source.
    return evaluate(contract,bundle["receipts"],source,approved)

def capture(root,contract,approved,completed,remaining,next_action,evidence=None,evidence_digest=None):
    assert_approved(contract,approved)
    root=repo_root(root)
    revision,source=identity(root,contract)
    report=evidence_report(contract,approved,source,evidence,evidence_digest)
    payload={"version":"1.0","task_id":contract["task_id"],"contract_digest":approved,
             "source_fingerprint":source,"revision":revision,"evidence_digest":evidence_digest,
             "completed":notes(completed),"remaining":notes(remaining),"next_action":text_field(next_action,512)}
    envelope=seal_checkpoint(payload)
    if identity(root,contract)!=(revision,source):
        raise ValueError("source or revision changed during checkpoint capture")
    return {"status":"CAPTURED","gate":report,"envelope":envelope}

def resume(root,contract,approved,envelope,expected,evidence=None,evidence_digest=None):
    assert_approved(contract,approved)
    payload=open_checkpoint(envelope,expected)
    if payload["contract_digest"]!=approved or payload["task_id"]!=contract["task_id"]:
        raise ValueError("checkpoint belongs to a different contract")
    if payload["evidence_digest"]!=evidence_digest:
        raise ValueError("checkpoint evidence identity mismatch")
    if (evidence is None)!=(evidence_digest is None):
        raise ValueError("checkpoint evidence is missing or unexpected")
    root=repo_root(root)
    revision,source=identity(root,contract)
    report=evidence_report(contract,approved,source,evidence,evidence_digest)
    changed=revision!=payload["revision"] or source!=payload["source_fingerprint"]
    if identity(root,contract)!=(revision,source):
        raise ValueError("source or revision changed during resume")
    if changed:
        report={"status":"BLOCKED","checks":report["checks"],
                "reasons":["checkpoint source or revision changed; review and capture fresh evidence",*report["reasons"]]}
    return {"status":report["status"],"gate":report,"checkpoint_current":not changed,
            "revision":revision,"source_fingerprint":source,
            "handoff":{"completed":payload["completed"],"remaining":payload["remaining"],"next_action":payload["next_action"]},
            "handoff_trusted":False,"authorization_transferred":False}

def add_commands(subs):
    for command in ("checkpoint","resume"):
        p=subs.add_parser(command)
        p.add_argument("--root",required=True)
        p.add_argument("--contract",required=True)
        p.add_argument("--approved-digest",required=True)
        p.add_argument("--evidence")
        p.add_argument("--evidence-digest")
        if command=="checkpoint":
            p.add_argument("--completed",action="append",default=[])
            p.add_argument("--remaining",action="append",default=[])
            p.add_argument("--next-action",required=True)
        else:
            p.add_argument("--checkpoint",required=True)
            p.add_argument("--checkpoint-digest",required=True)

def dispatch(args,load):
    contract=load(args.contract)
    evidence=load(args.evidence) if args.evidence else None
    common=(args.root,contract,args.approved_digest)
    if args.action=="checkpoint":
        result=capture(*common,args.completed,args.remaining,args.next_action,evidence,args.evidence_digest)
        print(json.dumps(result,indent=2,ensure_ascii=True))
        return 0
    checkpoint=load(args.checkpoint)
    # Accept the capture output as well as the bare sealed envelope; ignore its gate.
    if isinstance(checkpoint,dict) and set(checkpoint)=={"status","gate","envelope"}:
        checkpoint=checkpoint["envelope"]
    result=resume(*common,checkpoint,args.checkpoint_digest,evidence,args.evidence_digest)
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return EXIT[result["status"]]
