'use strict';
const $=id=>document.getElementById(id);
async function api(path,body){
  const r=await fetch(path,{cache:'no-store',...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})});
  const data=await r.json();if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:`Request failed (${r.status})`);return data;
}
async function run(button,fn){button.disabled=true;try{await fn();$('status').textContent='Local operation complete.';}catch(e){$('status').textContent=e.message;}finally{button.disabled=false;}}
$('queue').onclick=()=>run($('queue'),async()=>{const id=$('project').value;if(!id)throw Error('Select a project');$('queue-result').textContent=JSON.stringify(await api('/api/projects/'+encodeURIComponent(id)+'/localized-production-queue'),null,2);});
$('preview').onclick=()=>run($('preview'),async()=>{$('feed-result').textContent=JSON.stringify(await api('/api/recovery/feed-preview',{feed_url:$('feed-url').value,feed_xml:$('feed').value}),null,2);});
run($('queue'),async()=>{const status=await api('/api/recovery/runtime');const {projects}=await api('/api/recovery/projects');for(const p of projects){const opt=document.createElement('option');opt.value=p.project_id;opt.textContent=`${p.editorial_angle} — ${p.status}`;$('project').append(opt);} $('queue-result').textContent=`${status.migration_count} staged migrations; ${projects.length} projects listed. Select a project to inspect its improvement-derived queue.`;});
let research=null;
const researchRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/research';
function options(id,rows,key,label){$(id).replaceChildren();for(const r of rows){const o=document.createElement('option');o.value=r[key];o.textContent=label(r);$(id).append(o);}}
function showResearch(data){
  research=data;options('research-source',data.sources,'source_version_id',s=>s.original_publisher+' — '+s.canonical_url);
  options('research-claim',data.claims,'claim_id',c=>c.verification_status+' — '+c.proposition);
  $('research-source').onchange=()=>{$('source-excerpt').textContent=data.sources.find(s=>s.source_version_id===$('research-source').value)?.text_excerpt||'';};$('research-source').onchange();
  $('draft-preview').textContent=data.draft_blockers.length?data.draft_blockers.join('\n'):data.claims.map(c=>c.proposition).join('\n\n');
  $('research-result').textContent=JSON.stringify({status:data.project.status,locale:data.project.locale,sources:data.sources.length,claims:data.claims.length,blockers:data.draft_blockers},null,2);
}
$('project').addEventListener('change',()=>{research=null;for(const id of ['research-source','research-claim','source-excerpt','draft-preview','research-result'])$(id).replaceChildren();});
$('research-load').onclick=()=>run($('research-load'),async()=>{research=null;const path=researchRoot();const data=await api(path);if(path===researchRoot())showResearch(data);});
async function researchAction(action,fields){
  if(!research||research.project.project_id!==$('project').value)throw Error('Load current research first');
  const path=researchRoot();const body={expected_snapshot_sha256:research.snapshot_sha256,reviewer:$('reviewer').value,note:$('review-note').value,owner_confirmed:$('confirm-owner').checked,...fields};
  $('confirm-owner').checked=false;const result=await api(path+'/'+action,body);if(path!==researchRoot())return;
  if(action==='draft'){research=null;$('research-result').textContent=JSON.stringify(result,null,2);$('draft-preview').textContent=result.script_text;}else showResearch(result);
}
$('research-import').onclick=()=>run($('research-import'),()=>researchAction('import-feed',{feed_url:$('feed-url').value,feed_xml:$('feed').value,publisher:$('publisher').value,locale:research?.project.locale}));
$('research-attach').onclick=()=>run($('research-attach'),()=>researchAction('attach',{source_version_id:$('research-source').value,exact_excerpt:$('claim-excerpt').value}));
$('research-review').onclick=()=>run($('research-review'),()=>researchAction('review',{claim_id:$('research-claim').value,status:$('review-outcome').value}));
$('research-draft').onclick=()=>run($('research-draft'),()=>researchAction('draft',{}));

