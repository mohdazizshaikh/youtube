"""R021 isolated runtime routes; no schema auto-mutation."""
import json
from fastapi import Response
from pydantic import Field, StrictBool
from . import db, local_jobs, recovery_narration as n, recovery_research as r
from . import recovery_visuals as visuals, recovery_narration_versions as versions
from .recovery_production_jobs import worker_lock


class Adopt(r.Command):
    candidate_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    listening_confirmed: StrictBool
    voice_rights_confirmed: StrictBool


def require_schema(c):
    names = ('recovery_narration_candidates','recovery_narration_versions','recovery_narration_invalidated_assets')
    if c.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name IN (?,?,?)",names).fetchone()[0]!=3:
        r.fail('R021 staged schema required; build a new isolated runtime')


def stage_correction(pid,b):
    with db.read() as c:require_schema(c)
    raw=n.correction_candidate(pid,b)
    with db.transaction() as c:
        require_schema(c)
        current,_=n.saved(c,pid,n.source(c,pid))
        if not current or current['receipt_sha256']!=b.expected_snapshot_sha256:r.fail('Narration changed; regenerate candidate')
        try:pin=versions.stage(c,pid,b.expected_snapshot_sha256,raw,local_jobs.now())
        except ValueError as exc:r.fail(str(exc))
    return {'candidate_sha256':pin,'source_receipt_sha256':b.expected_snapshot_sha256,'publication_authorized':False}


def adopt_correction(pid,b):
    if not b.owner_confirmed or not b.listening_confirmed or not b.voice_rights_confirmed or not b.reviewer.strip() or len(b.note.strip())<5:
        r.fail('Explicit owner listening and voice rights confirmation required')
    with db.transaction() as c:
        require_schema(c)
        _,old,doc,assets,draft=visuals.state(c,pid)
        if old['receipt_sha256']!=b.expected_snapshot_sha256:r.fail('Narration changed; inspect again')
        try:return versions.adopt(c,pid,old,doc,assets,draft,b.candidate_sha256,b.reviewer,b.note,local_jobs.now())
        except ValueError as exc:r.fail(str(exc))


def history_row(c,pid,pin):
    row=db.one(c,'SELECT * FROM recovery_narration_versions WHERE project_id=? AND receipt_sha256=?',(pid,pin))
    if not row:r.fail('Historical narration not found',404)
    try:
        doc=json.loads(row['receipt_json'])
        if (r.sha(row['receipt_json'])!=pin or doc['project_id']!=pid or doc['publication_authorized'] is not False or n.sha(row['wav'])!=doc['wav_sha256'] or n.sha(row['captions'])!=doc['captions_sha256']):raise ValueError()
    except (ValueError,KeyError,TypeError):r.fail('Historical narration integrity changed')
    return row,doc


def register(app):
    root='/api/recovery/projects/{project_id}/narration'
    @app.post(root+'/correction-stage')
    def stage(project_id:str,body:n.Correction):
        with worker_lock():return stage_correction(project_id,body)

    @app.post(root+'/correction-adopt')
    def adopt(project_id:str,body:Adopt):
        with worker_lock():return adopt_correction(project_id,body)

    @app.get(root+'/correction-history')
    def history(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            c.execute('BEGIN');require_schema(c)
            active,_=n.saved(c,project_id,n.source(c,project_id))
            candidates=db.many(c,'SELECT candidate_sha256,source_receipt_sha256,created_at FROM recovery_narration_candidates WHERE project_id=? ORDER BY rowid DESC',(project_id,))
            history=[]
            for row in db.many(c,'SELECT receipt_sha256,created_at FROM recovery_narration_versions WHERE project_id=? ORDER BY rowid DESC',(project_id,)):
                _,doc=history_row(c,project_id,row['receipt_sha256'])
                history.append({**row,'duration_ms':doc['duration_ms'],'historical':True})
            return {'active_receipt_sha256':active['receipt_sha256'] if active else None,'candidates':candidates,'versions':history,'publication_authorized':False}

    @app.get(root+'/correction-candidates/{pin}')
    def candidate_download(project_id:str,pin:str):
        with db.read() as c:
            require_schema(c)
            row=db.one(c,'SELECT * FROM recovery_narration_candidates WHERE project_id=? AND candidate_sha256=?',(project_id,pin))
            if not row:r.fail('Correction candidate not found',404)
            try:
                if n.sha(row['archive'])!=pin:raise ValueError()
                versions.unpack(row['archive'],project_id,row['source_receipt_sha256'])
            except ValueError:r.fail('Correction candidate integrity changed')
        return Response(row['archive'],media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="narration-correction.zip"'})

    @app.get(root+'/versions/{pin}/{asset}')
    def historical_download(project_id:str,pin:str,asset:str):
        if asset not in ('narration.wav','captions.srt'):r.fail('Unknown historical narration asset',404)
        with db.read() as c:
            require_schema(c);row,_=history_row(c,project_id,pin)
        return Response(row['wav' if asset=='narration.wav' else 'captions'],media_type='audio/wav' if asset=='narration.wav' else 'application/x-subrip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':f'attachment; filename="{asset}"'})
