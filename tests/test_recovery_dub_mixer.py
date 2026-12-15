import io
import wave
import struct
import pytest
from app import recovery_dub_mixer as m, recovery_dub_delivery as d, recovery_multilingual_mux as multi
from test_recovery_dub_delivery import inputs, assemble
from test_recovery_speech_review import wav
from test_recovery_subtitle_mux import source


def samples(raw):
    with wave.open(io.BytesIO(raw),'rb') as w:
        return struct.unpack('<'+'h'*w.getnframes(),w.readframes(w.getnframes()))


def setup():
    doc,a=inputs(); rate=doc['voice']['sample_rate'];count=doc['sample_count']
    voice=wav([4000]*(count//2)+[0]*(count-count//2),rate)
    music=wav([1000]*count,rate)
    return doc,voice,music


def test_ducking():
    doc,v,b=setup();raw,report=m.mix(v,b,doc,0,0,-12)
    p=samples(raw);assert len(p)==doc['sample_count']
    assert 4200<p[10000]<4300 and 950<p[-1]<=1000
    assert report['speech_active_blocks']>0 and report['output_sha256']==m.timeline.sha(raw)


def test_peak_protection():
    doc,v,b=setup();rate=doc['voice']['sample_rate'];v=wav([32000]*doc['sample_count'],rate)
    raw,report=m.mix(v,b,doc,12,0,0)
    assert max(samples(raw))<=29204 and report['global_gain_db']<0


def test_normalization_cap():
    doc,v,b=setup();raw,report=m.mix(v,None,doc,0,-18,-12,True)
    assert 5.99<=report['global_gain_db']<=6.000001 and 7900<max(samples(raw))<8000


def test_voice_gain_only():
    doc,v,_=setup();raw,report=m.mix(v,None,doc,-6)
    assert 2000<=max(samples(raw))<=2006 and report['music_sha256'] is None


@pytest.mark.parametrize('fault',['rate','count','stereo','silence','bad','gain','duck','music_gain','bool','normalize'])
def test_reject(fault):
    doc,v,b=setup();rate=doc['voice']['sample_rate'];count=doc['sample_count'];opts={}
    if fault=='rate':b=wav([100]*count,8000)
    elif fault=='count':b=wav([100]*(count-1),rate)
    elif fault=='stereo':b=wav([100]*(count*2),rate,2)
    elif fault=='silence':b=wav([0]*count,rate)
    elif fault=='bad':b=b'bad'
    elif fault=='gain':opts['voice_db']=13
    elif fault=='duck':opts['duck_db']=-25
    elif fault=='music_gain':opts['music_db']=1
    elif fault=='bool':opts['voice_db']=True
    else:opts['normalize']=1
    with pytest.raises(ValueError):m.mix(v,b,doc,**opts)


def test_real_mixed_multilingual(source):
    mp4,ffmpeg,ffprobe=source;doc,a=inputs();files,_=assemble(doc,a)
    bed=wav([1000]*doc['sample_count'],doc['voice']['sample_rate'])
    mixed,report=m.mix(files['dub.wav'],bed,doc,3,-18,-12,True)
    dual=d.mux(mp4,mixed,doc,'en-US',ffmpeg,ffprobe)
    from test_recovery_caption_timeline import fixture
    _,_,srt=fixture()
    result=multi.mux(dual,srt,files['dub.srt'],doc,'en-US',ffmpeg,ffprobe)
    assert result[4:8]==b'ftyp' and mixed!=files['dub.wav']
