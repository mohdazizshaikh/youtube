"""R009: offline Pexels result intake, ranked scene suggestions and reviewed local acquisition."""
import json
import math
import unicodedata
from typing import Literal
from urllib.parse import urlsplit
from fastapi import Response
from pydantic import Field, StrictBool
from . import db, local_jobs, recovery_research as r, recovery_narration as n, recovery_visuals as v

LICENCE = 'https://www.pexels.com/license/'
MAX_HISTORY = 24


class Discover(r.Command):
    replace_existing: StrictBool = False
    scene_id: str = Field(min_length=1, max_length=100)
    kind: Literal['IMAGE', 'VIDEO']
    query: str = Field(min_length=3, max_length=160)
    provider_json: str = Field(min_length=2, max_length=262144)


class Select(v.Assign):
    replace_existing: StrictBool = False
    discovery_id: str = Field(min_length=1, max_length=100)
    discovery_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    result_id: int = Field(strict=True, gt=0, le=2**53-1)
    owner_reviewed_provider_and_licence: StrictBool
    owner_attested_local_bytes_match: StrictBool


def clean(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value)>limit or any(unicodedata.category(c)=='Cc' for c in value):
        raise ValueError('Invalid provider text')
    return value.strip()


def url(value, host, prefix):
    value=clean(value,2000); p=urlsplit(value)
    if p.scheme!='https' or p.netloc!=host or not p.path.startswith(prefix) or p.fragment or '\\' in value or any(c.isspace() for c in value):
        raise ValueError('Invalid provider URL')
    return value


def integer(value, low, high):
    if type(value) is not int or not low<=value<=high:raise ValueError('Invalid provider number')
    return value


def tokens(text):
    normalized=unicodedata.normalize('NFKC',text).casefold()
    return set(''.join(ch if unicodedata.category(ch)[0] in 'LMN' else ' ' for ch in normalized).split())


def parse(raw, kind, query, scene_text, fmt, duration_ms):
    """Metadata is untrusted; no URL is fetched. Score is a heuristic, not factual relevance."""
    try:
        if len(raw.encode('utf8'))>262144:raise ValueError()
        rows=json.loads(raw)['photos' if kind=='IMAGE' else 'videos']
        if not isinstance(rows,list) or len(rows)>24:raise ValueError()
    except (ValueError,KeyError,TypeError,RecursionError,UnicodeError):r.fail('Invalid bounded Pexels result document',422)
    out=[];seen=set();scene=tokens(scene_text);search=tokens(query);ratio=9/16 if fmt=='SHORT' else 16/9
    for row in rows:
        try:
            rid=integer(row['id'],1,2**53-1)
            if rid in seen:continue
            if kind=='IMAGE':
                w=integer(row['width'],16,20000);h=integer(row['height'],16,20000)
                landing=url(row['url'],'www.pexels.com','/photo/')
                creator=clean(row['photographer'],300);profile=url(row['photographer_url'],'www.pexels.com','/@')
                media=url(row['src']['medium'],'images.pexels.com','/photos/')
                description=clean(row.get('alt') or 'Unlabelled photo',500);seconds=None
            else:
                # Same bounded provider/CDN contract as the recovered stock video parser.
                seconds=integer(row['duration'],1,15);landing=url(row['url'],'www.pexels.com','/video/')
                creator=clean(row['user']['name'],300);profile=url(row['user']['url'],'www.pexels.com','/@')
                variants=[];files=row['video_files']
                if not isinstance(files,list) or len(files)>50:continue
                for f in files:
                    try:
                        if f['file_type']!='video/mp4' or f['quality'] not in ('sd','hd'):continue
                        fw=integer(f['width'],16,1920);fh=integer(f['height'],16,1920);fid=integer(f['id'],1,2**53-1)
                        link=url(f['link'],'videos.pexels.com','/video-files/')
                        if not urlsplit(link).path.endswith('.mp4'):continue
                        size=f.get('file_size')
                        if size is not None:integer(size,1,v.LIMIT)
                        variants.append((fw*fh,fid,fw,fh,link))
                    except (ValueError,KeyError,TypeError):continue
                if not variants:continue
                _,_,w,h,media=min(variants);description=urlsplit(landing).path.rstrip('/').rsplit('/',1)[-1].replace('-',' ')
            words=tokens(description);overlap=len(words & scene);query_hits=len(words & search)
            orientation=max(0,30-round(20*abs(math.log((w/h)/ratio))))
            timing=0 if seconds is None else min(10,round(seconds*10000/max(1,duration_ms)))
            score=10*overlap+5*query_hits+orientation+timing
            out.append(dict(result_id=rid,kind=kind,landing_url=landing,creator=creator,creator_url=profile,media_url=media,reported_licence_url=LICENCE,width=w,height=h,duration_seconds=seconds,description=description,score=score,scene_token_matches=overlap,query_token_matches=query_hits));seen.add(rid)
        except (ValueError,KeyError,TypeError,AttributeError,OverflowError):continue
    return sorted(out,key=lambda x:(-x['score'],x['result_id']))[:12]


def checked(row):
    try:
        d=json.loads(row['record_json'])
        if r.sha(row['record_json'])!=row['record_sha256'] or any(d[k]!=row[k] for k in ('project_id','scene_id','discovery_id')) or d['publication_authorized'] is not False or d['licence_independently_verified'] is not False:raise ValueError()
        return {**d,'record_sha256':row['record_sha256']}
    except (ValueError,KeyError,TypeError):r.fail('Stock discovery integrity failure')


