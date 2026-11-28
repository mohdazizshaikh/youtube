import copy
import io
import json
import re
import shutil
import zipfile
import pytest
from fastapi.testclient import TestClient
from app import domain_review_web as w, domain_review_queue as q, domain_draft_review as r
from app import domain_manual_handoff as h
from app.domain_draft_video import DraftPlan,compose,digest
from test_domain_draft_video import sample


def request(review,revision=1):
    return {'schema_version':'VIRALOS_DOMAIN_MANUAL_HANDOFF_REQUEST_V1','revision':revision,'review':review,
            'owner':'TEST ONLY - fictional owner','title':'Test title','description':'Fixture, not a real publication',
            'language':'en-US','category':'SPORTS','made_for_kids':False,'altered_or_synthetic_disclosure_required':True,
            **dict.fromkeys(('watched_full_video','facts_sources_reviewed','rights_originality_reviewed',
              'narration_captions_reviewed','metadata_disclosure_reviewed','private_manual_handoff_only'),True)}


def full_review(packet):
    review=r.template(packet);review['reviewer']='TEST ONLY - fictional reviewer'
    for s in review['scenes']:s['checks']=dict.fromkeys(r.CHECKS,'PASS')
    return review


@pytest.fixture
def prepared(tmp_path,monkeypatch):
    d=tmp_path/'draft';d.mkdir();a=tmp_path/'assets';a.mkdir()
    files={'draft.mp4':b'fixture not actual media','captions.vtt':b'WEBVTT\n','plan.json':b'{}'}
    for name,raw in files.items():(d/name).write_bytes(raw)
    m=h.encode({'files_sha256':{name:digest(raw) for name,raw in files.items()}})
    (d/'manifest.json').write_bytes(m);pin=digest(m)
    packet={'manifest_sha256':pin,'video_sha256':digest(files['draft.mp4']),'domain':'sports','format':'SHORT',
            'synthetic_demo':False,'scenes':[{'scene':1,'scene_sha256':'c'*64},{'scene':2,'scene_sha256':'d'*64}]}
    for mod in (q,r,w):monkeypatch.setattr(mod,'review_packet',lambda *args:packet)
    db=tmp_path/'queue.sqlite';q.initialize(db);q.register(db,d,a,pin)
    review=full_review(packet);q.submit(db,d,a,pin,0,review)
    return db,d,a,pin,review


@pytest.mark.parametrize('key,value',[('revision',True),('revision',0),('revision',2),('made_for_kids',1),
    ('altered_or_synthetic_disclosure_required',None),('watched_full_video',False),('watched_full_video',1),
    ('facts_sources_reviewed',False),('rights_originality_reviewed',False),('narration_captions_reviewed',False),
    ('metadata_disclosure_reviewed',False),('private_manual_handoff_only',False),('title',' '),('owner',''),
    ('description','x'*5001),('category','unknown'),('language','xx'),('privacy','public')])
def test_invalid_handoff(prepared,key,value):
    db,d,a,pin,review=prepared;obj=request(review);obj[key]=value
    with pytest.raises(ValueError):h.build(db,d,a,pin,obj)


def test_stale_or_changed_review(prepared):
    db,d,a,pin,review=prepared
    changed=copy.deepcopy(review);changed['reviewer']='changed'
    with pytest.raises(ValueError):h.build(db,d,a,pin,request(changed))
    changed['scenes'][0]['checks']['source_accuracy']='REVISE';changed['scenes'][0]['notes']='fix'
    q.submit(db,d,a,pin,1,changed)
    with pytest.raises(ValueError):h.build(db,d,a,pin,request(review))


@pytest.mark.parametrize('name',['manifest.json','draft.mp4','captions.vtt','plan.json'])
def test_changed_bytes(prepared,name):
    db,d,a,pin,review=prepared;(d/name).write_bytes(b'tampered')
    with pytest.raises(ValueError):h.build(db,d,a,pin,request(review))


def test_real_media_manual_handoff(tmp_path):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):pytest.skip('local media required')
    a=tmp_path/'assets';a.mkdir();d=tmp_path/'draft';data=sample(a)
    # This fixture exercises a non-demo-shaped technical path, not actual facts,
    # rights, reviewer identity or genuine owner acceptance.
    for s in data['scenes']:
        s['board']['synthetic_demo']=False
        for i,src in enumerate(s['board']['sources']):src['url']=f'https://example.{"com" if i==0 else "org"}/fixture-{i}'
    compose(DraftPlan.model_validate(data),a,d);pin=digest((d/'manifest.json').read_bytes())
    db=tmp_path/'queue.sqlite';q.initialize(db)
    with TestClient(w.create_app(db,{pin:(d,a)})) as c:
        page=c.get('/');assert 'Owner-attested manual handoff' in page.text
        hdr={'X-Review-Session':re.search(r'name="review-session" content="([0-9a-f]{64})"',page.text).group(1)}
        url=f'/api/drafts/{pin}';assert c.post(url+'/register',headers=hdr).status_code==200
        packet=c.get(url+'/packet',headers=hdr).json()['packet'];review=full_review(packet)
        assert c.post(url+'/manual-handoff',headers=hdr,json=request(review)).status_code==409
        assert c.post(url+'/submit',headers=hdr,json={'revision':0,'review':review}).json()['state']=='SELF_ATTESTED'
        assert c.post(url+'/manual-handoff',json=request(review)).status_code==403
        result=c.post(url+'/manual-handoff',headers=hdr,json=request(review));assert result.status_code==200,result.text[:300]
        with zipfile.ZipFile(io.BytesIO(result.content)) as z:
            rec=json.loads(z.read('handoff.json'));assert not rec['publication_eligible'] and not rec['studio_upload_authorized']
            assert rec['queue_revision']==1 and rec['review_sha256']==r._canonical(review)
            assert z.read('video.mp4')==(d/'draft.mp4').read_bytes()
            assert set(z.namelist())==set(rec['files_sha256'])|{'handoff.json'}
            assert all(digest(z.read(name))==value for name,value in rec['files_sha256'].items())
            assert json.loads(z.read('owner_handoff.json'))['made_for_kids'] is False
        assert q.status(db)['drafts'][0]['revision']==1
