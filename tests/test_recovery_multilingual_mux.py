import pytest
from app import recovery_multilingual_mux as m, recovery_dub_delivery as d
from test_recovery_dub_delivery import inputs, assemble
from test_recovery_caption_timeline import fixture
from test_recovery_subtitle_mux import source

@pytest.fixture(scope='module')
def dual(source):
    mp4,ffmpeg,ffprobe=source;doc,archives=inputs();files,_=assemble(doc,archives)
    _,_,srt=fixture()
    return d.mux(mp4,files['dub.wav'],doc,'en-US',ffmpeg,ffprobe),srt,files['dub.srt'],doc,ffmpeg,ffprobe


def test_real_multilingual(dual):
    raw,srt,dub,doc,ffmpeg,ffprobe=dual
    out=m.mux(raw,srt,dub,doc,'en-US',ffmpeg,ffprobe)
    assert out[4:8]==b'ftyp' and out!=raw


@pytest.mark.parametrize('fault',['same','unknown','hash','bad_dub','markup','bad_mp4'])
def test_reject(dual,fault):
    raw,srt,dub,doc,ffmpeg,ffprobe=dual;locale='en-US'
    if fault=='same':locale='hi-IN'
    elif fault=='unknown':locale='fr-FR'
    elif fault=='hash':srt+=b'x'
    elif fault=='bad_dub':dub=b'invalid'
    elif fault=='markup':
        from app import recovery_caption_timeline as t
        cues=t.read_srt(doc,srt);cues[0]['text']='<b>text</b>';srt=t.encode(doc,cues);doc={**doc,'captions_sha256':t.sha(srt)}
    else:raw=b'bad'
    with pytest.raises(ValueError):m.mux(raw,srt,dub,doc,locale,ffmpeg,ffprobe)
