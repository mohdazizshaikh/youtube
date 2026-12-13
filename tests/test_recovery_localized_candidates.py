"""Real app/SQLite/FFmpeg integration for the reconstructed recovery namespace."""
import hashlib
import io
import json
import shutil
import sqlite3
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from app import db, local_jobs, localized_release as r
import app.main as main
from test_localized_preview import client, make_variant, approval, send


def test_clock_contract():
    v=datetime.fromisoformat(local_jobs.now())
    assert v.utcoffset()==timezone.utc.utcoffset(v)
    assert abs((datetime.now(timezone.utc)-v).total_seconds())<5


def test_migration_namespace_and_idempotence(client):
    assert r.initialize() and r.initialize()
    with db.read() as c:
        assert {row[0] for row in c.execute('SELECT version FROM schema_migrations')}==r.BASELINE
        assert c.execute('SELECT version FROM recovery_schema_migrations').fetchone()[0]=='R001'
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
        assert not db.one(c,"SELECT name FROM sqlite_master WHERE name='localized_release_candidates'")


def test_unknown_baseline_never_migrated(tmp_path,monkeypatch):
    monkeypatch.setenv('VIRALOS_DB',str(tmp_path/'older.sqlite'));db.initialize()
    with db.transaction() as c:c.execute("INSERT INTO schema_migrations VALUES('015','t',?)",('a'*64,))
    assert not r.initialize()
    with db.read() as c:assert not db.one(c,"SELECT name FROM sqlite_master WHERE name='recovery_schema_migrations'")


def test_migration_checksum_and_schema_drift(client):
    with db.transaction() as c:c.execute("UPDATE recovery_schema_migrations SET checksum_sha256=?",('0'*64,))
    with pytest.raises(RuntimeError):r.initialize()
    with db.transaction() as c:
        c.execute('UPDATE recovery_schema_migrations SET checksum_sha256=?',(r.digest(r.SCHEMA.read_bytes()),))
        c.execute('DROP TRIGGER recovery_localized_candidate_no_update')
    with pytest.raises(RuntimeError):r.initialize()


def test_historical_upload_contract_not_emulated():
    for fn in (r.validated,r.current_for_package,r.media):
        with pytest.raises(HTTPException) as err:fn(None)
        assert err.value.status_code==409


@pytest.fixture
def actual_preview(client):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):pytest.skip('Local media tools required')
    pid,vid,plan=make_variant(client)
    assert approval(client,pid,vid).status_code==200
    response=send(client,pid,vid,plan);assert response.status_code==200,response.text
    preview=response.json()['preview_id'];root=f'/api/projects/{pid}/recovery/localized-candidates'
    res=client.get(root);assert res.status_code==200 and res.json()['previews'][0]['preview_id']==preview
    detail=client.get(root+'/'+preview);assert detail.status_code==200,detail.text
    assert detail.json()['revision']==0
    body={'expected_artifact_pin':detail.json()['artifact_pin'],'expected_revision':0,'title':'Original test diagram','description':'Synthetic laboratory preview; no factual claims.','reviewer':'Fixture owner','made_for_kids':False,'synthetic_media_disclosure':True,'confirmation':'SAVE_LOCAL_REVIEW_CANDIDATE',**dict.fromkeys(r.CHECKS,True)}
    return client,pid,preview,root+'/'+preview,body,response.json()['sha256']


def save(x,**changes):
    client,pid,preview,url,body,_=x
    return client.post(url,json={**body,**changes})


def test_actual_preview_to_revisioned_local_zip(actual_preview):
    x=actual_preview;client,pid,preview,url,body,video_sha=x
    first=save(x);assert first.status_code==201,first.text;doc=first.json()
    assert not doc['upload_authorized'] and not doc['publication_authorized']
    export=client.get(f"{url}/{doc['candidate_id']}/export",params={'pin':doc['candidate_pin']});assert export.status_code==200,export.text
    with zipfile.ZipFile(io.BytesIO(export.content)) as z:
        assert set(z.namelist())=={'video.mp4','candidate.json','receipt.json'}
        receipt=json.loads(z.read('receipt.json'));assert not receipt['upload_authorized']
        for p,h in receipt['files_sha256'].items():assert hashlib.sha256(z.read(p)).hexdigest()==h
        assert hashlib.sha256(z.read('video.mp4')).hexdigest()==video_sha
        assert json.loads(z.read('candidate.json'))==doc
    assert save(x).status_code==409
    next_=save(x,expected_revision=1,title='Revised local title');assert next_.status_code==201,next_.text
    assert next_.json()['revision']==2
    assert client.get(f"{url}/{doc['candidate_id']}/export",params={'pin':doc['candidate_pin']}).status_code==409
    with db.read() as c:assert not c.execute('PRAGMA foreign_key_check').fetchall()


def test_review_attestations_and_wrong_pin(actual_preview):
    x=actual_preview
    for key in r.CHECKS:assert save(x,**{key:False}).status_code==409
    assert save(x,expected_artifact_pin='0'*64).status_code==409
    assert save(x,expected_revision=1).status_code==409
    assert save(x,publication_authorized=True).status_code==422
    assert save(x,watched_full_video=1).status_code==422
    with db.read() as c:assert c.execute('SELECT count(*) FROM recovery_localized_candidates').fetchone()[0]==0


def test_concurrent_revision_and_immutable_history(actual_preview):
    x=actual_preview
    with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(lambda i:save(x,title=f'Test candidate {i}'),range(2)))
    assert sorted(a.status_code for a in responses)==[201,409]
    with db.transaction() as c:
        with pytest.raises(sqlite3.IntegrityError):c.execute("UPDATE recovery_localized_candidates SET record_json='{}'")
        with pytest.raises(sqlite3.IntegrityError):c.execute('DELETE FROM recovery_localized_candidates')


def test_stale_source_and_cross_project_binding(actual_preview):
    x=actual_preview;client,pid,preview,url,body,_=x
    first=save(x);assert first.status_code==201,first.text;doc=first.json()
    assert client.get(url.replace(pid,'not-the-project')).status_code==404
    assert client.post(f'/api/projects/{pid}/script',json={'text':'New original source invalidates every old localized preview and candidate.'}).status_code==200
    assert client.get(url).status_code==409
    assert save(x,expected_revision=1).status_code==409
    assert client.get(f"{url}/{doc['candidate_id']}/export",params={'pin':doc['candidate_pin']}).status_code==409


def test_tampered_preview_and_candidate(actual_preview):
    x=actual_preview;client,pid,preview,url,body,_=x
    doc=save(x).json()
    with db.read() as c:row=db.one(c,'SELECT * FROM m25_localized_previews WHERE preview_id=?',(preview,))
    file=main.OUT/row['preview_file_relpath'];raw=file.read_bytes();file.write_bytes(raw+b'TAMPER')
    assert client.get(url).status_code==409
    assert client.get(f"{url}/{doc['candidate_id']}/export",params={'pin':doc['candidate_pin']}).status_code==409
    file.write_bytes(raw)
    with db.transaction() as c:
        c.execute('DROP TRIGGER recovery_localized_candidate_no_update')
        c.execute("UPDATE recovery_localized_candidates SET record_json='{}'")
        c.execute("CREATE TRIGGER recovery_localized_candidate_no_update BEFORE UPDATE ON recovery_localized_candidates BEGIN\n    SELECT RAISE(ABORT,'Recovery candidate immutable');\nEND")
    assert client.get(url).status_code==409
