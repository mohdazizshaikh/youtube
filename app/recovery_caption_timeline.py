"""R025 measured-scene caption editing, without pretending to align words."""
import hashlib
import html
import re
import unicodedata


LIMIT = 100000
STAMP = re.compile(r'(\d{2}):(\d{2}):(\d{2}),(\d{3})', re.ASCII)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_stamp(value):
    m = STAMP.fullmatch(value)
    if not m:
        raise ValueError('Invalid caption timestamp')
    h, minute, sec, ms = map(int, m.groups())
    if minute >= 60 or sec >= 60:
        raise ValueError('Invalid caption timestamp')
    return ((h*60+minute)*60+sec)*1000+ms


def stamp(ms, sep=','):
    seconds, milli = divmod(ms,1000)
    minutes, sec = divmod(seconds,60)
    hour, minute = divmod(minutes,60)
    return f'{hour:02}:{minute:02}:{sec:02}{sep}{milli:03}'


def scene_bounds(doc):
    rate, total = doc['voice']['sample_rate'],doc['sample_count']
    timing=doc['scene_timing']
    if type(rate) is not int or not 8000<=rate<=48000 or type(total) is not int or not 0<total<=rate*300 or not 1<=len(timing)<=100:
        raise ValueError('Invalid measured scene bounds')
    cursor=0; result=[]; ids=set()
    for i,t in enumerate(timing):
        start,end=t['start_sample'],t['end_sample']; sid=t['scene_id']
        if not isinstance(sid,str) or not sid or sid in ids or type(start) is not int or type(end) is not int or start!=cursor or not start<end<=total or t['order_index']!=i:
            raise ValueError('Invalid measured scene order')
        a,b=start*1000//rate,end*1000//rate
        if b<=a or (t['start_ms'],t['end_ms'],t['duration_ms'])!=(a,b,b-a):
            raise ValueError('Invalid measured scene milliseconds')
        result.append(dict(scene_id=sid,start_ms=a,end_ms=b));ids.add(sid);cursor=end
    if cursor!=total or doc['duration_ms']!=total*1000//rate:
        raise ValueError('Incomplete measured scene bounds')
    return result


MAX_CUES = 500
MAX_PER_SCENE = 20


def validate(doc,cues):
    bounds=scene_bounds(doc)
    by_id={s['scene_id']:s for s in bounds}
    if not isinstance(cues,list) or not len(bounds)<=len(cues)<=MAX_CUES:
        raise ValueError('Invalid caption cue count')
    counts={sid:0 for sid in by_id}; prior_end=0
    for cue in cues:
        a,b,text=cue['start_ms'],cue['end_ms'],cue['text']
        scene=by_id.get(cue['scene_id'])
        if scene is None or type(a) is not int or type(b) is not int or not scene['start_ms']<=a<b<=scene['end_ms'] or a<prior_end:
            raise ValueError('Caption must remain within its measured scene without overlap')
        counts[cue['scene_id']]+=1; prior_end=b
        if not isinstance(text,str) or not 1<=len(text)<=900 or text!=text.strip() or any(unicodedata.category(ch).startswith('C') and ch not in ('\n','\u200c','\u200d') for ch in text) or any(not line.strip() for line in text.split('\n')) or '-->' in text:
            raise ValueError('Invalid caption text')
    if any(not 1<=count<=MAX_PER_SCENE for count in counts.values()):
        raise ValueError('Each scene needs 1–20 cues')
    return bounds


def read_srt(doc,raw):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=LIMIT or sha(raw)!=doc['captions_sha256']:
        raise ValueError('Caption integrity changed')
    try:
        blocks=raw.decode('utf8').replace('\r\n','\n').strip('\n').split('\n\n')
        bounds=scene_bounds(doc); cues=[]; scene_index=0
        if not len(bounds)<=len(blocks)<=MAX_CUES:raise ValueError('Unsupported cue count')
        for i,block in enumerate(blocks):
            lines=block.split('\n')
            if len(lines)<3 or lines[0]!=str(i+1):raise ValueError('Invalid cue order')
            start,end=map(parse_stamp,lines[1].split(' --> '))
            while scene_index<len(bounds) and start>=bounds[scene_index]['end_ms']:scene_index+=1
            if scene_index==len(bounds):raise ValueError('Cue outside scenes')
            cues.append(dict(scene_id=bounds[scene_index]['scene_id'],start_ms=start,end_ms=end,text='\n'.join(lines[2:])))
        validate(doc,cues)
        return cues
    except (UnicodeError,KeyError,TypeError) as exc:
        raise ValueError('Invalid saved caption format') from exc


def encode(doc,cues,*,vtt=False):
    validate(doc,cues)
    sep='.' if vtt else ','
    parts=[]
    for i,cue in enumerate(cues):
        # WebVTT treats tags/entities specially; escape arbitrary reviewed text.
        text=html.escape(cue['text'],quote=False) if vtt else cue['text']
        parts.append(f'{i+1}\n{stamp(cue["start_ms"],sep)} --> {stamp(cue["end_ms"],sep)}\n{text}\n')
    raw=(('WEBVTT\n\n' if vtt else '')+'\n'.join(parts)+'\n').encode('utf8')
    if len(raw)>LIMIT:raise ValueError('Caption output size limit')
    return raw


def revision(doc,old_pin,old_srt,cues,reviewer,note,confirmed):
    if confirmed is not True or not reviewer.strip() or len(note.strip())<5:
        raise ValueError('Explicit caption review required')
    previous=read_srt(doc,old_srt)
    if previous==cues:raise ValueError('No caption changes')
    raw=encode(doc,cues)
    # Keep all measured audio and voice metadata; do not carry old production job identity.
    new={k:doc[k] for k in ('project_id','scene_snapshot_sha256','voice','wav_sha256','scene_timing','sample_count','duration_ms','timing','owner_voice_rights_attested','owner_listening_review_required')}
    if 'owner_listening_attested' in doc:new['owner_listening_attested']=doc['owner_listening_attested']
    new.update(captions_sha256=sha(raw),reviewer=reviewer,note=note,publication_authorized=False,supersedes_receipt_sha256=old_pin,caption_revision=True,caption_timing='OWNER_EDITED_WITHIN_MEASURED_SCENES_NOT_WORD_ALIGNED')
    return new,raw
