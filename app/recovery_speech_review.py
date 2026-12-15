"""R030 reference-aware ASR review and non-destructive dubbed-scene preparation."""
import hashlib
import io
import json
import unicodedata
import wave
import zipfile
from . import recovery_word_timing as timing


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def normalize(token):
    return ''.join(c for c in unicodedata.normalize('NFC', token).casefold() if not unicodedata.category(c).startswith('P'))


def reference_tokens(reference):
    if not isinstance(reference, str) or not 1 <= len(reference) <= 900 or any(unicodedata.category(c).startswith('C') and c not in ('\n','\u200c','\u200d') for c in reference) or '-->' in reference:
        raise ValueError('Invalid reviewed reference text')
    tokens=reference.split()
    if not 1 <= len(tokens) <= timing.MAX_WORDS or any(not normalize(t) or len(t)>120 for t in tokens):
        raise ValueError('Unsupported reference tokenization')
    return tokens


def compare(reference, words, scene):
    """Word error rate against an owner-supplied reference, not forced alignment."""
    refs=reference_tokens(reference)
    hyp=[w['text'] for w in words]
    if not 1 <= len(hyp) <= timing.MAX_WORDS:
        raise ValueError('Invalid recognized word count')
    a,b=list(map(normalize,refs)),list(map(normalize,hyp))
    # Each cell is (distance, substitutions, deletions, insertions).
    prev=[(j,0,0,j) for j in range(len(b)+1)]
    for i,x in enumerate(a,1):
        row=[(i,0,i,0)]
        for j,y in enumerate(b,1):
            cost,s,d,ins=prev[j-1]; mismatch=int(x!=y)
            sub=(cost+mismatch,s+mismatch,d,ins)
            cost,s,d,ins=prev[j]; delete=(cost+1,s,d+1,ins)
            cost,s,d,ins=row[-1]; insert=(cost+1,s,d,ins+1)
            row.append(min(sub,delete,insert,key=lambda z:z[0]))
        prev=row
    distance,sub,delete,insert=prev[-1]
    exact=a==b and all(a)
    cues=timing.suggest([{**w,'text':t} for t,w in zip(refs,words)],scene) if exact else None
    return dict(reference_sha256=sha(reference.encode('utf8')),reference_words=len(a),recognized_words=len(b),substitutions=sub,deletions=delete,insertions=insert,word_error_rate=distance/len(a),exact_normalized_match=exact,reference_cues=cues,timing='ASR_ESTIMATES_NOT_FORCED_ALIGNMENT',review_required=True)


def dub_candidate(raw, doc, pin, index, locale, text, reviewer, note):
    """Fit an owner-supplied PCM clip into one measured scene; never cut speech."""
    if locale not in timing.LANG or locale==doc['voice']['locale'] or timing.LANG[locale]==timing.LANG[doc['voice']['locale']]:
        raise ValueError('Select a different narration language')
    reference_tokens(text)
    if type(index) is not int or not 0 <= index < len(doc['scene_timing']) or not reviewer.strip() or len(note.strip())<5:
        raise ValueError('Invalid scene or review')
    scene=doc['scene_timing'][index]; rate=doc['voice']['sample_rate']; target=scene['end_sample']-scene['start_sample']
    if not 8000<=rate<=48000 or not 0<target<=rate*60 or not 44<=len(raw)<=5760064:
        raise ValueError('Dub scene exceeds bounds')
    try:
        with wave.open(io.BytesIO(raw),'rb') as w:
            count=w.getnframes()
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())!=(1,2,rate,'NONE') or not 0<count<=target:
                raise ValueError('Use mono PCM16 at source rate, no longer than the scene')
            pcm=w.readframes(count)
    except (wave.Error,EOFError) as exc:
        raise ValueError('Invalid dub WAV') from exc
    if len(pcm)!=count*2 or not any(pcm):raise ValueError('Truncated or silent dub')
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm+b'\x00\x00'*(target-count))
    wav=out.getvalue()
    receipt=dict(schema='VIRALOS_PRIVATE_DUB_SCENE_V1',project_id=doc['project_id'],narration_receipt_sha256=pin,source_wav_sha256=doc['wav_sha256'],scene_id=scene['scene_id'],scene_index=index,target_locale=locale,reviewed_text=text,reviewer=reviewer,note=note,sample_rate=rate,source_clip_sha256=sha(raw),wav_sha256=sha(wav),start_sample=scene['start_sample'],end_sample=scene['end_sample'],spoken_samples=count,padding_samples=target-count,owner_voice_rights_attested=True,owner_listening_review_required=True,publication_authorized=False)
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
        z.writestr('dub-scene.wav',wav);z.writestr('dub-scene.json',json.dumps(receipt,ensure_ascii=False,sort_keys=True,separators=(',',':')))
    return archive.getvalue()
