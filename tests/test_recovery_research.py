"""Actual R004 fresh-project flow against staged canonical SQLite, not fake lineage."""
import pytest
from test_recovery_runtime import increment, populated, child, build


@pytest.mark.parametrize("locale,excerpt,engine", [("en-US", "The supplied report describes the original test observation.", "espeak"), ("hi-IN", "प्रस्तुत रिपोर्ट में परीक्षण के मूल अवलोकन का विवरण दिया गया है।", "espeak"), ("en-IN", "The supplied report describes an original test observation with several distinct recorded details about the local experiment and the sequence of observations during the review of the original fixture documentation and its results.", "espeak"), ("en-US", "The supplied report describes the original test observation.", "piper-fixture")])
def test_fresh_project_research_to_script(tmp_path,populated,increment,locale,excerpt,engine):
    source,pid=populated;root=tmp_path/'runtime';build(source,increment,root)
    # Existing fixture project already has a script; create a new manual project using its real plan structure.
    code='''import sys,uuid,json,hashlib,sqlite3,os,shutil,io,wave
from pathlib import Path
from app.recovery_runtime import create_app
from app import db,local_jobs
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
pid,locale,excerpt,engine=sys.argv[1:];new=str(uuid.uuid4());other=str(uuid.uuid4());t=local_jobs.now()
with db.transaction() as c:
 p=db.one(c,'SELECT * FROM content_projects WHERE project_id=?',(pid,))
 c.execute('UPDATE channels SET locale=? WHERE channel_id=?',(locale,p['channel_id']))
 cid=p['channel_id']
with TestClient(create_app(),base_url='http://localhost') as c:
 assert c.get('/api/recovery/channels').json()['channels'][0]['channel_id']==cid
 body={'channel_id':cid,'title':'Fresh research project','original_angle':'A distinct original local research angle','format':'SHORT','owner_confirmed':True}
 assert c.post('/api/recovery/projects',json={**body,'owner_confirmed':False}).status_code==409
 with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:c.post('/api/recovery/projects',json=body),range(2)))
 assert sorted(a.status_code for a in results)==[201,409],[a.text for a in results];new=next(a.json()['project_id'] for a in results if a.status_code==201)
 a=c.post('/api/recovery/projects',json={**body,'original_angle':'Second distinct original project angle'});assert a.status_code==201,a.text;other=a.json()['project_id']
 with db.transaction() as conn:conn.execute("UPDATE channels SET status='PAUSED' WHERE channel_id=?",(cid,))
 assert c.post('/api/recovery/projects',json={**body,'title':'Blocked project'}).status_code==409
 with db.transaction() as conn:conn.execute("UPDATE channels SET status='DRAFT' WHERE channel_id=?",(cid,))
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
 n='/api/recovery/projects/'+new+'/narration';os.environ.pop('VIRALOS_R006_ENGINE',None)
 assert c.get(n).json()['blockers']==['LOCAL_NARRATION_DISABLED']
 if engine=='espeak':
  exe=shutil.which('espeak-ng') or shutil.which('espeak');assert exe,'Local espeak fixture required'
  os.environ['VIRALOS_R006_ENGINE']='espeak';os.environ['VIRALOS_R006_ESPEAK']=exe
 else:
  # Executable protocol fixture produces a tone, not Piper inference.
  exe=Path('fixture-piper').resolve();exe.write_text('#!'+sys.executable+'\\nimport sys,wave,struct\\ntext=sys.stdin.buffer.read()\\nwith wave.open(sys.argv[sys.argv.index("--output_file")+1],"wb") as w:\\n w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes(struct.pack("<h",500)*11025)\\n');exe.chmod(0o755)
  model=Path('fixture.onnx').resolve();model.write_bytes(b'fixture only');cfg=Path(str(model)+'.json');cfg.write_text(json.dumps({'language':{'code':'hi_IN'},'audio':{'sample_rate':22050}}))
  os.environ.update(VIRALOS_R006_ENGINE='piper',VIRALOS_ENABLE_SCENE_PIPER='1',VIRALOS_SCENE_PIPER_EXECUTABLE=str(exe),VIRALOS_SCENE_PIPER_MODEL_EN_US=str(model))
  assert c.get(n).json()['blockers']==['PIPER_MODEL_LANGUAGE_MISMATCH']
  cfg.write_text(json.dumps({'language':{'code':'en_US'},'audio':{'sample_rate':22050}}))
 profile_key='VIRALOS_R018_VOICE_PROFILE_'+locale.replace('-','_').upper();os.environ.pop(profile_key,None)
 if locale=='hi-IN' or engine=='piper-fixture':
  profile=Path('reviewed-voice.json').resolve();word='परीक्षण' if locale=='hi-IN' else 'report';settings={'locale':locale,'pronunciations':{word:word+' '+word}}
  if locale=='hi-IN':settings.update(speed_wpm=150,pitch=60,variant='f1')
  profile.write_text(json.dumps(settings,ensure_ascii=False),encoding='utf8');os.environ[profile_key]=str(profile)
 a=c.get(n);assert a.status_code==200,a.text;preview=a.json();assert not preview['blockers']
 if locale=='hi-IN' or engine=='piper-fixture':
  assert preview['speech_plan'][0]['original_text']==parts[0]['text'] and word+' '+word in preview['speech_plan'][0]['spoken_text']
 reqn={**req,'expected_snapshot_sha256':preview['snapshot_sha256'],'voice_rights_confirmed':True}
 assert c.post(n,json={**reqn,'voice_rights_confirmed':False}).status_code==409
 assert c.post(n,json={**reqn,'expected_snapshot_sha256':'0'*64}).status_code==409
 if locale=='hi-IN' or engine=='piper-fixture':
  profile.write_bytes(profile.read_bytes()+b' ');assert c.post(n,json=reqn).status_code==409;reqn['expected_snapshot_sha256']=c.get(n).json()['snapshot_sha256']
 if engine=='piper-fixture':
  model.write_bytes(b'changed fixture');assert c.post(n,json=reqn).status_code==409;reqn['expected_snapshot_sha256']=c.get(n).json()['snapshot_sha256']
 jobs='/api/recovery/projects/'+new+'/production-jobs'
 def queue(kind,body):return c.post(jobs,json={**body,'kind':kind})
 def job_action(jid,action,confirm=True):return c.post(jobs+'/'+jid+'/'+action,json={'owner_confirmed':confirm})
 if engine=='espeak':
  with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:queue('NARRATION',reqn),range(2)))
  assert sorted(a.status_code for a in results)==[201,409],[a.text for a in results]
  jid=next(a.json()['job_id'] for a in results if a.status_code==201)
  assert job_action(jid,'run',False).status_code==409
  assert job_action(jid,'cancel').json()['status']=='CANCELLED'
  jid=queue('NARRATION',reqn).json()['job_id']
  with db.transaction() as conn:conn.execute("UPDATE recovery_production_jobs SET status='RUNNING',attempts=1 WHERE job_id=?",(jid,))
  assert job_action(jid,'run').json()['status']=='INTERRUPTED'
  assert job_action(jid,'retry').json()['status']=='QUEUED'
  orchestration='/api/recovery/projects/'+new+'/orchestration'
  assert c.get(orchestration).json()['eligible_jobs'][0]['job_id']==jid
  assert c.post(orchestration+'/dispatch',json={'owner_confirmed':False}).status_code==409
  if locale=='hi-IN':
   assert job_action(jid,'cancel').json()['status']=='CANCELLED'
   pipe='/api/recovery/projects/'+new+'/pipeline';assert c.get(pipe).json()['stage']=='NARRATION_REVIEW_REQUIRED'
   assert c.post(pipe,json={**reqn,'kind':'NARRATION','voice_rights_confirmed':False}).status_code==409
   approval=c.post(pipe,json={**reqn,'kind':'NARRATION'});assert approval.status_code==201,approval.text
   assert approval.json()['status']=='PENDING'
  worker=__import__('subprocess').run([sys.executable,'-m','app.recovery_worker','--project',new,'--execute'],capture_output=True,text=True,timeout=30)
  assert worker.returncode==0,worker.stderr;report=json.loads(worker.stdout);assert report['outcomes'][0]['outcome']=='SUCCEEDED'
  if locale=='hi-IN':
   assert report['pipeline']['created']==1;jid=report['pipeline']['outcomes'][0]['job_id'];assert c.get(pipe).json()['stage']=='ASSET_REVIEW_REQUIRED'
  doc=c.get(n).json()['result'];assert doc['production_job_id']==jid
  with db.transaction() as conn:conn.execute("UPDATE recovery_production_jobs SET status='RUNNING' WHERE job_id=?",(jid,))
  assert job_action(jid,'run').json()['status']=='SUCCEEDED'
  assert job_action(jid,'run').status_code==409
 else:
  with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:c.post(n,json=reqn),range(2)))
  assert sorted(a.status_code for a in results)==[201,409],[a.text for a in results];doc=next(a.json() for a in results if a.status_code==201)
 assert doc['owner_voice_rights_attested'];assert doc['timing']=='MEASURED_SCENE_PCM_NOT_WORD_ALIGNED' and not doc['publication_authorized']
 wav=c.get(n+'/narration.wav');assert wav.status_code==200 and hashlib.sha256(wav.content).hexdigest()==doc['wav_sha256']
 with wave.open(io.BytesIO(wav.content),'rb') as w:assert w.getnframes()==doc['sample_count'] and w.getframerate()==22050 and any(w.readframes(w.getnframes()))
 captions=c.get(n+'/captions.srt');assert captions.status_code==200 and hashlib.sha256(captions.content).hexdigest()==doc['captions_sha256'];assert len(doc['scene_timing'])==len(parts)
 if locale=='hi-IN' or engine=='piper-fixture':
  assert doc['scene_timing'][0]['spoken_text_sha256']!=doc['scene_timing'][0]['text_sha256'] and word+' '+word not in captions.content.decode()
 assert doc['scene_timing'][0]['start_sample']==0 and doc['scene_timing'][-1]['end_sample']==doc['sample_count']
 assert all(a['end_sample']==b['start_sample'] for a,b in zip(doc['scene_timing'],doc['scene_timing'][1:]))
 assert c.get(n).json()['result']==doc and c.post(n,json=reqn).status_code==409
 assert c.get('/api/recovery/projects/'+other+'/narration/narration.wav').status_code==409
 if engine=='espeak':
  import base64,subprocess
  from PIL import Image
  visual='/api/recovery/projects/'+new+'/visuals';v=c.get(visual);assert v.status_code==200,v.text;v=v.json();assert len(v['missing_scene_ids'])==len(parts)
  def visual_req(state):return {**req,'expected_snapshot_sha256':state['snapshot_sha256']}
  assert c.post(visual+'/render',json=visual_req(v)).status_code==409
  image=io.BytesIO();Image.new('RGB',(96,64),(40,120,160)).save(image,format='PNG')
  clip=Path('fixture-clip.mp4');subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=red:s=96x64:r=25','-t','0.4','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(clip)],check=True)
  for index,sceneid in enumerate(v['missing_scene_ids']):
   current=c.get(visual).json();kind='VIDEO' if index==1 else 'IMAGE';raw=clip.read_bytes() if kind=='VIDEO' else image.getvalue()
   payload={**visual_req(current),'scene_id':sceneid,'kind':kind,'media_base64':base64.b64encode(raw).decode(),'attribution':'Original generated test asset','rights_basis':'OWNER_ORIGINAL','rights_confirmed':True}
   assert c.post(visual+'/assign',json={**payload,'rights_confirmed':False}).status_code==409
   assert c.post(visual+'/assign',json={**payload,'media_base64':'YWFhYQ=='}).status_code==409
   assert c.post(visual+'/assign',json={**payload,'scene_id':'wrong'}).status_code==409
   stock='/api/recovery/projects/'+new+'/stock'
   photo={'id':71,'width':960,'height':640,'url':'https://www.pexels.com/photo/fixture-71/','photographer':'Fixture creator','photographer_url':'https://www.pexels.com/@fixture','alt':excerpt,'src':{'medium':'https://images.pexels.com/photos/71/fixture.jpg'}}
   movie={'id':72,'duration':1,'url':'https://www.pexels.com/video/fixture-72/','user':{'name':'Fixture creator','url':'https://www.pexels.com/@fixture'},'video_files':[{'id':73,'width':96,'height':64,'file_type':'video/mp4','quality':'sd','link':'https://videos.pexels.com/video-files/72/fixture.mp4'}]}
   discovery={**visual_req(current),'scene_id':sceneid,'kind':kind,'query':'fixture observation','provider_json':json.dumps({'photos':[photo,{**photo,'id':99,'src':{'medium':'https://evil.example/fixture.jpg'}}]} if kind=='IMAGE' else {'videos':[movie]})}
   assert c.post(stock,json={**discovery,'owner_confirmed':False}).status_code==409
   assert c.post(stock,json={**discovery,'expected_snapshot_sha256':'0'*64}).status_code==409
   a=c.post(stock,json=discovery);assert a.status_code==201,a.text;found=a.json();assert len(found['results'])==1 and not found['outbound_network_request_performed'] and not found['licence_independently_verified']
   assert c.get(stock).json()['discoveries'][0]==found
   selection={**payload,'rights_basis':'OWNER_LICENSED','discovery_id':found['discovery_id'],'discovery_sha256':found['record_sha256'],'result_id':found['results'][0]['result_id'],'owner_reviewed_provider_and_licence':True,'owner_attested_local_bytes_match':True}
   for change in ({'owner_reviewed_provider_and_licence':False},{'owner_attested_local_bytes_match':False},{'discovery_sha256':'0'*64},{'result_id':100},{'rights_basis':'OWNER_ORIGINAL'}):assert c.post(stock+'/select',json={**selection,**change}).status_code==409
   if locale=='en-IN':
    from app import recovery_stock_live as live
    calls=[]
    def fake_fetch(address,limit,types,key=None):
     calls.append((address,limit,key));return discovery['provider_json'].encode() if key else raw
    live.fetch=fake_fetch
    live_request={k:x for k,x in discovery.items() if k!='provider_json'};live_request['allow_network']=True
    os.environ.pop('VIRALOS_R010_ENABLE_PEXELS',None)
    assert c.post(stock+'/live-search',json=live_request).status_code==409 and not calls
    os.environ.update(VIRALOS_R010_ENABLE_PEXELS='1',VIRALOS_PEXELS_API_KEY='fixture-secret')
    assert c.post(stock+'/live-search',json={**live_request,'allow_network':False}).status_code==409 and not calls
    a=c.post(stock+'/live-search',json=live_request);assert a.status_code==201,a.text;live_found=a.json();assert live_found['outbound_network_request_performed'] and 'fixture-secret' not in a.text
    assert calls[0][0].startswith('https://api.pexels.com/v1/'+('search?' if kind=='IMAGE' else 'videos/search?'))
    acq={**visual_req(current),'scene_id':sceneid,'discovery_id':live_found['discovery_id'],'discovery_sha256':live_found['record_sha256'],'result_id':live_found['results'][0]['result_id'],'allow_network':True,'owner_reviewed_provider_and_licence':True}
    assert c.post(stock+'/live-acquire',json={**acq,'discovery_id':found['discovery_id'],'discovery_sha256':found['record_sha256']}).status_code==409
    assert c.post(stock+'/live-acquire',json={**acq,'owner_reviewed_provider_and_licence':False}).status_code==409 and len(calls)==1
    a=c.post(stock+'/live-acquire',json=acq);assert a.status_code==201,a.text;prov=next(x for x in a.json()['assets'] if x['scene_id']==sceneid)['stock_provenance'];assert prov['downloaded_from_selected_url'] and prov['download_sha256']==hashlib.sha256(raw).hexdigest() and calls[-1][2] is None
   else:
    a=c.post(stock+'/select',json=selection);assert a.status_code==201,a.text;prov=next(x for x in a.json()['assets'] if x['scene_id']==sceneid)['stock_provenance'];assert prov['discovery_sha256']==found['record_sha256'] and not prov['local_bytes_provider_match_verified']
   assert c.post(stock+'/select',json=selection).status_code==409
   try:
    with db.transaction() as conn:conn.execute('DELETE FROM recovery_stock_discoveries WHERE discovery_id=?',(found['discovery_id'],))
   except sqlite3.IntegrityError:pass
   else:raise AssertionError('Discovery receipt mutable')
   assert c.post(visual+'/assign',json=payload).status_code==409
  v=c.get(visual).json();assert not v['missing_scene_ids'];assert c.post(visual+'/render',json={**visual_req(v),'expected_snapshot_sha256':'0'*64}).status_code==409
  pipeline='/api/recovery/projects/'+new+'/pipeline';assert c.get(pipeline).json()['stage']=='RENDER_REVIEW_REQUIRED'
  render_command={**visual_req(v),'voice_rights_confirmed':False,'kind':'RENDER'}
  if locale in ('en-US','en-IN') and engine=='espeak':render_command['render_profile']='FULL_HD_MOTION'
  assert c.post(pipeline,json={**render_command,'owner_confirmed':False}).status_code==409
  a=c.post(pipeline,json=render_command);assert a.status_code==201,a.text;step=a.json();assert step['status']=='PENDING' and step['job_id'] is None
  assert c.post(pipeline,json=render_command).status_code==409
  a=c.post(orchestration+'/dispatch',json={'owner_confirmed':True,'max_jobs':3});assert a.status_code==200 and a.json()['outcomes'][0]['outcome']=='SUCCEEDED',a.text;assert a.json()['pipeline']['created']==1;renderjid=a.json()['pipeline']['outcomes'][0]['job_id'];draft=c.get(visual).json()['draft'];assert draft['production_job_id']==renderjid
  overview=c.get(pipeline).json();assert overview['stage']=='DRAFT_READY' and overview['checkpoints'][-1]['job_status']=='SUCCEEDED';assert c.post(orchestration+'/dispatch',json={'owner_confirmed':True,'max_jobs':3}).json()['processed']==0
  assert draft['media']['full_decode_passed'] and not draft['publication_authorized'];assert (draft['media']['width'],draft['media']['height'])==((1080,1920) if render_command.get('render_profile') else (360,640));assert draft['media']['render_profile']==render_command.get('render_profile','PREVIEW')
  if render_command.get('render_profile')=='FULL_HD_MOTION':assert draft['media']['motion_stills']==1 and draft['media']['freeze_dissolves']==len(parts)-1
  result=c.get(visual+'/draft.mp4');assert result.status_code==200 and hashlib.sha256(result.content).hexdigest()==draft['mp4_sha256'];assert c.post(visual+'/render',json=visual_req(v)).status_code==409
  if locale=='hi-IN':
   from app import recovery_visuals as vv
   from unittest.mock import patch
   previous=c.get(visual).json();pin=previous['draft_receipt_sha256'];old_bytes=result.content;old_doc=draft
   import math,struct
   bed=io.BytesIO()
   with wave.open(bed,'wb') as w:
    w.setparams((1,2,22050,0,'NONE','not compressed'));w.writeframes(b''.join(struct.pack('<h',int(2500*math.sin(2*math.pi*330*i/22050))) for i in range(22050)))
   music={'wav_base64':base64.b64encode(bed.getvalue()).decode(),'attribution':'Original test loop','rights_basis':'OWNER_ORIGINAL','rights_confirmed':True}
   request={**visual_req(previous),'expected_draft_sha256':pin,'render_profile':'FULL_HD','audio_mix':{'music':music}}
   assert c.post(visual+'/render',json={**request,'audio_mix':{'music':{**music,'rights_confirmed':False}}}).status_code==422
   assert c.post(visual+'/render',json={**request,'expected_draft_sha256':'0'*64}).status_code==409
   with patch.object(vv,'compose',side_effect=ValueError('injected failure')):
    assert c.post(visual+'/render',json=request).status_code==409
   assert c.get(visual+'/draft.mp4').content==old_bytes and c.get(visual+'/versions').json()['versions']==[]
   a=c.post(pipeline,json={**request,'kind':'RENDER','voice_rights_confirmed':False});assert a.status_code==201,a.text
   assert c.post(visual+'/render',json=request).status_code==409
   a=c.post(orchestration+'/dispatch',json={'owner_confirmed':True,'max_jobs':3});assert a.status_code==200 and a.json()['outcomes'][0]['outcome']=='SUCCEEDED',a.text
   now=c.get(visual).json();draft=now['draft'];result=c.get(visual+'/draft.mp4')
   assert draft['supersedes_receipt_sha256']==pin and now['snapshot_sha256']==previous['snapshot_sha256'] and now['assets']==previous['assets']
   assert draft['media']['width']==1080 and result.content!=old_bytes
   master=draft['media']['audio_mastering'];assert master['encoded_audio_measured'] and master['music']['sha256']==hashlib.sha256(bed.getvalue()).hexdigest() and abs(master['integrated_lufs']+16)<=3 and master['true_peak_dbtp']<=-.5
   history=c.get(visual+'/versions').json()['versions'];assert len(history)==1 and history[0]['receipt']==old_doc and history[0]['historical']
   url=visual+'/versions/'+pin+'/draft.mp4';assert c.get(url).content==old_bytes
   assert c.get('/api/recovery/projects/'+other+'/visuals/versions/'+pin+'/draft.mp4').status_code==404
   assert c.post(visual+'/render',json=request).status_code==409
   try:
    with db.transaction() as conn:conn.execute('DELETE FROM recovery_render_versions WHERE project_id=?',(new,))
   except sqlite3.IntegrityError:pass
   else:raise AssertionError('Archived render mutable')
  current=c.get(visual).json();replacement=io.BytesIO();Image.new('RGB',(96,64),(20,200,60)).save(replacement,format='PNG')
  replace={**visual_req(current),'scene_id':v['assets'][0]['scene_id'],'kind':'IMAGE','media_base64':base64.b64encode(replacement.getvalue()).decode(),'attribution':'Original replacement fixture','rights_basis':'OWNER_ORIGINAL','rights_confirmed':True}
  assert c.post(visual+'/replace',json={**replace,'rights_confirmed':False}).status_code==409
  if locale=='en-IN':
   # Real large PNG, mocked provider transport. Both history and current bytes stay hash-bound.
   import random
   pixels=random.Random(42).randbytes(1100*1000*3);large=io.BytesIO();Image.frombytes('RGB',(1100,1000),pixels).save(large,format='PNG');raw=large.getvalue();assert 2097152<len(raw)<8388608
   photo={'id':91,'width':1100,'height':1000,'url':'https://www.pexels.com/photo/fixture-91/','photographer':'Fixture creator','photographer_url':'https://www.pexels.com/@fixture','alt':excerpt,'src':{'medium':'https://images.pexels.com/photos/91/fixture.png'}}
   discovery={'provider_json':json.dumps({'photos':[photo]})};live_request={**visual_req(current),'scene_id':replace['scene_id'],'kind':'IMAGE','query':'fixture replacement','allow_network':True,'replace_existing':True}
   assert c.post(stock+'/live-search',json={**live_request,'replace_existing':False}).status_code==409
   a=c.post(stock+'/live-search',json=live_request);assert a.status_code==201,a.text;live_found=a.json()
   acq={**visual_req(current),'scene_id':replace['scene_id'],'discovery_id':live_found['discovery_id'],'discovery_sha256':live_found['record_sha256'],'result_id':91,'allow_network':True,'owner_reviewed_provider_and_licence':True,'replace_existing':True}
   assert c.post(stock+'/live-acquire',json={**acq,'replace_existing':False}).status_code==409
   a=c.post(stock+'/live-acquire',json=acq);assert a.status_code==201,a.text;revised=a.json();assert next(x for x in revised['assets'] if x['scene_id']==replace['scene_id'])['media_sha256']==hashlib.sha256(raw).hexdigest()
   assert c.post(stock+'/live-acquire',json=acq).status_code==409
  else:
   a=c.post(visual+'/replace',json=replace);assert a.status_code==201,a.text;revised=a.json()
  assert revised['draft'] is None and revised['snapshot_sha256']!=current['snapshot_sha256']
  assert c.get(visual+'/draft.mp4').status_code==404 and c.post(visual+'/replace',json=replace).status_code==409
  if locale=='hi-IN':assert c.get(url).content==old_bytes
  history=c.get(visual+'/revisions');assert history.status_code==200,history.text;record=history.json()['revisions'][0];assert record['prior_draft_receipt']==draft
  with db.read() as conn:
   prior=db.one(conn,'SELECT * FROM recovery_visual_revisions WHERE revision_id=?',(record['revision_id'],));assert prior['prior_mp4']==result.content
  a=queue('RENDER',{**visual_req(revised),'voice_rights_confirmed':False});assert a.status_code==201,a.text;jid2=a.json()['job_id']
  assert c.post(visual+'/replace',json={**replace,'expected_snapshot_sha256':revised['snapshot_sha256']}).status_code==409
  assert job_action(jid2,'run').json()['status']=='SUCCEEDED';newdraft=c.get(visual).json()['draft'];assert newdraft['mp4_sha256']!=draft['mp4_sha256']
  if locale=='en-IN':
   latest=c.get(visual).json();disc={**visual_req(latest),'scene_id':replace['scene_id'],'kind':'IMAGE','query':'fixture offline replacement','provider_json':discovery['provider_json'],'replace_existing':True}
   a=c.post(stock,json=disc);assert a.status_code==201,a.text;found=a.json()
   select={**replace,**visual_req(latest),'rights_basis':'OWNER_LICENSED','discovery_id':found['discovery_id'],'discovery_sha256':found['record_sha256'],'result_id':91,'owner_reviewed_provider_and_licence':True,'owner_attested_local_bytes_match':True,'replace_existing':True}
   assert c.post(stock+'/select',json={**select,'owner_attested_local_bytes_match':False}).status_code==409
   a=c.post(stock+'/select',json=select);assert a.status_code==201,a.text
   with db.read() as conn:
    saved_big=db.one(conn,'SELECT prior_asset FROM recovery_visual_revisions WHERE project_id=? AND length(prior_asset)>2097152',(new,));assert saved_big['prior_asset']==raw
   assert c.get(visual+'/draft.mp4').status_code==404
  with db.transaction() as conn:conn.execute('UPDATE recovery_visual_assets SET media=? WHERE project_id=? AND scene_id=?',(b'x',new,v['assets'][0]['scene_id']))
  assert c.get(visual+'/draft.mp4').status_code==409
 with db.transaction() as conn:conn.execute('UPDATE recovery_fresh_narration SET wav=? WHERE project_id=?',(b'x'*44,new))
 assert c.get(n+'/narration.wav').status_code==409
 with db.transaction() as conn:conn.execute('UPDATE scenes SET spec_sha256=? WHERE scene_id=?',('0'*64,saved['scenes'][0]['scene_id']))
 assert c.get(scene).status_code==409
 assert c.post(scene,json=req).status_code==409
'''
    r=child(root,code,pid,locale,excerpt,engine);assert r.returncode==0,r.stdout+r.stderr
