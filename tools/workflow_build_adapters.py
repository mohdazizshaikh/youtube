"""Actual CPU production jobs for the existing V2 pinned workflow.

Both renderers consume owner-local inputs. Outputs are immutable stopped
candidates with independent review queues, not authorized publications.
"""
from tools import bilingual_pilot as bp, bilingual_compose as bc, paired_mastered_pilot as pm
from tools import pilot_run_verify as pv, pilot_snapshot as ps
from tools.narration_qc import private_file
from tools.narration_prepare import pinned
from tools import workflow_pair_adapters as audit

KINDS={"BILINGUAL_BUILD","MASTERED_PAIR_BUILD"}
MIB=1024*1024


def validate(arg,kind,leaf,deps):
    common={"artifact_budget_mib"}
    fields=({"root","timing","timing_sha256","captions","captions_sha256","bundle","bundle_sha256","boards","boards_sha256"}
            if kind=="BILINGUAL_BUILD" else {"job","request","request_sha256"})
    pv.require(type(arg) is dict and set(arg)==fields|common,"BUILD_INPUT")
    pv.require(pv.exact_int(arg["artifact_budget_mib"],32,2048),"BUILD_ARTIFACT_BUDGET")
    for k in fields:
        if k.endswith("_sha256"):pv.pin(arg[k])
        else:leaf(arg[k])
    if kind=="BILINGUAL_BUILD":
        pv.require(len({arg[k] for k in ("root","timing","captions","bundle","boards")})==5,"BUILD_INPUT_COLLISION")
    else:pv.require(arg["job"] in deps,"INPUT_DEPENDENCY_REQUIRED")


def input_paths(source,job):
    arg=job["input"]
    if job["kind"]=="BILINGUAL_BUILD":
        for k in ("root","bundle"):ps.local_dir(source/arg[k])
        for k in ("timing","captions","boards"):pv.plain(source/arg[k])
    else:pv.plain(source/arg["request"])


def original_args(source,arg):
    def read(name,limit):return pinned(private_file(source/arg[name],limit),arg[name+"_sha256"],limit)
    return (ps.local_dir(source/arg["root"]),read("timing",bc.MAX_REQUEST),arg["timing_sha256"],
            read("captions",bc.MAX_CAPTIONS),arg["captions_sha256"],ps.local_dir(source/arg["bundle"]),
            arg["bundle_sha256"],read("boards",bp.MAX_BOARDS),arg["boards_sha256"])


def size_and_inventory(out,receipt_names):
    records={l:ps.inventory(ps.local_dir(out/l)) for l in bp.LANGS}
    receipts={n:pv.file_hash(out/n,pv.MAX_JSON) for n in receipt_names}
    size=sum(v["bytes"] for row in records.values() for v in row.values())+sum(pv.plain(out/n).st_size for n in receipt_names)
    return size,pv.canonical({"children":records,"receipts":receipts})


def run(source,workspace,job,completed,stored=None):
    arg=job["input"];out=workspace/"artifacts"/job["id"]
    if job["kind"]=="BILINGUAL_BUILD":
        inputs=original_args(source,arg)
        if stored is None:pin=bp.build(*inputs,out)["pair_sha256"]
        else:pin=stored["pair_sha256"]
        report=bp.verify(*inputs,out,pin)
        receipt_names={"pair.json"}
        pair_pin={"pair_sha256":pin}
    else:
        parent=completed[arg["job"]][1]
        parent_job={"input":{"run":parent["run"],"pair_sha256":parent["pair_sha256"]}}
        pv.require(audit.audit(source,parent_job)==parent,"MASTERED_PARENT_CHANGED")
        raw=pinned(private_file(source/arg["request"],pm.MAX_REQUEST),arg["request_sha256"],pm.MAX_REQUEST)
        inputs=(ps.local_dir(source/parent["run"]),parent["pair_sha256"],raw,arg["request_sha256"])
        if stored is None:pin=pm.build(*inputs,out)["mastered_pair_sha256"]
        else:pin=stored["mastered_pair_sha256"]
        report=pm.verify(*inputs,out,pin)
        pv.require(audit.audit(source,parent_job)==parent,"MASTERED_PARENT_CHANGED")
        receipt_names={"mastered_pair.json","pair_dynamics.json"}
        pair_pin={"mastered_pair_sha256":pin,"parent_pair_sha256":parent["pair_sha256"]}
    pv.require(report["fresh_media_audit"] is True and report["publication_eligible"] is False,"BUILD_AUDIT")
    size,inventory=size_and_inventory(out,receipt_names)
    pv.require(size+8*MIB<=arg["artifact_budget_mib"]*MIB,"BUILD_ARTIFACT_BUDGET_EXCEEDED")
    if stored is None:
        pv.require(all(row=={"revision":0,"state":"PENDING"} for row in report["review_states"].values()),"NEW_BUILD_QUEUE")
    return {**pair_pin,"artifact_bytes":size,"inventory_sha256":inventory,
            "review_states":report["review_states"],"fresh_media_audit":True,"publication_eligible":False}
