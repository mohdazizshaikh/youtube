"""R007: owner-supplied image/video assignment and offline narrated draft rendering."""
import base64
import binascii
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from typing import Literal
from fastapi import Response
from pydantic import Field, StrictBool
from PIL import Image
from . import db, local_jobs, recovery_research as r, recovery_narration as n, recovery_audio as mastering

LIMIT = 8 * 1024 * 1024
SLOT = threading.BoundedSemaphore(1)
FPS = 25
Profile = Literal['PREVIEW', 'FULL_HD', 'FULL_HD_CINEMATIC', 'FULL_HD_MOTION']


class Render(r.Command):
    audio_mix: mastering.Mix | None = None
    render_profile: Profile = 'PREVIEW'
    expected_draft_sha256: str | None = Field(default=None,pattern=r'^[0-9a-f]{64}$')


def profile_settings(fmt, profile):
    if fmt not in ('SHORT','LONG') or profile not in ('PREVIEW','FULL_HD','FULL_HD_CINEMATIC','FULL_HD_MOTION'):
        raise ValueError('Unsupported render format or profile')
    width,height=(360,640) if fmt=='SHORT' else (640,360)
    if profile!='PREVIEW':width,height=width*3,height*3
    return width,height


def shot_filter(width,height,count,profile,kind='VIDEO'):
    if profile=='FULL_HD_MOTION':
        if kind=='IMAGE':
            w,h=width*2,height*2
            return (f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,'
                    f"zoompan=z='1+0.12*on/{max(1,count-1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={count}:s={width}x{height}:fps={FPS}")
        return f'scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps={FPS}'
    if profile=='FULL_HD_CINEMATIC':
        # In-shot fades, not overlapping transitions: narration timing stays exact.
        fade=min(6,(count-1)//3)
        filters=f'scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1,fps={FPS}'
        if fade:filters+=f',fade=t=in:s=0:n={fade},fade=t=out:s={count-fade-1}:n={fade}'
        return filters
    return f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS}'



