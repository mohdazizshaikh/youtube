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
