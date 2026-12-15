import json
import sqlite3
import pytest
from app import recovery_narration_restore as restore
from app import recovery_narration_correction as c
from app import recovery_narration_versions as v
from test_recovery_narration_versions import state, apply
from test_recovery_narration_correction import wav


def prepared(state):
    db,old,doc,asset,draft,key,_=state
    # Build a real hash-bound historical narration fixture before first adoption.
    original={**doc,'captions_sha256':c.digest(old['captions']),'owner_voice_rights_attested':True,'duration_ms':0,'timing':'MEASURED_SCENE_PCM_NOT_WORD_ALIGNED'}
    raw=c.canonical(original).decode(); target=c.digest(raw.encode())
    asset_doc=dict(project_id='p',scene_id='0',narration_sha256=target,media_sha256=c.digest(b'asset'),kind='IMAGE',owner_rights_attested=True,publication_authorized=False)
    asset_raw=c.canonical(asset_doc).decode(); asset_pin=c.digest(asset_raw.encode())
    db.execute('INSERT INTO recovery_narration_versions VALUES(?,?,?,?,?,?)',('p',target,raw,old['wav'],old['captions'],'old'))
    db.execute('INSERT INTO recovery_narration_invalidated_assets VALUES(?,?,?,?,?,?)',('p',target,'0',asset_raw,asset_pin,b'asset'))
    db.commit(); apply(state)
    row=db.execute('SELECT receipt_json,receipt_sha256,wav,captions,created_at FROM recovery_fresh_narration').fetchone()
    active=dict(zip(('receipt_json','receipt_sha256','wav','captions','created_at'),row))
    return db,active,json.loads(active['receipt_json']),target,asset_pin,old


def test_restore(state):
    db,active,doc,target,_,old=prepared(state)
    with db:
        db.execute('BEGIN IMMEDIATE'); result=restore.restore(db,'p',active,doc,[],None,target,'Owner','Reviewed history','later')
    row=db.execute('SELECT receipt_json,wav,captions FROM recovery_fresh_narration').fetchone()
    assert row[1:]==(old['wav'],old['captions'])
    new=json.loads(row[0]); assert new['restored_from_receipt_sha256']==target and new['supersedes_receipt_sha256']==active['receipt_sha256']
    assert db.execute('SELECT wav FROM recovery_narration_versions WHERE receipt_sha256=?',(active['receipt_sha256'],)).fetchone()==(active['wav'],)
    assert not result['publication_authorized']


@pytest.mark.parametrize('fault',['running','stale','snapshot','rollback','unknown'])
def test_restore_rejects(state,fault):
    db,active,doc,target,_,_=prepared(state)
    if fault=='running': db.execute("UPDATE recovery_production_jobs SET status='RUNNING' WHERE project_id='p'")
    elif fault=='stale': db.execute("UPDATE recovery_fresh_narration SET receipt_sha256='changed'")
    elif fault=='snapshot': doc['scene_snapshot_sha256']='different'
    elif fault=='unknown': target='f'*64
    else: db.execute("CREATE TRIGGER fail_restore BEFORE UPDATE ON recovery_fresh_narration BEGIN SELECT RAISE(ABORT,'failure'); END")
    db.commit(); before=list(db.iterdump())
    with pytest.raises((ValueError,sqlite3.IntegrityError)):
        with db:
            db.execute('BEGIN IMMEDIATE');restore.restore(db,'p',active,doc,[],None,target,'Owner','Reviewed history','later')
    assert list(db.iterdump())==before


@pytest.mark.parametrize('fault',[None,'rights','pin','snapshot','assigned','project'])
def test_reassign(state,fault):
    db,active,_,target,pin,_=prepared(state)
    view=dict(project_id='p',snapshot_sha256='fresh',draft=None,missing_scene_ids=['0'])
    if fault=='assigned':view['missing_scene_ids']=[]
    if fault=='project':view['project_id']='other'
    before=list(db.iterdump())
    def do():
        with db:
            db.execute('BEGIN IMMEDIATE')
            return restore.reassign(db,'p',view,active['receipt_sha256'],target,'0','f'*64 if fault=='pin' else pin,'stale' if fault=='snapshot' else 'fresh','Owner','Reviewed media','Original asset','OWNER_ORIGINAL',fault!='rights')
    if fault:
        with pytest.raises(ValueError):do()
        assert list(db.iterdump())==before
    else:
        doc=do();assert doc['narration_sha256']==active['receipt_sha256'] and doc['archive_provenance']['asset_receipt_sha256']==pin
        assert db.execute('SELECT media FROM recovery_visual_assets').fetchone()==(b'asset',)
        assert db.execute('SELECT media FROM recovery_narration_invalidated_assets WHERE narration_sha256=?',(target,)).fetchone()==(b'asset',)
