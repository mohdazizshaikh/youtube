/* Durable preview audit controls; no automatic run or remote action. */
(() => {
  'use strict';
  const get=id=>document.getElementById(id), projects=get('projects'), select=get('audit-preview'), results=get('audit-results'), status=get('audit-status');
  let data=null, dataPid='', busy=false, generation=0;
  const root=pid=>`/api/projects/${encodeURIComponent(pid)}/recovery/audit-jobs`;
  async function api(url,body){const options={cache:'no-store'};if(body!==undefined){options.method='POST';options.headers={'Content-Type':'application/json'};options.body=JSON.stringify(body);}const r=await fetch(url,options),v=await r.json();if(!r.ok)throw Error(typeof v.detail==='string'?v.detail:'Audit request rejected');return v;}
  function reset(){generation++;data=null;dataPid='';select.replaceChildren(new Option('Select preview',''));results.replaceChildren();status.textContent='Refresh the selected project.';}
  function render(v,pid){data=v;dataPid=pid;const old=select.value;select.replaceChildren(new Option('Select preview',''));for(const p of v.previews)select.add(new Option(p.preview_id,p.preview_id));select.value=old;results.replaceChildren();for(const j of v.jobs){const row=document.createElement('div'),p=document.createElement('p');p.textContent=`${j.preview_id.slice(0,12)} · ${j.state} · attempt ${j.attempts}${j.error?' · '+j.error:''}`;row.append(p);if(j.result_json){const pre=document.createElement('pre');pre.textContent=JSON.stringify(JSON.parse(j.result_json),null,2);row.append(pre);}for(const [action,allowed] of [['retry',j.state==='FAILED'&&j.attempts<3],['cancel',j.state==='QUEUED']])if(allowed){const b=document.createElement('button');b.type='button';b.textContent=action;b.onclick=()=>operate(async selected=>{if(selected!==pid)throw Error('Project changed');await api(`${root(pid)}/${encodeURIComponent(j.id)}/${action}`,{});});row.append(b);}results.append(row);}status.textContent=`${v.jobs.length} local audit jobs. Technical evidence only.`;}
  async function operate(fn){if(busy)return;const pid=projects.value,g=generation;if(!pid){status.textContent='Select a project first.';return;}busy=true;status.textContent='Local audit operation…';try{await fn(pid);const v=await api(root(pid));if(g===generation&&pid===projects.value)render(v,pid);}catch(e){if(g===generation)status.textContent=e.message;}finally{busy=false;}}
  projects.addEventListener('change',reset);
  get('audit-load').onclick=()=>operate(async()=>{});
  get('audit-queue').onclick=()=>operate(async pid=>{if(dataPid!==pid)throw Error('Refresh selected project');const p=data?.previews.find(x=>x.preview_id===select.value);if(!p)throw Error('Refresh and select a preview');await api(root(pid),{preview_id:p.preview_id,expected_input_pin:p.input_pin,confirmation:'QUEUE_LOCAL_AUDIT'});});
  get('audit-run').onclick=()=>operate(pid=>api(`${root(pid)}/run-next`,{}));
})();
