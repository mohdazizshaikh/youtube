import hashlib
import json
import sqlite3
import pytest
from app import recovery_visual_batch as b


@pytest.fixture
def state():
    c=sqlite3.connect(':memory:')
    c.executescript('''CREATE TABLE recovery_visual_assets(project_id,scene_id,receipt_json,receipt_sha256,media,PRIMARY KEY(project_id,scene_id));
    CREATE TABLE recovery_production_jobs(project_id,status);
    CREATE TABLE recovery_pipeline_steps(project_id,status);''')
    items=[dict(scene_id=x,narration_sha256='old',asset_receipt_sha256=x,rights_confirmed=True,rights_basis='OWNER_ORIGINAL',attribution='Owner media') for x in ('a','b')]
    view=dict(project_id='p',snapshot_sha256='before',draft=None,missing_scene_ids=['a','b'])
    def load(pid,prior,scene):
        assert pid=='p' and prior=='old'
        return {'kind':'IMAGE'},scene,scene.encode()
    def refresh():
        assigned={r[0] for r in c.execute("SELECT scene_id FROM recovery_visual_assets WHERE project_id='p'")}
        return {**view,'snapshot_sha256':'after','missing_scene_ids':sorted({'a','b'}-assigned)}
    def enqueue(fresh,profile):
        assert not fresh['missing_scene_ids'] and fresh['snapshot_sha256']=='after'
        c.execute("INSERT INTO recovery_production_jobs VALUES('p','QUEUED')")
        return {'profile':profile,'status':'QUEUED'}
    yield c,items,view,load,refresh,enqueue
    c.close()


def run(state,profile=None):
    c,items,view,load,refresh,enqueue=state
    with c:
        c.execute('BEGIN IMMEDIATE')
        return b.apply(c,'p',view,'active',items,'before','Owner','Reviewed visuals',True,profile,load,refresh,enqueue)


@pytest.mark.parametrize('profile',[None,'FULL_HD'])
def test_batch(state,profile):
    c,*_=state
    result=run(state,profile)
    assert result['reassigned_count']==2 and not result['visual']['missing_scene_ids']
    assert bool(result['render_job'])==bool(profile) and not result['publication_authorized']
    for scene,raw,pin,media in c.execute('SELECT scene_id,receipt_json,receipt_sha256,media FROM recovery_visual_assets'):
        doc=json.loads(raw);assert doc['narration_sha256']=='active' and doc['archive_provenance']['asset_receipt_sha256']==scene
        assert media==scene.encode() and hashlib.sha256(raw.encode()).hexdigest()==pin


@pytest.mark.parametrize('fault',['duplicate','not_missing','rights','pin','stale','partial_render','profile','queued','pending','rollback','queue_failure'])
def test_reject_atomic(state,fault):
    c,items,view,load,refresh,enqueue=state;profile=None
    if fault=='duplicate':items[1]=items[0]
    elif fault=='not_missing':view['missing_scene_ids']=['a']
    elif fault=='rights':items[1]['rights_confirmed']=False
    elif fault=='pin':items[1]['asset_receipt_sha256']='wrong'
    elif fault=='stale':view['snapshot_sha256']='changed'
    elif fault=='partial_render':items.pop();profile='PREVIEW'
    elif fault=='profile':profile='bad'
    elif fault=='queued':c.execute("INSERT INTO recovery_production_jobs VALUES('p','QUEUED')")
    elif fault=='pending':c.execute("INSERT INTO recovery_pipeline_steps VALUES('p','PENDING')")
    elif fault=='rollback':c.execute("CREATE TRIGGER fail_second BEFORE INSERT ON recovery_visual_assets WHEN NEW.scene_id='b' BEGIN SELECT RAISE(ABORT,'failure'); END")
    else:
        profile='FULL_HD'
        def enqueue(fresh,profile):
            c.execute("INSERT INTO recovery_production_jobs VALUES('p','QUEUED')")
            raise ValueError('queue failure')
    c.commit();before=list(c.iterdump())
    with pytest.raises((ValueError,sqlite3.IntegrityError)):run((c,items,view,load,refresh,enqueue),profile)
    assert list(c.iterdump())==before


@pytest.mark.parametrize('header,expected',[(None,None),('bytes=0-2',(0,2)),('bytes=8-',(8,9)),('bytes=-3',(7,9)),('bytes=0-99',(0,9)),('bytes=-99',(0,9))])
def test_ranges(header,expected):
    assert b.byte_range(header,10)==expected


@pytest.mark.parametrize('header',['bytes=10-','bytes=8-2','bytes=-0','bytes=0-1,4-5','items=0-1','bytes=-'])
def test_invalid_ranges(header):
    with pytest.raises(ValueError):b.byte_range(header,10)
