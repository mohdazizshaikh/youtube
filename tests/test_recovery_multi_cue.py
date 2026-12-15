import copy
import pytest
from app import recovery_caption_timeline as t, recovery_caption_delivery as d, recovery_subtitle_mux as m
from test_recovery_caption_timeline import fixture
from test_recovery_caption_delivery import corrected
from test_recovery_subtitle_mux import source


def multi():
    doc,cues,_=fixture()
    cues[:1]=[dict(scene_id='a',start_ms=0,end_ms=333,text='First हिंदी'),dict(scene_id='a',start_ms=333,end_ms=900,text='Second')]
    raw=t.encode(doc,cues);doc['captions_sha256']=t.sha(raw)
    return doc,cues,raw


def test_roundtrip():
    doc,cues,raw=multi();assert t.read_srt(doc,raw)==cues
    assert b'3\n00:00:01.000' in t.encode(doc,cues,vtt=True)


def test_merge_revision():
    doc,cues,raw=multi();cues[:2]=[dict(scene_id='a',start_ms=0,end_ms=900,text='First हिंदी Second')]
    new,srt=t.revision(doc,'old',raw,cues,'Owner','Reviewed merge',True)
    assert t.read_srt(new,srt)==cues and new['wav_sha256']==doc['wav_sha256']


@pytest.mark.parametrize('length',[500,1000,1500,2000])
def test_retime(length):
    doc,cues,raw=multi();new=corrected(doc,length);srt=d.retime(doc,raw,new);new['captions_sha256']=t.sha(srt);out=t.read_srt(new,srt)
    assert [x['text'] for x in out]==[x['text'] for x in cues]
    assert out[0]['end_ms']<=out[1]['start_ms'] and out[2]['start_ms']==length


@pytest.mark.parametrize('fault',['overlap','cross','order','missing','unknown','many'])
def test_invalid(fault):
    doc,cues,_=multi()
    if fault=='overlap':cues[1]['start_ms']=332
    elif fault=='cross':cues[1]['end_ms']=1001
    elif fault=='order':cues.reverse()
    elif fault=='missing':cues.pop()
    elif fault=='unknown':cues[0]['scene_id']='other'
    else:cues[:2]=[dict(scene_id='a',start_ms=i,end_ms=i+1,text='x') for i in range(21)]
    with pytest.raises(ValueError):t.encode(doc,cues)


def test_short_correction():
    doc,cues,raw=multi();new=copy.deepcopy(doc)
    new['scene_timing'][0].update(end_sample=23,end_ms=1,duration_ms=1)
    new['scene_timing'][1].update(start_sample=23,end_sample=44123,start_ms=1,end_ms=2001)
    new.update(sample_count=44123,duration_ms=2001)
    with pytest.raises(ValueError):d.retime(doc,raw,new)


def test_real_multi_mux(source):
    mp4,ffmpeg,ffprobe=source;doc,cues,raw=multi()
    result=m.mux(mp4,raw,doc,'hi',ffmpeg,ffprobe)
    assert result[4:8]==b'ftyp' and result!=mp4
