/* Reconstructed local review workflow. No remote publishing actions. */
(() => {
  'use strict';
  const get=id=>document.getElementById(id);
  const projects=get('projects'), choose=get('recovery-preview'), form=get('recovery-candidate-form'), state=get('recovery-candidate-status'), video=get('recovery-video-link'), download=get('recovery-export-link');
  let active=null, generation=0, busy=false;
  const checks=['watched_full_video','reviewed_sources','reviewed_voice_media_rights','reviewed_captions','reviewed_disclosures'];
  const root=pid=>`/api/projects/${encodeURIComponent(pid)}/recovery/localized-candidates`;
  async function api(url,body){const options={cache:'no-store'};if(body!==undefined){options.method='POST';options.headers={'Content-Type':'application/json'};options.body=JSON.stringify(body);}const response=await fetch(url,options);const data=await response.json();if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Local review operation rejected');return data;}
  function reset(message){generation++;active=null;form.reset();form.hidden=true;video.hidden=true;video.removeAttribute('href');download.hidden=true;download.removeAttribute('href');state.textContent=message;}
  function lock(value){busy=value;get('recovery-refresh').disabled=value;choose.disabled=value;form.querySelectorAll('input,textarea,select,button').forEach(x=>x.disabled=value);}
  function valid(id,pid,preview){return id===generation&&projects.value===pid&&choose.value===preview;}
  function display(data,pid,preview){active={pid,preview,pin:data.artifact_pin,revision:data.revision};const prior=data.latest_candidate;
    form.reset();if(prior){for(const key of ['title','description','reviewer'])form.elements[key].value=key==='reviewer'?prior.reviewer:prior.metadata[key];}
    form.hidden=false;video.href=`/api/projects/${encodeURIComponent(pid)}/m25/localized-previews/${encodeURIComponent(preview)}/download`;video.hidden=false;
    if(prior&&prior.artifact_pin===data.artifact_pin){download.href=`${root(pid)}/${encodeURIComponent(preview)}/${encodeURIComponent(prior.candidate_id)}/export?pin=${encodeURIComponent(prior.candidate_pin)}`;download.hidden=false;}
    state.textContent=`${data.artifact.locale} · Revision ${data.revision} · Verified video SHA-256: ${data.artifact.preview_file_sha256}. Review the actual video. This is not upload permission.`;
  }
  projects.addEventListener('change',()=>{reset('Refresh localized previews for selected project.');choose.replaceChildren(new Option('Select localized preview…',''));});
  get('recovery-refresh').onclick=async()=>{if(busy)return;reset('Loading localized previews…');choose.replaceChildren(new Option('Select localized preview…',''));const id=generation,pid=projects.value;if(!pid){state.textContent='Select a project first.';return;}lock(true);try{const data=await api(root(pid));if(id!==generation||projects.value!==pid)return;for(const p of data.previews)choose.add(new Option(`${p.created_at} · ${p.preview_id.slice(0,12)}`,p.preview_id));state.textContent=data.previews.length?'Choose a localized technical preview.':'No localized technical previews exist for this project.';}catch(err){if(id===generation)state.textContent=err.message;}finally{lock(false);}};
  choose.onchange=async()=>{if(busy)return;reset('Verifying selected preview…');const id=generation,pid=projects.value,preview=choose.value;if(!pid||!preview){state.textContent='Select a preview.';return;}lock(true);try{const data=await api(`${root(pid)}/${encodeURIComponent(preview)}`);if(valid(id,pid,preview))display(data,pid,preview);}catch(err){if(id===generation)state.textContent=err.message;}finally{lock(false);}};
  form.onsubmit=async event=>{event.preventDefault();if(busy||!active||active.pid!==projects.value||active.preview!==choose.value){reset('Select and reload the current preview.');return;}
    const {pid,preview,pin,revision}=active,id=generation;const f=form.elements;
    if(!['yes','no'].includes(f.made_for_kids.value)||!['yes','no'].includes(f.synthetic_media_disclosure.value))return;
    const body={expected_artifact_pin:pin,expected_revision:revision,title:f.title.value,description:f.description.value,reviewer:f.reviewer.value,made_for_kids:f.made_for_kids.value==='yes',synthetic_media_disclosure:f.synthetic_media_disclosure.value==='yes',confirmation:'SAVE_LOCAL_REVIEW_CANDIDATE'};
    for(const k of checks)body[k]=f[k].checked;
    lock(true);try{await api(`${root(pid)}/${encodeURIComponent(preview)}`,body);const data=await api(`${root(pid)}/${encodeURIComponent(preview)}`);if(valid(id,pid,preview))display(data,pid,preview);}catch(err){if(id===generation){reset(`${err.message}. Reload before retrying.`);}}finally{lock(false);}
  };
})();
