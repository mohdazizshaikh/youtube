import io
import json
import struct
import wave
import zipfile
import pytest
from app import recovery_speech_review as s

SCENE=dict(scene_id='s',start_ms=1000,end_ms=4000)
WORDS=[dict(text='नमस्ते',start_ms=1100,end_ms=1500,probability=.9),dict(text='world',start_ms=1700,end_ms=2100,probability=.8)]

@pytest.mark.parametrize('ref,counts',[('नमस्ते World!',(0,0,0)),('नमस्ते earth',(1,0,0)),('नमस्ते my world',(0,1,0)),('world',(0,0,1))])
def test_review(ref,counts):
    result=s.compare(ref,WORDS,SCENE)
    assert tuple(result[k] for k in ('substitutions','deletions','insertions'))==counts
    assert result['word_error_rate']==sum(counts)/len(ref.split())
    assert bool(result['reference_cues'])== (counts==(0,0,0))
    if result['reference_cues']:assert result['reference_cues'][0]['text']==ref

@pytest.mark.parametrize('ref',['','!','a\x00b','a --> b','a'*901])
def test_invalid_ref(ref):
    with pytest.raises(ValueError):s.compare(ref,WORDS,SCENE)


def wav(samples,rate=8000,channels=1):
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(channels);w.setsampwidth(2);w.setframerate(rate);w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
    return out.getvalue()

DOC=dict(project_id='p',wav_sha256='source',voice=dict(locale='hi-IN',sample_rate=8000),scene_timing=[dict(scene_id='s',start_sample=8000,end_sample=16000)])

@pytest.mark.parametrize('length',[4000,8000])
def test_dub(length):
    raw=wav([123]*length);result=s.dub_candidate(raw,DOC,'pin',0,'en-US','Hello world','Owner','Reviewed audio')
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        out=z.read('dub-scene.wav');doc=json.loads(z.read('dub-scene.json'))
        assert out==wav([123]*length+[0]*(8000-length))
        assert doc['wav_sha256']==s.sha(out) and doc['source_clip_sha256']==s.sha(raw)
        assert doc['padding_samples']==8000-length and doc['start_sample']==8000 and not doc['publication_authorized']

@pytest.mark.parametrize('fault',['long','rate','stereo','silent','garbage','locale','index'])
def test_bad_dub(fault):
    raw=wav([1]*4000);locale='en-US';index=0
    if fault=='long':raw=wav([1]*8001)
    elif fault=='rate':raw=wav([1]*4000,16000)
    elif fault=='stereo':raw=wav([1]*4000,channels=2)
    elif fault=='silent':raw=wav([0]*4000)
    elif fault=='garbage':raw=b'x'*100
    elif fault=='locale':locale='hi-IN'
    else:index=True
    with pytest.raises(ValueError):s.dub_candidate(raw,DOC,'pin',index,locale,'Hello','Owner','Reviewed audio')
