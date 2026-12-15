"""R018: strict local voice configuration, exact spoken text and real PCM."""
import json
import shutil
import pytest
from app import recovery_narration as n


@pytest.mark.parametrize('data',[
    {'locale':'en-US','speed_wpm':True}, {'locale':'en-US','pitch':81},
    {'locale':'en-US','variant':'../../other'}, {'locale':'hi-IN'},
    {'locale':'en-US','pronunciations':{'A':'bad\nline'}},
    {'locale':'en-US','unknown':1},
])
def test_invalid_profile(tmp_path,monkeypatch,data):
    p=tmp_path/'voice.json';p.write_text(json.dumps(data));monkeypatch.setenv('VIRALOS_R018_VOICE_PROFILE_EN_US',str(p))
    with pytest.raises(ValueError,match='INVALID_LOCAL_VOICE_PROFILE'):n.profile('en-US','ESPEAK_ROBOTIC_PREVIEW')


def test_profile_bounds_and_piper_controls(tmp_path,monkeypatch):
    p=tmp_path/'voice.json';monkeypatch.setenv('VIRALOS_R018_VOICE_PROFILE_EN_US',str(p))
    for raw in (b'{"locale":"en-US","locale":"en-US"}',b' '*16385,b'{"locale":"en-US","speed_wpm":150}'):
        p.write_bytes(raw)
        with pytest.raises(ValueError):n.profile('en-US','PIPER_LOCAL_DRAFT')
    p.write_text('{"locale":"en-US","pronunciations":{"API":"A P I"}}')
    assert n.profile('en-US','PIPER_LOCAL_DRAFT')['pronunciations']=={'API':'A P I'}
    monkeypatch.setenv('VIRALOS_R018_VOICE_PROFILE_EN_US','relative.json')
    with pytest.raises(ValueError):n.profile('en-US','PIPER_LOCAL_DRAFT')


def test_literal_nonrecursive_unicode_boundaries():
    assert n.spoken('API APIs XAPI API.',{'API':'A P I','A':'B'})=='A P I APIs XAPI A P I.'
    assert n.spoken('राम रामा राम।',{'राम':'राम्'})=='राम् रामा राम्।'
    with pytest.raises(ValueError,match='SPOKEN_SCENE_TOO_LONG'):n.spoken('A '*30,{'A':'x'*80})


@pytest.mark.parametrize('locale,text,rule',[('en-US','API research observation.','API'),('hi-IN','परीक्षण का विवरण दिया गया है।','परीक्षण'),('en-IN','API research observation.','API')])
def test_real_espeak_profile_pcm(tmp_path,monkeypatch,locale,text,rule):
    import app,os
    from pathlib import Path
    source=os.getenv('VIRALOS_RECOVERY_INCREMENT093')
    if not source:pytest.skip('Exact Increment 093 tree required')
    monkeypatch.setattr(app,'__path__',[*app.__path__,str(Path(source)/'app')])
    exe=shutil.which('espeak-ng') or shutil.which('espeak');assert exe
    monkeypatch.setenv('VIRALOS_R006_ENGINE','espeak');monkeypatch.setenv('VIRALOS_R006_ESPEAK',exe)
    key='VIRALOS_R018_VOICE_PROFILE_'+locale.replace('-','_').upper();monkeypatch.delenv(key,raising=False)
    paths,legacy=n.config(locale);assert 'voice_profile' not in legacy
    rows=[{'scene_id':'s','spec_json':json.dumps({'text':text})}]
    original=n.synthesize(paths,legacy,rows)
    p=tmp_path/'voice.json';p.write_text(json.dumps({'locale':locale,'speed_wpm':110,'pitch':65,'variant':'f1','pronunciations':{rule:rule+' '+rule}},ensure_ascii=False),encoding='utf8');monkeypatch.setenv(key,str(p))
    paths,voice=n.config(locale);assert voice['voice_profile']['profile_sha256']==n.sha(p.read_bytes())
    wav,srt,timing,frames=n.synthesize(paths,voice,rows)
    assert wav!=original[0] and frames>original[3]
    assert text in srt.decode() and rule+' '+rule not in srt.decode()
    assert timing[0]['text_sha256']==n.r.sha(text) and timing[0]['spoken_text_sha256']==n.r.sha(n.speech_plan(voice,rows)[0]['spoken_text'])
    assert timing[0]['end_sample']==frames
    p.write_bytes(p.read_bytes()+b' ');assert n.config(locale)[1]!=voice
