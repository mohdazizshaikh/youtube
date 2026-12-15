import math
from types import SimpleNamespace
import pytest
from app import recovery_word_timing as w

SCENE=dict(scene_id='s',start_ms=1000,end_ms=4000)

def raw():
    return [dict(text=' नमस्ते',start=.1,end=.5,probability=.9),dict(text=' world',start=.7,end=1.1,probability=.8)]

def test_offsets_and_suggestion():
    words=w.validate_words(raw(),SCENE)
    assert words[0]['start_ms']==1100 and words[1]['end_ms']==2100
    assert w.suggest(words,SCENE)==[dict(scene_id='s',start_ms=1100,end_ms=2100,text='नमस्ते world')]

@pytest.mark.parametrize('fault',['empty','overlap','outside','nan','negative','bool','probability','collapse','control','arrow'])
def test_invalid(fault):
    x=raw()
    if fault=='empty':x=[]
    elif fault=='overlap':x[1]['start']=.4
    elif fault=='outside':x[1]['end']=3.1
    elif fault=='nan':x[0]['start']=math.nan
    elif fault=='negative':x[0]['start']=-.1
    elif fault=='bool':x[0]['probability']=True
    elif fault=='probability':x[0]['probability']=1.1
    elif fault=='collapse':x[0]['end']=.1001
    elif fault=='control':x[0]['text']='a\x00b'
    else:x[0]['text']='a --> b'
    with pytest.raises(ValueError):w.validate_words(x,SCENE)

def test_gap():
    x=raw();x[1].update(start=1.5,end=2)
    assert len(w.suggest(w.validate_words(x,SCENE),SCENE))==2

def test_model_adapter():
    class Model:
        supported_languages=['hi']
        def transcribe(self,path,**kwargs):
            assert kwargs['word_timestamps'] and kwargs['task']=='transcribe' and kwargs['language']=='hi'
            return iter([SimpleNamespace(words=[SimpleNamespace(word=x['text'],start=x['start'],end=x['end'],probability=x['probability']) for x in raw()])]),None
    assert w.transcribe(Model(),'scene.wav','hi')==raw()
    with pytest.raises(ValueError):w.transcribe(Model(),'scene.wav','en')

def test_model_pin(tmp_path,monkeypatch):
    for name in ('model.bin','config.json','tokenizer.json','vocabulary.json'):(tmp_path/name).write_bytes(name.encode())
    pin=w.model_identity(tmp_path)
    monkeypatch.setenv('VIRALOS_R029_MODEL',str(tmp_path));monkeypatch.setenv('VIRALOS_R029_MODEL_SHA256',pin)
    assert w.configuration('hi-IN')==(str(tmp_path),pin,'hi')
    (tmp_path/'model.bin').write_bytes(b'changed')
    with pytest.raises(ValueError):w.configuration('hi-IN')

def test_disabled(monkeypatch):
    monkeypatch.delenv('VIRALOS_R029_MODEL',raising=False);monkeypatch.delenv('VIRALOS_R029_MODEL_SHA256',raising=False)
    with pytest.raises(ValueError):w.configuration('en-US')
