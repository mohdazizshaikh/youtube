"""Real local audit queue, SQLite state and FFmpeg preview decode."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi import HTTPException
from app import db, recovery_jobs as jobs
import app.main as main
from test_recovery_localized_candidates import actual_preview
from test_localized_preview import client

@pytest.fixture
def audit(actual_preview):
    client,pid,preview,*_ = actual_preview
    url=f'/api/projects/{pid}/recovery/audit-jobs'
    data=client.get(url).json();p=data['previews'][0]
    assert p['preview_id']==preview
    body={'preview_id':preview,'expected_input_pin':p['input_pin'],'confirmation':'QUEUE_LOCAL_AUDIT'}
    return client,pid,preview,url,body

def queue(audit):
    client,_,_,url,body=audit;r=client.post(url,json=body);assert r.status_code==200,r.text;return r.json()

def test_real_decode_and_persistent_history(audit):
    c,pid,preview,url,body=audit;j=queue(audit);assert j==queue(audit) and 'token' not in j
    r=c.post(url+'/run-next');assert r.status_code==200,r.text;j=r.json();assert j['state']=='SUCCEEDED',j
    evidence=json.loads(j['result_json']);assert evidence['full_decode_passed'] and not evidence['publication_authorized']
    assert c.post(url+'/run-next').json()['state']=='EMPTY'
    assert jobs.initialize()
    history=c.get(url).json();assert [e['state'] for e in history['events']]==['SUCCEEDED','RUNNING','QUEUED']
    assert history['jobs'][0]==j and not history['publication_authorized']
    with db.transaction() as conn:
        with pytest.raises(sqlite3.IntegrityError):conn.execute('DELETE FROM recovery_audit_events')
        assert not conn.execute('PRAGMA foreign_key_check').fetchall()

def test_concurrent_enqueue_and_claim(audit):
    c,pid,preview,url,body=audit
    with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(lambda _:queue(audit),range(4)))
    assert len({r['id'] for r in rows})==1
    job=jobs.claim(pid);assert job['attempts']==1
    with pytest.raises(HTTPException) as err:jobs.claim(pid)
    assert err.value.status_code==409
    assert c.post(url+'/'+job['id']+'/cancel').status_code==409

def test_expiry_explicit_retry_attempt_cap(audit):
    c,pid,preview,url,body=audit;j=queue(audit);jid=j['id']
    for i in range(3):
        claim=jobs.claim(pid);assert claim['attempts']==i+1
        with db.transaction() as conn:conn.execute('UPDATE recovery_audit_jobs SET lease=0 WHERE id=?',(jid,))
        if i<2:assert c.post(url+'/'+jid+'/retry').json()['state']=='QUEUED'
        else:
            assert c.post(url+'/run-next').json()['state']=='EMPTY'
            assert c.post(url+'/'+jid+'/retry').status_code==409
    assert c.get(url).json()['jobs'][0]['error']=='LEASE_EXPIRED'

def test_cancel_and_project_scope(audit):
    c,pid,preview,url,body=audit;j=queue(audit)
    assert c.post(url+'/'+j['id']+'/cancel').json()['state']=='CANCELLED'
    assert c.post(url+'/'+j['id']+'/retry').status_code==409
    assert c.post(url.replace(pid,'unknown')+'/'+j['id']+'/cancel').status_code==404
    assert c.post(url+'/run-next').json()['state']=='EMPTY'

def test_stale_and_tampered_media(audit):
    c,pid,preview,url,body=audit;j=queue(audit)
    assert c.post(url,json={**body,'expected_input_pin':'0'*64}).status_code==409
    with db.read() as conn:r=db.one(conn,'SELECT * FROM m25_localized_previews WHERE preview_id=?',(preview,))
    p=main.OUT/r['preview_file_relpath'];raw=p.read_bytes();p.write_bytes(raw+b'tamper')
    assert c.post(url+'/run-next').json()['state']=='FAILED';p.write_bytes(raw)
    assert c.post(url+'/'+j['id']+'/retry').status_code==200
    assert c.post(f'/api/projects/{pid}/script',json={'text':'Changed source invalidates the old localized evidence for all production purposes.'}).status_code==200
    assert c.post(url+'/run-next').json()['state']=='FAILED'
    assert c.post(url+'/'+j['id']+'/retry').status_code==409

def test_schema_drift_refused(audit):
    c,pid,preview,url,body=audit
    with db.transaction() as conn:conn.execute('DROP TRIGGER recovery_audit_event_no_delete')
    with pytest.raises(RuntimeError):jobs.initialize()
    assert c.get(url).status_code==409

def test_unknown_migration_refused(audit):
    c,pid,preview,url,body=audit
    with db.transaction() as conn:conn.execute("INSERT INTO schema_migrations VALUES('015','t',?)",('a'*64,))
    assert not jobs.initialize();assert c.get(url).status_code==409

def test_late_worker_cannot_overwrite_new_attempt(audit,monkeypatch):
    c,pid,preview,url,body=audit;j=queue(audit);jid=j['id']
    def expired(job):
        with db.transaction() as conn:conn.execute('UPDATE recovery_audit_jobs SET lease=0 WHERE id=?',(jid,))
        assert jobs.transition(pid,jid,'retry')['state']=='QUEUED'
        assert jobs.claim(pid)['attempts']==2
        return {'full_decode_passed':True,'publication_authorized':False}
    monkeypatch.setattr(jobs,'execute',expired)
    assert c.post(url+'/run-next').status_code==409
    current=c.get(url).json()['jobs'][0]
    assert current['state']=='RUNNING' and current['attempts']==2 and current['result_json'] is None

def test_queued_job_survives_fresh_application_lifespan(audit):
    from fastapi.testclient import TestClient
    c,pid,preview,url,body=audit;j=queue(audit)
    with TestClient(main.app) as restarted:
        assert restarted.get(url).json()['jobs'][0]==j
        assert restarted.post(url+'/run-next').json()['state']=='SUCCEEDED'

def test_corrupt_quality_evidence_fails_closed(audit):
    c,pid,preview,url,body=audit
    with db.transaction() as conn:conn.execute("UPDATE m25_localized_previews SET quality_json='[]' WHERE preview_id=?",(preview,))
    assert c.get(url).json()['previews']==[]
    assert c.post(url,json=body).status_code==409
