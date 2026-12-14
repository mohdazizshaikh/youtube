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


@pytest.mark.parametrize('old_version',['R010','R012','R013'])
def test_clone_upgrade_preserves_populated_rows(tmp_path,populated,increment,old_version):
    from tools.upgrade_recovery_runtime import upgrade, tables
    from tools.build_recovery_runtime import rows, schema
    source,pid=populated;old=tmp_path/'old';new=tmp_path/'new'
    marker=build(source,increment,old,reference_r012=True)
    with sqlite3.connect(old/'runtime.sqlite') as c:
        c.execute('PRAGMA foreign_keys=ON')
        c.execute("INSERT INTO recovery_production_jobs(job_id,project_id,kind,command_json,command_sha256,status,created_at,updated_at) VALUES(?,?,'NARRATION','{}',?,'CANCELLED','t','t')",('j',pid,'a'*64))
        c.execute("INSERT INTO recovery_production_events(job_id,status,detail,created_at) VALUES('j','CANCELLED','fixture','t')")
        c.execute("INSERT INTO recovery_fresh_narration VALUES(?,'{}',?,?,'captions','t')",(pid,'b'*64,b'W'*100))
        if old_version=='R010':
            c.execute('DROP TABLE recovery_pipeline_steps');marker['recovery_migrations'].pop('R012')
        else:
            c.execute("INSERT INTO recovery_pipeline_steps VALUES('step',?,'NARRATION','{}',?,'t','LINKED','j')",(pid,'a'*64))
        if old_version=='R013':
            from tools.build_recovery_runtime import apply_r013, ROOT, digest
            c.commit();apply_r013(c,ROOT);marker['recovery_migrations']['R013']=digest((ROOT/'sql/recovery/R013_large_visuals.sql').read_bytes())
            c.execute("INSERT INTO recovery_visual_drafts VALUES(?,'{}',?,?,'t')",(pid,'c'*64,b'prior draft bytes'))
        marker['schema_sha256']=schema(c);names=tables(c);before=rows(c,names)
    (old/'runtime.json').write_text(json.dumps(marker))
    old_hash=hashlib.sha256((old/'runtime.sqlite').read_bytes()).hexdigest()
    with pytest.raises(ValueError,match='Stop the source'):upgrade(old,increment,new)
    report=upgrade(old,increment,new,source_stopped=True)
    assert report['upgrade']['from']==old_version and report['upgrade']['source_snapshot_preserved']
    assert {'R013','R016'} <= set(report['recovery_migrations']) and hashlib.sha256((old/'runtime.sqlite').read_bytes()).hexdigest()==old_hash
    with sqlite3.connect(new/'runtime.sqlite') as c:
        assert rows(c,names)==before and schema(c)==report['schema_sha256']
        assert c.execute("SELECT sql FROM sqlite_master WHERE name='recovery_visual_assets'").fetchone()[0].find('8388608')>0
    result=child(new,'from app.recovery_runtime import create_app;create_app()');assert result.returncode==0,result.stderr
    with pytest.raises(ValueError,match='New output'):upgrade(old,increment,new,source_stopped=True)


def test_clone_upgrade_rejects_forged_schema_marker(tmp_path,populated,increment):
    from tools.upgrade_recovery_runtime import upgrade
    from tools.build_recovery_runtime import schema
    source,_=populated;old=tmp_path/'old';new=tmp_path/'new';marker=build(source,increment,old,reference_r012=True)
    with sqlite3.connect(old/'runtime.sqlite') as c:
        c.execute('CREATE TABLE unrecognized(x)');marker['schema_sha256']=schema(c)
    (old/'runtime.json').write_text(json.dumps(marker))
    with pytest.raises(ValueError,match='trusted reference'):upgrade(old,increment,new,source_stopped=True)
    assert not new.exists()
