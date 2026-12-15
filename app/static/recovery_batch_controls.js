/* R024: individually reviewed batch visual recovery and pinned draft playback. */
(() => {
  const el=id=>document.getElementById(id);
  const root=()=>'/api/recovery/projects/'+encodeURIComponent(el('project').value);
  let epoch=0, state=null, rows=[], previewEpoch=0;
  function clearPreview(){previewEpoch++;const video=el('batch-preview');video.pause();video.removeAttribute('src');video.load();el('batch-preview-info').textContent='';}
  function reset(){epoch++;state=null;rows=[];el('batch-choices').replaceChildren();el('batch-render-confirm').checked=false;el('batch-result').textContent='';clearPreview();}
  function option(select,value,label){const o=document.createElement('option');o.value=value;o.textContent=label;select.append(o);}
  function label(parent,name,control){const l=document.createElement('label');l.append(document.createTextNode(name+' '),control);parent.append(l);}
  function disarm(){el('batch-render-confirm').checked=false;el('confirm-owner').checked=false;}
  function choice(scene,assets){
    const field=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Scene '+scene;field.append(legend);
    const select=document.createElement('select');option(select,'','Do not recover this scene');for(const [i,a] of assets.entries())option(select,String(i),a.kind+' — '+a.receipt_sha256);
    const attribution=document.createElement('input');attribution.maxLength=500;
    const basis=document.createElement('select');option(basis,'','Select rights basis');option(basis,'OWNER_ORIGINAL','Owner original');option(basis,'OWNER_LICENSED','Owner licensed');
    const rights=document.createElement('input');rights.type='checkbox';rights.style.width='auto';
    const download=document.createElement('a');download.textContent='Download selected archive for review';download.hidden=true;download.setAttribute('download','');
    label(field,'Archived visual',select);field.append(download);label(field,'Attribution / license evidence',attribution);label(field,'Rights basis',basis);label(field,'I reviewed the exact selected media and confirm its rights',rights);
    select.onchange=()=>{const a=select.value===''?null:assets[Number(select.value)];rights.checked=false;basis.value='';attribution.value=a?.attribution||'';download.hidden=!a;if(a)download.href=root()+'/narration/archived-visuals/'+encodeURIComponent(a.narration_sha256)+'/'+encodeURIComponent(a.scene_id);else download.removeAttribute('href');disarm();};
    attribution.oninput=()=>{rights.checked=false;disarm();};basis.onchange=()=>{rights.checked=false;disarm();};rights.onchange=disarm;
    el('batch-choices').append(field);rows.push({assets,select,attribution,basis,rights});
  }
  async function load(){reset();const ticket=epoch,path=root();const result=await api(path+'/narration/restoration');if(ticket!==epoch||path!==root())return;
    state=result;const groups=new Map();for(const a of result.assets.filter(x=>x.eligible_for_reassignment)){if(!groups.has(a.scene_id))groups.set(a.scene_id,[]);groups.get(a.scene_id).push(a);}for(const [scene,assets] of groups)choice(scene,assets);
    if(!rows.length)el('batch-result').textContent='No archived visuals eligible for missing scenes.';
  }
  el('project').addEventListener('change',reset);el('batch-profile').addEventListener('change',disarm);
  el('batch-load').onclick=()=>run(el('batch-load'),load);
  el('batch-submit').onclick=()=>run(el('batch-submit'),async()=>{
    if(!state)throw Error('Load current archived visuals first');const items=[];
    for(const row of rows){if(row.select.value==='')continue;const a=row.assets[Number(row.select.value)];if(!row.rights.checked||!row.basis.value||row.attribution.value.trim().length<5)throw Error('Confirm fresh rights and attribution for every selected visual');items.push({scene_id:a.scene_id,narration_sha256:a.narration_sha256,asset_receipt_sha256:a.receipt_sha256,attribution:row.attribution.value,rights_basis:row.basis.value,rights_confirmed:true});}
    if(items.length<1||items.length>8)throw Error('Select 1–8 archived visuals');
    const path=root(),ticket=epoch,confirmed=el('batch-render-confirm').checked,body={expected_snapshot_sha256:state.visual_snapshot_sha256,items,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:el('confirm-owner').checked,render_confirmed:confirmed,render_profile:confirmed?el('batch-profile').value:null};
    el('confirm-owner').checked=false;el('batch-render-confirm').checked=false;for(const row of rows)row.rights.checked=false;
    const result=await api(path+'/visuals/recover-batch',body);if(ticket!==epoch||path!==root())return;
    el('project').dispatchEvent(new Event('change'));el('batch-result').textContent=JSON.stringify({reassigned_count:result.reassigned_count,missing_scenes:result.visual.missing_scene_ids,render_job:result.render_job},null,2)+'\nReload visual and job views. A queued render needs the local worker or dispatch.';
  });
  el('batch-preview-load').onclick=()=>run(el('batch-preview-load'),async()=>{
    clearPreview();const path=root(),ticket=previewEpoch;const view=await api(path+'/visuals');if(path!==root()||ticket!==previewEpoch)return;
    if(!view.draft_receipt_sha256)throw Error('No current draft; complete and dispatch the render first');
    el('batch-preview').src=path+'/visuals/preview/'+encodeURIComponent(view.draft_receipt_sha256)+'/draft.mp4';el('batch-preview-info').textContent='Current reviewed-input draft receipt: '+view.draft_receipt_sha256+' — private preview, not publication approval.';
  });
  reset();
})();
