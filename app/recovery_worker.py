"""R011: explicitly enabled local worker for previously approved durable jobs."""
import argparse
import json
import os
import time
from fastapi import HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from . import db, recovery_production_jobs as jobs, recovery_research as r


class Dispatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    owner_confirmed: StrictBool
    max_jobs: int = Field(default=1, ge=1, le=3, strict=True)


def candidates(pid=None):
    # Reconcile abandoned RUNNING operations first. A render cannot overtake
    # an active narration for its own project; other projects remain eligible.
    with db.read() as c:
        return db.many(c, """SELECT j.job_id,j.project_id,j.kind,j.status FROM recovery_production_jobs j
            WHERE j.status IN ('QUEUED','RUNNING') AND (? IS NULL OR j.project_id=?)
            AND (j.status='RUNNING' OR j.kind='NARRATION' OR NOT EXISTS (
                SELECT 1 FROM recovery_production_jobs n WHERE n.project_id=j.project_id
                AND n.kind='NARRATION' AND n.status IN ('QUEUED','RUNNING')))
            ORDER BY CASE j.status WHEN 'RUNNING' THEN 0 ELSE 1 END,j.created_at,j.job_id LIMIT 100""", (pid,pid))


def dispatch(pid, max_jobs=1):
    if type(max_jobs) is not int or not 1 <= max_jobs <= 3:
        raise ValueError('max_jobs must be an integer from 1 to 3')
    from . import recovery_pipeline as pipeline
    checkpoints=pipeline.advance(pid,max_jobs)
    outcomes=[]; busy=checkpoints['busy']; processed=0
    for item in candidates(pid):
        if processed >= max_jobs:break
        try:
            result=jobs.run(item['project_id'],item['job_id'])
        except HTTPException as exc:
            if exc.detail=='Production worker busy':
                busy=True;break
            # A stale, cancelled or corrupt command cannot block unrelated jobs.
            outcomes.append({**item,'outcome':'REJECTED_WITHOUT_DISPATCH'})
            continue
        processed+=1
        outcomes.append({**item,'outcome':result['status'],'attempts':result['attempts']})
    return {'processed':processed,'busy':busy,'outcomes':outcomes,'pipeline':checkpoints,'publication_authorized':False}


def overview(pid):
    with db.read() as c:
        if not db.one(c,'SELECT project_id FROM content_projects WHERE project_id=?',(pid,)):
            r.fail('Project not found',404)
        counts=db.many(c,'SELECT status,count(*) AS count FROM recovery_production_jobs WHERE project_id=? GROUP BY status ORDER BY status',(pid,))
    return {'project_id':pid,'job_counts':counts,'eligible_jobs':candidates(pid),
            'automatic_retry':False,'requires_review_for_new_jobs':True,'approved_checkpoint_materialization':True,'publication_authorized':False}


def register(app):
    root='/api/recovery/projects/{project_id}/orchestration'
    @app.get(root)
    def status(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store';return overview(project_id)
    @app.post(root+'/dispatch')
    def execute(project_id:str,body:Dispatch):
        if not body.owner_confirmed:r.fail('Explicit local dispatch confirmation required')
        overview(project_id)
        return dispatch(project_id,body.max_jobs)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    scope=parser.add_mutually_exclusive_group(required=True)
    scope.add_argument('--project');scope.add_argument('--all-projects',action='store_true')
    parser.add_argument('--execute',action='store_true',help='Explicitly dispatch approved local jobs')
    parser.add_argument('--watch',action='store_true',help='Poll until stopped; never auto-retry failed jobs')
    parser.add_argument('--max-jobs',type=int,choices=range(1,4),default=1)
    parser.add_argument('--poll-seconds',type=int,choices=range(2,61),default=5)
    args=parser.parse_args(argv)
    if not args.execute:parser.error('--execute is required')
    from . import recovery_runtime as runtime
    runtime.validate()
    configured=os.environ.get('VIRALOS_DB')
    if configured and db.path()!=runtime.DB.resolve():raise RuntimeError('Worker must use the isolated runtime database')
    os.environ['VIRALOS_DB']=str(runtime.DB)
    if args.project:overview(args.project)
    try:
        while True:
            result=dispatch(args.project,args.max_jobs)
            print(json.dumps(result,ensure_ascii=True),flush=True)
            if not args.watch:return
            time.sleep(args.poll_seconds)
    except KeyboardInterrupt:
        # If interrupted during media production, R008 reconciles the RUNNING
        # receipt on the next dispatch. No automatic retries or new approvals.
        return


if __name__=='__main__':main()
