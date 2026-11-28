"""Operator review, coordinated submission and recovery for mastered bilingual media.

Original source pair and mastering request are always independently pinned.
The operator must stop all writers before transaction/backup/restore. No upload
or release authority is created by a completed checklist.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import uvicorn
from tools import paired_mastered_pilot as pm, bilingual_review_dashboard as dash
from tools import bilingual_review_preflight as pre, bilingual_review_transaction as tx
from tools import pilot_snapshot as ps, pilot_run_verify as pv
from tools.bilingual_snapshot import state
from tools.paired_mix_snapshot import write_raw
from tools.narration_prepare import pinned, sha
from tools.narration_qc import private_file

LANGS=pm.LANGS
REQUEST="VIRALOS_MASTERED_REVIEW_REQUEST_V1"
TRANSACTION="VIRALOS_MASTERED_REVIEW_TRANSACTION_V1"
SNAPSHOT="VIRALOS_MASTERED_PAIR_SNAPSHOT_V1"
RECEIPTS={"mastered_pair.json","pair_dynamics.json"}


def records(root,mastered_pin,*,snapshot=False):
    root=ps.local_dir(root)
    expected=set(LANGS)|RECEIPTS|({"snapshot.json"} if snapshot else set())
    pv.require({p.name for p in root.iterdir()}==expected,"MASTERED_INVENTORY")
    obj=pv.decode(pinned(pv.read(root/"mastered_pair.json",pv.MAX_JSON),mastered_pin,pv.MAX_JSON))
    pv.require(type(obj) is dict and obj.get("schema")==pm.SCHEMA and obj.get("publication_eligible") is False
               and obj.get("human_review_verified") is False and obj.get("word_alignment_verified") is False
               and obj.get("professional_mastering_verified") is False,"MASTERED_RECEIPT")
    for k in ("pair_sha256","request_sha256","audio_bundle_sha256"):pv.pin(obj[k])
    pv.require(pv.file_hash(root/"pair_dynamics.json",pv.MAX_JSON)==obj["audio_bundle_sha256"],"AUDIO_PIN")
    pv.require(pv.exact_int(obj["duration_ms"],3000,120000) and obj["duration_ms"]%40==0,"DURATION")
    pv.require(type(obj["runs"]) is dict and set(obj["runs"])==set(LANGS),"LANGUAGES")
    for row in obj["runs"].values():
        pv.require(type(row) is dict and set(row)=={"manifest_sha256","video_sha256","duration_ms","decoded_16khz_audio"}
                   and row["duration_ms"]==obj["duration_ms"],"TRACK_BINDING")
        pv.pin(row["manifest_sha256"]);pv.pin(row["video_sha256"])
    pv.require(obj["runs"]["hindi"]["manifest_sha256"]!=obj["runs"]["english"]["manifest_sha256"],"DUPLICATE_TRACK")
    return obj


def select(root,mastered_pin):
    root=ps.local_dir(root)
    obj=records(root,mastered_pin)
    return {l:(root/l,obj["runs"][l]["manifest_sha256"],obj["runs"][l]["video_sha256"]) for l in LANGS},obj["duration_ms"]


def verified_selector(inputs,root,mastered_pin):
    checked=pm.verify(*inputs,root,mastered_pin)
    runs,duration=select(root,mastered_pin)
    current=dash.snapshot(runs,duration)
    pv.require(checked["fresh_media_audit"] is True and checked["publication_eligible"] is False
               and checked["duration_ms"]==duration and checked["mastered_pair_sha256"]==mastered_pin
               and checked["review_states"]=={l:{"revision":r["revision"],"state":r["state"]}
                   for l,r in current["languages"].items()},"MASTERED_SELECTION")
    def selector():
        # Rebind immutable parent receipt and original source media as well as
        # the derived media on each operator operation. Full DSP recomposition
        # is performed at entry, not repeatedly between queue writes.
        parent_runs,parent_duration=dash.select_runs(inputs[0],inputs[1])
        dash.snapshot(parent_runs,parent_duration)
        value=select(root,mastered_pin)
        pv.require(value==(runs,duration),"MASTERED_CHANGED")
        return value
    return selector


def create_app(inputs,root,mastered_pin):
    return dash.create_selected_app(verified_selector(inputs,root,mastered_pin),mastered=True)


def reviews(raw,pin,mastered_pin):
    obj=pv.decode(pinned(raw,pin,pre.MAX_REQUEST))
    pv.require(type(obj) is dict and set(obj)=={"schema","mastered_pair_sha256","reviews"}
               and obj["schema"]==REQUEST and obj["mastered_pair_sha256"]==mastered_pin,"REVIEW_BINDING")
    return pre.validate_reviews(obj["reviews"])


def prepare_review(inputs,root,mastered_pin,raw,review_pin):
    return tx.prepare_selected(verified_selector(inputs,root,mastered_pin),reviews(raw,review_pin,mastered_pin),review_pin,
                               {"schema":TRANSACTION,"mastered_pair_sha256":mastered_pin,"native_sha256":None})


def review_status(inputs,root,mastered_pin,raw,review_pin,plan,plan_pin,*,apply=False):
    obj=tx.validate_plan(plan,plan_pin,review_pin,mastered_pin,None,schema=TRANSACTION,binding="mastered_pair_sha256")
    selector=verified_selector(inputs,root,mastered_pin)
    envelopes=reviews(raw,review_pin,mastered_pin)
    if apply:return tx.apply_selected(selector,envelopes,obj,plan_pin)
    return {"languages":tx.reconcile_selected(selector,envelopes,obj),"queues_modified":False,"publication_eligible":False}


def inspect(root,snapshot_pin,mastered_pin):
    root=ps.local_dir(root)
    obj=records(root,mastered_pin,snapshot=True)
    meta=pv.decode(pinned(pv.read(root/"snapshot.json",pv.MAX_JSON),snapshot_pin,pv.MAX_JSON))
    pv.require(type(meta) is dict and set(meta)=={"schema","mastered_pair_sha256","children","publication_eligible"}
               and meta["schema"]==SNAPSHOT and meta["mastered_pair_sha256"]==mastered_pin
               and meta["publication_eligible"] is False,"SNAPSHOT_BINDING")
    pv.require(type(meta["children"]) is dict and set(meta["children"])==set(LANGS),"SNAPSHOT_LANGUAGES")
    for lang,row in meta["children"].items():
        track=obj["runs"][lang]
        pv.require(type(row) is dict and set(row)=={"snapshot_sha256","manifest_sha256","revision","state"}
                   and row["manifest_sha256"]==track["manifest_sha256"],"CHILD_BINDING")
        checked=ps.inspect(root/lang,row["snapshot_sha256"],row["manifest_sha256"])
        pv.require(state(checked)=={"revision":row["revision"],"state":row["state"]}
                   and checked["files"]["draft/draft.mp4"]["sha256"]==track["video_sha256"],"CHILD_STATE")
    return meta


def destination(output,source,inputs):
    output=ps.new_dir(output,ps.local_dir(source))
    ps.new_dir(output,ps.local_dir(inputs[0]))
    return output


def backup(inputs,root,mastered_pin,output):
    root=ps.local_dir(root);output=destination(output,root,inputs)
    before=pm.verify(*inputs,root,mastered_pin)
    obj=records(root,mastered_pin)
    raw={n:pv.read(root/n,pv.MAX_JSON) for n in RECEIPTS}
    output.mkdir(mode=0o700);marker=output/"INCOMPLETE";marker.touch(exist_ok=False)
    children={}
    for lang in LANGS:
        pin=obj["runs"][lang]["manifest_sha256"]
        result=ps.backup(root/lang,output/lang,pin)
        child=ps.inspect(output/lang,result["snapshot_sha256"],pin)
        pv.require(state(child)==before["review_states"][lang],"QUEUE_CHANGED")
        children[lang]={"snapshot_sha256":result["snapshot_sha256"],"manifest_sha256":pin,**state(child)}
    pv.require(pm.verify(*inputs,root,mastered_pin)==before,"SOURCE_CHANGED")
    for lang,row in children.items():
        pv.require(ps.inventory(root/lang)==ps.inspect(output/lang,row["snapshot_sha256"],row["manifest_sha256"])["files"],"SOURCE_CHANGED")
    for n,data in raw.items():
        pv.require(pv.read(root/n,pv.MAX_JSON)==data,"RECEIPT_CHANGED");write_raw(output/n,data)
    ps.write_json(output/"snapshot.json",{"schema":SNAPSHOT,"mastered_pair_sha256":mastered_pin,"children":children,"publication_eligible":False})
    tip=pv.file_hash(output/"snapshot.json",pv.MAX_JSON);marker.unlink()
    try:inspect(output,tip,mastered_pin)
    except BaseException:marker.touch(exist_ok=True);raise
    return {"snapshot_sha256":tip,"mastered_pair_sha256":mastered_pin,"review_states":before["review_states"],"publication_eligible":False}


def restore(inputs,snapshot,snapshot_pin,mastered_pin,output):
    snapshot=ps.local_dir(snapshot);output=destination(output,snapshot,inputs)
    meta=inspect(snapshot,snapshot_pin,mastered_pin);obj=records(snapshot,mastered_pin,snapshot=True)
    pv.require(obj["pair_sha256"]==inputs[1] and obj["request_sha256"]==inputs[3],"ORIGINAL_INPUT_BINDING")
    pm.prepare(*inputs)
    output.mkdir(mode=0o700);marker=output/"INCOMPLETE";marker.touch(exist_ok=False)
    for lang,row in meta["children"].items():
        result=ps.restore(snapshot/lang,output/lang,row["snapshot_sha256"],row["manifest_sha256"])
        pv.require(state(result)=={"revision":row["revision"],"state":row["state"]},"RESTORE_QUEUE")
    for n in RECEIPTS:write_raw(output/n,pv.read(snapshot/n,pv.MAX_JSON))
    pv.require(inspect(snapshot,snapshot_pin,mastered_pin)==meta,"SNAPSHOT_CHANGED")
    marker.unlink()
    try:
        checked=pm.verify(*inputs,output,mastered_pin)
        pv.require(checked["review_states"]=={l:{"revision":r["revision"],"state":r["state"]} for l,r in meta["children"].items()},"RESTORE_STATE")
    except BaseException:marker.touch(exist_ok=True);raise
    return {"restored":True,**checked}


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="mode",required=True)
    for mode in ("serve","prepare-review","review-status","apply-review","backup","verify-snapshot","restore"):
        a=sub.add_parser(mode);a.add_argument("--mastered-pair-sha256",required=True)
        if mode!="verify-snapshot":
            for name in ("pair","request","mastered"):a.add_argument("--"+name,type=Path,required=True)
            for name in ("pair","request"):a.add_argument("--"+name+"-sha256",required=True)
        if mode=="serve":a.add_argument("--port",type=int,default=8769)
        if mode in ("prepare-review","review-status","apply-review"):
            for name in ("review-request","plan"):a.add_argument("--"+name,type=Path,required=True)
            a.add_argument("--review-request-sha256",required=True)
            if mode!="prepare-review":a.add_argument("--plan-sha256",required=True)
            if mode=="apply-review":a.add_argument("--confirm-independent-writes",action="store_true",required=True)
        if mode in ("backup","verify-snapshot","restore"):
            a.add_argument("--snapshot",type=Path,required=True)
            if mode!="backup":a.add_argument("--snapshot-sha256",required=True)
    a=p.parse_args();pin=a.mastered_pair_sha256
    try:
        if a.mode=="verify-snapshot":
            inspect(a.snapshot,a.snapshot_sha256,pin)
            result={"snapshot_integrity_passed":True,"fresh_media_audit":False,"publication_eligible":False}
        else:
            inputs=(a.pair,a.pair_sha256,private_file(a.request,pm.MAX_REQUEST),a.request_sha256)
            if a.mode=="serve":
                uvicorn.run(create_app(inputs,a.mastered,pin),host="127.0.0.1",port=a.port);return 0
            if a.mode=="backup":result=backup(inputs,a.mastered,pin,a.snapshot)
            elif a.mode=="restore":result=restore(inputs,a.snapshot,a.snapshot_sha256,pin,a.mastered)
            else:
                target=tx.plan_path(a.plan,a.pair,a.mastered)
                raw=private_file(a.review_request,pre.MAX_REQUEST)
                common=(inputs,a.mastered,pin,raw,a.review_request_sha256)
                if a.mode=="prepare-review":
                    plan=prepare_review(*common);write_raw(target,plan)
                    result={"transaction_sha256":sha(plan),"queues_modified":False,"publication_eligible":False}
                else:result=review_status(*common,private_file(target,tx.MAX_PLAN),a.plan_sha256,apply=a.mode=="apply-review")
    except Exception as exc:
        print(json.dumps({"completed":False,"error_type":type(exc).__name__,"manual_inspection_required":True,"publication_eligible":False}));return 1
    print(json.dumps(result,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
