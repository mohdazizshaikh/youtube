"""Reconstructed local-only candidate workflow on verified migrations 001–014.

No claim of historical migration 029 compatibility. Old upload consumers are
explicitly refused; this module never imports a provider or calls a network API.
"""
from __future__ import annotations
import hashlib
import io
import json
import re
import sqlite3
import uuid
from contextlib import closing
import zipfile
from pathlib import Path
from typing import Literal
from fastapi import HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator
from . import db, local_jobs, localized_preview

SCHEMA = Path(__file__).resolve().parents[1] / 'sql/recovery/R001_localized_candidates.sql'
VERSION = 'R001'
BASELINE = {f'{n:03d}' for n in range(1,15)}
MAX_VIDEO = 128*1024*1024
MAX_REVISIONS = 20
SHA = r'^[0-9a-f]{64}$'
CHECKS = ('watched_full_video','reviewed_sources','reviewed_voice_media_rights','reviewed_captions','reviewed_disclosures')


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False).encode('utf8')


def schema_state(c):
    versions={r[0] for r in c.execute('SELECT version FROM schema_migrations')}
    if versions!=BASELINE or db.one(c,"SELECT name FROM sqlite_master WHERE name='localized_release_candidates'"):
        return False
    return True


def schema_objects(c):
    return {r[0]:r[1] for r in c.execute("SELECT name,sql FROM sqlite_master WHERE name LIKE 'recovery_localized_candidate%' OR name='recovery_schema_migrations'")}


def expected_objects():
    with closing(sqlite3.connect(':memory:')) as c:
        c.execute('CREATE TABLE recovery_schema_migrations (version TEXT PRIMARY KEY, checksum_sha256 TEXT NOT NULL, applied_at TEXT NOT NULL)')
        c.executescript(SCHEMA.read_text(encoding='utf8'))
        return schema_objects(c)


def initialize():
    """Add an atomic, separate recovery ledger only on the verified old baseline."""
    with db.transaction() as c:
        if not schema_state(c):return False
        sql=SCHEMA.read_text(encoding='utf8');checksum=digest(sql.encode('utf8'))
        objects=schema_objects(c)
        if 'recovery_schema_migrations' in objects:
            rows=db.many(c,'SELECT version,checksum_sha256 FROM recovery_schema_migrations')
            if rows!=[{'version':VERSION,'checksum_sha256':checksum}] or objects!=expected_objects():
                raise RuntimeError('Recovery migration checksum or schema mismatch')
            return True
        if objects:raise RuntimeError('Untracked recovery schema; refusing implicit repair')
        c.execute('CREATE TABLE recovery_schema_migrations (version TEXT PRIMARY KEY, checksum_sha256 TEXT NOT NULL, applied_at TEXT NOT NULL)')
        pending=''
        for line in sql.splitlines(keepends=True):
            pending+=line
            if sqlite3.complete_statement(pending):
                c.execute(pending);pending=''
        if pending.strip():raise RuntimeError('Incomplete recovery migration')
        c.execute('INSERT INTO recovery_schema_migrations VALUES(?,?,?)',(VERSION,checksum,local_jobs.now()))
        if schema_objects(c)!=expected_objects():raise RuntimeError('Unexpected recovery schema')
        return True


def require_schema(c):
    if not schema_state(c) or schema_objects(c)!=expected_objects():
        raise HTTPException(409,'Recovery candidate schema not available on this database')
    row=db.one(c,'SELECT checksum_sha256 FROM recovery_schema_migrations WHERE version=?',(VERSION,))
    if not row or row['checksum_sha256']!=digest(SCHEMA.read_text(encoding='utf8').encode('utf8')):
        raise HTTPException(409,'Recovery migration checksum mismatch')


