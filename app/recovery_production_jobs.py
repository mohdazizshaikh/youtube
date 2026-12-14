"""R008: persistent, explicitly dispatched local production with crash reconciliation."""
from contextlib import contextmanager, closing
import json
import sqlite3
from typing import Literal
from fastapi import HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError
from . import db, local_jobs, recovery_research as r, recovery_narration as n, recovery_visuals as v


class Enqueue(n.Generate):
    kind: Literal['NARRATION', 'RENDER']
    audio_mix: v.mastering.Mix | None = None
    render_profile: v.Profile = 'PREVIEW'
    expected_draft_sha256: str | None = Field(default=None,pattern=r'^[0-9a-f]{64}$')


def command_text(b):
    # Legacy R012 approvals must retain their byte-identical command hash.
    omit={'render_profile'} if b.render_profile=='PREVIEW' else set()
    if b.expected_draft_sha256 is None:omit.add('expected_draft_sha256')
    if b.audio_mix is None:omit.add('audio_mix')
    return r.canon(b.model_dump(exclude=omit))


class Confirm(BaseModel):
    model_config = ConfigDict(extra='forbid')
    owner_confirmed: StrictBool


@contextmanager
def worker_lock():
    # Separate SQLite file: its OS lock survives request disconnects, and is
    # released on process death. No wall-clock lease can expire mid-render.
    path = db.path().with_name('production-worker.sqlite')
    if path.is_symlink(): r.fail('Invalid worker lock path')
    with closing(sqlite3.connect(path, timeout=0)) as lock:
        try:
            lock.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError:
            r.fail('Production worker busy')
        try: yield
        finally: lock.rollback()


def get(c,pid,jid):
    row=db.one(c,'SELECT * FROM recovery_production_jobs WHERE project_id=? AND job_id=?',(pid,jid))
    if not row:r.fail('Production job not found',404)
    return row


def command(row):
    if r.sha(row['command_json'])!=row['command_sha256']:r.fail('Job command integrity changed')
    try:b=Enqueue.model_validate_json(row['command_json'])
    except ValidationError:r.fail('Invalid stored job command')
    if b.kind!=row['kind']:r.fail('Job kind changed')
    return b


def event(c,jid,status,detail):
    c.execute('INSERT INTO recovery_production_events(job_id,status,detail,created_at) VALUES(?,?,?,?)',(jid,status,detail,local_jobs.now()))


def change(c,row,status,detail,result=None,increment=0):
    c.execute('UPDATE recovery_production_jobs SET status=?,error=?,result_sha256=?,attempts=attempts+?,updated_at=? WHERE job_id=?',(status,detail if status in ('FAILED','INTERRUPTED') else None,result,increment,local_jobs.now(),row['job_id']))
    event(c,row['job_id'],status,detail)
    return get(c,row['project_id'],row['job_id'])


def public(c,row):
    return {**{k:x for k,x in row.items() if k!='command_json'},'events':db.many(c,'SELECT status,detail,created_at FROM recovery_production_events WHERE job_id=? ORDER BY event_id',(row['job_id'],)),'publication_authorized':False}


def preflight(pid,b):
    v.approved(b)
    if b.kind=='NARRATION':
        if b.render_profile!='PREVIEW' or b.expected_draft_sha256 is not None or b.audio_mix is not None:r.fail('Render profile applies only to video jobs')
        if not b.voice_rights_confirmed:r.fail('Voice rights confirmation required')
        state=n.inspect(pid)
        if state['blockers'] or state.get('snapshot_sha256')!=b.expected_snapshot_sha256:r.fail('Narration unavailable or changed')
    else:
        with db.read() as c:
            c.execute('BEGIN');state=v.state(c,pid)[0]
            v.render_ready(state,b);v.capacity(c,pid,state)


def enqueue_in_transaction(c,pid,b):
    text=command_text(b);jid=r.uid();now=local_jobs.now()
    if db.one(c,"SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND kind=? AND status IN ('QUEUED','RUNNING')",(pid,b.kind)):r.fail('Active production job already exists')
    c.execute('INSERT INTO recovery_production_jobs(job_id,project_id,kind,command_json,command_sha256,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)',(jid,pid,b.kind,text,r.sha(text),'QUEUED',now,now))
    event(c,jid,'QUEUED','Owner confirmed exact input')
    return public(c,get(c,pid,jid))