let sceneState=null;
const sceneRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/scenes';
function showScenes(data){sceneState=data;$('scene-result').textContent=JSON.stringify({locale:data.locale,timing:data.timing,seconds:data.estimated_duration_seconds,scenes:data.scenes.length?data.scenes.map(x=>JSON.parse(x.spec_json)):data.proposed_scenes},null,2);}
$('project').addEventListener('change',()=>{sceneState=null;$('scene-result').replaceChildren();});
$('scene-load').onclick=()=>run($('scene-load'),async()=>{sceneState=null;const path=sceneRoot();const data=await api(path);if(path===sceneRoot())showScenes(data);});
$('scene-save').onclick=()=>run($('scene-save'),async()=>{if(!sceneState||sceneState.project_id!==$('project').value)throw Error('Load current scene preview first');const path=sceneRoot();const body={expected_snapshot_sha256:sceneState.snapshot_sha256,reviewer:$('reviewer').value,note:$('review-note').value,owner_confirmed:$('confirm-owner').checked};$('confirm-owner').checked=false;const data=await api(path,body);if(path===sceneRoot())showScenes(data);});

$('channels-load').onclick=()=>run($('channels-load'),async()=>{const data=await api('/api/recovery/channels');options('new-channel',data.channels,'channel_id',x=>x.name+' — '+x.locale);});
$('new-create').onclick=()=>run($('new-create'),async()=>{const body={channel_id:$('new-channel').value,title:$('new-title').value,original_angle:$('new-angle').value,format:$('new-format').value,owner_confirmed:$('new-confirm').checked};$('new-confirm').checked=false;const data=await api('/api/recovery/projects',body);const opt=document.createElement('option');opt.value=data.project_id;opt.textContent=body.original_angle+' — DRAFT';$('project').append(opt);$('project').value=data.project_id;$('project').dispatchEvent(new Event('change'));});
let narration=null;
const narrationRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/narration';
function showNarration(data,path){narration=data;$('narration-result').textContent=JSON.stringify(data,null,2);$('narration-downloads').replaceChildren();if(data.result){for(const asset of ['narration.wav','captions.srt']){const a=document.createElement('a');a.href=path+'/'+asset;a.textContent='Download '+asset;a.download=asset;$('narration-downloads').append(a,document.createTextNode(' '));}}}
$('project').addEventListener('change',()=>{narration=null;$('narration-result').replaceChildren();$('narration-downloads').replaceChildren();$('voice-rights').checked=false;});
$('narration-load').onclick=()=>run($('narration-load'),async()=>{narration=null;const path=narrationRoot();const data=await api(path);if(path===narrationRoot())showNarration(data,path);});
$('narration-generate').onclick=()=>run($('narration-generate'),async()=>{if(!narration?.snapshot_sha256||narration.blockers.length)throw Error('Inspect available voice first');const path=narrationRoot();const body={expected_snapshot_sha256:narration.snapshot_sha256,reviewer:$('reviewer').value,note:$('review-note').value,owner_confirmed:$('confirm-owner').checked,voice_rights_confirmed:$('voice-rights').checked};$('confirm-owner').checked=false;$('voice-rights').checked=false;narration=null;const jobs=jobsRoot();await api(jobs,{...body,kind:'NARRATION'});if(jobs===jobsRoot())await loadJobs();});

