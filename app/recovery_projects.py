"""R006 manual project creation on the staged database only."""
import json
from typing import Literal
from fastapi import Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from . import db, local_jobs, recovery_research as r


class Create(BaseModel):
    model_config = ConfigDict(extra='forbid')
    channel_id: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=6,max_length=180)
    original_angle: str = Field(min_length=10,max_length=600)
    format: Literal['SHORT','LONG'] = 'SHORT'
    owner_confirmed: StrictBool


def channels(c):
    return [ch for ch in db.many(c,"SELECT channel_id,name,locale,domain_id,content_formats_json FROM channels WHERE status<>'PAUSED' AND approval_mode='MANUAL' ORDER BY name,channel_id LIMIT 100") if ch['locale'] in ('hi-IN','en-US','en-IN')]


def create(b):
    title,angle=b.title.strip(),b.original_angle.strip()
    if not b.owner_confirmed or len(title)<6 or len(angle)<10:
        r.fail('Explicit confirmation and non-empty title and angle required')
    with db.transaction() as c:
        ch=db.one(c,'SELECT * FROM channels WHERE channel_id=?',(b.channel_id,))
        if not ch: r.fail('Channel not found',404)
        if ch['status']=='PAUSED' or ch['approval_mode']!='MANUAL' or ch['locale'] not in ('hi-IN','en-US','en-IN') or b.format not in json.loads(ch['content_formats_json']):
            r.fail('Channel does not permit this manual project')
        now=local_jobs.now();key=r.sha(title.casefold());pid=r.uid();plan=r.uid()
        old=db.one(c,'SELECT topic_id FROM topics WHERE domain_id=? AND canonical_key=?',(ch['domain_id'],key))
        topic=old['topic_id'] if old else r.uid()
        if not old:c.execute('INSERT INTO topics(topic_id,domain_id,canonical_key,first_observed_at) VALUES(?,?,?,?)',(topic,ch['domain_id'],key,now))
        if db.one(c,"SELECT project_id FROM content_projects WHERE channel_id=? AND topic_id=? AND angle_sha256=? AND format=? AND status<>'CANCELLED'",(b.channel_id,topic,r.sha(angle),b.format)):
            r.fail('Identical active project already exists')
        c.execute('INSERT INTO content_projects(project_id,channel_id,topic_id,domain_id,editorial_angle,angle_sha256,format,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(pid,b.channel_id,topic,ch['domain_id'],angle,r.sha(angle),b.format,now,now))
        c.execute('INSERT INTO research_plans VALUES(?,?,?,?,?,?,?,?,?)',(plan,b.channel_id,topic,ch['domain_id'],'QUICK_VERIFIED_BRIEF',r.canon({'project_id':pid,'mode':'MANUAL_EVIDENCE_FIRST','title':title,'question':angle,'completeness':'NOT_EVALUATED','origin':'R006'}),'DRAFT',now,now))
        return {'project_id':pid,'research_plan_id':plan,'title':title,'publication_authorized':False}


def register(app):
    @app.get('/api/recovery/channels')
    def get(response: Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:return {'channels':channels(c)}
    @app.post('/api/recovery/projects',status_code=201)
    def post(body: Create,response: Response):
        response.headers['Cache-Control']='no-store';return create(body)
