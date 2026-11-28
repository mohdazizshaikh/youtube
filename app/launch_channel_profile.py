"""Revisioned operator channel profile edits using the existing canonical table.

Scope: Launch manual profiles. Do not change an established project's locale,
market or supported formats, or an account binding, through profile editing.
"""
from __future__ import annotations
import json
import hashlib
import uuid
from datetime import datetime,timezone
from typing import Literal
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
from pydantic import BaseModel, ConfigDict, Field, model_validator
from fastapi import HTTPException
from . import db


class Changes(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,str_strip_whitespace=True)
    name:str|None=Field(default=None,min_length=2,max_length=100)
    locale:Literal['hi-IN','en-IN','en-US']|None=None
    market:str|None=Field(default=None,min_length=2,max_length=80)
    timezone:str|None=Field(default=None,min_length=3,max_length=60)
    content_formats:list[Literal['SHORT','LONG']]|None=Field(default=None,min_length=1,max_length=2)
    approval_mode:Literal['MANUAL']|None=None

    @model_validator(mode='after')
    def check_changes(self):
        if not self.model_fields_set or any(getattr(self,k) is None for k in self.model_fields_set):
            raise ValueError('Provide non-null supported changes')
        if self.content_formats and len(set(self.content_formats))!=len(self.content_formats):
            raise ValueError('Duplicate format')
        if self.timezone:
            # Windows without IANA timezone data refuses edits rather than guessing.
            try:ZoneInfo(self.timezone)
            except (ValueError,ZoneInfoNotFoundError) as exc:raise ValueError('Valid installed IANA timezone required') from exc
        for text in (self.name,self.market):
            if text and any(ord(ch)<32 for ch in text):raise ValueError('Plain text required')
        return self


class Patch(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    contract_version:Literal['2.0.0']
    expected_revision:int=Field(ge=1)
    changes:Changes


def profile(c,channel_id):
    row=db.one(c,'SELECT * FROM channels WHERE channel_id=?',(channel_id,))
    if not row:raise HTTPException(404,'Channel not found')
    bound=bool(row['youtube_channel_id'] or any(db.one(c,sql,(channel_id,)) for sql in (
        'SELECT 1 FROM content_projects WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM channel_accounts WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM m3_upload_accounts WHERE local_channel_id=? LIMIT 1',
        'SELECT 1 FROM m3_youtube_accounts WHERE local_channel_id=? LIMIT 1',
        'SELECT 1 FROM m3_analytics_imports WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM analytics_snapshots WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM experiments WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM revenue_entries WHERE channel_id=? LIMIT 1',
        'SELECT 1 FROM launch_hardware_quotes WHERE channel_id=? LIMIT 1')))
    return {'channel_id':channel_id,'domain_id':row['domain_id'],'sport_id':row['sport_id'],
            'name':row['name'],'locale':row['locale'],'market':row['market'],'timezone':row['timezone'],
            'content_formats':json.loads(row['content_formats_json']),'approval_mode':row['approval_mode'],
            'status':row['status'],'revision':row['revision'],'identity_settings_locked':bound,
            'publishing_authorized_by_profile':False,'voice_profile_id':row['voice_profile_id']}


def fingerprint(row):return hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def register_channel_profile(app):
    @app.get('/api/channels/{channel_id}/profile')
    def get_profile(channel_id:str):
        with db.read() as c:return profile(c,channel_id)

    @app.patch('/api/channels/{channel_id}/profile')
    def patch_profile(channel_id:str,b:Patch):
        with db.transaction() as c:
            before=profile(c,channel_id)
            if before['revision']!=b.expected_revision:raise HTTPException(409,'Stale channel revision; reload')
            changes=b.changes.model_dump(exclude_unset=True)
            if before['identity_settings_locked'] and any(k not in ('name','approval_mode') and v!=before[k] for k,v in changes.items()):
                raise HTTPException(409,'Identity settings locked after project/account/analytics creation; use a new channel')
            changes={k:v for k,v in changes.items() if before[k]!=v}
            if not changes:return {**before,'already_current':True}
            columns={'name':'name','locale':'locale','market':'market','timezone':'timezone','content_formats':'content_formats_json','approval_mode':'approval_mode'}
            vals={columns[k]:json.dumps(v) if k=='content_formats' else v for k,v in changes.items()}
            now=datetime.now(timezone.utc).isoformat(timespec='microseconds')
            sql='UPDATE channels SET '+','.join(k+'=?' for k in vals)+',revision=revision+1,updated_at=? WHERE channel_id=? AND revision=?'
            if c.execute(sql,(*vals.values(),now,channel_id,b.expected_revision)).rowcount!=1:raise HTTPException(409,'Stale channel revision')
            after=profile(c,channel_id)
            event=str(uuid.uuid4())
            c.execute('INSERT INTO audit_events(event_id,actor_type,event_type,resource_type,resource_id,before_sha256,after_sha256,reason,trace_id,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                      (event,'LOCAL_OPERATOR','CHANNEL_PROFILE_EDIT','CHANNEL',channel_id,fingerprint(before),fingerprint(after),'Owner profile edit',event,now))
        return {**after,'already_current':False}
