import io
import json
import wave
import zipfile
import pytest
from app import recovery_dub_delivery as d, recovery_speech_review as s
from test_recovery_caption_timeline import fixture
from test_recovery_speech_review import wav
from test_recovery_subtitle_mux import source


def inputs():
    doc,_,_=fixture();doc['voice']['locale']='hi-IN'
    rate=doc['voice']['sample_rate'];archives=[]
    for i,scene in enumerate(doc['scene_timing']):
        n=scene['end_sample']-scene['start_sample'];archives.append(s.dub_candidate(wav([123+i]*(n//2),rate),doc,'pin',i,'en-US','Reviewed English '+str(i),'Owner','Reviewed audio'))
    return doc,archives


def assemble(doc,archives,locale='en-US',confirmed=True):
    return d.assemble(archives,doc,'pin',locale,'Owner','Reviewed complete dub',confirmed)


def test_assemble():
    doc,a=inputs();files,m=assemble(doc,a[::-1]);rate=doc['voice']['sample_rate']
    expected=[]
    for i,scene in enumerate(doc['scene_timing']):
        n=scene['end_sample']-scene['start_sample'];expected += [123+i]*(n//2)+[0]*(n-n//2)
    assert files['dub.wav']==wav(expected,rate)
    assert b'Reviewed English 0' in files['dub.srt'] and b'Reviewed English 1' in files['dub.vtt']
    with zipfile.ZipFile(io.BytesIO(d.package(files,m))) as z:
        receipt=json.loads(z.read('delivery.json'));assert not receipt['publication_authorized']
        assert all(s.sha(z.read(k))==v for k,v in receipt['files_sha256'].items())


@pytest.mark.parametrize('fault',['missing','duplicate','stale','locale','rights','corrupt','hash','padding','extra','compressed'])
def test_reject(fault):
    doc,a=inputs();locale='en-US';confirmed=True
    if fault=='missing':a.pop()
    elif fault=='duplicate':a[1]=a[0]
    elif fault=='stale':doc['wav_sha256']='wrong'
    elif fault=='locale':locale='en-IN'
    elif fault=='rights':confirmed=False
    elif fault=='corrupt':a[0]=b'bad'
    else:
        with zipfile.ZipFile(io.BytesIO(a[0])) as z:r=json.loads(z.read('dub-scene.json'));raw=z.read('dub-scene.wav')
        if fault=='hash':r['wav_sha256']='wrong'
        if fault=='padding':raw=wav([123]*r['end_sample'],r['sample_rate']);r['wav_sha256']=s.sha(raw)
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED if fault=='compressed' else zipfile.ZIP_STORED) as z:
            z.writestr('dub-scene.json',json.dumps(r));z.writestr('dub-scene.wav',raw)
            if fault=='extra':z.writestr('extra','x')
        a[0]=out.getvalue()
    with pytest.raises(ValueError):assemble(doc,a,locale,confirmed)


def test_actual_dual_audio(source):
    mp4,ffmpeg,ffprobe=source;doc,a=inputs();files,m=assemble(doc,a)
    out=d.mux(mp4,files['dub.wav'],doc,'en-US',ffmpeg,ffprobe)
    assert out[4:8]==b'ftyp' and out!=mp4
