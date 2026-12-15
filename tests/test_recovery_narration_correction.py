import copy
import io
import json
import struct
import wave
import zipfile
import pytest
from app import recovery_narration_correction as c


def wav(samples, rate=22050):
    out = io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack('<'+'h'*len(samples), *samples))
    return out.getvalue()


def fixture():
    raw = wav([1,2,3,4,5,6])
    scenes = [{'scene_id': str(i), 'spec_json': json.dumps({'text': text})} for i,text in enumerate(['API original','हिंदी मूल','Last scene'])]
    timing = [{'scene_id': s['scene_id'], 'order_index': i, 'start_sample': i*2, 'end_sample': i*2+2,
               'text_sha256': c.digest(json.loads(s['spec_json'])['text'].encode()),
               'pcm_sha256': c.digest(struct.pack('<2h',i*2+1,i*2+2))} for i,s in enumerate(scenes)]
    receipt = {'voice':{'sample_rate':22050},'scene_timing':timing,'sample_count':6,'wav_sha256':c.digest(raw),
               'project_id':'p','scene_snapshot_sha256':'a'*64,'publication_authorized':False}
    return raw,receipt,scenes


@pytest.mark.parametrize('index',[0,1,2])
def test_splice_preserves_other_samples_and_captions(index):
    raw,r,scenes=fixture(); before=copy.deepcopy(r)
    result=c.build(raw,r,c.digest(c.canonical(r)),scenes,index,'A P I',wav([9,8,7]),'Owner','Pronunciation correction')
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        d=json.loads(z.read('correction.json')); audio=z.read('narration.wav'); captions=z.read('captions.srt')
        expected=[1,2,3,4,5,6];expected[index*2:index*2+2]=[9,8,7]
        assert audio==wav(expected)
        assert d['sample_count']==7 and d['scene_timing'][-1]['end_sample']==7
        assert d['scene_timing'][index]['spoken_text_sha256']==c.digest(b'A P I')
        for i in range(3):
            if i!=index: assert d['scene_timing'][i]['pcm_sha256']==r['scene_timing'][i]['pcm_sha256']
        assert b'API original' in captions and 'हिंदी मूल'.encode() in captions and b'A P I' not in captions
        assert d['files_sha256']=={'narration.wav':c.digest(audio),'captions.srt':c.digest(captions)}
        assert not d['publication_authorized'] and not d['active_narration_changed']
    assert r==before


@pytest.mark.parametrize('fault',['receipt','source','scene','pcm','rate','index','control','oversize','authority'])
def test_reject(fault):
    raw,r,scenes=fixture(); pin=c.digest(c.canonical(r)); index=1; text='A P I'; replacement=wav([9])
    if fault=='receipt':pin='0'*64
    elif fault=='source':raw=wav([1,2,3,4,5,7])
    elif fault=='scene':scenes[0]['spec_json']='{"text":"Changed"}'
    elif fault=='pcm':r['scene_timing'][2]['pcm_sha256']='0'*64;pin=c.digest(c.canonical(r))
    elif fault=='rate':replacement=wav([9],16000)
    elif fault=='index':index=True
    elif fault=='control':text='bad\ntext'
    elif fault=='oversize':text='x'*901
    elif fault=='authority':r['publication_authorized']=True;pin=c.digest(c.canonical(r))
    with pytest.raises(ValueError):c.build(raw,r,pin,scenes,index,text,replacement,'Owner','Correction')
