"""R006 bounded local speech for reviewed fresh scenes; never authorizes publishing."""
import hashlib
import io
import json
import os
import re
import unicodedata
from pathlib import Path
import subprocess
import tempfile
import threading
import time
import wave
from fastapi import Response
from pydantic import StrictBool, StrictInt, Field
from . import db, recovery_research as r, recovery_scenes as scenes, local_jobs

SLOT=threading.BoundedSemaphore(1)


class Generate(r.Command):
    voice_rights_confirmed: StrictBool


class Correction(Generate):
    scene_index: StrictInt = Field(ge=0, le=99)
    corrected_spoken_text: str = Field(min_length=1, max_length=900)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def profile(locale,engine):
    """Optional trusted administrator file; canonical settings are approval-bound."""
    value=os.getenv('VIRALOS_R018_VOICE_PROFILE_'+locale.replace('-','_').upper())
    if not value:return None
    try:
        path=Path(value)
        if not path.is_absolute() or not path.is_file():raise ValueError()
        with path.open('rb') as f:raw=f.read(16385)
        if len(raw)>16384:raise ValueError()
        def unique(pairs):
            result={}
            for k,v in pairs:
                if k in result:raise ValueError()
                result[k]=v
            return result
        data=json.loads(raw,object_pairs_hook=unique)
        if not isinstance(data,dict) or data.get('locale')!=locale or set(data)-{'locale','speed_wpm','pitch','variant','pronunciations'}:raise ValueError()
        rules=data.get('pronunciations',{})
        if not isinstance(rules,dict) or len(rules)>32:raise ValueError()
        for key,val in rules.items():
            if any(not isinstance(x,str) or not 1<=len(x)<=80 or x!=x.strip() or any(unicodedata.category(ch).startswith('C') or ch in '\r\n\t' for ch in x) for x in (key,val)):raise ValueError()
        controls={k:data[k] for k in ('speed_wpm','pitch','variant') if k in data}
        if engine=='PIPER_LOCAL_DRAFT' and controls:raise ValueError()
        if 'speed_wpm' in controls and (type(controls['speed_wpm']) is not int or not 100<=controls['speed_wpm']<=220):raise ValueError()
        if 'pitch' in controls and (type(controls['pitch']) is not int or not 20<=controls['pitch']<=80):raise ValueError()
        if 'variant' in controls and controls['variant'] not in ('m1','m2','f1','f2'):raise ValueError()
        return {'profile_sha256':sha(raw),'pronunciations':rules,**controls}
    except (OSError,ValueError,TypeError,UnicodeError):raise ValueError('INVALID_LOCAL_VOICE_PROFILE') from None


def configured(paths,voice):
    settings=profile(voice['locale'],voice['engine'])
    return paths,({**voice,'voice_profile':settings} if settings is not None else voice)


def spoken(text,rules):
    # Literal, case-sensitive, one pass; marks count as part of a word in Hindi.
    if not rules:return text
    def word(ch):return unicodedata.category(ch)[0] in 'LMN' or ch=='_'
    pattern=re.compile('|'.join(re.escape(k) for k in sorted(rules,key=lambda k:(-len(k),k))))
    def replace(m):
        a,b=m.span()
        if (a and word(text[a-1]) and word(text[a])) or (b<len(text) and word(text[b-1]) and word(text[b])):return m[0]
        return rules[m[0]]
    result=pattern.sub(replace,text)
    if len(result)>900:raise ValueError('SPOKEN_SCENE_TOO_LONG')
    return result


def speech_plan(voice,records):
    rules=voice.get('voice_profile',{}).get('pronunciations',{})
    return [{'scene_id':row['scene_id'],'original_text':text,'spoken_text':spoken(text,rules)} for row in records for text in [json.loads(row['spec_json'])['text']]]


def config(locale):
    from . import localized_narration as original
    if os.getenv('VIRALOS_R006_ENGINE')=='piper':
        paths,voice=original.config(locale)
        return configured(paths,{**voice,'engine':'PIPER_LOCAL_DRAFT'})
    if os.getenv('VIRALOS_R006_ENGINE')!='espeak':raise ValueError('LOCAL_NARRATION_DISABLED')
    path=Path(os.getenv('VIRALOS_R006_ESPEAK',''))
    if not path.is_absolute() or not path.is_file() or not os.access(path,os.X_OK):raise ValueError('LOCAL_ESPEAK_EXECUTABLE_REQUIRED')
    path=path.resolve();voice={'hi-IN':'hi','en-US':'en-us','en-IN':'en'}[locale]
    return configured((path,),{'engine':'ESPEAK_ROBOTIC_PREVIEW','locale':locale,'voice':voice,'sample_rate':22050,'executable_sha256':original.file_hash(path,128*1024*1024),'accent_verified':False})


