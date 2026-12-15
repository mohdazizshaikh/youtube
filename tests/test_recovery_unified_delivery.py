import io
import json
import subprocess
import zipfile
import pytest
from PIL import Image
from app import recovery_unified_delivery as u, recovery_dub_mixer as mixer
from app import recovery_dub_delivery as d, recovery_subtitle_mux as media
from test_recovery_dub_delivery import inputs, assemble
from test_recovery_graphics import font, overlays
from test_recovery_subtitle_mux import source
from test_recovery_speech_review import wav


@pytest.mark.parametrize('embed',[False,True])
def test_real_unified(source,font,tmp_path,embed):
    mp4,ffmpeg,ffprobe=source;doc,archives=inputs();files,manifest=assemble(doc,archives)
    from test_recovery_caption_timeline import fixture
    _,_,srt=fixture()
    alternate,_=mixer.mix(files['dub.wav'],wav([1000]*doc['sample_count'],doc['voice']['sample_rate']),doc,3,-18,-12,True)
    name,raw,report=u.compose(mp4,alternate,srt,files['dub.srt'],doc,'en-US',overlays(),font,True,embed,ffmpeg,ffprobe)
    assert report['final_sha256']==u.timeline.sha(raw) and report['source_sha256']==u.timeline.sha(mp4)
    assert report['alternate_wav_sha256']==u.timeline.sha(alternate) and not report['publication_authorized']
    path=tmp_path/'final.mp4';path.write_bytes(raw)
    original=tmp_path/'source.mp4';original.write_bytes(mp4)
    assert media.packets(ffprobe,original,'a:0')==media.packets(ffprobe,path,'a:0')
    assert u.graphics.frames(ffprobe,original)==u.graphics.frames(ffprobe,path)
    types=sorted(s['codec_type'] for s in media.probe(ffprobe,path))
    assert types==(['audio','audio','subtitle','subtitle','video'] if embed else ['audio','audio','video'])
    def bright(sec):
        frame=subprocess.check_output([ffmpeg,'-v','error','-ss',str(sec),'-i',str(path),'-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'])
        return sum(min(p)>160 for p in Image.open(io.BytesIO(frame)).convert('RGB').getdata())
    assert bright(.4)>10 and bright(1.6)>10 and bright(1.0)==0
    with zipfile.ZipFile(io.BytesIO(d.package({**files,name:raw},{**manifest,'unified':report}))) as z:
        receipt=json.loads(z.read('delivery.json'))
        assert receipt['files_sha256'][name]==report['final_sha256'] and z.read(name)==raw


@pytest.mark.parametrize('fault',['review','embed','scene','original','dub'])
def test_preflight(fault,monkeypatch):
    doc,archives=inputs();files,_=assemble(doc,archives)
    from test_recovery_caption_timeline import fixture
    _,_,srt=fixture();alt_srt=files['dub.srt'];items=overlays();confirmed=True;embed=True
    if fault=='review':confirmed=False
    elif fault=='embed':embed=1
    elif fault=='scene':items[0]['scene_id']='wrong'
    elif fault=='original':srt+=b'x'
    else:alt_srt=b'invalid'
    def unexpected(*args):pytest.fail('Invalid input reached renderer')
    monkeypatch.setattr(u.graphics,'render',unexpected)
    with pytest.raises(ValueError):u.compose(b'mp4',files['dub.wav'],srt,alt_srt,doc,'en-US',items,b'font',confirmed,embed,'ffmpeg','ffprobe')
