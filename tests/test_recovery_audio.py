"""Real PCM mixing and post-AAC mastering verification."""
import base64
import hashlib
import io
import math
import struct
import wave
import shutil
import subprocess
import pytest
from PIL import Image
from pydantic import ValidationError
from app import recovery_audio as a, recovery_visuals as v, recovery_production_jobs as j


def tone(hz,seconds=2,amp=7000,rate=22050):
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed'))
        w.writeframes(b''.join(struct.pack('<h',int(amp*math.sin(2*math.pi*hz*i/rate))) for i in range(int(seconds*rate))))
    return out.getvalue()


def music():
    return dict(wav_base64=base64.b64encode(tone(880,1)).decode(),attribution='Original synthetic test tone',rights_basis='OWNER_ORIGINAL',rights_confirmed=True)


@pytest.mark.parametrize('changes',[{'rights_confirmed':False},{'wav_base64':'AAAA'},{'attribution':'     '}])
def test_music_validation(changes):
    with pytest.raises(ValidationError):a.Music(**{**music(),**changes})


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg required')
@pytest.mark.parametrize('with_music',[False,True])
def test_mastered_render(tmp_path,with_music):
    wav=tone(440,2);im=io.BytesIO();Image.new('RGB',(96,64),'blue').save(im,'PNG')
    settings=a.Mix(music=a.Music(**music()) if with_music else None)
    raw,receipt=v.compose({'wav':wav},{'voice':{'sample_rate':22050},'sample_count':44100,'scene_timing':[{'scene_id':'a','end_sample':44100}]},[({'media':im.getvalue()},{'scene_id':'a','kind':'IMAGE'})],'LONG','PREVIEW',settings)
    m=receipt['audio_mastering'];assert receipt['frames']==50 and m['encoded_audio_measured'] and abs(m['integrated_lufs']+16)<=3 and m['true_peak_dbtp']<=-.5
    out=tmp_path/'master.mp4';out.write_bytes(raw);audio=next(s for s in v.probe(out)['streams'] if s['codec_type']=='audio');assert audio['channels']==2 and audio['sample_rate']=='48000'
    if with_music:
        assert m['music']['sha256']==hashlib.sha256(base64.b64decode(music()['wav_base64'])).hexdigest() and m['music']['sidechain_ducking']
        pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(out),'-vn','-ac','1','-ar','8000','-f','s16le','-'])
        x=struct.unpack('<'+'h'*(len(pcm)//2),pcm)[4000:12000]
        def power(hz):return abs(sum(y*complex(math.cos(2*math.pi*hz*i/8000),math.sin(2*math.pi*hz*i/8000)) for i,y in enumerate(x)))
        assert power(440)>power(880)>1000
    else:assert m['music'] is None


def test_command_binding():
    body=dict(kind='RENDER',expected_snapshot_sha256='a'*64,reviewer='Owner',note='Reviewed exact audio',owner_confirmed=True,voice_rights_confirmed=False)
    legacy=j.Enqueue(**body);master=j.Enqueue(**body,audio_mix={'music':music()})
    assert 'audio_mix' not in j.command_text(legacy) and j.command_text(master)!=j.command_text(legacy)
    assert j.Enqueue.model_validate_json(j.command_text(master))==master
    from fastapi import HTTPException
    with pytest.raises(HTTPException):j.preflight('p',j.Enqueue(**{**body,'kind':'NARRATION'},audio_mix={}))


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_voice_activity_ducks_bed(tmp_path):
    """A real constant bed gets quieter under speech-like signal, not merely a receipt flag."""
    rate=22050;out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed'))
        w.writeframes(b''.join(struct.pack('<h',int(14000*math.sin(2*math.pi*440*i/rate)) if rate<=i<2*rate else 0) for i in range(3*rate)))
    (tmp_path/'audio.wav').write_bytes(out.getvalue())
    a.master(tmp_path,a.Mix(music=a.Music(**music())),3*rate,rate,v.run,v.executable('ffmpeg'),lambda:30)
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(tmp_path/'mix.wav'),'-ac','1','-ar','8000','-f','s16le','-'])
    x=struct.unpack('<'+'h'*(len(pcm)//2),pcm)
    def amplitude(start):
        segment=x[int(start*8000):int((start+.1)*8000)]
        return abs(sum(y*complex(math.cos(2*math.pi*880*i/8000),math.sin(2*math.pi*880*i/8000)) for i,y in enumerate(segment)))
    assert amplitude(.5)>2*amplitude(1.5)
    assert amplitude(2.6)>2*amplitude(1.5)
    assert amplitude(.01)<.5*amplitude(.5) and amplitude(2.89)<.5*amplitude(2.6)


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg required')
def test_silent_master_rejected(tmp_path):
    (tmp_path/'audio.wav').write_bytes(tone(440,2,amp=0))
    with pytest.raises(ValueError,match='Unmeasurable audio'):
        a.master(tmp_path,a.Mix(),44100,22050,v.run,v.executable('ffmpeg'),lambda:30)
