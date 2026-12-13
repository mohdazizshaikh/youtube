"""R004 fresh-project evidence-to-script path, isolated runtime only.
Historical follow-up lineage remains under the recovered queue API.
"""
import hashlib
import json
import uuid
from typing import Literal
from fastapi import HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from . import db, local_jobs


def sha(text): return hashlib.sha256(text.encode('utf8')).hexdigest()
def canon(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
def uid(): return str(uuid.uuid4())
def fail(message, status=409): raise HTTPException(status, message)


class Command(BaseModel):
    model_config = ConfigDict(extra='forbid')
    expected_snapshot_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    reviewer: str = Field(min_length=1, max_length=120)
    note: str = Field(min_length=5, max_length=500)
    owner_confirmed: StrictBool


class Feed(Command):
    feed_url: str = Field(min_length=8,max_length=2000)
    feed_xml: str = Field(min_length=1,max_length=262144)
    publisher: str = Field(min_length=2,max_length=150)
    locale: Literal['hi-IN','en-IN','en-US']


class Attach(Command):
    source_version_id: str = Field(min_length=1,max_length=100)
    exact_excerpt: str = Field(min_length=15,max_length=900)


class Review(Command):
    claim_id: str = Field(min_length=1,max_length=100)
    status: Literal['SUPPORTED','REFUTED','REQUIRES_HUMAN_REVIEW']


def state(c, pid):
    p=db.one(c,'SELECT p.*,ch.locale,ch.status AS channel_status FROM content_projects p JOIN channels ch ON ch.channel_id=p.channel_id WHERE p.project_id=?',(pid,))
    if not p: fail('Project not found',404)
    if db.one(c,'SELECT target_project_id FROM canonical_production_lineage WHERE target_project_id=?',(pid,)):
        fail('Historical follow-up must use its original queue')
    plans=db.many(c,"SELECT * FROM research_plans WHERE channel_id=? AND json_extract(plan_json,'$.project_id')=?",(p['channel_id'],pid))
    if len(plans)!=1 or plans[0]['topic_id']!=p['topic_id'] or plans[0]['domain_id']!=p['domain_id'] or json.loads(plans[0]['plan_json']).get('mode')!='MANUAL_EVIDENCE_FIRST':
        fail('Exactly one original manual project research plan required')
    plan=plans[0]
    sources=db.many(c,'SELECT v.*,s.canonical_url,s.original_publisher FROM m1_project_sources b JOIN source_versions v ON v.source_version_id=b.source_version_id JOIN sources s ON s.source_id=v.source_id WHERE b.project_id=? ORDER BY v.source_version_id LIMIT 101',(pid,))
    claims=db.many(c,'SELECT * FROM claims WHERE research_plan_id=? ORDER BY created_at,claim_id LIMIT 101',(plan['research_plan_id'],))
    edges=db.many(c,'SELECT e.* FROM evidence_edges e JOIN claims cl ON cl.claim_id=e.claim_id WHERE cl.research_plan_id=? ORDER BY e.evidence_edge_id LIMIT 501',(plan['research_plan_id'],))
    scripts=db.many(c,'SELECT script_version_id,content_sha256,revision FROM scripts WHERE project_id=? ORDER BY revision LIMIT 101',(pid,))
    if len(sources)>100 or len(claims)>100 or len(edges)>500: fail('Research capacity exceeded')
    valid={s['source_version_id']:s for s in sources if isinstance(s['text_excerpt'],str) and sha(s['text_excerpt'])==s['content_sha256'] and s['access_status'] in ('CAPTURED','METADATA_ONLY')}
    edit=[]
    if p['status'] not in ('DRAFT','RESEARCHING') or p['channel_status']=='PAUSED' or plan['status'] not in ('DRAFT','RUNNING','NEEDS_MORE_RESEARCH','HUMAN_ADJUDICATION_REQUIRED','SUFFICIENT_FOR_DRAFT') or scripts: edit.append('PROJECT_NOT_EDITABLE')
    if p['locale'] not in ('hi-IN','en-IN','en-US'): edit.append('UNSUPPORTED_LOCALE')
    def exact(e):
        s=valid.get(e['source_version_id']);return s is not None and s['original_language']==p['locale'] and bool(e['excerpt_or_value'].strip()) and e['excerpt_or_value'] in s['text_excerpt']
    supported={cl['claim_id'] for cl in claims for e in edges if e['claim_id']==cl['claim_id'] and e['relation']=='SUPPORTS' and e['excerpt_or_value']==cl['proposition'] and exact(e)}
    blockers=list(edit)
    if not claims: blockers.append('NO_CLAIMS')
    if any(cl['verification_status']!='SUPPORTED' or not (cl['reviewer_id'] or '').strip() or not (cl['review_reason'] or '').strip() for cl in claims): blockers.append('REVIEW_REQUIRED')
    if any(cl['claim_id'] not in supported for cl in claims) or any(not exact(e) for e in edges): blockers.append('EXACT_SUPPORT_REQUIRED')
    if any(e['relation'] in ('REFUTES','CORRECTION') for e in edges): blockers.append('CONFLICTING_EVIDENCE')
    snap={'project':p,'plan':plan,'sources':sources,'claims':claims,'edges':edges,'scripts':scripts}
    return {**snap,'snapshot_sha256':sha(canon(snap)),'edit_blockers':edit,'draft_blockers':blockers,'publication_authorized':False,'independent_fact_verification':False}


def guard(c,pid,b):
    if not b.owner_confirmed or not b.reviewer.strip() or len(b.note.strip())<5: fail('Explicit owner confirmation, reviewer and note required')
    v=state(c,pid)
    if v['snapshot_sha256']!=b.expected_snapshot_sha256: fail('Research snapshot changed; reload')
    if v['edit_blockers']: fail(', '.join(v['edit_blockers']))
    return v


def advance(c,v,status='RESEARCHING'):
    now=local_jobs.now();p=v['project'];plan=v['plan']
    c.execute('UPDATE research_plans SET status=?,updated_at=? WHERE research_plan_id=?',('SUFFICIENT_FOR_DRAFT' if status=='SCRIPTING' else 'RUNNING',now,plan['research_plan_id']))
    if c.execute('UPDATE content_projects SET status=?,revision=revision+1,updated_at=? WHERE project_id=? AND revision=?',(status,now,p['project_id'],p['revision'])).rowcount!=1: fail('Project changed')


def ingest(pid,b):
    from .production_research import parse
    entries=parse(b)
    if len(b.publisher.strip())<2: fail('Publisher required',422)
    with db.transaction() as c:
        v=guard(c,pid,b)
        if b.locale!=v['project']['locale']: fail('Feed language must match project locale')
        known={(s['canonical_url'],s['content_sha256']) for s in v['sources']};fresh=[e for e in entries if (e['url'],e['content_sha256']) not in known]
        if not fresh or len(v['sources'])+len(fresh)>100: fail('No new sources or source limit reached')
        now=local_jobs.now()
        for e in fresh:
            old=db.one(c,'SELECT * FROM sources WHERE canonical_url=?',(e['url'],));sid=old['source_id'] if old else uid()
            if not old:c.execute('INSERT INTO sources(source_id,canonical_url,original_publisher,source_class,created_at) VALUES(?,?,?,?,?)',(sid,e['url'],b.publisher.strip(),'MANUAL_SUPPLIED',now))
            # Preserve submitted publisher even when canonical URL already exists.
            prior=db.one(c,'SELECT * FROM source_versions WHERE source_id=? AND content_sha256=? AND retrieved_at=?',(sid,e['content_sha256'],now))
            metadata={'intake':'R004_OWNER_SUPPLIED_FEED','feed_url':b.feed_url,'feed_sha256':sha(b.feed_xml),'title':e['title'],'date_labels_unverified':e['date_labels'],'submitted_publisher':b.publisher.strip(),'reviewer':b.reviewer,'note':b.note,'not_downloaded':True}
            if prior:
                if prior['text_excerpt']!=e['excerpt'] or prior['original_language']!=b.locale or json.loads(prior['metadata_json'])!=metadata: fail('Source version provenance conflict; retry later')
                vid=prior['source_version_id']
            else:
                vid=uid();c.execute('INSERT INTO source_versions(source_version_id,source_id,retrieved_at,content_sha256,original_language,rights_policy_id,access_status,text_excerpt,metadata_json) VALUES(?,?,?,?,?,?,?,?,?)',(vid,sid,now,e['content_sha256'],b.locale,'UNKNOWN_RIGHTS_NOT_FOR_MEDIA','METADATA_ONLY',e['excerpt'],canon(metadata)))
            c.execute('INSERT INTO m1_project_sources(project_id,source_version_id,bound_at) VALUES(?,?,?)',(pid,vid,now))
        advance(c,v);return state(c,pid)


def attach(pid,b):
    with db.transaction() as c:
        v=guard(c,pid,b);s=next((s for s in v['sources'] if s['source_version_id']==b.source_version_id),None);t=b.exact_excerpt
        if not s or s['original_language']!=v['project']['locale'] or s['access_status'] not in ('CAPTURED','METADATA_ONLY') or not isinstance(s['text_excerpt'],str) or sha(s['text_excerpt'])!=s['content_sha256'] or t!=t.strip() or t not in s['text_excerpt']: fail('Exact current project-bound excerpt required')
        if any(cl['proposition']==t for cl in v['claims']) or len(v['claims'])>=100 or len(v['edges'])>=500: fail('Duplicate claim or capacity reached')
        cid=uid();now=local_jobs.now();pos=s['text_excerpt'].index(t)
        c.execute('INSERT INTO claims(claim_id,research_plan_id,proposition,claim_type,verification_status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)',(cid,v['plan']['research_plan_id'],t,'FACT','UNREVIEWED',now,now))
        c.execute('INSERT INTO evidence_edges(evidence_edge_id,claim_id,source_version_id,relation,locator,excerpt_or_value,human_review_required) VALUES(?,?,?,?,?,?,?)',(uid(),cid,s['source_version_id'],'SUPPORTS',f'Normalized excerpt chars {pos}:{pos+len(t)}',t,1))
        advance(c,v);return state(c,pid)


def review(pid,b):
    with db.transaction() as c:
        v=guard(c,pid,b);cl=next((cl for cl in v['claims'] if cl['claim_id']==b.claim_id),None)
        if not cl: fail('Claim not in project',404)
        if b.status=='SUPPORTED':
            sources={s['source_version_id']:s for s in v['sources']};edges=[e for e in v['edges'] if e['claim_id']==b.claim_id]
            if any(e['relation'] in ('REFUTES','CORRECTION') for e in edges) or not any(e['relation']=='SUPPORTS' and e['excerpt_or_value']==cl['proposition'] and (s:=sources.get(e['source_version_id'])) and s['original_language']==v['project']['locale'] and s['access_status'] in ('CAPTURED','METADATA_ONLY') and isinstance(s['text_excerpt'],str) and sha(s['text_excerpt'])==s['content_sha256'] and cl['proposition'] in s['text_excerpt'] for e in edges):fail('Current exact support without recorded conflict required')
        c.execute('UPDATE claims SET verification_status=?,reviewer_id=?,review_reason=?,updated_at=? WHERE claim_id=?',(b.status,b.reviewer,b.note,local_jobs.now(),b.claim_id));advance(c,v);return state(c,pid)


def draft(pid,b):
    with db.transaction() as c:
        v=guard(c,pid,b)
        if v['draft_blockers']: fail(', '.join(v['draft_blockers']))
        # Reuse the recovered deterministic narrative planner, not a model or invented lineage.
        from .production_narrative import build
        p=v['project'];n=build({'first_script_blockers':[],'title':p['editorial_angle'],'source_script_locale':p['locale'],'snapshot_sha256':v['snapshot_sha256']},{'claims':v['claims'],'edges':v['edges'],'plan_sha256':sha(v['plan']['plan_json'])},p['format'],'RESEARCH_ORDER')
        sid=uid();text=n['text'];meta={'origin':'R004_FRESH_PROJECT_OWNER_REVIEWED_DRAFT','evidence_snapshot_sha256':v['snapshot_sha256'],'reviewer':b.reviewer,'note':b.note,'editorial_sequence':n,'human_review_required':True,'publication_authorized':False}
        c.execute('INSERT INTO scripts(script_version_id,project_id,revision,original_language,script_text,narrative_plan_json,content_sha256,created_at) VALUES(?,?,?,?,?,?,?,?)',(sid,pid,1,p['locale'],text,canon(meta),sha(text),local_jobs.now()))
        for beat in n['beats']:c.execute('INSERT INTO script_claim_links(script_version_id,claim_id,span_start,span_end) VALUES(?,?,?,?)',(sid,beat['claim_id'],beat['span_start'],beat['span_end']))
        advance(c,v,'SCRIPTING');return {'script_version_id':sid,'script_text':text,'content_sha256':sha(text),'claim_count':len(n['beats']),'publication_authorized':False,'human_review_required':True}


def register(app):
    root='/api/recovery/projects/{project_id}/research'
    @app.get(root)
    def get(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:c.execute('BEGIN');return state(c,project_id)
    @app.post(root+'/import-feed')
    def feed(project_id:str,body:Feed):return ingest(project_id,body)
    @app.post(root+'/attach')
    def add(project_id:str,body:Attach):return attach(project_id,body)
    @app.post(root+'/review')
    def check(project_id:str,body:Review):return review(project_id,body)
    @app.post(root+'/draft')
    def create(project_id:str,body:Command):return draft(project_id,body)
