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
