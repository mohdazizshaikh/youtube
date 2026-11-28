"""Same-channel, same-format, same-provenance observational comparison.

A saved comparison is a historical snapshot, not a randomized experiment or a
causal claim. Missing days/metrics remain unavailable. No revenue estimation.
"""
from __future__ import annotations
import hashlib
import json
import math
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from . import db


class Comparison(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,str_strip_whitespace=True)
    hypothesis:str=Field(min_length=10,max_length=500)
    format:Literal['SHORT','LONG','ALL']
    provenance:Literal['OWNER_ENTERED_NOT_VERIFIED','AUTHORIZED_API']
    baseline_start:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    comparison_start:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    days:int=Field(ge=1,le=90)

    @model_validator(mode='after')
    def windows(self):
        a,b=date.fromisoformat(self.baseline_start),date.fromisoformat(self.comparison_start)
        try:ae=a+timedelta(days=self.days-1);be=b+timedelta(days=self.days-1)
        except OverflowError as exc:raise ValueError('Date window out of range') from exc
        if ae>=b or be>=datetime.now(timezone.utc).date():raise ValueError('Equal-length non-overlapping windows, in chronological order, must end before today')
        return self


def _canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)


def _window(c,channel_id,start,b):
    first=date.fromisoformat(start)
    dates=[(first+timedelta(days=i)).isoformat() for i in range(b.days)]
    rows=db.many(c,'SELECT import_id,report_date,views,watch_hours,subscribers_gained,created_at FROM m3_analytics_imports WHERE channel_id=? AND format=? AND provenance=? AND report_date BETWEEN ? AND ? ORDER BY report_date',(channel_id,b.format,b.provenance,dates[0],dates[-1]))
    expected=set(dates);found={r['report_date'] for r in rows};missing=sorted(expected-found)
    if len(rows)!=len(found) or found-expected:raise HTTPException(409,'Ambiguous stored observation dates')
    metrics={}
    for key in ('views','watch_hours','subscribers_gained'):
        valid=[]
        for row in rows:
            val=row[key]
            if val is None:continue
            if type(val) not in (int,float) or not math.isfinite(val) or val<0 or (key!='watch_hours' and type(val) is not int):
                raise HTTPException(409,'Stored observation value invalid; reconcile source')
            valid.append(val)
        value=sum(valid) if len(valid)==b.days else None
        if value is not None and not math.isfinite(value):raise HTTPException(409,'Observation total exceeds supported range')
        metrics[key]={'total':value,'observed_days':len(valid)}
    return {'start':dates[0],'end':dates[-1],'expected_days':b.days,'recorded_days':len(rows),'missing_dates':missing,'metrics':metrics,'observations':rows}


def calculate(c,channel_id,b):
    if not db.one(c,'SELECT channel_id FROM channels WHERE channel_id=?',(channel_id,)):raise HTTPException(404,'Channel not found')
    baseline=_window(c,channel_id,b.baseline_start,b);comparison=_window(c,channel_id,b.comparison_start,b)
    changes={}
    for key in baseline['metrics']:
        a=baseline['metrics'][key]['total'];v=comparison['metrics'][key]['total']
        changes[key]={'absolute_change':None if a is None or v is None else v-a,'relative_change_percent':None if a is None or v is None or a==0 else round((v-a)/a*100,4)}
    complete=not baseline['missing_dates'] and not comparison['missing_dates']
    return {'schema':'VIRALOS_OBSERVATIONAL_WINDOW_COMPARISON_V1','channel_id':channel_id,'protocol':b.model_dump(),'baseline':baseline,'comparison':comparison,'changes':changes,
            'status':'OBSERVED_NOT_CAUSAL' if complete else 'INCOMPLETE_OBSERVATIONS',
            'controlled_experiment':False,'causal_inference_supported':False,'revenue_inferred':False,
            'live_account_verified_by_comparison':False,'source_label':b.provenance}


def register_observations(app):
    @app.post('/api/channels/{channel_id}/observation-comparisons/preview')
    def preview(channel_id:str,b:Comparison):
        with db.read() as c:
            result=calculate(c,channel_id,b)
        return {**result,'comparison_sha256':hashlib.sha256(_canonical(result).encode()).hexdigest()}

    @app.post('/api/channels/{channel_id}/observation-comparisons')
    def save(channel_id:str,b:Comparison):
        with db.transaction() as c:
            result=calculate(c,channel_id,b)
            raw=_canonical(result);digest=hashlib.sha256(raw.encode()).hexdigest()
            ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'viralos:comparison:'+digest));state='COMPLETED' if result['status']=='OBSERVED_NOT_CAUSAL' else 'BLOCKED'
            t=datetime.now(timezone.utc).isoformat(timespec='seconds')
            old=db.one(c,'SELECT * FROM experiments WHERE experiment_id=?',(ident,))
            if old and (old['protocol_json']!=raw or old['channel_id']!=channel_id):raise HTTPException(409,'Comparison identity conflict')
            if not old:c.execute('INSERT INTO experiments(experiment_id,channel_id,hypothesis,protocol_json,status,concluded_at) VALUES(?,?,?,?,?,?)',(ident,channel_id,b.hypothesis,raw,state,t if state=='COMPLETED' else None))
        return {**result,'experiment_id':ident,'comparison_sha256':digest,'already_exists':bool(old),'record_status':state}

    @app.get('/api/channels/{channel_id}/observation-comparisons')
    def list_comparisons(channel_id:str):
        with db.read() as c:
            if not db.one(c,'SELECT channel_id FROM channels WHERE channel_id=?',(channel_id,)):raise HTTPException(404,'Channel not found')
            records=db.many(c,"SELECT experiment_id,hypothesis,status,concluded_at,protocol_json FROM experiments WHERE channel_id=? AND json_extract(protocol_json,'$.schema')='VIRALOS_OBSERVATIONAL_WINDOW_COMPARISON_V1' ORDER BY concluded_at DESC,experiment_id",(channel_id,))
        for row in records:row['historical_snapshot']=json.loads(row.pop('protocol_json'))
        return {'records':records,'historical_not_live':True,'causal_inference_supported':False}
