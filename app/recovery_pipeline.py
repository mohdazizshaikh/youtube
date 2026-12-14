"""R012: durable exact-input approval checkpoints and atomic job materialization."""
from fastapi import HTTPException, Response
from . import db, local_jobs, recovery_production_jobs as jobs, recovery_research as r


def get(c,pid,sid):
    row=db.one(c,'SELECT * FROM recovery_pipeline_steps WHERE project_id=? AND step_id=?',(pid,sid))
    if not row:r.fail('Pipeline checkpoint not found',404)
    return row


def public(c,row):
    out={k:v for k,v in row.items() if k!='command_json'}
    if row['job_id']:
        job=jobs.get(c,row['project_id'],row['job_id'])
        if job['command_sha256']!=row['command_sha256'] or job['kind']!=row['kind']:r.fail('Pipeline job binding changed')
        out['job_status']=job['status']
    return out


def approve(pid,b):
    # No blanket approval: voice and full visual snapshot must already be reviewed.
    with jobs.worker_lock(),db.transaction() as c:
        jobs.preflight(pid,b)
        if db.one(c,"SELECT step_id FROM recovery_pipeline_steps WHERE project_id=? AND kind=? AND status='PENDING'",(pid,b.kind)):r.fail('Pending approval already exists')
        if db.one(c,"SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND kind=? AND status IN ('QUEUED','RUNNING')",(pid,b.kind)):r.fail('Active production job already exists')
        if c.execute('SELECT count(*) FROM recovery_pipeline_steps WHERE project_id=?',(pid,)).fetchone()[0]>=50:r.fail('Pipeline checkpoint capacity reached')
        sid=r.uid();text=jobs.command_text(b)
        c.execute('INSERT INTO recovery_pipeline_steps(step_id,project_id,kind,command_json,command_sha256,created_at) VALUES(?,?,?,?,?,?)',(sid,pid,b.kind,text,r.sha(text),local_jobs.now()))
        return public(c,get(c,pid,sid))


def cancel(pid,sid):
    with db.transaction() as c:
        row=get(c,pid,sid)
        if row['status']!='PENDING':r.fail('Only pending checkpoints can be cancelled; use job controls for linked work')
        c.execute("UPDATE recovery_pipeline_steps SET status='CANCELLED' WHERE step_id=?",(sid,))
        return public(c,get(c,pid,sid))


def advance(pid=None,limit=3):
    if type(limit) is not int or not 1<=limit<=3:raise ValueError('Invalid checkpoint batch size')
    outcomes=[];created=0;busy=False
    try:
        with jobs.worker_lock():
            with db.read() as c:
                pending=db.many(c,"SELECT step_id,project_id FROM recovery_pipeline_steps WHERE status='PENDING' AND (? IS NULL OR project_id=?) ORDER BY created_at,step_id LIMIT 100",(pid,pid))
            for item in pending:
                if created>=limit:break
                try:
                    with db.transaction() as c:
                        row=get(c,item['project_id'],item['step_id'])
                        if row['status']!='PENDING':continue
                        b=jobs.command(row);jobs.preflight(row['project_id'],b)
                        job=jobs.enqueue_in_transaction(c,row['project_id'],b)
                        if job['command_sha256']!=row['command_sha256']:r.fail('Checkpoint command binding changed')
                        c.execute("UPDATE recovery_pipeline_steps SET status='LINKED',job_id=? WHERE step_id=?",(job['job_id'],row['step_id']))
                    created+=1;outcomes.append({**item,'outcome':'LINKED','job_id':job['job_id']})
                except HTTPException:
                    # Stale, unavailable or conflicting approval stays visible; never refresh the pin or retry implicitly.
                    outcomes.append({**item,'outcome':'BLOCKED_REVIEW_REQUIRED'})
    except HTTPException as exc:
        if exc.detail!='Production worker busy':raise
        busy=True
    return {'created':created,'busy':busy,'outcomes':outcomes,'publication_authorized':False}


def overview(pid):
    with db.read() as c:
        if not db.one(c,'SELECT project_id FROM content_projects WHERE project_id=?',(pid,)):r.fail('Project not found',404)
        steps=[public(c,x) for x in db.many(c,'SELECT * FROM recovery_pipeline_steps WHERE project_id=? ORDER BY created_at,step_id',(pid,))]
    try:
        narration=jobs.n.inspect(pid)
        if not narration.get('result'):stage='NARRATION_REVIEW_REQUIRED' if not narration['blockers'] else 'NARRATION_BLOCKED'
        else:
            visual=jobs.v.inspect(pid)
            stage='DRAFT_READY' if visual['draft'] else 'ASSET_REVIEW_REQUIRED' if visual['missing_scene_ids'] else 'RENDER_REVIEW_REQUIRED'
    except HTTPException:stage='INPUT_REVIEW_REQUIRED'
    return {'project_id':pid,'stage':stage,'checkpoints':steps,'publication_authorized':False}


def register(app):
    root='/api/recovery/projects/{project_id}/pipeline'
    @app.get(root)
    def inspect(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store';return overview(project_id)
    @app.post(root,status_code=201)
    def create(project_id:str,body:jobs.Enqueue):return approve(project_id,body)
    @app.post(root+'/{step_id}/cancel')
    def revoke(project_id:str,step_id:str,body:jobs.Confirm):
        if not body.owner_confirmed:r.fail('Explicit cancellation confirmation required')
        return cancel(project_id,step_id)