def check_scene(view,b):
    missing = b.scene_id in view['missing_scene_ids']
    assigned = any(a['scene_id']==b.scene_id for a in view['assets'])
    if view['snapshot_sha256']!=b.expected_snapshot_sha256 or not (assigned if b.replace_existing else missing and not view['draft']):
        r.fail('Current scene and explicit assignment/replacement mode required')


def discover(pid,b,*,live=False):
    v.approved(b)
    try:q=clean(b.query,160)
    except ValueError:r.fail('Invalid search query',422)
    if len(q)<3:r.fail('Invalid search query',422)
    with db.transaction() as c:
        view,narr,_,_,_=v.state(c,pid)
        check_scene(view,b)
        if c.execute('SELECT count(*) FROM recovery_stock_discoveries WHERE project_id=?',(pid,)).fetchone()[0]>=MAX_HISTORY:r.fail('Discovery history limit reached')
        scene=next(s for s in n.source(c,pid)['scenes'] if s['scene_id']==b.scene_id)
        timing=next(s for s in view['scenes'] if s['scene_id']==b.scene_id)
        results=parse(b.provider_json,b.kind,q,json.loads(scene['spec_json'])['text'],view['format'],timing['duration_ms'])
        d=dict(discovery_id=r.uid(),project_id=pid,scene_id=b.scene_id,narration_sha256=narr['receipt_sha256'],provider='PEXELS',query=q,kind=b.kind,provider_response_sha256=r.sha(b.provider_json),results=results,reviewer=b.reviewer,note=b.note,created_at=local_jobs.now(),licence_independently_verified=False,outbound_network_request_performed=live,publication_authorized=False)
        text=r.canon(d);h=r.sha(text);c.execute('INSERT INTO recovery_stock_discoveries VALUES(?,?,?,?,?)',(pid,b.scene_id,d['discovery_id'],text,h));return {**d,'record_sha256':h}


def select(pid,b):
    if not b.owner_reviewed_provider_and_licence or not b.owner_attested_local_bytes_match or b.rights_basis!='OWNER_LICENSED':r.fail('Review provider source and licence before assigning local bytes')
    def bind(c,narr):
        row=db.one(c,'SELECT * FROM recovery_stock_discoveries WHERE project_id=? AND scene_id=? AND discovery_id=?',(pid,b.scene_id,b.discovery_id))
        if not row:r.fail('Discovery not found',404)
        d=checked(row);item=next((x for x in d['results'] if x['result_id']==b.result_id),None)
        if d['record_sha256']!=b.discovery_sha256 or d['narration_sha256']!=narr['receipt_sha256'] or not item or item['kind']!=b.kind:r.fail('Discovery selection changed')
        return {'discovery_id':b.discovery_id,'discovery_sha256':b.discovery_sha256,'provider':'PEXELS','result':item,'owner_reviewed_provider_and_licence':True,'owner_attested_local_bytes_match':True,'local_bytes_provider_match_verified':False}
    return v.assign(pid,b,stock_binding=bind,replace=b.replace_existing)


def verify_provenance(c, doc):
    """Recheck the selected discovery on every visual-state read, including render."""
    p=doc.get('stock_provenance')
    if p is None:return
    try:
        row=db.one(c,'SELECT * FROM recovery_stock_discoveries WHERE project_id=? AND scene_id=? AND discovery_id=?',(doc['project_id'],doc['scene_id'],p['discovery_id']))
        if not row:raise ValueError()
        d=checked(row)
        if (d['record_sha256']!=p['discovery_sha256'] or d['narration_sha256']!=doc['narration_sha256'] or p['provider']!='PEXELS' or p['result'] not in d['results'] or p['result']['kind']!=doc['kind'] or doc['rights_basis']!='OWNER_LICENSED' or p['owner_reviewed_provider_and_licence'] is not True or p['local_bytes_provider_match_verified'] is not False):raise ValueError()
        if p.get('downloaded_from_selected_url') is True:
            if d['outbound_network_request_performed'] is not True or p['download_url']!=p['result']['media_url'] or p['download_sha256']!=doc['media_sha256'] or p['owner_attested_local_bytes_match'] is not False:raise ValueError()
        elif p['owner_attested_local_bytes_match'] is not True:raise ValueError()
    except (ValueError,KeyError,TypeError):r.fail('Visual stock provenance changed')


def register(app):
    root='/api/recovery/projects/{project_id}/stock'
    @app.get(root)
    def history(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            c.execute('BEGIN');view,narr,_,_,_=v.state(c,project_id)
            records=[checked(x) for x in db.many(c,'SELECT * FROM recovery_stock_discoveries WHERE project_id=? ORDER BY rowid DESC',(project_id,))]
            return {'snapshot_sha256':view['snapshot_sha256'],'discoveries':[x for x in records if x['narration_sha256']==narr['receipt_sha256']],'publication_authorized':False}
    @app.post(root,status_code=201)
    def post(project_id:str,body:Discover,response:Response):
        response.headers['Cache-Control']='no-store';return discover(project_id,body)
    @app.post(root+'/select',status_code=201)
    def acquire(project_id:str,body:Select,response:Response):
        response.headers['Cache-Control']='no-store';return select(project_id,body)