def enqueue(pid,b):
    preflight(pid,b)
    with db.transaction() as c:
        if db.one(c,"SELECT step_id FROM recovery_pipeline_steps WHERE project_id=? AND kind=? AND status='PENDING'",(pid,b.kind)):r.fail('Pending pipeline approval exists; cancel it or let the worker schedule it')
        return enqueue_in_transaction(c,pid,b)


def receipt(pid,row):
    # Existing producers validate source + stored binary before returning a receipt.
    state=n.inspect(pid) if row['kind']=='NARRATION' else v.inspect(pid)
    doc=state.get('result') if row['kind']=='NARRATION' else state.get('draft')
    if doc is None:return None
    if doc.get('production_job_id')!=row['job_id'] or doc.get('production_command_sha256')!=row['command_sha256']:
        r.fail('Output belongs to another operation')
    return r.sha(r.canon(doc))


def run(pid,jid):
    with worker_lock():
        with db.transaction() as c:
            row=get(c,pid,jid);b=command(row)
            if row['status'] not in ('QUEUED','RUNNING'):r.fail('Job not dispatchable')
        if row['status']=='RUNNING':
            # Acquiring the OS lock proves the old queue worker is no longer active.
            try: result=receipt(pid,row)
            except (HTTPException,ValueError):result=None
            with db.transaction() as c:
                return public(c,change(c,row,'SUCCEEDED' if result else 'INTERRUPTED','Recovered committed output' if result else 'Interrupted; review before retry',result))
        with db.transaction() as c:
            row=get(c,pid,jid)
            if row['status']!='QUEUED' or row['attempts']>=3:r.fail('Job not dispatchable')
            row=change(c,row,'RUNNING','Worker admitted',increment=1)
        try:
            preflight(pid,b)
            binding={'production_job_id':jid,'production_command_sha256':row['command_sha256']}
            if b.kind=='NARRATION':n.generate(pid,b,job_binding=binding)
            else:v.render(pid,b,job_binding=binding)
            result=receipt(pid,row)
            if result is None:r.fail('Output missing after execution')
            status,detail='SUCCEEDED','Verified committed output'
        except (HTTPException,ValueError,OSError,sqlite3.Error):
            # A producer can commit before an error is delivered. Reconcile first.
            try:result=receipt(pid,row)
            except (HTTPException,ValueError,OSError,sqlite3.Error):result=None
            status,detail=('SUCCEEDED','Recovered committed output') if result else ('FAILED','Production failed; inspect current inputs before retry')
        with db.transaction() as c:return public(c,change(c,row,status,detail,result))


def control(pid,jid,action):
    if action=='retry':
        with db.read() as c:row=get(c,pid,jid);b=command(row)
        if row['status'] not in ('FAILED','INTERRUPTED') or row['attempts']>=3:r.fail('Retry unavailable')
        preflight(pid,b)
    with db.transaction() as c:
        row=get(c,pid,jid);command(row)
        if action=='cancel' and row['status']=='QUEUED':status='CANCELLED'
        elif action=='retry' and row['status'] in ('FAILED','INTERRUPTED') and row['attempts']<3:
            if db.one(c,"SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND kind=? AND status IN ('QUEUED','RUNNING')",(pid,row['kind'])):r.fail('Another active production job exists')
            status='QUEUED'
        else:r.fail('Job state changed or action unavailable')
        return public(c,change(c,row,status,'Owner '+action))


def register(app):
    root='/api/recovery/projects/{project_id}/production-jobs'
    @app.get(root)
    def listing(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            return {'jobs':[public(c,row) for row in db.many(c,'SELECT * FROM recovery_production_jobs WHERE project_id=? ORDER BY created_at DESC,job_id LIMIT 100',(project_id,))],'publication_authorized':False}
    @app.post(root,status_code=201)
    def create(project_id:str,body:Enqueue):return enqueue(project_id,body)
    @app.post(root+'/{job_id}/{action}')
    def act(project_id:str,job_id:str,action:Literal['run','retry','cancel'],body:Confirm):
        if not body.owner_confirmed:r.fail('Explicit owner confirmation required')
        return run(project_id,job_id) if action=='run' else control(project_id,job_id,action)
