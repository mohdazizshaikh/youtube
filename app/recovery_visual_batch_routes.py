"""R024 isolated batch recovery, explicit render queue and pinned draft preview."""
import subprocess
import tempfile
from pathlib import Path
from typing import Literal
from fastapi import Request, Response
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from . import db, recovery_research as r, recovery_visuals as visuals
from . import recovery_narration_restore as archive, recovery_visual_batch as batch
from . import recovery_production_jobs as jobs
from .recovery_narration_version_routes import require_schema


class Item(BaseModel):
    model_config = ConfigDict(extra='forbid')
    narration_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    asset_receipt_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    scene_id: str = Field(min_length=1,max_length=100)
    attribution: str = Field(min_length=5,max_length=500)
    rights_basis: Literal['OWNER_ORIGINAL','OWNER_LICENSED']
    rights_confirmed: StrictBool


class Recover(r.Command):
    items: list[Item] = Field(min_length=1,max_length=8)
    render_profile: visuals.Profile | None = None
    render_confirmed: StrictBool = False


def recover(pid,body):
    visuals.approved(body)
    if body.render_confirmed != (body.render_profile is not None):
        r.fail('Confirm the exact requested render profile or omit render approval')
    items=[item.model_dump() for item in body.items]
    args=(items,body.expected_snapshot_sha256,body.reviewer,body.note,body.owner_confirmed,body.render_profile)
    with jobs.worker_lock():
        try:
            with db.read() as c:
                c.execute('BEGIN');require_schema(c);view=visuals.state(c,pid)[0]
                prepared=batch.prepare(pid,view,*args,lambda p,a,s:archive.archived_asset(c,p,a,s))
            # Decode every exact pinned archive before writing anything.
            for _,doc,media in prepared:
                with tempfile.TemporaryDirectory(prefix='viralos-r024-') as directory:
                    visuals.input_media(media,doc['kind'],Path(directory))
        except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError,Image.DecompressionBombError):
            r.fail('Batch selection, archive integrity or media decode failed; reload and inspect')
        with db.transaction() as c:
            require_schema(c);view,active,_,_,_=visuals.state(c,pid)
            def enqueue(fresh,profile):
                command=jobs.Enqueue(expected_snapshot_sha256=fresh['snapshot_sha256'],reviewer=body.reviewer,note=body.note,owner_confirmed=True,voice_rights_confirmed=False,kind='RENDER',render_profile=profile)
                visuals.render_ready(fresh,command);visuals.capacity(c,pid,fresh)
                return jobs.enqueue_in_transaction(c,pid,command)
            try:
                return batch.apply(c,pid,view,active['receipt_sha256'],*args,lambda p,a,s:archive.archived_asset(c,p,a,s),lambda:visuals.state(c,pid)[0],enqueue)
            except ValueError as exc:r.fail(str(exc))


def register(app):
    root='/api/recovery/projects/{project_id}/visuals'
    @app.post(root+'/recover-batch')
    def recover_batch(project_id:str,body:Recover,response:Response):
        response.headers['Cache-Control']='no-store'
        return recover(project_id,body)

    @app.get(root+'/preview/{pin}/draft.mp4')
    def preview(project_id:str,pin:str,request:Request):
        with db.read() as c:
            c.execute('BEGIN');view,_,_,_,row=visuals.state(c,project_id)
            if not row or view['draft_receipt_sha256']!=pin:r.fail('Draft changed or unavailable; reload',404)
            media=row['mp4']
        headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'inline','Accept-Ranges':'bytes'}
        size=len(media)
        try:bounds=batch.byte_range(request.headers.get('range'),size)
        except ValueError:return Response(status_code=416,headers={**headers,'Content-Range':f'bytes */{size}'})
        if bounds is None:return Response(media,media_type='video/mp4',headers=headers)
        start,end=bounds
        return Response(media[start:end+1],status_code=206,media_type='video/mp4',headers={**headers,'Content-Range':f'bytes {start}-{end}/{size}'})
