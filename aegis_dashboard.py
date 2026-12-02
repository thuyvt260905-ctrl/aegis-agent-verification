"""Offline HTML verification snapshots."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from aegis_engine import assert_approved, repo_root, snapshot
from aegis_protocol import evaluate
from aegis_replay import unseal
from aegis_recovery import digest, resume

STATES=("PASS","FAIL","BLOCKED")
CSS="""*{box-sizing:border-box}body{margin:0;background:#101522;color:#edf1f7;font:15px/1.55 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:32px 20px}header{display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap}
h1{font-size:27px;margin:0}h2{font-size:18px;margin:0 0 16px}p{margin:8px 0}small,.muted{color:#aab6c9}
section{background:#191f30;border:1px solid #303a4e;border-radius:14px;padding:20px;margin:16px 0}
.cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.metric{background:#101522;border-radius:10px;padding:14px}
.metric strong{font-size:28px;display:block}.pass{color:#c4f35a}.fail{color:#ff9a9a}.blocked{color:#ffd37a}
.status{font-weight:700}.bar{height:9px;background:#303a4e;border-radius:9px;overflow:hidden;display:flex;margin-top:18px}.bar span{height:100%}.bar .pass{background:#c4f35a}.bar .fail{background:#ff9a9a}.bar .blocked{background:#ffd37a}
table{width:100%;border-collapse:collapse;text-align:left}th,td{padding:11px 6px;border-bottom:1px solid #303a4e;overflow-wrap:anywhere}th,dt{color:#aab6c9;font-weight:500}tr:last-child td{border:0}
code{font:12px/1.6 ui-monospace,monospace;overflow-wrap:anywhere}dd{margin:0 0 10px}
@media(max-width:500px){main{padding:20px 12px}section{padding:14px}.cards{gap:6px}.metric{padding:9px}.metric strong{font-size:23px}}
@media print{body{background:white;color:#111}section,.metric{background:white;border:1px solid #aaa}.muted,small,th,dt{color:#444}.pass,.fail,.blocked{color:#111}}
"""

def label(state):
    if state not in STATES:
        raise ValueError("invalid gate status")
    return '<span class="status '+state.lower()+'">'+state+'</span>'

def row(*cells):
    return "<tr>"+"".join("<td>"+cell+"</td>" for cell in cells)+"</tr>"

def report_data(root,contract,approved,envelope,expected,baseline=None,checkpoint=None):
    assert_approved(contract,approved)
    root=repo_root(root)
    digest(expected)
    source=snapshot(root,contract)
    current=evaluate(contract,unseal(envelope,expected)["receipts"],source,approved)
    previous=None
    if baseline is not None:
        old,old_digest,old_source=baseline
        digest(old_digest)
        digest(old_source)
        previous=evaluate(contract,unseal(old,old_digest)["receipts"],old_source,approved)
    handoff=None
    if checkpoint is not None:
        cp,cp_digest=checkpoint
        if isinstance(cp,dict) and set(cp)=={"status","gate","envelope"}:
            cp=cp["envelope"]
        handoff=resume(root,contract,approved,cp,cp_digest,envelope,expected)
    if snapshot(root,contract)!=source:
        raise ValueError("source changed during report generation")
    return {"task":contract["task_id"],"contract":approved,"source":source,"evidence":expected,
            "current":current,"baseline":previous,"baseline_identity":None if baseline is None else {"source":baseline[2],"evidence":baseline[1]},"criteria":contract["criteria"],"handoff":handoff}

def render(data):
    gate=data["current"]
    checks=gate["checks"]
    counts={s:sum(v==s for v in checks.values()) for s in STATES}
    total=sum(counts.values())
    metrics="".join('<div class="metric"><small>'+s+'</small><strong class="'+s.lower()+'">'+str(counts[s])+'</strong></div>' for s in STATES)
    bar="".join('<span class="'+s.lower()+'" style="width:'+str(100*counts[s]/max(total,1))+'%"></span>' for s in STATES)
    prev=data["baseline"]
    rows=[]
    for key in sorted(checks):
        cells=[escape(key),label(checks[key])]
        if prev is not None:
            cells.append(label(prev["checks"].get(key,"BLOCKED")))
        rows.append(row(*cells))
    criteria=[]
    for criterion in data["criteria"]:
        states=[checks.get(k,"BLOCKED") for k in criterion["required_checks"]]
        status="FAIL" if "FAIL" in states else "BLOCKED" if "BLOCKED" in states else "PASS"
        criteria.append(row(escape(criterion["id"]),escape(", ".join(criterion["required_checks"])),label(status)))
    identity="".join("<dt>"+k+"</dt><dd><code>"+escape(data[v])+"</code></dd>" for k,v in (
        ("Contract digest","contract"),("Source fingerprint","source"),("Evidence digest","evidence")))
    if data["baseline_identity"] is not None:
        for key, value in (("Historical source fingerprint",data["baseline_identity"]["source"]),("Historical evidence digest",data["baseline_identity"]["evidence"])):
            identity+="<dt>"+key+"</dt><dd><code>"+escape(value)+"</code></dd>"
    handoff=""
    if data["handoff"] is not None:
        h=data["handoff"]
        handoff="<section><h2>Checkpoint</h2><p>"+label(h["status"])+"</p><p>Source and revision match: "+("yes" if h["checkpoint_current"] else "no")+"</p><p>Completed notes: "+str(len(h["handoff"]["completed"]))+" &middot; Remaining notes: "+str(len(h["handoff"]["remaining"]))+"</p><small>Notes omitted. Authorization is not transferred.</small></section>"
    reasons="".join("<li>"+escape(str(r))+"</li>" for r in gate["reasons"])
    generated=datetime.now(timezone.utc).isoformat(timespec="seconds")
    historical="<th>Historical baseline</th>" if prev is not None else ""
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;; base-uri &apos;none&apos;; form-action &apos;none&apos;">'
            '<title>AEGIS Evidence Report</title><style>'+CSS+'</style></head><body><main>'
            '<header><div><small>AEGIS / EVIDENCE REPORT</small><h1>'+escape(data["task"])+'</h1></div><div>'+label(gate["status"])+'</div></header>'
            '<p class="muted">Generated '+escape(generated)+' &middot; Offline snapshot, not live status</p>'
            '<section><h2>Verification overview</h2><div class="cards">'+metrics+'</div><div class="bar" aria-hidden="true">'+bar+'</div>'
            '<p class="muted">'+str(total)+' evaluated checks. Overall gate: '+label(gate["status"])+'</p>'
            +("<ul>"+reasons+"</ul>" if reasons else "")+'</section>'
            '<section><h2>Check results</h2><table><thead><tr><th>Check</th><th>Current</th>'+historical+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table>'
            +("<p class=\"muted\">Baseline is evaluated against the supplied historical fingerprint, not current source.</p>" if prev is not None else "")+'</section>'
            '<section><h2>Acceptance coverage</h2><table><thead><tr><th>Criterion</th><th>Required checks</th><th>Check coverage</th></tr></thead><tbody>'+''.join(criteria)+'</tbody></table><small>Passing checks do not prove semantic correctness.</small></section>'
            +handoff+'<section><h2>Evidence identity</h2><dl>'+identity+'</dl></section>'
            '<footer class="muted">Local evidence is not independent attestation. Approval, scope and trusted digest provenance remain the responsibility of the operator. Commands, criterion descriptions, source paths and handoff text are omitted. Revalidate after changes.</footer></main></body></html>')

def write_report(root,output,html):
    root=repo_root(root)
    path=Path(output).absolute()
    if path.resolve().is_relative_to(root):
        raise ValueError("HTML report output must be outside the Git worktree")
    if path.suffix.lower()!=".html" or not path.parent.is_dir():
        raise ValueError("use an existing output directory and .html filename")
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(html)
    return path

def dispatch_html(args,load,root,contract,approved):
    if not args.output:
        raise ValueError("HTML format requires --output")
    baseline_args=(args.baseline_evidence,args.baseline_digest,args.baseline_source)
    if any(x is not None for x in baseline_args) and not all(baseline_args):
        raise ValueError("baseline requires evidence, digest and source fingerprint")
    if bool(args.checkpoint)!=bool(args.checkpoint_digest):
        raise ValueError("checkpoint requires file and separately retained digest")
    baseline=(load(args.baseline_evidence),args.baseline_digest,args.baseline_source) if all(baseline_args) else None
    checkpoint=(load(args.checkpoint),args.checkpoint_digest) if args.checkpoint else None
    data=report_data(root,contract,approved,load(args.evidence),args.expected_digest,baseline,checkpoint)
    path=write_report(root,args.output,render(data))
    status=data["current"]["status"]
    print("AEGIS "+status+" | HTML report: "+str(path))
    return {"PASS":0,"FAIL":1,"BLOCKED":2}[status]