let visual=null;
const visualRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/visuals';
function showVisual(v,path){visual=v;options('visual-replace-scene',v.scenes.filter(s=>!v.missing_scene_ids.includes(s.scene_id)),'scene_id',s=>`Scene ${s.order_index+1}`);options('visual-scene',v.scenes.filter(s=>v.missing_scene_ids.includes(s.scene_id)),'scene_id',s=>`Scene ${s.order_index+1} — ${s.duration_ms} ms`);$('visual-result').textContent=JSON.stringify(v,null,2);$('visual-download').replaceChildren();if(v.draft){const a=document.createElement('a');a.href=path+'/draft.mp4';a.download='draft.mp4';a.textContent='Download narrated MP4 draft';$('visual-download').append(a);}}
function visualReview(){if(!visual||visual.project_id!==$('project').value)throw Error('Inspect current narrated scenes');const b={expected_snapshot_sha256:visual.snapshot_sha256,reviewer:$('reviewer').value,note:$('review-note').value,owner_confirmed:$('confirm-owner').checked};$('confirm-owner').checked=false;return b;}
$('project').addEventListener('change',()=>{visual=null;$('visual-result').replaceChildren();$('visual-download').replaceChildren();$('visual-scene').replaceChildren();$('visual-file').value='';$('visual-rights').checked=false;$('visual-attribution').value='';});
$('visual-load').onclick=()=>run($('visual-load'),async()=>{const path=visualRoot();visual=null;const data=await api(path);if(path===visualRoot())showVisual(data,path);});
$('visual-assign').onclick=()=>run($('visual-assign'),async()=>{const file=$('visual-file').files[0];if(!file||file.size>8388608)throw Error('Select a file up to 8 MiB');const path=visualRoot();const b={...visualReview(),scene_id:$('visual-scene').value,kind:$('visual-kind').value,attribution:$('visual-attribution').value,rights_basis:$('visual-rights-basis').value,rights_confirmed:$('visual-rights').checked};$('visual-rights').checked=false;const bytes=new Uint8Array(await file.arrayBuffer());let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));b.media_base64=btoa(raw);const data=await api(path+'/assign',b);if(path===visualRoot())showVisual(data,path);});
function renderVersion(){return visual?.draft_receipt_sha256?{expected_draft_sha256:visual.draft_receipt_sha256}:{};}
$('visual-render').onclick=()=>run($('visual-render'),async()=>{const path=visualRoot();const b=visualReview();const jobs=jobsRoot();await api(jobs,{...b,kind:'RENDER',voice_rights_confirmed:false,...renderVersion(),render_profile:$('render-profile').value});if(jobs===jobsRoot())await loadJobs();});

const jobsRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/production-jobs';
async function loadJobs(){const path=jobsRoot();const data=await api(path);if(path!==jobsRoot())return;const old=$('job-id').value;options('job-id',data.jobs,'job_id',j=>j.kind+' — '+j.status+' ('+j.attempts+'/3)');if(data.jobs.some(j=>j.job_id===old))$('job-id').value=old;$('jobs-result').textContent=JSON.stringify(data,null,2);}
$('project').addEventListener('change',()=>{$('job-id').replaceChildren();$('jobs-result').replaceChildren();});
$('jobs-load').onclick=()=>run($('jobs-load'),loadJobs);
for(const action of ['run','retry','cancel'])$('job-'+action).onclick=()=>run($('job-'+action),async()=>{const path=jobsRoot(),id=$('job-id').value;if(!id)throw Error('Select a production job');const confirmed=$('confirm-owner').checked;$('confirm-owner').checked=false;await api(path+'/'+encodeURIComponent(id)+'/'+action,{owner_confirmed:confirmed});if(path===jobsRoot())await loadJobs();});

