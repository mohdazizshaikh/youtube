"""Separate recovered offline production API; never load the legacy upload app."""
from contextlib import asynccontextmanager, closing
import json
import os
from pathlib import Path
import sqlite3
from fastapi import FastAPI, Response
from fastapi.responses import FileResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field
from .local_http_guard import local_http_guard
from tools.build_recovery_runtime import INCREMENT_PIN, schema, check

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT/'runtime.sqlite'
MARKER = ROOT/'runtime.json'
QUEUE = '/api/projects/{project_id}/localized-production-queue'
TARGET = QUEUE+'/{target_id}'
RESEARCH = TARGET+'/research-evidence'
ALLOWED = {('GET',QUEUE),('GET',TARGET),('GET',TARGET+'/narrative'),('POST',TARGET+'/narrative/editorial-preview'),('POST',TARGET),('GET',RESEARCH),('POST',RESEARCH+'/import-feed'),('POST',RESEARCH+'/attach'),('POST',RESEARCH+'/review'),('POST',RESEARCH+'/sufficient')}


def validate():
    if not DB.is_file() or DB.is_symlink() or not MARKER.is_file() or MARKER.is_symlink():
        raise RuntimeError('Build an isolated recovery runtime first')
    r = json.loads(MARKER.read_text(encoding='utf8'))
    if r.get('schema') != 'VIRALOS_RECOVERY_RUNTIME_R003' or r.get('increment_manifest_sha256') != INCREMENT_PIN or r.get('publication_authorized') is not False:
        raise RuntimeError('Invalid recovery marker')
    if not {'R006','R007','R008','R009','R010','R012','R013','R016'} <= set(r.get('recovery_migrations', {})):
        raise RuntimeError('R016 staged schema required; build or clone-upgrade an isolated runtime')
    with closing(sqlite3.connect(DB)) as c:
        c.execute('PRAGMA foreign_keys=ON'); check(c)
        if schema(c) != r['schema_sha256']:
            raise RuntimeError('Runtime schema changed')
    return r


def create_app():
    # Do not import recovered modules from the normal R002 application.
    validate()
    from . import db, localized_production_queue as queue, production_research as research
    @asynccontextmanager
    async def lifespan(app):
        if db.path() != DB.resolve():
            raise RuntimeError('VIRALOS_DB must point at the isolated runtime database')
        validate(); yield
    app = FastAPI(title='ViralOS isolated recovery runtime', lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.middleware('http')(local_http_guard)
    # Register exact recovered handlers without exposing external model or publishing paths.
    scratch = FastAPI(); queue.register(scratch); research.register(scratch)
    selected = [r for r in scratch.routes if isinstance(r,APIRoute) and any((m,r.path) in ALLOWED for m in r.methods)]
    if {(m,r.path) for r in selected for m in r.methods} != ALLOWED:
        raise RuntimeError('Recovered route contract changed')
    app.router.routes.extend(selected)
    from . import recovery_research, recovery_scenes, recovery_projects, recovery_narration, recovery_visuals, recovery_production_jobs, recovery_stock, recovery_stock_live, recovery_worker, recovery_pipeline
    recovery_research.register(app)
    recovery_scenes.register(app)
    recovery_projects.register(app)
    from . import recovery_narration_version_routes
    recovery_narration_version_routes.register(app)
    from . import recovery_visual_batch_routes
    recovery_visual_batch_routes.register(app)
    from . import recovery_caption_routes
    recovery_caption_routes.register(app)
    recovery_narration.register(app)
    recovery_visuals.register(app)
    recovery_production_jobs.register(app)
    recovery_stock.register(app)
    recovery_stock_live.register(app)
    recovery_worker.register(app)
    recovery_pipeline.register(app)
    @app.get('/')
    def home():
        return FileResponse(ROOT/'app/static/recovery_runtime.html', headers={'Cache-Control':'no-store','Content-Security-Policy':"default-src 'none'; script-src 'self'; connect-src 'self'; media-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
    @app.get('/recovery-runtime.js')
    def javascript():
        return FileResponse(ROOT/'app/static/recovery_runtime.js', media_type='application/javascript', headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    @app.get('/recovery-narration-versions.js')
    def narration_version_javascript():
        return FileResponse(ROOT/'app/static/recovery_narration_versions.js', media_type='application/javascript', headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    @app.get('/recovery-restore-controls.js')
    def restoration_javascript():
        return FileResponse(ROOT/'app/static/recovery_restore_controls.js',media_type='application/javascript',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    @app.get('/recovery-batch-controls.js')
    def batch_javascript():
        return FileResponse(ROOT/'app/static/recovery_batch_controls.js',media_type='application/javascript',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    @app.get('/recovery-caption-controls.js')
    def caption_javascript():
        return FileResponse(ROOT/'app/static/recovery_caption_controls.js',media_type='application/javascript',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    @app.get('/api/recovery/runtime')
    def status(response: Response):
        response.headers['Cache-Control']='no-store'
        return {'mode':'ISOLATED_OFFLINE_RECOVERY','stock_network_enabled':os.getenv('VIRALOS_R010_ENABLE_PEXELS')=='1','publication_authorized':False,'route_count':len(ALLOWED),'fresh_research_route_count':5,'fresh_scene_route_count':2,'fresh_narration_route_count':3,'fresh_visual_route_count':8,'production_job_route_count':3,'stock_route_count':5,'migration_count':len(validate()['migrations'])}
    class FeedPreview(BaseModel):
        feed_xml: str = Field(min_length=1,max_length=262144)
        feed_url: str = Field(min_length=8,max_length=2000)
    @app.post('/api/recovery/feed-preview')
    def feed_preview(body: FeedPreview):
        return {'entries':research.parse(body),'independent_sources_verified':False,'outbound_network_request_performed':False}
    @app.get('/api/recovery/projects')
    def projects(response: Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            return {'projects':db.many(c,'SELECT project_id,editorial_angle,status,format FROM content_projects ORDER BY project_id LIMIT 100'),'publication_authorized':False}
    return app


if __name__ == '__main__':
    import uvicorn
    validate()
    os.environ['VIRALOS_DB'] = str(DB)
    uvicorn.run(create_app(),host='127.0.0.1',port=8766)
