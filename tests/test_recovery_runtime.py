"""R003 bridge regression against the exact owner-supplied Increment 093 tree."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import pytest
from fastapi.testclient import TestClient
from app import main
from tools.build_recovery_runtime import build, INCREMENT_PIN


@pytest.fixture(scope='module')
def increment():
    value = os.getenv('VIRALOS_RECOVERY_INCREMENT093')
    if not value:
        pytest.skip('Exact Increment 093 tree required for bridge integration')
    return Path(value)


@pytest.fixture
def populated(tmp_path, monkeypatch):
    source=tmp_path/'baseline.sqlite'
    monkeypatch.setenv('VIRALOS_DB',str(source)); monkeypatch.setattr(main,'OUT',tmp_path/'outputs')
    with TestClient(main.app) as c:
        ch=c.post('/api/channels',json={'name':'Original fixture','sport_id':'nfl','locale':'en-US','market':'US','timezone':'UTC'});assert ch.status_code==200,ch.text
        p=c.post('/api/projects',json={'channel_id':ch.json()['channel_id'],'title':'Original study fixture','original_angle':'Use original diagrams to illustrate reviewed evidence.'});assert p.status_code==200,p.text
        pid=p.json()['project_id'];r=c.post(f'/api/projects/{pid}/script',json={'text':'An original fixture narration without factual claims or external media.'});assert r.status_code==200,r.text
    return source,pid


def child(root,code,*args):
    env={**os.environ,'VIRALOS_DB':str(root/'runtime.sqlite')};env.pop('PYTHONPATH',None)
    return subprocess.run([sys.executable,'-c',code,*args],cwd=root,env=env,text=True,capture_output=True,timeout=60)


def test_populated_clone_and_offline_routes(tmp_path,populated,increment):
    source,pid=populated;old=hashlib.sha256(source.read_bytes()).hexdigest();root=tmp_path/'staged'
    receipt=build(source,increment,root)
    assert receipt['baseline_rows_preserved'] and receipt['baseline_rows']>50 and len(receipt['migrations'])==58
    assert receipt['increment_manifest_sha256']==INCREMENT_PIN and not receipt['original_030_recovered']
    assert hashlib.sha256(source.read_bytes()).hexdigest()==old
    assert not (root/'app/main.py').exists()
    code='''import sys
from app.recovery_runtime import create_app
from fastapi.testclient import TestClient
from app import db
with TestClient(create_app(),base_url='http://localhost') as c:
 p=sys.argv[1];q='/api/projects/'+p+'/localized-production-queue'
 assert c.get('/').status_code==200 and c.get('/recovery-runtime.js').status_code==200
 assert c.get('/api/recovery/runtime').json()['migration_count']==58
 assert c.get('/api/recovery/projects').json()['projects'][0]['project_id']==p
 assert c.get(q).json()['matched_count']==0
 assert c.get(q+'/nonexistent').status_code==404
 assert c.post(q+'/x/narrative/model-preview',json={}).status_code==404
 assert c.post(q+'/x/narrative/audited-model-preview',json={}).status_code==404
 assert c.post('/api/projects/'+p+'/m3/private-upload',json={}).status_code==404
 assert c.get(q,headers={'Host':'evil.example'}).status_code==403
 feed={'feed_url':'https://example.org/rss','feed_xml':'<rss><channel><item><title>Study</title><link>https://example.org/item</link><description>Original research evidence for the test.</description></item></channel></rss>'}
 r=c.post('/api/recovery/feed-preview',json=feed);assert r.status_code==200,r.text
 assert len(r.json()['entries'])==1 and not r.json()['outbound_network_request_performed']
 assert c.post('/api/recovery/feed-preview',json={**feed,'feed_xml':'<!DOCTYPE rss><rss/>'}).status_code==422
 with db.read() as conn: assert conn.execute('SELECT COUNT(*) FROM schema_migrations').fetchone()[0]==14
'''
    r=child(root,code,pid);assert r.returncode==0,r.stdout+r.stderr
    assert hashlib.sha256(source.read_bytes()).hexdigest()==old


def test_unknown_ledger_cleanup(tmp_path,populated,increment):
    source,_=populated;root=tmp_path/'staged'
    with sqlite3.connect(source) as c:c.execute("INSERT INTO schema_migrations VALUES('015','fixture',?)",('f'*64,))
    old=hashlib.sha256(source.read_bytes()).hexdigest()
    with pytest.raises(ValueError,match='exact original 001'):build(source,increment,root)
    assert not root.exists() and hashlib.sha256(source.read_bytes()).hexdigest()==old


def test_existing_output_is_never_overwritten(tmp_path,populated,increment):
    source,_=populated;root=tmp_path/'staged';root.mkdir();(root/'sentinel').write_text('preserve')
    with pytest.raises(ValueError,match='New output'):build(source,increment,root)
    assert (root/'sentinel').read_text()=='preserve'


def test_runtime_refuses_schema_drift_and_wrong_database(tmp_path,populated,increment):
    source,_=populated;root=tmp_path/'staged';build(source,increment,root)
    r=child(root,"import os,sys;from app.recovery_runtime import create_app;from fastapi.testclient import TestClient;os.environ['VIRALOS_DB']=sys.argv[1]\nwith TestClient(create_app()): pass",str(source));assert r.returncode!=0 and 'isolated runtime database' in r.stderr
    with sqlite3.connect(root/'runtime.sqlite') as c:c.execute('CREATE TABLE unexpected_drift(id INTEGER)')
    r=child(root,'from app.recovery_runtime import create_app;create_app()');assert r.returncode!=0 and 'Runtime schema changed' in r.stderr


def test_multiset_fingerprint_detects_value_and_duplicate_changes():
    from tools.build_recovery_runtime import rows
    with sqlite3.connect(':memory:') as c:
        c.execute('CREATE TABLE sample(a,b)')
        c.executemany('INSERT INTO sample VALUES(?,?)',[(1,b'x'),(None,'a'),(1,b'x')])
        first=rows(c,['sample']);c.execute('DELETE FROM sample');c.executemany('INSERT INTO sample VALUES(?,?)',[(None,'a'),(1,b'x'),(1,b'x')])
        assert rows(c,['sample'])==first
        c.execute('UPDATE sample SET b=? WHERE a=1',(b'y',));assert rows(c,['sample'])!=first
        c.execute('DELETE FROM sample WHERE rowid=(SELECT max(rowid) FROM sample)');assert rows(c,['sample'])['sample'][0]==2


from test_recovery_localized_candidates import actual_preview, save
from test_localized_preview import client


def test_preserves_real_preview_candidate_and_job(tmp_path,actual_preview,increment):
    from app import db
    c,pid,preview,*_=actual_preview;assert save(actual_preview).status_code==201
    url=f'/api/projects/{pid}/recovery/audit-jobs';p=c.get(url).json()['previews'][0]
    q=c.post(url,json={'preview_id':preview,'expected_input_pin':p['input_pin'],'confirmation':'QUEUE_LOCAL_AUDIT'});assert q.status_code==200,q.text
    assert c.post(url+'/run-next').json()['state']=='SUCCEEDED'
    source=db.path();root=tmp_path/'staged';old=hashlib.sha256(source.read_bytes()).hexdigest()
    receipt=build(source,increment,root);assert receipt['baseline_rows_preserved']
    with sqlite3.connect(root/'runtime.sqlite') as conn:
        assert conn.execute('SELECT count(*) FROM m25_localized_previews').fetchone()[0]==1
        assert conn.execute('SELECT count(*) FROM recovery_localized_candidates').fetchone()[0]==1
        assert conn.execute('SELECT state FROM recovery_audit_jobs').fetchone()[0]=='SUCCEEDED'
        assert conn.execute('SELECT count(*) FROM recovery_audit_events').fetchone()[0]==3
    assert hashlib.sha256(source.read_bytes()).hexdigest()==old