let stockRecords=[];
const stockRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/stock';
function stockChoice(){const d=stockRecords.find(x=>x.discovery_id===$('stock-id').value);options('stock-result-id',d?.results||[],'result_id',x=>`${x.score} — ${x.description} — ${x.creator} (${x.width}×${x.height})`);$('stock-result').textContent=JSON.stringify(d||{},null,2);$('stock-review').checked=false;$('stock-live-review').checked=false;}
function showStock(records){stockRecords=records;options('stock-id',records,'discovery_id',x=>x.kind+' — '+x.query+' — '+x.scene_id);stockChoice();}
$('stock-id').onchange=stockChoice;$('stock-result-id').onchange=()=>{$('stock-review').checked=false;$('stock-live-review').checked=false;};
$('project').addEventListener('change',()=>{showStock([]);$('stock-json').value='';$('stock-query').value='';});
$('stock-history').onclick=()=>run($('stock-history'),async()=>{const path=stockRoot();const data=await api(path);if(path===stockRoot())showStock(data.discoveries);});
function stockScene(){return $('stock-replace-mode').checked?$('visual-replace-scene').value:$('visual-scene').value;}
$('stock-replace-mode').onchange=()=>{$('stock-review').checked=false;$('stock-live-review').checked=false;$('stock-network').checked=false;};
$('project').addEventListener('change',()=>{$('stock-replace-mode').checked=false;});
$('stock-discover').onclick=()=>run($('stock-discover'),async()=>{const path=stockRoot();const body={...visualReview(),replace_existing:$('stock-replace-mode').checked,scene_id:stockScene(),kind:$('visual-kind').value,query:$('stock-query').value,provider_json:$('stock-json').value};const data=await api(path,body);if(path===stockRoot())showStock([data,...stockRecords.filter(x=>x.discovery_id!==data.discovery_id)]);});
$('stock-select').onclick=()=>run($('stock-select'),async()=>{const path=stockRoot(),vp=visualRoot(),d=stockRecords.find(x=>x.discovery_id===$('stock-id').value),item=d?.results.find(x=>String(x.result_id)===$('stock-result-id').value),file=$('visual-file').files[0];if(!item||!file||file.size>8388608||d.scene_id!==stockScene()||item.kind!==$('visual-kind').value)throw Error('Select matching scene, result, type and local file up to 8 MiB');const confirmed=$('stock-review').checked;const body={...visualReview(),replace_existing:$('stock-replace-mode').checked,scene_id:d.scene_id,kind:item.kind,attribution:$('visual-attribution').value,rights_basis:$('visual-rights-basis').value,rights_confirmed:$('visual-rights').checked,discovery_id:d.discovery_id,discovery_sha256:d.record_sha256,result_id:item.result_id,owner_reviewed_provider_and_licence:confirmed,owner_attested_local_bytes_match:confirmed};$('stock-review').checked=false;$('visual-rights').checked=false;const bytes=new Uint8Array(await file.arrayBuffer());let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));body.media_base64=btoa(raw);const data=await api(path+'/select',body);if(vp===visualRoot())showVisual(data,vp);});

$('visual-replace').onclick=()=>run($('visual-replace'),async()=>{const file=$('visual-file').files[0];if(!file||file.size>8388608)throw Error('Select replacement file up to 8 MiB');const path=visualRoot(),b={...visualReview(),scene_id:$('visual-replace-scene').value,kind:$('visual-kind').value,attribution:$('visual-attribution').value,rights_basis:$('visual-rights-basis').value,rights_confirmed:$('visual-rights').checked};$('visual-rights').checked=false;const bytes=new Uint8Array(await file.arrayBuffer());let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));b.media_base64=btoa(raw);const data=await api(path+'/replace',b);if(path===visualRoot())showVisual(data,path);});
$('visual-revisions').onclick=()=>run($('visual-revisions'),async()=>{const path=visualRoot(),data=await api(path+'/revisions');if(path===visualRoot())$('visual-result').textContent=JSON.stringify(data,null,2);});
function networkReview(){const allow=$('stock-network').checked;$('stock-network').checked=false;return allow;}
$('stock-live-search').onclick=()=>run($('stock-live-search'),async()=>{const path=stockRoot(),b={...visualReview(),replace_existing:$('stock-replace-mode').checked,scene_id:stockScene(),kind:$('visual-kind').value,query:$('stock-query').value,allow_network:networkReview()};const data=await api(path+'/live-search',b);if(path===stockRoot())showStock([data,...stockRecords.filter(x=>x.discovery_id!==data.discovery_id)]);});
$('stock-live-acquire').onclick=()=>run($('stock-live-acquire'),async()=>{const path=stockRoot(),vp=visualRoot(),d=stockRecords.find(x=>x.discovery_id===$('stock-id').value),item=d?.results.find(x=>String(x.result_id)===$('stock-result-id').value);if(!item||!d.outbound_network_request_performed||d.scene_id!==stockScene())throw Error('Select a current live candidate');const b={...visualReview(),replace_existing:$('stock-replace-mode').checked,scene_id:d.scene_id,discovery_id:d.discovery_id,discovery_sha256:d.record_sha256,result_id:item.result_id,allow_network:networkReview(),owner_reviewed_provider_and_licence:$('stock-live-review').checked};$('stock-live-review').checked=false;const data=await api(path+'/live-acquire',b);if(vp===visualRoot())showVisual(data,vp);});
$('project').addEventListener('change',()=>{$('stock-network').checked=false;$('stock-live-review').checked=false;$('visual-replace-scene').replaceChildren();});

const orchestrationRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/orchestration';
$('project').addEventListener('change',()=>{$('orchestration-result').replaceChildren();});
$('orchestration-load').onclick=()=>run($('orchestration-load'),async()=>{const path=orchestrationRoot(),data=await api(path);if(path===orchestrationRoot())$('orchestration-result').textContent=JSON.stringify(data,null,2);});
$('orchestration-dispatch').onclick=()=>run($('orchestration-dispatch'),async()=>{const path=orchestrationRoot(),confirmed=$('confirm-owner').checked;$('confirm-owner').checked=false;const data=await api(path+'/dispatch',{owner_confirmed:confirmed,max_jobs:3});if(path===orchestrationRoot()){$('orchestration-result').textContent=JSON.stringify(data,null,2);await loadJobs();}});

const pipelineRoot=()=>'/api/recovery/projects/'+encodeURIComponent($('project').value)+'/pipeline';
async function loadPipeline(){const path=pipelineRoot(),data=await api(path);if(path!==pipelineRoot())return;options('pipeline-id',data.checkpoints.filter(x=>x.status==='PENDING'),'step_id',x=>x.kind+' — '+x.created_at);$('pipeline-result').textContent=JSON.stringify(data,null,2);}
$('project').addEventListener('change',()=>{$('pipeline-id').replaceChildren();$('pipeline-result').replaceChildren();$('confirm-owner').checked=false;});
$('pipeline-load').onclick=()=>run($('pipeline-load'),loadPipeline);
$('pipeline-narration').onclick=()=>run($('pipeline-narration'),async()=>{if(!narration?.snapshot_sha256||narration.blockers.length)throw Error('Inspect current voice first');const path=pipelineRoot(),body={kind:'NARRATION',expected_snapshot_sha256:narration.snapshot_sha256,reviewer:$('reviewer').value,note:$('review-note').value,owner_confirmed:$('confirm-owner').checked,voice_rights_confirmed:$('voice-rights').checked};$('confirm-owner').checked=false;$('voice-rights').checked=false;await api(path,body);if(path===pipelineRoot())await loadPipeline();});
$('pipeline-render').onclick=()=>run($('pipeline-render'),async()=>{const path=pipelineRoot(),body={...visualReview(),kind:'RENDER',voice_rights_confirmed:false,...renderVersion(),render_profile:$('render-profile').value};await api(path,body);if(path===pipelineRoot())await loadPipeline();});
$('pipeline-cancel').onclick=()=>run($('pipeline-cancel'),async()=>{const path=pipelineRoot(),id=$('pipeline-id').value,confirmed=$('confirm-owner').checked;$('confirm-owner').checked=false;if(!id)throw Error('Select pending checkpoint');await api(path+'/'+encodeURIComponent(id)+'/cancel',{owner_confirmed:confirmed});if(path===pipelineRoot())await loadPipeline();});

$('visual-versions').onclick=()=>run($('visual-versions'),async()=>{const path=visualRoot(),data=await api(path+'/versions');if(path!==visualRoot())return;const target=$('visual-versions-list');target.replaceChildren();for(const v of data.versions){const a=document.createElement('a');a.href=path+'/versions/'+encodeURIComponent(v.receipt_sha256)+'/draft.mp4';a.textContent='Historical '+v.receipt.media.render_profile+' — '+v.receipt_sha256.slice(0,12);a.download='historical-draft.mp4';const item=document.createElement('p');item.append(a);target.append(item);}});
$('project').addEventListener('change',()=> $('visual-versions-list').replaceChildren());
