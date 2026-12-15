import shutil
import subprocess
import pytest
from app import recovery_subtitle_mux as m, recovery_caption_timeline as t
from test_recovery_caption_timeline import fixture

@pytest.fixture(scope='module')
def source(tmp_path_factory):
    ffmpeg,ffprobe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    if not ffmpeg or not ffprobe:pytest.skip('FFmpeg required')
    path=tmp_path_factory.mktemp('mux')/'draft.mp4'
    subprocess.run([ffmpeg,'-v','error','-f','lavfi','-i','color=c=blue:s=160x90:r=25:d=3','-f','lavfi','-i','sine=frequency=440:sample_rate=22050:duration=3','-c:v','libx264','-threads','1','-c:a','aac','-movflags','+faststart',str(path)],check=True)
    return path.read_bytes(),ffmpeg,ffprobe

@pytest.mark.parametrize('lang',['hi','en'])
def test_real_mux(source,lang):
    raw,ffmpeg,ffprobe=source;doc,cues,_=fixture();cues[0].update(start_ms=100,end_ms=800,text='English\nहिंदी');cues[1].update(start_ms=1200,end_ms=2900,text='दूसरी पंक्ति')
    srt=t.encode(doc,cues);doc['captions_sha256']=t.sha(srt)
    result=m.mux(raw,srt,doc,lang,ffmpeg,ffprobe)
    assert result[4:8]==b'ftyp' and result!=raw

@pytest.mark.parametrize('fault',['language','hash','mp4','markup'])
def test_reject(source,fault):
    raw,ffmpeg,ffprobe=source;doc,cues,srt=fixture();lang='hi'
    if fault=='language':lang='bad'
    elif fault=='hash':srt+=b'x'
    elif fault=='mp4':raw=b'bad'
    else:
        cues[0]['text']='literal <b> bold </b>';srt=t.encode(doc,cues);doc['captions_sha256']=t.sha(srt)
    with pytest.raises(ValueError):m.mux(raw,srt,doc,lang,ffmpeg,ffprobe)
