import copy
import io
import json
import zipfile
import pytest
from app import recovery_caption_delivery as d, recovery_caption_timeline as t
from test_recovery_caption_timeline import fixture


def corrected(old, first_ms):
    new=copy.deepcopy(old)
    new['scene_timing']=[{**old['scene_timing'][0],'end_sample':first_ms*22050//1000,'end_ms':first_ms,'duration_ms':first_ms},{**old['scene_timing'][1],'start_sample':first_ms*22050//1000,'end_sample':(first_ms+2000)*22050//1000,'start_ms':first_ms,'end_ms':first_ms+2000}]
    new['sample_count']=(first_ms+2000)*22050//1000;new['duration_ms']=first_ms+2000
    return new


@pytest.mark.parametrize('length',[500,1000,1500,2000])
def test_retime(length):
    old,cues,_=fixture();cues[0].update(start_ms=200,end_ms=800,text='Edited हिंदी');cues[1].update(start_ms=1200,end_ms=2900,text='Edited English')
    srt=t.encode(old,cues);old['captions_sha256']=t.sha(srt);new=corrected(old,length)
    result=d.retime(old,srt,new);new['captions_sha256']=t.sha(result);out=t.read_srt(new,result)
    assert out==[dict(scene_id='a',start_ms=length//5,end_ms=length*4//5,text='Edited हिंदी'),dict(scene_id='b',start_ms=length+200,end_ms=length+1900,text='Edited English')]


def test_candidate_preserve_and_check():
    old,cues,srt=fixture();new=corrected(old,1500);wav=b'candidate WAV';raw=b'old script'
    candidate={**new,'source_receipt_sha256':'pin','files_sha256':{'narration.wav':t.sha(wav),'captions.srt':t.sha(raw)}}
    archive=d.zip_bytes({'narration.wav':wav,'captions.srt':raw,'correction.json':d.canonical(candidate)})
    with zipfile.ZipFile(io.BytesIO(d.preserve(archive,old,srt,'pin'))) as z:
        doc=json.loads(z.read('correction.json'));captions=z.read('captions.srt')
        assert z.read('narration.wav')==wav and doc['files_sha256']['captions.srt']==t.sha(captions)
        assert d.check_adoption(old,srt,doc,captions,True)['caption_revision']
        with pytest.raises(ValueError):d.check_adoption(old,srt,doc,captions+b'x',True)
        with pytest.raises(ValueError):d.check_adoption(old,srt,doc,captions)


@pytest.mark.parametrize('fault',['hash','scene','bounds','legacy','pin','policy'])
def test_rejection(fault):
    old,cues,srt=fixture();new=corrected(old,1500)
    if fault=='hash':srt+=b'x'
    elif fault=='scene':new['scene_timing'][0]['scene_id']='c'
    elif fault=='bounds':new['scene_timing'][0]['end_ms']=0
    if fault in ('hash','scene','bounds'):
        with pytest.raises(ValueError):d.retime(old,srt,new)
    elif fault=='legacy':
        old['caption_revision']=True
        with pytest.raises(ValueError):d.check_adoption(old,srt,new,b'')
    else:
        new.update(source_captions_sha256='wrong' if fault=='pin' else t.sha(srt),caption_timing='wrong' if fault=='policy' else d.POLICY,caption_review_required=True)
        with pytest.raises(ValueError):d.check_adoption(old,srt,new,d.retime(old,srt,new),True)


def delivery_fixture():
    doc,_,srt=fixture();raw=d.canonical(doc).decode();n=dict(receipt_json=raw,receipt_sha256=t.sha(raw.encode()),captions=srt)
    mp4=b'synthetic video bytes';rd=dict(project_id='p',snapshot_sha256='visual',publication_authorized=False,mp4_sha256=t.sha(mp4));raw=d.canonical(rd).decode();draft=dict(receipt_json=raw,receipt_sha256=t.sha(raw.encode()),mp4=mp4)
    view=dict(project_id='p',snapshot_sha256='visual',missing_scene_ids=[],draft_receipt_sha256=draft['receipt_sha256'])
    return view,n,doc,draft,n['receipt_sha256'],draft['receipt_sha256']


def test_delivery():
    args=delivery_fixture()
    with zipfile.ZipFile(io.BytesIO(d.delivery('p',*args))) as z:
        manifest=json.loads(z.read('delivery.json'));assert not manifest['publication_authorized']
        assert set(z.namelist())=={'draft.mp4','captions.srt','captions.vtt','delivery.json'}
        assert all(t.sha(z.read(k))==v for k,v in manifest['files_sha256'].items())
        assert z.read('draft.mp4')==args[3]['mp4'] and z.read('captions.srt')==args[1]['captions']
        assert manifest['narration_receipt_sha256']==args[4] and manifest['draft_receipt_sha256']==args[5]


@pytest.mark.parametrize('fault',['narration','draft','media','srt','missing','snapshot','project'])
def test_delivery_reject(fault):
    view,n,doc,draft,np,dp=delivery_fixture()
    if fault=='narration':np='wrong'
    elif fault=='draft':dp='wrong'
    elif fault=='media':draft['mp4']+=b'x'
    elif fault=='srt':n['captions']+=b'x'
    elif fault=='missing':view['missing_scene_ids']=['a']
    elif fault=='snapshot':view['snapshot_sha256']='changed'
    else:view['project_id']='other'
    with pytest.raises(ValueError):d.delivery('p',view,n,doc,draft,np,dp)
