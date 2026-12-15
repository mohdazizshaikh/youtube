import copy
import pytest
from app import recovery_caption_timeline as t


def fixture():
    doc=dict(project_id='p',scene_snapshot_sha256='a'*64,voice={'sample_rate':22050},wav_sha256='b'*64,sample_count=66150,duration_ms=3000,timing='MEASURED_SCENE_PCM_NOT_WORD_ALIGNED',owner_voice_rights_attested=True,owner_listening_review_required=True,publication_authorized=False,production_job_id='old-job',scene_timing=[dict(scene_id='a',order_index=0,start_sample=0,end_sample=22050,start_ms=0,end_ms=1000,duration_ms=1000),dict(scene_id='b',order_index=1,start_sample=22050,end_sample=66150,start_ms=1000,end_ms=3000,duration_ms=2000)])
    cues=[dict(scene_id='a',start_ms=0,end_ms=1000,text='Original'),dict(scene_id='b',start_ms=1000,end_ms=3000,text='हिंदी मूल')]
    raw=t.encode(doc,cues);doc['captions_sha256']=t.sha(raw)
    return doc,cues,raw


def test_roundtrip():
    doc,cues,raw=fixture();assert t.read_srt(doc,raw)==cues


def test_revision():
    doc,cues,raw=fixture();before=copy.deepcopy(doc);cues[1].update(start_ms=1200,end_ms=2800,text='नई पंक्ति\nSecond line')
    new,srt=t.revision(doc,'old',raw,cues,'Owner','Caption reviewed',True)
    assert t.read_srt(new,srt)==cues and new['wav_sha256']==doc['wav_sha256'] and new['scene_timing']==doc['scene_timing']
    assert new['supersedes_receipt_sha256']=='old' and not new['publication_authorized'] and 'production_job_id' not in new
    assert doc==before


def test_vtt_escape():
    doc,cues,_=fixture();cues[0]['text']='A <b> & B';raw=t.encode(doc,cues,vtt=True)
    assert raw.startswith(b'WEBVTT\n\n') and b'00:00:00.000 --> 00:00:01.000' in raw and b'A &lt;b&gt; &amp; B' in raw


@pytest.mark.parametrize('fault',['cross','negative','zero','bool','order','missing','extra','control','blank','arrow','oversize','gap','rate','milliseconds','duration','duplicate'])
def test_invalid(fault):
    doc,cues,_=fixture()
    if fault=='cross':cues[0]['end_ms']=1001
    elif fault=='negative':cues[0]['start_ms']=-1
    elif fault=='zero':cues[0]['end_ms']=0
    elif fault=='bool':cues[0]['start_ms']=False
    elif fault=='order':cues.reverse()
    elif fault=='missing':cues.pop()
    elif fault=='extra':cues.append(cues[0])
    elif fault=='control':cues[0]['text']='bad\x00text'
    elif fault=='blank':cues[0]['text']='bad\n\ntext'
    elif fault=='arrow':cues[0]['text']='a --> b'
    elif fault=='oversize':cues[0]['text']='x'*901
    elif fault=='gap':doc['scene_timing'][1]['start_sample']+=1
    elif fault=='rate':doc['voice']['sample_rate']=0
    elif fault=='milliseconds':doc['scene_timing'][1]['start_ms']=999
    elif fault=='duration':doc['duration_ms']=2999
    else:doc['scene_timing'][1]['scene_id']='a'
    with pytest.raises(ValueError):t.encode(doc,cues)


@pytest.mark.parametrize('fault',['hash','timestamp','count','index','encoding'])
def test_bad_srt(fault):
    doc,cues,raw=fixture()
    if fault=='hash':raw+=b'x'
    else:
        if fault=='timestamp':raw=raw.replace(b'00:00:01,000',b'00:99:01,000',1)
        elif fault=='count':raw=raw.split(b'\n\n')[0]
        elif fault=='index':raw=b'9'+raw[1:]
        else:raw=b'\xff'
        doc['captions_sha256']=t.sha(raw)
    with pytest.raises(ValueError):t.read_srt(doc,raw)


@pytest.mark.parametrize('confirmed,changed',[(False,True),(True,False)])
def test_review_required(confirmed,changed):
    doc,cues,raw=fixture()
    if changed:cues[0]['text']='Edited'
    with pytest.raises(ValueError):t.revision(doc,'old',raw,cues,'Owner','Reviewed',confirmed)
