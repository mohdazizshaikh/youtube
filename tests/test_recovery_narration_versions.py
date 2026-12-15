import sqlite3
from pathlib import Path
import pytest
from app import recovery_narration_versions as v
from app import recovery_narration_correction as c
from test_recovery_narration_correction import fixture, wav


@pytest.fixture
def state():
    db=sqlite3.connect(':memory:')
    db.executescript('''CREATE TABLE content_projects(project_id TEXT PRIMARY KEY); CREATE TABLE scenes(scene_id TEXT PRIMARY KEY);
    CREATE TABLE recovery_fresh_narration(project_id TEXT PRIMARY KEY,receipt_json TEXT,receipt_sha256 TEXT,wav BLOB,captions BLOB,created_at TEXT);
    CREATE TABLE recovery_visual_assets(project_id TEXT,scene_id TEXT,receipt_json TEXT,receipt_sha256 TEXT,media BLOB);
    CREATE TABLE recovery_visual_drafts(project_id TEXT,receipt_json TEXT,receipt_sha256 TEXT,mp4 BLOB,created_at TEXT);
    CREATE TABLE recovery_render_versions(project_id TEXT,receipt_sha256 TEXT,receipt_json TEXT,mp4 BLOB,created_at TEXT);
    CREATE TABLE recovery_production_jobs(job_id TEXT,project_id TEXT,status TEXT,error TEXT,result_sha256 TEXT,updated_at TEXT);
    CREATE TABLE recovery_production_events(job_id TEXT,status TEXT,detail TEXT,created_at TEXT);
    CREATE TABLE recovery_pipeline_steps(project_id TEXT,status TEXT);
    INSERT INTO content_projects VALUES('p'),('other'); INSERT INTO scenes VALUES('0');
    INSERT INTO recovery_production_jobs VALUES('j','p','QUEUED',NULL,NULL,'old'),('j2','other','QUEUED',NULL,NULL,'old');
    INSERT INTO recovery_pipeline_steps VALUES('p','PENDING'),('other','PENDING');''')
    db.executescript((Path(__file__).resolve().parents[1]/'sql/recovery/R021_narration_versions.sql').read_text())
    raw,doc,scenes=fixture(); text=c.canonical(doc).decode(); pin=c.digest(text.encode())
    old=dict(receipt_sha256=pin,receipt_json=text,wav=raw,captions=b'original',created_at='old')
    asset=dict(scene_id='0',receipt_json='{}',receipt_sha256='a'*64,media=b'asset')
    draft=dict(receipt_sha256='b'*64,receipt_json='{}',mp4=b'video',created_at='old')
    db.execute('INSERT INTO recovery_fresh_narration VALUES(?,?,?,?,?,?)',('p',text,pin,raw,b'original','old'))
    db.execute('INSERT INTO recovery_visual_assets VALUES(?,?,?,?,?)',('p',*asset.values()))
    db.execute('INSERT INTO recovery_visual_drafts VALUES(?,?,?,?,?)',('p',draft['receipt_json'],draft['receipt_sha256'],draft['mp4'],'old'))
    archive=c.build(raw,doc,pin,scenes,1,'A P I',wav([9,8,7]),'Owner','Correction')
    key=v.stage(db,'p',pin,archive,'now');db.commit()
    yield db,old,doc,asset,draft,key,archive
    db.close()


def apply(state):
    db,old,doc,asset,draft,key,_=state
    with db:
        db.execute('BEGIN IMMEDIATE')
        return v.adopt(db,'p',old,doc,[(asset,{})],draft,key,'Owner','Listened','now')


def test_adoption(state):
    db,old,doc,asset,draft,key,archive=state
    result=apply(state)
    assert result['cancelled_jobs']==1 and result['cancelled_checkpoints']==1 and result['invalidated_visuals']==1 and result['archived_render']
    assert db.execute('SELECT wav,captions FROM recovery_narration_versions').fetchone()==(old['wav'],old['captions'])
    assert db.execute('SELECT media FROM recovery_narration_invalidated_assets').fetchone()==(b'asset',)
    assert db.execute('SELECT mp4 FROM recovery_render_versions').fetchone()==(b'video',)
    assert db.execute('SELECT count(*) FROM recovery_visual_drafts').fetchone()==(0,)
    assert db.execute('SELECT count(*) FROM recovery_visual_assets').fetchone()==(0,)
    assert db.execute('SELECT status FROM recovery_production_jobs ORDER BY job_id').fetchall()==[('CANCELLED',),('QUEUED',)]
    assert db.execute('SELECT status FROM recovery_pipeline_steps ORDER BY project_id').fetchall()==[('PENDING',),('CANCELLED',)]
    assert db.execute('SELECT wav FROM recovery_fresh_narration').fetchone()==(wav([1,2,9,8,7,5,6]),)
    assert not result['publication_authorized']


@pytest.mark.parametrize('fault',['running','stale','rollback'])
def test_atomic_rejection(state,fault):
    db,old,doc,asset,draft,key,archive=state
    if fault=='running': db.execute("UPDATE recovery_production_jobs SET status='RUNNING' WHERE job_id='j'")
    elif fault=='stale': db.execute("UPDATE recovery_fresh_narration SET receipt_sha256='changed'")
    else: db.execute("CREATE TRIGGER fail_switch BEFORE UPDATE ON recovery_fresh_narration BEGIN SELECT RAISE(ABORT,'failure'); END")
    db.commit()
    before=list(db.iterdump())
    with pytest.raises((ValueError,sqlite3.IntegrityError)): apply(state)
    assert list(db.iterdump())==before


def test_immutable_and_idempotent(state):
    db,old,doc,asset,draft,key,archive=state
    with db: assert v.stage(db,'p',old['receipt_sha256'],archive,'later')==key
    with pytest.raises(sqlite3.IntegrityError):
        with db: db.execute('DELETE FROM recovery_narration_candidates')
    apply(state)
    with pytest.raises(sqlite3.IntegrityError):
        with db: db.execute('DELETE FROM recovery_narration_versions')
    with pytest.raises(sqlite3.IntegrityError):
        with db: db.execute('UPDATE recovery_narration_invalidated_assets SET media=?',(b'changed',))


@pytest.mark.parametrize('mode',['project','pin','bytes'])
def test_archive_binding(state,mode):
    _,old,doc,asset,draft,key,archive=state
    with pytest.raises(ValueError): v.unpack(archive if mode!='bytes' else b'junk','other' if mode=='project' else 'p','x'*64 if mode=='pin' else old['receipt_sha256'])
