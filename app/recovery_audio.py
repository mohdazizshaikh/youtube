"""R017 opt-in local stereo mastering; music is an exact owner-reviewed PCM loop."""
import base64
import hashlib
import io
import json
import math
import subprocess
import wave
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator

LIMIT = 512 * 1024
TARGET = 'loudnorm=I=-16:TP=-2:LRA=7'


class Music(BaseModel):
    model_config = ConfigDict(extra='forbid')
    wav_base64: str = Field(min_length=4,max_length=4*((LIMIT+2)//3))
    attribution: str = Field(min_length=5,max_length=500)
    rights_basis: Literal['OWNER_ORIGINAL','OWNER_LICENSED']
    rights_confirmed: StrictBool

    def raw(self):
        raw=base64.b64decode(self.wav_base64,validate=True)
        if not 0<len(raw)<=LIMIT or not self.rights_confirmed or len(self.attribution.strip())<5:
            raise ValueError('Music rights or size invalid')
        with wave.open(io.BytesIO(raw),'rb') as w:
            count=w.getnframes();rate=w.getframerate();channels=w.getnchannels()
            if w.getsampwidth()!=2 or channels not in (1,2) or not 8000<=rate<=48000 or not .5<=count/rate<=30 or len(w.readframes(count))!=count*channels*2:
                raise ValueError('Expected bounded 16-bit PCM WAV')
        return raw

    @model_validator(mode='after')
    def validate_music(self):
        try:self.raw()
        except (ValueError,EOFError,wave.Error) as e:raise ValueError('Invalid reviewed PCM music') from e
        return self


class Mix(BaseModel):
    model_config = ConfigDict(extra='forbid')
    music: Music | None = None


def measure(path,ffmpeg,remaining):
    result=subprocess.run([ffmpeg,'-hide_banner','-nostdin','-protocol_whitelist','file,pipe','-i',str(path),'-map','0:a:0','-vn','-af',TARGET+':print_format=json','-f','null','-'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=remaining())
    text=result.stderr.decode('utf8',errors='replace');doc=json.loads(text[text.rfind('{'):text.rfind('}')+1])
    metrics={k:float(doc[k]) for k in ('input_i','input_tp','input_lra','input_thresh','target_offset')}
    if not all(math.isfinite(v) for v in metrics.values()):raise ValueError('Unmeasurable audio')
    return metrics


def master(root,settings,samples,rate,run,ffmpeg,remaining):
    duration=samples/rate
    if duration<1:raise ValueError('Mastering requires at least one second')
    source=root/'audio.wav';mixed=root/'mix.wav';output=root/'master.wav';music=settings.music
    args=['-v','error','-xerror','-y','-protocol_whitelist','file,pipe','-f','wav','-i',str(source)]
    if music:
        raw=music.raw();path=root/'music.wav';path.write_bytes(raw);fade=min(.35,duration/4)
        graph=('[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[voice][key];'
               f'[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.18,atrim=duration={duration:.9f},afade=t=in:d={fade:.6f},afade=t=out:st={duration-fade:.6f}:d={fade:.6f}[bed];'
               '[bed][key]sidechaincompress=threshold=0.025:ratio=8:attack=15:release=250[duck];'
               '[voice][duck]amix=inputs=2:duration=first:normalize=0[out]')
        args+=['-stream_loop','-1','-protocol_whitelist','file,pipe','-f','wav','-i',str(path),'-filter_complex',graph,'-map','[out]']
    else:args+=['-map','0:a:0','-af','aresample=48000,aformat=channel_layouts=stereo']
    run('ffmpeg',[*args,'-t',f'{duration:.9f}','-c:a','pcm_f32le',str(mixed)],timeout=remaining())
    m=measure(mixed,ffmpeg,remaining)
    filt=TARGET+f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    run('ffmpeg',['-v','error','-xerror','-y','-i',str(mixed),'-af',filt,'-ar','48000','-ac','2','-c:a','pcm_s16le',str(output)],timeout=remaining())
    receipt={'target_lufs':-16,'target_true_peak_dbtp':-2,'music':None,'input_lufs':m['input_i']}
    if music:receipt['music']={'sha256':hashlib.sha256(raw).hexdigest(),'attribution':music.attribution,'rights_basis':music.rights_basis,'owner_rights_attested':True,'looped':True,'gain':0.18,'sidechain_ducking':True,'fade_seconds':fade}
    return output,receipt


def verify(path,receipt,ffmpeg,remaining):
    m=measure(path,ffmpeg,remaining)
    if abs(m['input_i']+16)>3 or m['input_tp']>-.5:raise ValueError('Encoded audio outside mastering acceptance window')
    receipt.update(integrated_lufs=m['input_i'],true_peak_dbtp=m['input_tp'],loudness_range_lu=m['input_lra'],encoded_audio_measured=True)