class Assign(r.Command):
    scene_id: str = Field(min_length=1, max_length=100)
    kind: Literal['IMAGE', 'VIDEO']
    media_base64: str = Field(min_length=4, max_length=4 * ((LIMIT + 2) // 3))
    attribution: str = Field(min_length=5, max_length=500)
    rights_basis: Literal['OWNER_ORIGINAL', 'OWNER_LICENSED']
    rights_confirmed: StrictBool


def executable(name):
    path = shutil.which(name)
    if not path:
        raise ValueError('LOCAL_FFMPEG_AND_FFPROBE_REQUIRED')
    return path


def run(name, args, timeout=30):
    return subprocess.run([executable(name), *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=timeout).stdout


def probe(path):
    return json.loads(run('ffprobe', ['-v','error','-protocol_whitelist','file,pipe', '-show_streams','-show_format','-of','json',str(path)]))


def input_media(raw, kind, folder):
    if not 0 < len(raw) <= LIMIT:
        raise ValueError('Media size limit')
    if kind == 'IMAGE':
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','JPEG') or not 1 <= im.width <= 3840 or not 1 <= im.height <= 2160 or getattr(im,'n_frames',1)!=1:
                raise ValueError('Only single bounded PNG/JPEG images')
            im.load(); path=folder/'input.png'; im.convert('RGB').save(path)
        return path
    if raw[4:8] != b'ftyp':
        raise ValueError('Only local MP4 video accepted')
    path=folder/'input.mp4';path.write_bytes(raw)
    info=probe(path); streams=info['streams']; videos=[s for s in streams if s['codec_type']=='video']
    if len(videos)!=1 or videos[0]['codec_name'] not in ('h264','hevc','mpeg4') or not 1<=videos[0]['width']<=3840 or not 1<=videos[0]['height']<=2160 or not 0.1<=float(info['format']['duration'])<=60 or any(s['codec_type'] not in ('video','audio') for s in streams):
        raise ValueError('Unsupported or oversized video')
    # Decode a frame before acceptance. No source audio is used in composition.
    run('ffmpeg',['-v','error','-xerror','-protocol_whitelist','file,pipe','-i',str(path),'-map','0:v:0','-frames:v','1','-f','null','-'])
    return path


def approved(b):
    if not b.owner_confirmed or not b.reviewer.strip() or len(b.note.strip())<5:
        r.fail('Explicit owner review required')


def state(c,pid):
    v=n.source(c,pid); narr,ndoc=n.saved(c,pid,v)
    if not narr:r.fail('Generate reviewed narration first')
    timing=ndoc['scene_timing']; ids=[x['scene_id'] for x in v['scenes']]
    if [x['scene_id'] for x in timing]!=ids:r.fail('Narration scene order changed')
    assets=[]
    for row in db.many(c,'SELECT * FROM recovery_visual_assets WHERE project_id=? ORDER BY scene_id',(pid,)):
        try:
            d=json.loads(row['receipt_json'])
            if (r.sha(row['receipt_json'])!=row['receipt_sha256'] or d['project_id']!=pid or d['scene_id']!=row['scene_id'] or d['scene_id'] not in ids or d['narration_sha256']!=narr['receipt_sha256'] or n.sha(row['media'])!=d['media_sha256'] or d['owner_rights_attested'] is not True or d['kind'] not in ('IMAGE','VIDEO')):raise ValueError('binding')
        except (ValueError,KeyError,TypeError):r.fail('Visual asset integrity or source binding changed')
        if 'stock_provenance' in d:
            from .recovery_stock import verify_provenance
            verify_provenance(c,d)
        assets.append((row,d))
    fmt=db.one(c,'SELECT format FROM content_projects WHERE project_id=?',(pid,))['format']
    pin=r.sha(r.canon([fmt,narr['receipt_sha256'],[a[0]['receipt_sha256'] for a in assets]]))
    saved=db.one(c,'SELECT * FROM recovery_visual_drafts WHERE project_id=?',(pid,)); draft=None
    if saved:
        try:
            draft=json.loads(saved['receipt_json'])
            if r.sha(saved['receipt_json'])!=saved['receipt_sha256'] or draft['snapshot_sha256']!=pin or draft['project_id']!=pid or draft['mp4_sha256']!=n.sha(saved['mp4']) or draft['publication_authorized'] is not False:raise ValueError('binding')
        except (ValueError,KeyError,TypeError):r.fail('Draft integrity or source binding changed')
    view={'project_id':pid,'format':fmt,'snapshot_sha256':pin,'scenes':timing,'assets':[a[1] for a in assets],'missing_scene_ids':[i for i in ids if i not in {a[1]['scene_id'] for a in assets}],'draft':draft,'draft_receipt_sha256':saved['receipt_sha256'] if saved else None,'publication_authorized':False}
    return view,narr,ndoc,assets,saved


def inspect(pid):
    with db.read() as c:c.execute('BEGIN');return state(c,pid)[0]


def assign(pid,b,*,stock_binding=None,replace=False):
    approved(b)
    if not b.rights_confirmed or len(b.attribution.strip())<5:r.fail('Rights and attribution required')
    try:
        raw=base64.b64decode(b.media_base64,validate=True)
        with tempfile.TemporaryDirectory(prefix='viralos-r007-') as temp:input_media(raw,b.kind,Path(temp))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError,Image.DecompressionBombError,binascii.Error):r.fail('Invalid or unsupported local visual media')
    with db.transaction() as c:
        v,narr,_,assets,saved=state(c,pid)
        if v['snapshot_sha256']!=b.expected_snapshot_sha256:r.fail('Scene assignment changed; reload')
        if replace:
            prior=next(((row,d) for row,d in assets if d['scene_id']==b.scene_id),None)
            if not prior:r.fail('Existing scene assignment required')
            if db.one(c,"SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND kind='RENDER' AND status IN ('QUEUED','RUNNING')",(pid,)):r.fail('Cancel or reconcile active render before replacement')
            if c.execute('SELECT count(*) FROM recovery_visual_revisions WHERE project_id=?',(pid,)).fetchone()[0]>=10:r.fail('Revision history limit reached')
        elif v['draft'] or b.scene_id not in v['missing_scene_ids']:r.fail('Scene assignment changed or already exists; reload')
        doc={'project_id':pid,'scene_id':b.scene_id,'kind':b.kind,'media_sha256':n.sha(raw),'narration_sha256':narr['receipt_sha256'],'attribution':b.attribution,'rights_basis':b.rights_basis,'owner_rights_attested':True,'reviewer':b.reviewer,'note':b.note,'publication_authorized':False}
        if stock_binding:doc['stock_provenance']=stock_binding(c,narr)
        if replace:
            revision=r.uid();doc['revision_id']=revision
            old,old_doc=prior
            record=dict(revision_id=revision,project_id=pid,scene_id=b.scene_id,prior_asset_receipt=old_doc,prior_asset_receipt_sha256=old['receipt_sha256'],prior_draft_receipt=v['draft'],prior_draft_receipt_sha256=saved['receipt_sha256'] if saved else None,replacement_sha256=doc['media_sha256'],reviewer=b.reviewer,note=b.note,created_at=local_jobs.now(),publication_authorized=False)
            audit=r.canon(record);c.execute('INSERT INTO recovery_visual_revisions VALUES(?,?,?,?,?,?,?)',(revision,pid,b.scene_id,audit,r.sha(audit),old['media'],saved['mp4'] if saved else None))
            c.execute('DELETE FROM recovery_visual_drafts WHERE project_id=?',(pid,))
            c.execute('DELETE FROM recovery_visual_assets WHERE project_id=? AND scene_id=?',(pid,b.scene_id))
        text=r.canon(doc);c.execute('INSERT INTO recovery_visual_assets VALUES(?,?,?,?,?)',(pid,b.scene_id,text,r.sha(text),raw))
        return state(c,pid)[0]


def compose(narr,ndoc,assets,fmt,profile='PREVIEW',audio_mix=None):
    width,height=profile_settings(fmt,profile)
    deadline=time.monotonic()+180
    def remaining():
        left=deadline-time.monotonic()
        if left<=0:raise ValueError('Composition time limit')
        return min(60 if profile!='PREVIEW' else 30,left)
    encode=['-threads','1','-preset','ultrafast'] if profile=='PREVIEW' else ['-threads','2','-preset','veryfast','-crf','22','-maxrate','4M','-bufsize','8M']
    rate=ndoc['voice']['sample_rate']; end=0
    byid={d['scene_id']:(row,d) for row,d in assets}
    with tempfile.TemporaryDirectory(prefix='viralos-r007-') as tmp:
        root=Path(tmp);(root/'audio.wav').write_bytes(narr['wav']);segments=[];previous=None;dissolves=0;motion_stills=0
        audio_path=root/'audio.wav';master_receipt=None
        if audio_mix is not None:audio_path,master_receipt=mastering.master(root,audio_mix,ndoc['sample_count'],rate,run,executable('ffmpeg'),remaining)
        for idx,t in enumerate(ndoc['scene_timing']):
            row,d=byid[t['scene_id']];folder=root/str(idx);folder.mkdir();path=input_media(row['media'],d['kind'],folder)
            target=(t['end_sample']*FPS+rate-1)//rate;count=target-end;end=target
            if count<1:raise ValueError('Scene too short for draft frame rate')
            segment=root/f's{idx}.mp4';loop=['-loop','1','-framerate',str(FPS)] if d['kind']=='IMAGE' else ['-stream_loop','-1']
            filters=shot_filter(width,height,count,profile,d['kind'])
            extra=[];mapping=['-map','0:v:0','-vf',filters];threading_args=[]
            if profile=='FULL_HD_MOTION':
                threading_args=['-filter_threads','1','-filter_complex_threads','1']
                if d['kind']=='IMAGE':loop=[];motion_stills+=1
                fade=min(6,(count-1)//2)
                if previous is not None and fade:
                    extra=['-loop','1','-framerate',str(FPS),'-i',str(previous)]
                    graph=(f'[0:v]{filters},format=yuva420p,setpts=PTS-STARTPTS,fade=t=in:s=0:n={fade}:alpha=1[new];'
                           '[1:v]format=yuv420p,setsar=1,setpts=PTS-STARTPTS[old];'
                           '[old][new]overlay=shortest=1:format=yuv420[out]')
                    mapping=['-filter_complex',graph,'-map','[out]'];dissolves+=1
            run('ffmpeg',['-v','error','-xerror','-y','-protocol_whitelist','file,pipe',*threading_args,*loop,'-i',str(path),*extra,*mapping,'-an','-frames:v',str(count),'-c:v','libx264',*encode,'-pix_fmt','yuv420p',str(segment)],timeout=remaining())
            if profile=='FULL_HD_MOTION' and idx+1<len(ndoc['scene_timing']):
                previous=root/f'last{idx}.png'
                run('ffmpeg',['-v','error','-xerror','-y','-i',str(segment),'-vf',f'select=eq(n\\,{count-1})','-frames:v','1','-threads','1',str(previous)],timeout=remaining())
                if not previous.is_file():raise ValueError('Missing transition frame')
            segments.append(f"file '{segment.name}'\n")
        (root/'segments.txt').write_text(''.join(segments),encoding='ascii'); out=root/'draft.mp4'
        run('ffmpeg',['-v','error','-xerror','-y','-protocol_whitelist','file,pipe','-f','concat','-safe','1','-i',str(root/'segments.txt'),'-i',str(audio_path),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','96k' if profile=='PREVIEW' and audio_mix is None else '160k','-movflags','+faststart',str(out)],timeout=remaining())
        if out.stat().st_size>64*1024*1024:raise ValueError('Draft output limit')
        info=probe(out);streams=info['streams']; video=next(s for s in streams if s['codec_type']=='video');audio=next(s for s in streams if s['codec_type']=='audio')
        if (video['width'],video['height'])!=(width,height) or int(video['nb_frames'])!=end or abs(float(audio['duration'])-ndoc['sample_count']/rate)>0.15:raise ValueError('Output timing or format mismatch')
        run('ffmpeg',['-v','error','-xerror','-i',str(out),'-map','0:v:0','-map','0:a:0','-f','null','-'],timeout=remaining())
        if master_receipt is not None:
            if audio['sample_rate']!='48000' or audio['channels']!=2:raise ValueError('Mastered audio format mismatch')
            mastering.verify(out,master_receipt,executable('ffmpeg'),remaining)
        return out.read_bytes(),{**({'audio_mastering':master_receipt} if master_receipt is not None else {}),'width':width,'height':height,'fps':FPS,'frames':end,'duration_seconds':float(info['format']['duration']),'video_codec':video['codec_name'],'audio_codec':audio['codec_name'],'full_decode_passed':True,'render_profile':profile,'visual_fit':'CROP' if profile in ('FULL_HD_CINEMATIC','FULL_HD_MOTION') else 'CONTAIN','in_shot_fades':profile=='FULL_HD_CINEMATIC',**({'motion_stills':motion_stills,'freeze_dissolves':dissolves} if profile=='FULL_HD_MOTION' else {})}


def render_ready(view,b):
    if view['snapshot_sha256']!=b.expected_snapshot_sha256 or view['missing_scene_ids']:
        r.fail('Complete current scene assignments required')
    if view['draft_receipt_sha256']!=getattr(b,'expected_draft_sha256',None):
        r.fail('Current draft version changed; review exact version')


def history_receipt(row,pid):
    try:
        doc=json.loads(row['receipt_json'])
        if (r.sha(row['receipt_json'])!=row['receipt_sha256'] or doc['project_id']!=pid or doc['mp4_sha256']!=n.sha(row['mp4']) or doc['publication_authorized'] is not False):raise ValueError('binding')
        return doc
    except (ValueError,KeyError,TypeError):r.fail('Render version integrity changed')


def archived(c,pid,sha=None):
    if sha is not None:
        row=db.one(c,'SELECT * FROM recovery_render_versions WHERE project_id=? AND receipt_sha256=?',(pid,sha))
        if not row:r.fail('Archived render not found',404)
        history_receipt(row,pid);return row
    return [{'receipt_sha256':row['receipt_sha256'],'receipt':history_receipt(row,pid),'created_at':row['created_at'],'historical':True} for row in db.many(c,'SELECT * FROM recovery_render_versions WHERE project_id=? ORDER BY rowid DESC',(pid,))]


def capacity(c,pid,view):
    if view['draft'] and c.execute('SELECT count(*) FROM recovery_render_versions WHERE project_id=?',(pid,)).fetchone()[0]>=6:
        r.fail('Archived render capacity reached')


def render(pid,b,*,job_binding=None):
    approved(b)
    if not SLOT.acquire(blocking=False):r.fail('Local composition capacity busy')
    try:
        with db.read() as c:
            c.execute('BEGIN');v,narr,ndoc,assets,_=state(c,pid)
            render_ready(v,b);capacity(c,pid,v)
            fmt=v['format']
        try:raw,media=compose(narr,ndoc,assets,fmt,getattr(b,'render_profile','PREVIEW'),getattr(b,'audio_mix',None))
        except (ValueError,OSError,KeyError,TypeError,StopIteration,subprocess.SubprocessError,Image.DecompressionBombError):r.fail('Local visual draft composition failed; no output committed')
        doc={'project_id':pid,'snapshot_sha256':v['snapshot_sha256'],'mp4_sha256':n.sha(raw),'media':media,'reviewer':b.reviewer,'note':b.note,'owner_visual_review_required':True,'publication_authorized':False}
        if v['draft']:doc['supersedes_receipt_sha256']=v['draft_receipt_sha256']
        if job_binding:doc.update(job_binding)
        with db.transaction() as c:
            current,_,_,_,prior=state(c,pid)
            render_ready(current,b);capacity(c,pid,current)
            if prior:
                c.execute('INSERT INTO recovery_render_versions VALUES(?,?,?,?,?)',(pid,prior['receipt_sha256'],prior['receipt_json'],prior['mp4'],prior['created_at']))
                c.execute('DELETE FROM recovery_visual_drafts WHERE project_id=?',(pid,))
            text=r.canon(doc);c.execute('INSERT INTO recovery_visual_drafts VALUES(?,?,?,?,?)',(pid,text,r.sha(text),raw,local_jobs.now()))
        return doc
    finally:SLOT.release()


def register(app):
    root='/api/recovery/projects/{project_id}/visuals'
    @app.get(root)
    def get(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store';return inspect(project_id)
    @app.post(root+'/assign',status_code=201)
    def post(project_id:str,body:Assign,response:Response):
        response.headers['Cache-Control']='no-store';return assign(project_id,body)
    @app.post(root+'/replace',status_code=201)
    def replace_media(project_id:str,body:Assign,response:Response):
        from .recovery_production_jobs import worker_lock
        response.headers['Cache-Control']='no-store'
        with worker_lock():return assign(project_id,body,replace=True)
    @app.get(root+'/revisions')
    def revisions(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            c.execute('BEGIN');state(c,project_id);records=[]
            for row in db.many(c,'SELECT * FROM recovery_visual_revisions WHERE project_id=? ORDER BY rowid DESC',(project_id,)):
                d=json.loads(row['record_json']);prior=d['prior_draft_receipt']
                if r.sha(row['record_json'])!=row['record_sha256'] or d['project_id']!=project_id or d['revision_id']!=row['revision_id'] or d['scene_id']!=row['scene_id'] or n.sha(row['prior_asset'])!=d['prior_asset_receipt']['media_sha256'] or r.sha(r.canon(d['prior_asset_receipt']))!=d['prior_asset_receipt_sha256'] or (prior is None)!=(row['prior_mp4'] is None) or (prior is not None and (n.sha(row['prior_mp4'])!=prior['mp4_sha256'] or r.sha(r.canon(prior))!=d['prior_draft_receipt_sha256'])):r.fail('Revision history integrity changed')
                records.append(d)
            return {'revisions':records,'publication_authorized':False}
    @app.post(root+'/render',status_code=201)
    def draft(project_id:str,body:Render,response:Response):
        from .recovery_production_jobs import worker_lock
        response.headers['Cache-Control']='no-store'
        with worker_lock():
            with db.read() as c:
                if db.one(c,"SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND kind='RENDER' AND status IN ('QUEUED','RUNNING')",(project_id,)) or db.one(c,"SELECT step_id FROM recovery_pipeline_steps WHERE project_id=? AND kind='RENDER' AND status='PENDING'",(project_id,)):r.fail('Approved render already pending')
            return render(project_id,body)
    @app.get(root+'/draft.mp4')
    def download(project_id:str):
        with db.read() as c:
            c.execute('BEGIN');v,_,_,_,row=state(c,project_id)
            if not row:r.fail('Draft not found',404)
            return Response(row['mp4'],media_type='video/mp4',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="draft.mp4"'})

    @app.get(root+'/versions')
    def versions(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            c.execute('BEGIN')
            if not db.one(c,'SELECT project_id FROM content_projects WHERE project_id=?',(project_id,)):r.fail('Project not found',404)
            return {'versions':archived(c,project_id),'publication_authorized':False}
    @app.get(root+'/versions/{receipt_sha256}/draft.mp4')
    def version_download(project_id:str,receipt_sha256:str):
        with db.read() as c:
            c.execute('BEGIN');row=archived(c,project_id,receipt_sha256)
            return Response(row['mp4'],media_type='video/mp4',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="historical-draft.mp4"'})
