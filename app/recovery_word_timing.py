"""R029 offline ASR word-time suggestions; never a forced-alignment claim."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata
import wave

MAX_WORDS = 400
MAX_SCENE_MS = 60000
LANG = {'hi-IN': 'hi', 'en-IN': 'en', 'en-US': 'en'}


def model_identity(folder):
    root = Path(folder)
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():
        raise ValueError('Local model directory required')
    files = sorted(root.iterdir())
    names = {p.name for p in files}
    if not {'model.bin', 'config.json', 'tokenizer.json', 'vocabulary.json'} <= names or len(files) > 32:
        raise ValueError('Incomplete local multilingual model')
    total = 0
    digests = {}
    for path in files:
        if path.is_symlink() or not path.is_file():
            raise ValueError('Model directory must contain regular files only')
        total += path.stat().st_size
        if total > 4 * 1024**3:
            raise ValueError('Model size limit')
        with path.open('rb') as f:
            digests[path.name] = hashlib.file_digest(f, 'sha256').hexdigest()
    return hashlib.sha256(json.dumps(digests, sort_keys=True).encode()).hexdigest()


def configuration(locale):
    if locale not in LANG:
        raise ValueError('Unsupported narration locale')
    path = os.environ.get('VIRALOS_R029_MODEL', '')
    expected = os.environ.get('VIRALOS_R029_MODEL_SHA256', '')
    if len(expected) != 64 or model_identity(path) != expected:
        raise ValueError('Configured model missing or fingerprint changed')
    return path, expected, LANG[locale]


def transcribe(model, path, language):
    if language not in model.supported_languages:
        raise ValueError('Configured model does not support this language')
    segments, _ = model.transcribe(str(path), language=language, task='transcribe', word_timestamps=True,
                                   vad_filter=False, condition_on_previous_text=False, beam_size=5)
    words = []
    for segment in segments:
        if not segment.words:
            raise ValueError('Model returned speech without word timestamps')
        for w in segment.words:
            if len(words) >= MAX_WORDS:
                raise ValueError('Word count limit')
            words.append(dict(text=w.word, start=w.start, end=w.end, probability=w.probability))
    return words


def validate_words(words, scene):
    if not isinstance(words, list) or not 1 <= len(words) <= MAX_WORDS:
        raise ValueError('No bounded word timestamps returned')
    duration = scene['end_ms'] - scene['start_ms']
    if not 1 <= duration <= MAX_SCENE_MS:
        raise ValueError('Scene duration limit')
    out = []; prior = 0
    for word in words:
        text = word['text'].strip()
        start, end, prob = (word[k] for k in ('start', 'end', 'probability'))
        if not text or len(text)>120 or any(unicodedata.category(c).startswith('C') and c not in ('\u200c','\u200d') for c in text) or '-->' in text:
            raise ValueError('Invalid recognized text')
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (start,end,prob)) or not 0 <= start < end or not 0 <= prob <= 1:
            raise ValueError('Invalid model word timing')
        # Round to milliseconds; do not invent durations or clip model output.
        a,b=round(start*1000),round(end*1000)
        if a < prior or not a < b <= duration:
            raise ValueError('Model timestamps overlap or exceed measured scene')
        out.append(dict(text=text,start_ms=scene['start_ms']+a,end_ms=scene['start_ms']+b,probability=prob))
        prior=b
    return out


def suggest(words, scene):
    """Segment actual recognized word intervals, never distribute time by text length."""
    cues=[]; group=[]
    for word in words:
        if group and (len(group)>=8 or word['end_ms']-group[0]['start_ms']>4500 or word['start_ms']-group[-1]['end_ms']>700 or len(' '.join(w['text'] for w in group+[word]))>90):
            cues.append(group); group=[]
        group.append(word)
    if group:cues.append(group)
    if not 1<=len(cues)<=20:raise ValueError('Suggested captions exceed scene capacity')
    return [dict(scene_id=scene['scene_id'],start_ms=g[0]['start_ms'],end_ms=g[-1]['end_ms'],text=' '.join(w['text'] for w in g)) for g in cues]


def infer(clip, scene, locale):
    path,pin,language=configuration(locale)
    with wave.open(io.BytesIO(clip),'rb') as wav:
        if wav.getnframes()/wav.getframerate()>60:raise ValueError('Scene exceeds inference limit')
    with tempfile.TemporaryDirectory(prefix='viralos-r029-') as folder:
        audio=Path(folder)/'scene.wav'; result=Path(folder)/'words.json';audio.write_bytes(clip)
        env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1'}
        subprocess.run([sys.executable,str(Path(__file__).resolve()),path,str(audio),language,str(result)],cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120,check=True)
        if result.stat().st_size>256000:raise ValueError('Model output limit')
        words=validate_words(json.loads(result.read_bytes()),scene)
    if configuration(locale)!=(path,pin,language):raise ValueError('Model changed during inference')
    return {'engine':'FASTER_WHISPER_LOCAL_ASR','model_sha256':pin,'language':language,'words':words,'cues':suggest(words,scene),'timing':'MODEL_ESTIMATED_WORD_TIMESTAMPS_NOT_FORCED_ALIGNMENT','review_required':True,'publication_authorized':False}


def worker(model_path,audio,language,result):
    from faster_whisper import WhisperModel
    model=WhisperModel(model_path,device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,local_files_only=True)
    Path(result).write_text(json.dumps(transcribe(model,audio,language),ensure_ascii=False),encoding='utf8')


if __name__=='__main__':
    worker(*sys.argv[1:])
