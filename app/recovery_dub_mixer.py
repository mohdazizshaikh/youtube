"""R033 optional PCM dub mastering; original narration and video are untouched."""
import array
import io
import math
import sys
import wave
from . import recovery_caption_timeline as timeline


def read_pcm(raw, rate, count):
    if not isinstance(raw, bytes) or not 44 <= len(raw) <= count*2+65536:
        raise ValueError('Invalid bounded WAV')
    try:
        with wave.open(io.BytesIO(raw), 'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes(),w.getcomptype()) != (1,2,rate,count,'NONE'):
                raise ValueError('Use exact-duration mono PCM16 at narration rate')
            pcm=w.readframes(count)
    except (wave.Error,EOFError) as exc:
        raise ValueError('Invalid PCM WAV') from exc
    if len(pcm)!=count*2:raise ValueError('Truncated PCM')
    samples=array.array('h');samples.frombytes(pcm)
    if sys.byteorder!='little':samples.byteswap()
    if not any(samples):raise ValueError('Silent audio input')
    return samples


def db_gain(db):
    return 10**(db/20)


def mix(voice, music, doc, voice_db=0, music_db=-18, duck_db=-12, normalize=False):
    timeline.scene_bounds(doc)
    for value,low,high in ((voice_db,-18,12),(music_db,-36,0),(duck_db,-24,0)):
        if type(value) is not int or not low<=value<=high:raise ValueError('Invalid gain setting')
    if type(normalize) is not bool:raise ValueError('Invalid normalization setting')
    rate,count=doc['voice']['sample_rate'],doc['sample_count']
    speech=read_pcm(voice,rate,count); bed=read_pcm(music,rate,count) if music is not None else None
    vg,mg,dg=map(db_gain,(voice_db,music_db,duck_db))
    ceiling=math.floor(32767*db_gain(-1)); block=max(1,rate//50)
    mixed=array.array('f'); envelope=1.0; peak=0.; ducked=0
    for start in range(0,count,block):
        end=min(start+block,count); part=speech[start:end]
        rms=math.sqrt(sum(x*x for x in part)/len(part))/32768
        target=dg if bed is not None and rms>=0.01 else 1.0
        if target<1:ducked+=1
        tau=.04 if target<envelope else .25
        next_env=target+(envelope-target)*math.exp(-(end-start)/rate/tau)
        step=(next_env-envelope)/(end-start)
        for i,x in enumerate(part,start):
            v=x*vg+(bed[i]*mg*(envelope+step*(i-start+1)) if bed is not None else 0.)
            mixed.append(v);peak=max(peak,abs(mixed[-1]))
        envelope=next_env
    if peak==0:raise ValueError('Silent mixed output')
    scale=min(ceiling/peak,db_gain(6) if normalize else 1.)
    pcm=array.array('h',(max(-ceiling,min(ceiling,round(x*scale))) for x in mixed))
    final_peak=max(abs(x) for x in pcm)
    if final_peak==0:raise ValueError('Silent mixed output')
    if sys.byteorder!='little':pcm.byteswap()
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm.tobytes())
    raw=out.getvalue()
    return raw,dict(policy='PCM_RMS_DUCKING_AND_SAMPLE_PEAK_CONTROL',voice_sha256=timeline.sha(voice),music_sha256=timeline.sha(music) if music is not None else None,output_sha256=timeline.sha(raw),voice_db=voice_db,music_db=music_db,duck_db=duck_db,peak_normalization=normalize,global_gain_db=20*math.log10(scale),peak_dbfs=20*math.log10(final_peak/32767),speech_active_blocks=ducked,sample_count=count,sample_rate=rate,requires_listening_review=True)
