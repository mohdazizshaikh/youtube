"""R008 job-state and worker-lock contracts; actual media covered in staged E2E."""
from pathlib import Path
import sqlite3
import pytest
from fastapi import HTTPException
from app import db, recovery_production_jobs as j


@pytest.fixture
def queue(tmp_path,monkeypatch):
    monkeypatch.setenv('VIRALOS_DB',str(tmp_path/'runtime.sqlite'))
    with db.transaction() as c:
        c.execute('CREATE TABLE content_projects(project_id TEXT PRIMARY KEY)')
        c.execute("INSERT INTO content_projects VALUES('p'),('other')")
        c.executescript((Path(__file__).resolve().parents[1]/'sql/recovery/R008_production_jobs.sql').read_text())
    with db.transaction() as c:c.executescript((Path(__file__).resolve().parents[1]/'sql/recovery/R012_pipeline.sql').read_text())
    monkeypatch.setattr(j,'preflight',lambda pid,b:None)
    monkeypatch.setattr(j,'receipt',lambda pid,row:None)
    def fail(*args,**kwargs):raise HTTPException(409,'fixture failure')
    monkeypatch.setattr(j.n,'generate',fail)
    return j.Enqueue(kind='NARRATION',expected_snapshot_sha256='a'*64,reviewer='Owner',note='Reviewed local work',owner_confirmed=True,voice_rights_confirmed=True)


def test_retry_limit_and_immutable_events(queue):
    jid=j.enqueue('p',queue)['job_id']
    for i in range(3):
        row=j.run('p',jid);assert row['status']=='FAILED' and row['attempts']==i+1
        if i<2:assert j.control('p',jid,'retry')['status']=='QUEUED'
    with pytest.raises(HTTPException):j.control('p',jid,'retry')
    with pytest.raises(sqlite3.IntegrityError),db.transaction() as c:c.execute('DELETE FROM recovery_production_events')
    assert len(row['events'])==9 and not row['publication_authorized']


def test_busy_worker_and_cross_project(queue):
    jid=j.enqueue('p',queue)['job_id']
    with j.worker_lock():
        with pytest.raises(HTTPException,match='busy'):j.run('p',jid)
    with pytest.raises(HTTPException) as exc:j.run('other',jid)
    assert exc.value.status_code==404
    assert j.control('p',jid,'cancel')['status']=='CANCELLED'
    with pytest.raises(HTTPException):j.run('p',jid)


def test_tampered_command_and_active_conflict(queue):
    old=j.enqueue('p',queue)['job_id'];assert j.run('p',old)['status']=='FAILED'
    new=j.enqueue('p',queue)['job_id']
    with pytest.raises(HTTPException,match='Another active'):j.control('p',old,'retry')
    with db.transaction() as c:c.execute("UPDATE recovery_production_jobs SET command_json='{}' WHERE job_id=?",(new,))
    with pytest.raises(HTTPException,match='integrity'):j.run('p',new)


def test_os_lock_released_on_worker_death(queue):
    import subprocess,sys
    path=db.path().with_name('production-worker.sqlite')
    child=subprocess.Popen([sys.executable,'-u','-c',"import sqlite3,sys,time; c=sqlite3.connect(sys.argv[1]); c.execute('BEGIN IMMEDIATE'); print('locked',flush=True); time.sleep(60)",str(path)],stdout=subprocess.PIPE,text=True)
    try:
        assert child.stdout.readline().strip()=='locked'
        with pytest.raises(HTTPException,match='busy'):
            with j.worker_lock():pass
    finally:
        child.kill();child.wait(timeout=5);child.stdout.close()
    with j.worker_lock():pass


def test_worker_dispatch_scope_and_no_retry(queue):
    from app import recovery_worker as w
    a=j.enqueue('p',queue)['job_id'];b=j.enqueue('other',queue)['job_id']
    assert w.overview('p')['eligible_jobs'][0]['job_id']==a
    result=w.dispatch('p',3);assert result['processed']==1 and result['outcomes'][0]['outcome']=='FAILED'
    assert w.dispatch('p')['processed']==0
    with db.read() as c:assert j.get(c,'other',b)['status']=='QUEUED'
    assert w.dispatch(None)['processed']==1
    assert w.dispatch(None)['processed']==0


def test_worker_dependencies_and_reconciliation(queue):
    from app import recovery_worker as w
    a=j.enqueue('p',queue)['job_id'];b=j.enqueue('p',queue.model_copy(update={'kind':'RENDER'}))['job_id']
    other=j.enqueue('other',queue)['job_id']
    with db.transaction() as c:c.execute("UPDATE recovery_production_jobs SET status='RUNNING',attempts=1 WHERE job_id=?",(a,))
    rows=w.candidates();assert rows[0]['job_id']==a and {x['job_id'] for x in rows}=={a,other}
    assert w.dispatch('p')['outcomes'][0]['outcome']=='INTERRUPTED'
    assert w.candidates('p')[0]['job_id']==b
    with j.worker_lock():assert w.dispatch('p')['busy']
    with db.read() as c:assert j.get(c,'p',b)['attempts']==0


def test_worker_skips_corrupt_and_cancelled(queue):
    from app import recovery_worker as w
    a=j.enqueue('p',queue)['job_id'];b=j.enqueue('other',queue)['job_id']
    with db.transaction() as c:c.execute("UPDATE recovery_production_jobs SET command_json='{}',created_at='0000' WHERE job_id=?",(a,))
    result=w.dispatch(None);assert result['processed']==1 and [x['outcome'] for x in result['outcomes']]==['REJECTED_WITHOUT_DISPATCH','FAILED']
    with db.read() as c:assert j.get(c,'p',a)['attempts']==0 and j.get(c,'other',b)['attempts']==1
    cancelled=j.enqueue('other',queue)['job_id'];j.control('other',cancelled,'cancel')
    assert cancelled not in {x['job_id'] for x in w.candidates()}
    with pytest.raises(ValueError):w.dispatch(None,4)
    with pytest.raises(SystemExit):w.main(['--all-projects'])


