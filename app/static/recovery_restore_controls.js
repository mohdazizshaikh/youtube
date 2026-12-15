/* R023: review historical narration and reassign archived visuals. */
(() => {
  const el = id => document.getElementById(id);
  const root = () => '/api/recovery/projects/' + encodeURIComponent(el('project').value) + '/narration';
  let epoch = 0, data = null;
  function reset() {
    epoch++; data = null;
    for (const id of ['restore-version','restore-asset','restore-downloads']) el(id).replaceChildren();
    el('restore-listen').checked = false; el('restore-result').textContent = '';
  }
  function option(parent,value,label) {
    const o=document.createElement('option');o.value=value;o.textContent=label;parent.append(o);
  }
  function link(parent,url,label) {
    const a=document.createElement('a');a.href=url;a.textContent=label;a.setAttribute('download','');parent.append(a,document.createElement('br'));
  }
  async function load() {
    reset();const ticket=epoch,path=root();const result=await api(path+'/restoration');
    if(ticket!==epoch||path!==root())return;
    data=result;
    for(const v of result.versions){option(el('restore-version'),v.receipt_sha256,v.receipt_sha256+' — '+v.created_at);link(el('restore-downloads'),path+'/versions/'+v.receipt_sha256+'/narration.wav','Listen/download '+v.receipt_sha256);}
    for(const a of result.assets){const key=a.narration_sha256+'/'+encodeURIComponent(a.scene_id);option(el('restore-asset'),key,a.scene_id+' — '+a.kind+' — '+a.receipt_sha256);link(el('restore-downloads'),path+'/archived-visuals/'+key,'Review visual '+a.scene_id+' — '+a.receipt_sha256);}
  }
  function review(){const b={reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:el('confirm-owner').checked};el('confirm-owner').checked=false;return b;}
  el('project').addEventListener('change',reset);
  el('restore-version').addEventListener('change',()=>{el('restore-listen').checked=false;el('voice-rights').checked=false;});
  el('restore-asset').addEventListener('change',()=>{el('visual-rights').checked=false;});
  el('restore-load').onclick=()=>run(el('restore-load'),load);
  el('restore-apply').onclick=()=>run(el('restore-apply'),async()=>{
    const pin=el('restore-version').value;if(!data||!data.versions.some(v=>v.receipt_sha256===pin)||!el('restore-listen').checked)throw Error('Select and listen to a historical version first');
    const path=root(),ticket=epoch,body={...review(),expected_snapshot_sha256:data.active_receipt_sha256,history_sha256:pin,listening_confirmed:true,voice_rights_confirmed:el('voice-rights').checked};
    el('restore-listen').checked=false;el('voice-rights').checked=false;
    const result=await api(path+'/restore-version',body);if(ticket!==epoch||path!==root())return;
    el('project').dispatchEvent(new Event('change'));el('restore-result').textContent=JSON.stringify(result,null,2)+'\nReload narration and visuals.';
  });
  el('restore-reassign').onclick=()=>run(el('restore-reassign'),async()=>{
    const a=data?.assets.find(x=>x.narration_sha256+'/'+encodeURIComponent(x.scene_id)===el('restore-asset').value);
    if(!a)throw Error('Load and review an archived visual first');
    const path=root(),ticket=epoch,body={...review(),expected_snapshot_sha256:data.visual_snapshot_sha256,narration_sha256:a.narration_sha256,scene_id:a.scene_id,asset_receipt_sha256:a.receipt_sha256,attribution:el('visual-attribution').value,rights_basis:el('visual-rights-basis').value,rights_confirmed:el('visual-rights').checked};
    el('visual-rights').checked=false;
    const result=await api(path+'/reassign-archived-visual',body);if(ticket!==epoch||path!==root())return;
    el('project').dispatchEvent(new Event('change'));el('restore-result').textContent=JSON.stringify(result,null,2)+'\nReload visuals; queue a newly approved render when complete.';
  });
  reset();
})();
