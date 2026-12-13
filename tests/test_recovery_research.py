"""Actual R004 fresh-project flow against staged canonical SQLite, not fake lineage."""
import pytest
from test_recovery_runtime import increment, populated, child, build


@pytest.mark.parametrize("locale,excerpt", [("en-US", "The supplied report describes the original test observation."), ("hi-IN", "प्रस्तुत रिपोर्ट में परीक्षण के मूल अवलोकन का विवरण दिया गया है।"), ("en-IN", "The supplied report describes an original test observation with several distinct recorded details about the local experiment and the sequence of observations during the review of the original fixture documentation and its results.")])
def test_fresh_project_research_to_script(tmp_path,populated,increment,locale,excerpt):
    source,pid=populated;root=tmp_path/'runtime';build(source,increment,root)
    # Existing fixture project already has a script; create a new manual project using its real plan structure.
    code='''import sys,uuid,json,hashlib,sqlite3
from app.recovery_runtime import create_app
from app import db,local_jobs
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
pid,locale,excerpt=sys.argv[1:];new=str(uuid.uuid4());other=str(uuid.uuid4());t=local_jobs.now()
with db.transaction() as c:
 p=db.one(c,'SELECT * FROM content_projects WHERE project_id=?',(pid,))
 c.execute('UPDATE channels SET locale=? WHERE channel_id=?',(locale,p['channel_id']))
 for ident in (new,other):
  c.execute('INSERT INTO content_projects(project_id,channel_id,topic_id,domain_id,editorial_angle,angle_sha256,format,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',(ident,p['channel_id'],p['topic_id'],p['domain_id'],'Fresh test '+ident,hashlib.sha256(ident.encode()).hexdigest(),'SHORT',t,t))
  c.execute('INSERT INTO research_plans VALUES(?,?,?,?,?,?,?,?,?)',(str(uuid.uuid4()),p['channel_id'],p['topic_id'],p['domain_id'],'QUICK_VERIFIED_BRIEF',json.dumps({'project_id':ident,'mode':'MANUAL_EVIDENCE_FIRST'}),'DRAFT',t,t))
with TestClient(create_app(),base_url='http://localhost') as c:
 r='/api/recovery/projects/'+new+'/research';old='/api/recovery/projects/'+pid+'/research';o='/api/recovery/projects/'+other+'/research'
 def get(path=r):
  a=c.get(path);assert a.status_code==200,a.text;return a.json()
 def post(action,**fields):return c.post(r+'/'+action,json={'expected_snapshot_sha256':get()['snapshot_sha256'],'reviewer':'Owner','note':'Reviewed supplied evidence','owner_confirmed':True,**fields})
 assert 'PROJECT_NOT_EDITABLE' in get(old)['edit_blockers']
 assert post('draft').status_code==409
 feed={'feed_url':'https://example.org/feed','publisher':'Fixture publisher','locale':locale,'feed_xml':'<rss><channel><item><title>Fixture</title><link>https://example.org/item</link><description>'+excerpt+'</description></item></channel></rss>'}
 initial=get()['snapshot_sha256'];assert post('import-feed',**feed,owner_confirmed=False).status_code==409
 assert post('import-feed',**{**feed,'locale':('en-US' if locale=='en-IN' else 'en-IN')}).status_code==409
 payload={'expected_snapshot_sha256':initial,'reviewer':'Owner','note':'Reviewed supplied evidence','owner_confirmed':True,**feed}
 with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:c.post(r+'/import-feed',json=payload),range(2)))
 assert sorted(a.status_code for a in results)==[200,409], [a.text for a in results];v=get();s=v['sources'][0];assert s['text_excerpt']==excerpt and not get(o)['sources'];assert post('import-feed',**feed).status_code==409
 assert c.post(r+'/attach',json={'expected_snapshot_sha256':initial,'reviewer':'Owner','note':'Reviewed evidence','owner_confirmed':True,'source_version_id':s['source_version_id'],'exact_excerpt':s['text_excerpt']}).status_code==409
 assert post('attach',source_version_id=s['source_version_id'],exact_excerpt='This is not a real excerpt.').status_code==409
 a=post('attach',source_version_id=s['source_version_id'],exact_excerpt=s['text_excerpt']);assert a.status_code==200,a.text;cl=a.json()['claims'][0];assert post('draft').status_code==409
 assert post('review',claim_id=cl['claim_id'],status='REFUTED').status_code==200;assert post('draft').status_code==409
 assert post('review',claim_id=cl['claim_id'],status='SUPPORTED').status_code==200
 try:
  with db.transaction() as conn:conn.execute('UPDATE source_versions SET text_excerpt=? WHERE source_version_id=?',('tampered',s['source_version_id']))
 except sqlite3.IntegrityError:pass
 else:raise AssertionError('Source version mutable')
 with db.transaction() as conn:conn.execute('UPDATE claims SET proposition=? WHERE claim_id=?',('tampered claim',cl['claim_id']))
 assert post('draft').status_code==409
 with db.transaction() as conn:conn.execute('UPDATE claims SET proposition=? WHERE claim_id=?',(s['text_excerpt'],cl['claim_id']))
 a=post('draft');assert a.status_code==200,a.text;d=a.json();assert d['script_text']==s['text_excerpt'] and not d['publication_authorized'];assert post('draft').status_code==409
 with db.read() as conn:
  script=db.one(conn,'SELECT * FROM scripts WHERE project_id=?',(new,));link=db.one(conn,'SELECT * FROM script_claim_links WHERE script_version_id=?',(script['script_version_id'],));assert script['script_text'][link['span_start']:link['span_end']]==s['text_excerpt'];assert conn.execute('SELECT count(*) FROM canonical_production_lineage').fetchone()[0]==0
  assert not conn.execute('PRAGMA foreign_key_check').fetchall()
 scene='/api/recovery/projects/'+new+'/scenes';assert c.get('/api/recovery/projects/'+other+'/scenes').status_code==409
 a=c.get(scene);assert a.status_code==200,a.text;preview=a.json();parts=preview['proposed_scenes'];assert len(parts)==(2 if locale=='en-IN' else 1);assert preview['timing']=='ESTIMATED_NOT_ALIGNED' and not preview['publication_authorized'];assert all(d['script_text'][x['span_start']:x['span_end']]==x['text'] and x['claim_ids']==[cl['claim_id']] for x in parts)
 req={'expected_snapshot_sha256':preview['snapshot_sha256'],'reviewer':'Owner','note':'Reviewed exact draft scenes','owner_confirmed':True}
 assert c.post(scene,json={**req,'owner_confirmed':False}).status_code==409
 assert c.post(scene,json={**req,'expected_snapshot_sha256':'0'*64}).status_code==409
 with db.transaction() as conn:conn.execute('UPDATE claims SET review_reason=? WHERE claim_id=?',('Changed review',cl['claim_id']))
 assert c.get(scene).status_code==409
 with db.transaction() as conn:conn.execute('UPDATE claims SET review_reason=? WHERE claim_id=?',('Reviewed supplied evidence',cl['claim_id']))
 assert c.get(scene).json()['snapshot_sha256']==preview['snapshot_sha256']
 with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:c.post(scene,json=req),range(2)))
 assert sorted(a.status_code for a in results)==[200,409],[a.text for a in results]
 saved=c.get(scene).json();assert not saved['proposed_scenes'] and len(saved['scenes'])==len(parts)
 assert c.post(scene,json={**req,'expected_snapshot_sha256':saved['snapshot_sha256']}).status_code==409
 with db.read() as conn:
  assert db.one(conn,'SELECT status FROM content_projects WHERE project_id=?',(new,))['status']=='PRODUCING'
  assert conn.execute('SELECT count(*) FROM canonical_production_lineage').fetchone()[0]==0
  assert not conn.execute('PRAGMA foreign_key_check').fetchall()
 with db.transaction() as conn:conn.execute('UPDATE scenes SET spec_sha256=? WHERE scene_id=?',('0'*64,saved['scenes'][0]['scene_id']))
 assert c.get(scene).status_code==409
 assert c.post(scene,json=req).status_code==409
'''
    r=child(root,code,pid,locale,excerpt);assert r.returncode==0,r.stdout+r.stderr