def test_worker_watch_repeats_until_stopped(queue,monkeypatch,capsys):
    from app import recovery_worker as w, recovery_runtime as runtime
    monkeypatch.setattr(runtime,'validate',lambda:None)
    monkeypatch.setattr(runtime,'DB',db.path())
    jid=j.enqueue('p',queue)['job_id'];pauses=[]
    def sleep(seconds):
        pauses.append(seconds)
        if len(pauses)==2:raise KeyboardInterrupt
    monkeypatch.setattr(w.time,'sleep',sleep)
    w.main(['--project','p','--execute','--watch','--poll-seconds','2'])
    import json
    reports=[json.loads(x) for x in capsys.readouterr().out.splitlines()]
    assert pauses==[2,2] and [x['processed'] for x in reports]==[1,0]
    assert reports[0]['outcomes'][0]['job_id']==jid
    assert all(not x['publication_authorized'] for x in reports)


def test_pipeline_atomic_checkpoint_and_scope(queue,monkeypatch):
    from app import recovery_pipeline as p,recovery_worker as w
    a=p.approve('p',queue);b=p.approve('other',queue)
    with pytest.raises(HTTPException):p.approve('p',queue)
    with pytest.raises(HTTPException,match='Pending pipeline approval'):j.enqueue('p',queue)
    with pytest.raises(HTTPException) as exc:p.cancel('other',a['step_id'])
    assert exc.value.status_code==404
    real=j.enqueue_in_transaction
    def fail(c,pid,body):
        real(c,pid,body);raise HTTPException(409,'fixture rollback')
    monkeypatch.setattr(j,'enqueue_in_transaction',fail)
    assert p.advance('p')['created']==0
    with db.read() as c:assert c.execute('SELECT count(*) FROM recovery_production_jobs').fetchone()[0]==0
    monkeypatch.setattr(j,'enqueue_in_transaction',real)
    result=w.dispatch('p');assert result['pipeline']['created']==1 and result['processed']==1
    assert p.advance('p')['created']==0
    with db.read() as c:
        row=p.public(c,p.get(c,'p',a['step_id']));assert row['status']=='LINKED' and row['job_status']=='FAILED'
        assert p.get(c,'other',b['step_id'])['status']=='PENDING'
    with pytest.raises(sqlite3.IntegrityError),db.transaction() as c:c.execute('DELETE FROM recovery_pipeline_steps')
    with pytest.raises(sqlite3.IntegrityError),db.transaction() as c:c.execute("UPDATE recovery_pipeline_steps SET command_json='{}' WHERE step_id=?",(b['step_id'],))
    assert p.cancel('other',b['step_id'])['status']=='CANCELLED'
    assert p.advance()['created']==0


def test_pipeline_stale_and_busy(queue,monkeypatch):
    from app import recovery_pipeline as p
    a=p.approve('p',queue)
    with j.worker_lock():assert p.advance('p')['busy']
    def stale(*args):raise HTTPException(409,'changed input')
    monkeypatch.setattr(j,'preflight',stale)
    result=p.advance('p');assert result['created']==0 and result['outcomes'][0]['outcome']=='BLOCKED_REVIEW_REQUIRED'
    with db.read() as c:assert p.get(c,'p',a['step_id'])['status']=='PENDING' and not c.execute('SELECT * FROM recovery_production_jobs').fetchall()
    assert p.cancel('p',a['step_id'])['status']=='CANCELLED'


def test_legacy_and_hd_checkpoint_command_binding(queue):
    from app import recovery_pipeline as p, recovery_research as r
    legacy=queue.model_dump(exclude={'render_profile','expected_draft_sha256','audio_mix'})
    assert j.command_text(queue)==r.canon(legacy)
    a=p.approve('p',queue)
    hd=j.Enqueue.model_validate({**legacy,'kind':'RENDER','render_profile':'FULL_HD_CINEMATIC'})
    b=p.approve('other',hd)
    assert p.advance(None)['created']==2
    with db.read() as c:
        for pid,step,profile in [('p',a,'PREVIEW'),('other',b,'FULL_HD_CINEMATIC')]:
            linked=p.get(c,pid,step['step_id']);job=j.get(c,pid,linked['job_id'])
            assert job['command_sha256']==step['command_sha256']
            assert j.command(job).render_profile==profile


def test_rerender_command_bound_to_current_receipt(queue):
    from app import recovery_research as r, recovery_visuals as v, recovery_pipeline as p
    body=j.Enqueue.model_validate({**queue.model_dump(),'kind':'RENDER','expected_draft_sha256':'b'*64,'render_profile':'FULL_HD'})
    view={'snapshot_sha256':'a'*64,'missing_scene_ids':[],'draft_receipt_sha256':'b'*64}
    v.render_ready(view,body)
    with pytest.raises(HTTPException,match='version changed'):v.render_ready({**view,'draft_receipt_sha256':'c'*64},body)
    step=p.approve('p',body);assert p.advance(None)['created']==1
    with db.read() as c:
        row=p.get(c,'p',step['step_id']);job=j.get(c,'p',row['job_id'])
        assert j.command(job).expected_draft_sha256=='b'*64 and job['command_sha256']==r.sha(j.command_text(body))
