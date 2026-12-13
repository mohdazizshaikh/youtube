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