class Candidate(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    expected_artifact_pin:str=Field(pattern=SHA)
    expected_revision:int=Field(ge=0,le=MAX_REVISIONS)
    title:str=Field(min_length=1,max_length=100)
    description:str=Field(min_length=1,max_length=5000)
    reviewer:str=Field(min_length=2,max_length=100)
    made_for_kids:StrictBool
    synthetic_media_disclosure:StrictBool
    watched_full_video:StrictBool
    reviewed_sources:StrictBool
    reviewed_voice_media_rights:StrictBool
    reviewed_captions:StrictBool
    reviewed_disclosures:StrictBool
    confirmation:Literal['SAVE_LOCAL_REVIEW_CANDIDATE']

    @field_validator('title','description','reviewer')
    @classmethod
    def text(cls,v):
        if not v.strip() or any(ord(ch)<32 and ch not in '\n\t' for ch in v):raise ValueError('Nonempty plain text required')
        return v.strip()


def snapshot(c,pid,preview):
    from . import main as m
    require_schema(c)
    row=db.one(c,'SELECT * FROM m25_localized_previews WHERE project_id=? AND preview_id=?',(pid,preview))
    if not row:raise HTTPException(404,'Localized preview not found')
    try:
        project,variant,content=localized_preview.reviewed_variant(c,pid,row['variant_id'])
        if (variant['dependency_sha256']!=row['source_dependency_sha256'] or variant['content_sha256']!=row['variant_content_sha256'] or
            digest(m.j(content).encode('utf8'))!=variant['content_sha256'] or row['owner_voice_rights_attested']!=1 or
            row['status']!='TECHNICAL_PREVIEW_OWNER_REVIEW_REQUIRED' or json.loads(row['quality_json'])['status']!='TECHNICAL_QC_PASSED_HUMAN_REVIEW_REQUIRED'):
            raise ValueError('Stale or unreviewed preview')
        script=m.latest_script(c,pid)
        if digest(script['script_text'].encode('utf8'))!=script['content_sha256']:raise ValueError('Source script hash mismatch')
        fields=('preview_id','project_id','variant_id','source_dependency_sha256','variant_content_sha256','plan_sha256','voice_sha256','preview_file_sha256','status','created_at')
        artifact={k:row[k] for k in fields};artifact.update(locale=variant['locale'],variant_reviewer=variant['reviewer'],variant_reviewed_at=variant['reviewed_at'],channel_id=project['channel_id'],quality=json.loads(row['quality_json']))
        for key in ('source_dependency_sha256','variant_content_sha256','plan_sha256','voice_sha256','preview_file_sha256'):
            if not re.fullmatch(SHA,artifact[key]):raise ValueError('Bad digest')
    except (ValueError,TypeError,KeyError) as exc:raise HTTPException(409,'Preview evidence changed or technical review incomplete') from exc
    return row,artifact,digest(encode(artifact))


def media_bytes(row):
    from . import main as m
    try:
        rel=Path(row['preview_file_relpath']);root=m.OUT.resolve();path=root/rel
        if rel.is_absolute() or '..' in rel.parts or not rel.parts or any(x.is_symlink() for x in [path,*path.parents] if x!=root and x.is_relative_to(root)):
            raise ValueError('Invalid preview path')
        path=path.resolve(strict=True)
        if root not in path.parents or not path.is_file() or not 8<=path.stat().st_size<=MAX_VIDEO:raise ValueError('Invalid preview media')
        with path.open('rb') as f:raw=f.read(MAX_VIDEO+1)
        if len(raw)>MAX_VIDEO or raw[4:8]!=b'ftyp' or digest(raw)!=row['preview_file_sha256']:raise ValueError('Invalid preview bytes')
        return raw
    except (ValueError,OSError,TypeError) as exc:raise HTTPException(409,'Preview file missing, oversized or changed') from exc


def checked(row):
    try:
        record=json.loads(row['record_json'])
        if (record['schema']!='VIRALOS_RECOVERY_LOCAL_CANDIDATE_V1' or record['publication_authorized'] is not False or
            record['upload_authorized'] is not False or any(record[k]!=row[k] for k in ('candidate_id','preview_id','project_id','revision','artifact_pin','created_at')) or
            digest(encode(record))!=row['candidate_pin'] or not all(record['owner_attestations'][k] is True for k in CHECKS)):
            raise ValueError('Candidate mismatch')
        return {**record,'candidate_pin':row['candidate_pin']}
    except (ValueError,TypeError,KeyError,RecursionError) as exc:raise HTTPException(409,'Candidate record integrity mismatch') from exc


def latest(c,pid,preview):
    row=db.one(c,'SELECT * FROM recovery_localized_candidates WHERE project_id=? AND preview_id=? ORDER BY revision DESC LIMIT 1',(pid,preview))
    return checked(row) if row else None


def inspect(pid,preview):
    with db.read() as c:
        c.execute('BEGIN');row,artifact,pin=snapshot(c,pid,preview);candidate=latest(c,pid,preview)
        media_bytes(row)
    return {'artifact':artifact,'artifact_pin':pin,'revision':candidate['revision'] if candidate else 0,'latest_candidate':candidate,'publication_authorized':False}


def create(pid,preview,b):
    if not all(getattr(b,k) for k in CHECKS):raise HTTPException(409,'Complete all owner review declarations')
    with db.transaction() as c:
        row,artifact,pin=snapshot(c,pid,preview);prior=latest(c,pid,preview);rev=prior['revision'] if prior else 0
        if pin!=b.expected_artifact_pin or rev!=b.expected_revision or rev>=MAX_REVISIONS:raise HTTPException(409,'Stale artifact or candidate revision; refresh')
        media_bytes(row)
        record={'schema':'VIRALOS_RECOVERY_LOCAL_CANDIDATE_V1','candidate_id':str(uuid.uuid4()),'preview_id':preview,'project_id':pid,'revision':rev+1,'artifact_pin':pin,'artifact':artifact,'metadata':{k:getattr(b,k) for k in ('title','description','made_for_kids','synthetic_media_disclosure')},'reviewer':b.reviewer,'owner_attestations':{k:getattr(b,k) for k in CHECKS},'created_at':local_jobs.now(),'publication_authorized':False,'upload_authorized':False,'rights_independently_verified':False,'source_truth_independently_verified':False,'original_029_compatibility_verified':False}
        raw=encode(record);candidate_pin=digest(raw)
        c.execute('INSERT INTO recovery_localized_candidates VALUES(?,?,?,?,?,?,?,?)',(record['candidate_id'],preview,pid,rev+1,pin,raw.decode('utf8'),candidate_pin,record['created_at']))
    return {**record,'candidate_pin':candidate_pin}


def export(pid,preview,candidate_id,pin):
    with db.read() as c:
        c.execute('BEGIN');row,_,artifact_pin=snapshot(c,pid,preview);doc=latest(c,pid,preview)
        if not doc or doc['candidate_id']!=candidate_id or doc['candidate_pin']!=pin or doc['artifact_pin']!=artifact_pin:
            raise HTTPException(409,'Only the exact current local review candidate can be exported')
        video=media_bytes(row)
    # Export verified bytes (not a subsequent open of mutable local files).
    record=encode(doc);receipt=encode({'schema':'VIRALOS_RECOVERY_LOCAL_EXPORT_V1','candidate_pin':pin,'files_sha256':{'video.mp4':digest(video),'candidate.json':digest(record)},'publication_authorized':False,'upload_authorized':False})
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for name,raw in [('video.mp4',video),('candidate.json',record),('receipt.json',receipt)]:z.writestr(name,raw)
    # Reject changes made while the package was built.
    with db.read() as c:
        c.execute('BEGIN');fresh,_,new_pin=snapshot(c,pid,preview)
        if new_pin!=artifact_pin or latest(c,pid,preview)!=doc or media_bytes(fresh)!=video:raise HTTPException(409,'Candidate or media changed during export')
    return out.getvalue()


# The unknown original upload contract is deliberately NOT emulated.
def validated(*args,**kwargs):
    raise HTTPException(409,'Historical migration 029 candidate contract not recovered')


def current_for_package(*args,**kwargs):
    raise HTTPException(409,'Recovered local candidates never authorize an upload')


def media(*args,**kwargs):
    raise HTTPException(409,'Historical publication media contract not recovered')


def register(app):
    root='/api/projects/{project_id}/recovery/localized-candidates'
    @app.get(root)
    def listing(project_id:str,response:Response):
        from . import main as m
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            require_schema(c);m.from_project(c,project_id)
            rows=db.many(c,'SELECT preview_id,variant_id,created_at,preview_file_sha256 FROM m25_localized_previews WHERE project_id=? ORDER BY created_at DESC,preview_id LIMIT 30',(project_id,))
        return {'previews':rows,'publication_authorized':False}
    @app.get(root+'/{preview_id}')
    def detail(project_id:str,preview_id:str,response:Response):
        response.headers['Cache-Control']='no-store';return inspect(project_id,preview_id)
    @app.post(root+'/{preview_id}',status_code=201)
    def save(project_id:str,preview_id:str,body:Candidate,response:Response):
        response.headers['Cache-Control']='no-store';return create(project_id,preview_id,body)
    @app.get(root+'/{preview_id}/{candidate_id}/export')
    def download(project_id:str,preview_id:str,candidate_id:str,pin:str):
        raw=export(project_id,preview_id,candidate_id,pin)
        return Response(raw,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="ViralOS-local-review-NOT-PUBLISHABLE.zip"'})