def synthesize(paths,voice,records):
    if 'voice_profile' not in voice:return _synthesize(paths,voice,records)
    from . import localized_narration as original
    plan=speech_plan(voice,records)
    revised=[{**row,'spec_json':r.canon({**json.loads(row['spec_json']),'text':item['spoken_text']})} for row,item in zip(records,plan)]
    wav,_,timing,frames=_synthesize(paths,voice,revised)
    cues=[]
    for i,(t,item) in enumerate(zip(timing,plan)):
        t['spoken_text_sha256']=r.sha(item['spoken_text']);t['text_sha256']=r.sha(item['original_text'])
        cues.append(f"{i+1}\n{original.stamp(t['start_ms'])} --> {original.stamp(t['end_ms'])}\n"+' '.join(item['original_text'].split())+'\n')
    return wav,('\n'.join(cues)+'\n').encode('utf8'),timing,frames


def _synthesize(paths,voice,records):
    from . import localized_narration as original
    if voice['engine']=='PIPER_LOCAL_DRAFT':return original.synthesize(paths,voice,records)
    controls=voice.get('voice_profile',{});name=voice['voice']+('+'+controls['variant'] if 'variant' in controls else '')
    args=['-v',name,'-s',str(controls.get('speed_wpm',150))]
    if 'pitch' in controls:args+=['-p',str(controls['pitch'])]
    parts=[];timing=[];cues=[];frames=0;rate=voice['sample_rate'];deadline=time.monotonic()+120
    with tempfile.TemporaryDirectory(prefix='viralos-r006-') as folder:
        for i,row in enumerate(records):
            text=json.loads(row['spec_json'])['text'];out=Path(folder)/f'{i}.wav';remaining=deadline-time.monotonic()
            if remaining<=0:raise ValueError('NARRATION_TIME_LIMIT')
            subprocess.run([str(paths[0]),*args,'-w',str(out),'--stdin'],input=text.encode('utf8'),cwd=folder,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=min(20,remaining),check=True)
            pcm,count=original.read_pcm(out,rate);start=frames*1000//rate;frames+=count;end=frames*1000//rate
            if frames>rate*300 or frames*2+44>original.MAX_WAV:raise ValueError('TOTAL_AUDIO_LIMIT')
            parts.append(pcm);timing.append({'scene_id':row['scene_id'],'order_index':i,'start_sample':frames-count,'end_sample':frames,'start_ms':start,'end_ms':end,'duration_ms':end-start,'text_sha256':r.sha(text),'pcm_sha256':sha(pcm)})
            cues.append(f'{i+1}\n{original.stamp(start)} --> {original.stamp(end)}\n'+ ' '.join(text.split())+'\n')
    out=io.BytesIO()
    with wave.open(out,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(b''.join(parts))
    return out.getvalue(), ('\n'.join(cues)+'\n').encode('utf8'),timing,frames


def source(c,pid):
    v,_=scenes.inspect(c,pid)
    if not v['scenes']:r.fail('Save reviewed scenes before narration')
    return v


def saved(c,pid,v):
    row=db.one(c,'SELECT * FROM recovery_fresh_narration WHERE project_id=?',(pid,))
    if not row:return None,None
    try:
        doc=json.loads(row['receipt_json'])
        if (r.sha(row['receipt_json'])!=row['receipt_sha256'] or doc['scene_snapshot_sha256']!=v['snapshot_sha256'] or doc['project_id']!=pid or doc['publication_authorized'] is not False or sha(row['wav'])!=doc['wav_sha256'] or sha(row['captions'])!=doc['captions_sha256']):raise ValueError('binding')
    except (ValueError,TypeError,KeyError):r.fail('Narration integrity or source snapshot changed')
    return row,doc


def inspect(pid):
    with db.read() as c:
        c.execute('BEGIN');v=source(c,pid);row,doc=saved(c,pid,v)
        if doc:return {'result':doc,'receipt_sha256':row['receipt_sha256'],'blockers':['ALREADY_GENERATED'],'publication_authorized':False}
        try:
            _,voice=config(v['locale']);plan=speech_plan(voice,v['scenes']) if 'voice_profile' in voice else None
        except (ValueError,OSError,TypeError) as exc:return {'result':None,'blockers':[str(exc) if isinstance(exc,ValueError) else 'LOCAL_VOICE_CONFIGURATION_INVALID'],'publication_authorized':False}
        return {'result':None,'voice':voice,**({'speech_plan':plan} if plan is not None else {}),'snapshot_sha256':r.sha(r.canon([v['snapshot_sha256'],voice])),'blockers':[],'publication_authorized':False}


def generate(pid,b,*,job_binding=None):
    if not b.owner_confirmed or not b.voice_rights_confirmed or not b.reviewer.strip() or len(b.note.strip())<5:r.fail('Explicit owner and local voice rights confirmation required')
    if not SLOT.acquire(blocking=False):r.fail('Local narration capacity busy')
    try:
        with db.read() as c:
            c.execute('BEGIN');v=source(c,pid)
            if saved(c,pid,v)[0]:r.fail('Narration already generated')
            try:paths,voice=config(v['locale'])
            except (ValueError,OSError,TypeError):r.fail('Local voice configuration unavailable')
            if b.expected_snapshot_sha256!=r.sha(r.canon([v['snapshot_sha256'],voice])):r.fail('Narration input changed; inspect again')
        try:
            wav,captions,timing,frames=synthesize(paths,voice,v['scenes'])
            if config(v['locale'])!=(paths,voice):raise ValueError('VOICE_CHANGED')
        except (ValueError,OSError,subprocess.SubprocessError,wave.Error,EOFError,TypeError):r.fail('Local narration failed; no output committed')
        doc={'project_id':pid,'scene_snapshot_sha256':v['snapshot_sha256'],'voice':voice,'wav_sha256':sha(wav),'captions_sha256':sha(captions),'scene_timing':timing,'sample_count':frames,'duration_ms':frames*1000//voice['sample_rate'],'timing':'MEASURED_SCENE_PCM_NOT_WORD_ALIGNED','reviewer':b.reviewer,'note':b.note,'owner_voice_rights_attested':True,'owner_listening_review_required':True,'publication_authorized':False}
        if job_binding:doc.update(job_binding)
        with db.transaction() as c:
            fresh=source(c,pid)
            if fresh['snapshot_sha256']!=v['snapshot_sha256'] or saved(c,pid,fresh)[0]:r.fail('Scene input changed or narration already generated')
            raw=r.canon(doc);c.execute('INSERT INTO recovery_fresh_narration VALUES(?,?,?,?,?,?)',(pid,raw,r.sha(raw),wav,captions,local_jobs.now()))
        return doc
    finally:SLOT.release()


def correction_candidate(pid,b):
    from . import recovery_narration_correction as correction
    if not b.owner_confirmed or not b.voice_rights_confirmed or not b.reviewer.strip() or len(b.note.strip())<5:
        r.fail('Explicit owner and local voice rights confirmation required')
    if not SLOT.acquire(blocking=False):r.fail('Local narration capacity busy')
    try:
        with db.read() as c:
            c.execute('BEGIN');v=source(c,pid);row,doc=saved(c,pid,v)
            if not row or row['receipt_sha256']!=b.expected_snapshot_sha256:r.fail('Narration changed; inspect again')
            if not 0<=b.scene_index<len(v['scenes']):r.fail('Unknown scene')
        try:
            text=correction.validate_spoken(b.corrected_spoken_text)
            paths,voice=config(v['locale'])
            if voice!=doc['voice']:raise ValueError('VOICE_CHANGED')
            scene=v['scenes'][b.scene_index]
            replacement={**scene,'spec_json':r.canon({**json.loads(scene['spec_json']),'text':text})}
            # Exact reviewed correction, not a second pass through pronunciation rules.
            wav,_,_,_=_synthesize(paths,voice,[replacement])
            if config(v['locale'])!=(paths,voice):raise ValueError('VOICE_CHANGED')
            result=correction.build(row['wav'],doc,row['receipt_sha256'],v['scenes'],b.scene_index,text,wav,b.reviewer,b.note)
            from . import recovery_caption_delivery as captions
            result=captions.preserve(result,doc,row['captions'],row['receipt_sha256'])
        except (ValueError,OSError,subprocess.SubprocessError,wave.Error,EOFError,TypeError,KeyError):r.fail('Correction failed; no active narration changed')
        with db.read() as c:
            c.execute('BEGIN');fresh=source(c,pid);current,_=saved(c,pid,fresh)
            if not current or current['receipt_sha256']!=b.expected_snapshot_sha256:r.fail('Narration changed; discard candidate')
        return result
    finally:SLOT.release()


def register(app):
    root='/api/recovery/projects/{project_id}/narration'
    @app.get(root)
    def get(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store';return inspect(project_id)
    @app.post(root,status_code=201)
    def post(project_id:str,body:Generate,response:Response):
        from .recovery_production_jobs import worker_lock
        response.headers['Cache-Control']='no-store'
        with worker_lock():return generate(project_id,body)
    @app.post(root+'/correction-candidate')
    def correct(project_id:str,body:Correction):
        from .recovery_production_jobs import worker_lock
        with worker_lock():raw=correction_candidate(project_id,body)
        return Response(raw,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="narration-correction.zip"'})

    @app.get(root+'/scenes/{wav_sha256}/{index}/audio')
    def audition(project_id:str,wav_sha256:str,index:int):
        from .recovery_scene_audio import scene_clip
        with db.read() as c:
            c.execute('BEGIN');row,doc=saved(c,project_id,source(c,project_id))
            if not row:r.fail('Narration not found',404)
            if wav_sha256!=doc['wav_sha256']:r.fail('Narration changed; inspect again')
            try:raw=scene_clip(row['wav'],doc,index)
            except ValueError:r.fail('Scene audio unavailable; inspect narration integrity')
        return Response(raw,media_type='audio/wav',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

    @app.get(root+'/{asset}')
    def download(project_id:str,asset:str):
        if asset not in ('narration.wav','captions.srt'):r.fail('Unknown narration asset',404)
        with db.read() as c:
            c.execute('BEGIN');row,doc=saved(c,project_id,source(c,project_id))
            if not row:r.fail('Narration not found',404)
            return Response(row['wav' if asset=='narration.wav' else 'captions'],media_type='audio/wav' if asset=='narration.wav' else 'application/x-subrip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':f'attachment; filename="{asset}"'})
