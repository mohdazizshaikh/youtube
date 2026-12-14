"""Explicit, bounded Pexels acquisition. No automatic publication or licence inference."""
import base64
import http.client
import os
import ssl
import time
from typing import Literal
from urllib.parse import urlencode, urlsplit
from pydantic import Field, StrictBool
from fastapi import Response
from . import db, recovery_research as r, recovery_stock as s, recovery_visuals as v, recovery_narration as n


class Search(r.Command):
    scene_id: str = Field(min_length=1, max_length=100)
    kind: Literal['IMAGE', 'VIDEO']
    query: str = Field(min_length=3, max_length=160)
    allow_network: StrictBool


class Acquire(r.Command):
    scene_id: str = Field(min_length=1, max_length=100)
    discovery_id: str = Field(min_length=1, max_length=100)
    discovery_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    result_id: int = Field(strict=True, gt=0, le=2**53-1)
    allow_network: StrictBool
    owner_reviewed_provider_and_licence: StrictBool


def enabled(b):
    v.approved(b)
    if not b.allow_network or os.getenv('VIRALOS_R010_ENABLE_PEXELS') != '1':
        r.fail('Explicit Pexels network opt-in required')


def fetch(address, limit, types, key=None):
    """TLS, fixed HTTPS hosts, no proxies, no redirects, bounded response bytes."""
    p=urlsplit(address)
    hosts={'api.pexels.com'} if key is not None else {'images.pexels.com','videos.pexels.com'}
    if p.scheme!='https' or p.netloc not in hosts or p.fragment or '\\' in address or any(x.isspace() for x in address):
        r.fail('Unsupported provider request',422)
    conn=http.client.HTTPSConnection(p.netloc,timeout=8,context=ssl.create_default_context())
    deadline=time.monotonic()+25
    try:
        headers={'Accept':', '.join(types),'Accept-Encoding':'identity','User-Agent':'ViralOS/1.0'}
        if key is not None:headers['Authorization']=key
        conn.request('GET',p.path+('?' + p.query if p.query else ''),headers=headers)
        response=conn.getresponse()
        if response.status!=200 or response.getheader('Content-Type','').split(';')[0].strip().lower() not in types or response.getheader('Content-Encoding','identity').lower()!='identity':
            raise ValueError('Unexpected provider response')
        length=response.getheader('Content-Length')
        if length is not None and not 0<int(length)<=limit:raise ValueError('Provider response exceeds limit')
        data=bytearray()
        while True:
            if time.monotonic()>deadline:raise TimeoutError()
            chunk=response.read1(min(65536,limit+1-len(data)))
            if not chunk:break
            data.extend(chunk)
            if len(data)>limit:raise ValueError('Provider response exceeds limit')
        if not data or (length is not None and len(data)!=int(length)):raise ValueError('Incomplete provider response')
        return bytes(data)
    except (OSError,ValueError,http.client.HTTPException):
        r.fail('Pexels request failed or exceeded local limits',502)
    finally:conn.close()


def search(pid,b):
    enabled(b)
    try:q=s.clean(b.query,160)
    except ValueError:r.fail('Invalid search query',422)
    if len(q)<3:r.fail('Invalid search query',422)
    key=os.getenv('VIRALOS_PEXELS_API_KEY','')
    if not key or len(key)>512 or not key.isascii() or any(c.isspace() or ord(c)<33 or ord(c)>126 for c in key):r.fail('Configure a valid local Pexels API key')
    with db.read() as c:
        c.execute('BEGIN');view,_,_,_,_=v.state(c,pid)
        if view['snapshot_sha256']!=b.expected_snapshot_sha256 or b.scene_id not in view['missing_scene_ids'] or view['draft']:r.fail('Current unassigned scene required')
        if c.execute('SELECT count(*) FROM recovery_stock_discoveries WHERE project_id=?',(pid,)).fetchone()[0]>=s.MAX_HISTORY:r.fail('Discovery history limit reached')
    endpoint='/v1/search' if b.kind=='IMAGE' else '/v1/videos/search'
    raw=fetch('https://api.pexels.com'+endpoint+'?'+urlencode({'query':q,'orientation':'portrait' if view['format']=='SHORT' else 'landscape','per_page':12}),262144,('application/json',),key)
    try:text=raw.decode('utf8')
    except UnicodeError:r.fail('Invalid provider JSON encoding',502)
    return s.discover(pid,s.Discover(**b.model_dump(exclude={'allow_network'}),provider_json=text),live=True)


def selection(c,pid,b,narr):
    row=db.one(c,'SELECT * FROM recovery_stock_discoveries WHERE project_id=? AND scene_id=? AND discovery_id=?',(pid,b.scene_id,b.discovery_id))
    if not row:r.fail('Discovery not found',404)
    d=s.checked(row);item=next((x for x in d['results'] if x['result_id']==b.result_id),None)
    if d['outbound_network_request_performed'] is not True or d['record_sha256']!=b.discovery_sha256 or d['narration_sha256']!=narr['receipt_sha256'] or not item:r.fail('Current live provider discovery required')
    return item


def acquire(pid,b):
    enabled(b)
    if not b.owner_reviewed_provider_and_licence:r.fail('Review selected provider page and licence first')
    with db.read() as c:
        c.execute('BEGIN');view,narr,_,_,_=v.state(c,pid)
        if view['snapshot_sha256']!=b.expected_snapshot_sha256 or b.scene_id not in view['missing_scene_ids'] or view['draft']:r.fail('Current unassigned scene required')
        item=selection(c,pid,b,narr)
    kind=item['kind']
    try:address=s.url(item['media_url'], 'images.pexels.com' if kind=='IMAGE' else 'videos.pexels.com', '/photos/' if kind=='IMAGE' else '/video-files/')
    except ValueError:r.fail('Invalid selected media URL')
    raw=fetch(address,v.LIMIT,('image/jpeg','image/png') if kind=='IMAGE' else ('video/mp4',))
    payload=v.Assign(**b.model_dump(exclude={'allow_network','discovery_id','discovery_sha256','result_id','owner_reviewed_provider_and_licence'}),kind=kind,media_base64=base64.b64encode(raw).decode('ascii'),attribution=f"Pexels — {item['creator']} — {item['landing_url']}"[:500],rights_basis='OWNER_LICENSED',rights_confirmed=True)
    def bind(c,narr):
        if selection(c,pid,b,narr)!=item:r.fail('Discovery selection changed')
        return dict(discovery_id=b.discovery_id,discovery_sha256=b.discovery_sha256,provider='PEXELS',result=item,owner_reviewed_provider_and_licence=True,owner_attested_local_bytes_match=False,local_bytes_provider_match_verified=False,downloaded_from_selected_url=True,download_sha256=n.sha(raw),download_url=address)
    return v.assign(pid,payload,stock_binding=bind)


def register(app):
    root='/api/recovery/projects/{project_id}/stock'
    @app.post(root+'/live-search',status_code=201)
    def find(project_id:str,body:Search,response:Response):
        response.headers['Cache-Control']='no-store';return search(project_id,body)
    @app.post(root+'/live-acquire',status_code=201)
    def get_media(project_id:str,body:Acquire,response:Response):
        response.headers['Cache-Control']='no-store';return acquire(project_id,body)
