"""R002: durable, manually driven local preview audit jobs; no publishing."""
from __future__ import annotations
import hashlib
import json
import shutil
import sqlite3
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Literal
from fastapi import HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from . import db, localized_preview

LEASE = 120
MAX_BYTES = 128 * 1024 * 1024
MAX_ATTEMPTS = 3
MAX_JOBS = 100
BASELINE = {f'{i:03d}' for i in range(1, 15)}
DDL = (
    "CREATE TABLE recovery_audit_jobs (id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES content_projects(project_id), preview_id TEXT NOT NULL REFERENCES m25_localized_previews(preview_id), input_pin TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED')), attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3), token TEXT, lease INTEGER, error TEXT, result_json TEXT, created INTEGER NOT NULL, updated INTEGER NOT NULL, UNIQUE(project_id,preview_id,input_pin), CHECK((state='RUNNING' AND token IS NOT NULL AND lease IS NOT NULL) OR (state<>'RUNNING' AND token IS NULL AND lease IS NULL)))",
    "CREATE UNIQUE INDEX recovery_audit_single_worker ON recovery_audit_jobs(state) WHERE state='RUNNING'",
    "CREATE TABLE recovery_audit_events (seq INTEGER PRIMARY KEY, job_id TEXT NOT NULL REFERENCES recovery_audit_jobs(id), state TEXT NOT NULL, code TEXT, at INTEGER NOT NULL)",
    "CREATE TRIGGER recovery_audit_event_no_update BEFORE UPDATE ON recovery_audit_events BEGIN SELECT RAISE(ABORT,'Immutable audit event'); END",
    "CREATE TRIGGER recovery_audit_event_no_delete BEFORE DELETE ON recovery_audit_events BEGIN SELECT RAISE(ABORT,'Immutable audit event'); END",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def schema(c):
    return dict(c.execute("SELECT name,sql FROM sqlite_master WHERE name LIKE 'recovery_audit_%'"))


def expected_schema():
    scratch = sqlite3.connect(':memory:')
    try:
        for sql in DDL: scratch.execute(sql)
        return schema(scratch)
    finally:
        scratch.close()


def initialize():
    with db.transaction() as c:
        if {r[0] for r in c.execute('SELECT version FROM schema_migrations')} != BASELINE:
            return False
        expected = expected_schema()
        actual = schema(c)
        if actual and actual != expected:
            raise RuntimeError('R002 audit schema drift')
        if not actual:
            for sql in DDL: c.execute(sql)
        return True


def require(c):
    if {r[0] for r in c.execute('SELECT version FROM schema_migrations')} != BASELINE or schema(c) != expected_schema():
        raise HTTPException(409, 'R002 audit schema unavailable')


def snapshot(c, pid, preview):
    from . import main
    require(c)
    row = db.one(c, 'SELECT * FROM m25_localized_previews WHERE project_id=? AND preview_id=?', (pid, preview))
    if not row: raise HTTPException(404, 'Preview not found')
    try:
        _, variant, content = localized_preview.reviewed_variant(c, pid, row['variant_id'])
        script = main.latest_script(c, pid)
        quality = json.loads(row['quality_json'])
        if (row['source_dependency_sha256'] != variant['dependency_sha256'] or row['variant_content_sha256'] != variant['content_sha256'] or digest(main.j(content).encode()) != variant['content_sha256'] or not script or digest(script['script_text'].encode()) != script['content_sha256'] or row['owner_voice_rights_attested'] != 1 or not isinstance(quality, dict) or quality.get('status') != 'TECHNICAL_QC_PASSED_HUMAN_REVIEW_REQUIRED'):
            raise ValueError('Preview evidence changed')
        return row, digest(canonical({'preview': row, 'variant_reviewed_at': variant['reviewed_at'], 'variant_reviewer': variant['reviewer']}).encode())
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        raise HTTPException(409, 'Preview evidence changed') from exc


def public(row):
    return {k: v for k, v in row.items() if k != 'token'}


def event(c, jid, state, code=None):
    c.execute('INSERT INTO recovery_audit_events(job_id,state,code,at) VALUES(?,?,?,?)', (jid, state, code, int(time.time())))


def find(c, pid, jid):
    require(c)
    row = db.one(c, 'SELECT * FROM recovery_audit_jobs WHERE project_id=? AND id=?', (pid, jid))
    if not row: raise HTTPException(404, 'Audit job not found')
    return row


def enqueue(pid, preview, pin):
    with db.transaction() as c:
        _, current = snapshot(c, pid, preview)
        if current != pin: raise HTTPException(409, 'Stale preview pin')
        prior = db.one(c, 'SELECT * FROM recovery_audit_jobs WHERE project_id=? AND preview_id=? AND input_pin=?', (pid, preview, pin))
        if prior: return public(prior)
        if c.execute('SELECT count(*) FROM recovery_audit_jobs WHERE project_id=?', (pid,)).fetchone()[0] >= MAX_JOBS:
            raise HTTPException(409, 'Project audit limit reached')
        jid, now = str(uuid.uuid4()), int(time.time())
        c.execute("INSERT INTO recovery_audit_jobs(id,project_id,preview_id,input_pin,state,created,updated) VALUES(?,?,?,?,'QUEUED',?,?)", (jid, pid, preview, pin, now, now))
        event(c, jid, 'QUEUED')
        return public(find(c, pid, jid))


def expire(c, now):
    for row in db.many(c, "SELECT id FROM recovery_audit_jobs WHERE state='RUNNING' AND lease<=?", (now,)):
        c.execute("UPDATE recovery_audit_jobs SET state='FAILED',token=NULL,lease=NULL,error='LEASE_EXPIRED',updated=? WHERE id=?", (now, row['id']))
        event(c, row['id'], 'FAILED', 'LEASE_EXPIRED')


def claim(pid):
    with db.transaction() as c:
        require(c)
        from . import main
        main.from_project(c, pid)
        now = int(time.time()); expire(c, now)
        if db.one(c, "SELECT id FROM recovery_audit_jobs WHERE state='RUNNING'"):
            raise HTTPException(409, 'Local audit worker busy')
        row = db.one(c, "SELECT * FROM recovery_audit_jobs WHERE project_id=? AND state='QUEUED' ORDER BY created,id LIMIT 1", (pid,))
        if not row: return None
        token = uuid.uuid4().hex
        c.execute("UPDATE recovery_audit_jobs SET state='RUNNING',attempts=attempts+1,token=?,lease=?,updated=? WHERE id=?", (token, now+LEASE, now, row['id']))
        event(c, row['id'], 'RUNNING')
        return find(c, pid, row['id'])


def transition(pid, jid, action):
    with db.transaction() as c:
        require(c); expire(c, int(time.time()))
        row = find(c, pid, jid)
        if action == 'retry':
            if row['state'] != 'FAILED' or row['attempts'] >= MAX_ATTEMPTS: raise HTTPException(409, 'Job not retryable')
            _, pin = snapshot(c, pid, row['preview_id'])
            if pin != row['input_pin']: raise HTTPException(409, 'Stale job; queue current preview')
            state = 'QUEUED'
        else:
            if row['state'] != 'QUEUED': raise HTTPException(409, 'Only queued jobs can be cancelled')
            state = 'CANCELLED'
        c.execute('UPDATE recovery_audit_jobs SET state=?,error=NULL,result_json=NULL,updated=? WHERE id=?', (state, int(time.time()), jid))
        event(c, jid, state)
        return public(find(c, pid, jid))


def verified_media(row, dest):
    from . import main
    root = main.OUT.resolve(); rel = Path(row['preview_file_relpath']); path = root / rel
    if rel.is_absolute() or '..' in rel.parts or any(p.is_symlink() for p in [path, *path.parents] if p != root and p.is_relative_to(root)) or root not in path.resolve().parents or not path.is_file():
        raise ValueError('Unsafe media path')
    h = hashlib.sha256(); size = 0
    with path.open('rb') as source, dest.open('xb') as target:
        for chunk in iter(lambda: source.read(1024*1024), b''):
            size += len(chunk)
            if size > MAX_BYTES: raise ValueError('Media too large')
            h.update(chunk); target.write(chunk)
    if size < 8 or h.hexdigest() != row['preview_file_sha256']: raise ValueError('Media changed')
    return {'video_sha256': h.hexdigest(), 'video_bytes': size}


def execute(job):
    with db.read() as c:
        c.execute('BEGIN'); row, pin = snapshot(c, job['project_id'], job['preview_id'])
        if pin != job['input_pin']: raise ValueError('Stale input')
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg: raise RuntimeError('FFmpeg unavailable')
    with tempfile.TemporaryDirectory(prefix='viralos-audit-') as tmp:
        path = Path(tmp)/'preview.mp4'; evidence = verified_media(row, path)
        subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file,pipe', '-f', 'mov', '-enable_drefs', '0', '-threads', '2', '-i', str(path), '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True, timeout=45, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with db.read() as c:
        c.execute('BEGIN'); fresh, current = snapshot(c, job['project_id'], job['preview_id'])
        if current != pin: raise ValueError('Stale input')
        with tempfile.TemporaryDirectory(prefix='viralos-recheck-') as tmp:
            if verified_media(fresh, Path(tmp)/'check.mp4') != evidence: raise ValueError('Media changed')
    return {**evidence, 'input_pin': pin, 'full_decode_passed': True, 'publication_authorized': False, 'human_review_required': True}


def run(pid):
    job = claim(pid)
    if not job: return {'state': 'EMPTY'}
    try:
        result = execute(job); state, error = 'SUCCEEDED', None
    except (HTTPException, ValueError, OSError, RuntimeError, subprocess.SubprocessError, sqlite3.Error):
        result, state, error = None, 'FAILED', 'LOCAL_AUDIT_FAILED'
    with db.transaction() as c:
        current = find(c, pid, job['id']); now = int(time.time())
        if current['state'] != 'RUNNING' or current['token'] != job['token'] or current['lease'] <= now:
            raise HTTPException(409, 'Worker lease no longer current')
        c.execute('UPDATE recovery_audit_jobs SET state=?,token=NULL,lease=NULL,error=?,result_json=?,updated=? WHERE id=?', (state, error, canonical(result) if result else None, now, job['id']))
        event(c, job['id'], state, error)
        return public(find(c, pid, job['id']))


class Enqueue(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    preview_id: str = Field(min_length=1, max_length=100)
    expected_input_pin: str = Field(pattern=r'^[a-f0-9]{64}$')
    confirmation: Literal['QUEUE_LOCAL_AUDIT']


def register(app):
    root = '/api/projects/{project_id}/recovery/audit-jobs'
    @app.get(root)
    def listing(project_id: str, response: Response):
        from . import main
        response.headers['Cache-Control'] = 'no-store'
        with db.read() as c:
            c.execute('BEGIN'); require(c); main.from_project(c, project_id)
            previews = []
            for row in db.many(c, 'SELECT preview_id FROM m25_localized_previews WHERE project_id=? ORDER BY created_at DESC LIMIT 30', (project_id,)):
                try:
                    _, pin = snapshot(c, project_id, row['preview_id']); previews.append({**row, 'input_pin': pin})
                except HTTPException: continue
            jobs = [public(r) for r in db.many(c, 'SELECT * FROM recovery_audit_jobs WHERE project_id=? ORDER BY created DESC,id LIMIT 100', (project_id,))]
            events = db.many(c, 'SELECT e.* FROM recovery_audit_events e JOIN recovery_audit_jobs j ON j.id=e.job_id WHERE j.project_id=? ORDER BY e.seq DESC LIMIT 300', (project_id,))
        return {'previews': previews, 'jobs': jobs, 'events': events, 'publication_authorized': False}
    @app.post(root)
    def queue(project_id: str, body: Enqueue): return enqueue(project_id, body.preview_id, body.expected_input_pin)
    @app.post(root+'/run-next')
    def worker(project_id: str): return run(project_id)
    @app.post(root+'/{job_id}/{action}')
    def change(project_id: str, job_id: str, action: Literal['retry','cancel']): return transition(project_id, job_id, action)
