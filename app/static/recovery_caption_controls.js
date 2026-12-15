/* R025 measured scene timeline, draft caption editing and pinned playback. */
(() => {
  const el=id=>document.getElementById(id);
  const root=()=>'/api/recovery/projects/'+encodeURIComponent(el('project').value);
  const audio=el('timeline-audio'),video=el('timeline-video');
  let epoch=0,data=null,rows=[];
  function active(){return el('timeline-mode').value==='video'?video:audio;}
  function stop(player){player.pause();player.removeAttribute('src');player.replaceChildren();player.load();}
  function disarm(){el('timeline-confirm').checked=false;el('confirm-owner').checked=false;}
  function reset(){epoch++;data=null;rows=[];el('timeline-embedded').hidden=true;el('timeline-embedded').removeAttribute('href');el('timeline-delivery').hidden=true;el('timeline-delivery').removeAttribute('href');stop(audio);stop(video);video.hidden=true;audio.hidden=false;el('timeline-mode').value='audio';el('timeline-mode').options[1].disabled=true;el('timeline-bars').replaceChildren();el('timeline-cues').replaceChildren();el('timeline-live').textContent='';el('timeline-result').textContent='';el('timeline-confirm').checked=false;}
  function cue(row){return {scene_id:row.scene.scene_id,start_ms:row.start.valueAsNumber,end_ms:row.end.valueAsNumber,text:row.text.value};}
  function tick(){if(!data)return;const ms=Math.floor(active().currentTime*1000);const current=rows.find(row=>row.scene.start_ms<=ms&&ms<row.scene.end_ms);for(const row of rows)row.bar.setAttribute('aria-current',row===current?'true':'false');const c=current?cue(current):null;el('timeline-live').textContent=c&&c.start_ms<=ms&&ms<c.end_ms?c.text:'';el('timeline-clock').textContent=(ms/1000).toFixed(2)+' / '+(data.duration_ms/1000).toFixed(2)+' s';}
  function input(parent,name,value,min,max){const l=document.createElement('label'),n=document.createElement('input');n.type='number';n.min=String(min);n.max=String(max);n.step='1';n.value=String(value);l.append(document.createTextNode(name+' '),n);parent.append(l);return n;}
  function change(){disarm();tick();}
  function sceneRow(scene,c,i){
    const bar=document.createElement('button');bar.type='button';bar.textContent=String(i+1);bar.style.flexBasis=((scene.end_ms-scene.start_ms)/data.duration_ms*100)+'%';bar.title='Scene '+(i+1)+' — '+(scene.end_ms-scene.start_ms)+' ms';bar.setAttribute('aria-label','Seek to '+bar.title);bar.onclick=()=>{active().currentTime=scene.start_ms/1000;tick();};el('timeline-bars').append(bar);
    const field=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Scene '+(i+1)+' | '+scene.start_ms+'–'+scene.end_ms+' ms | '+(data.missing_scene_ids.includes(scene.scene_id)?'Visual missing':'Visual assigned');field.append(legend);
    const start=input(field,'Caption start (ms)',c.start_ms,scene.start_ms,scene.end_ms-1),end=input(field,'Caption end (ms)',c.end_ms,scene.start_ms+1,scene.end_ms);
    const label=document.createElement('label'),text=document.createElement('textarea');text.rows=2;text.maxLength=900;text.value=c.text;label.append(document.createTextNode('Caption text '),text);field.append(label);el('timeline-cues').append(field);
    for(const node of [start,end,text])node.addEventListener('input',change);rows.push({scene,start,end,text,bar});
  }
  async function load(){reset();const ticket=epoch,path=root(),result=await api(path+'/timeline');if(ticket!==epoch||path!==root())return;data=result;const pin=encodeURIComponent(data.receipt_sha256);audio.src=path+'/timeline/'+pin+'/narration.wav';if(data.draft_receipt_sha256){video.src=path+'/visuals/preview/'+encodeURIComponent(data.draft_receipt_sha256)+'/draft.mp4';const track=document.createElement('track');track.kind='subtitles';track.label='Saved captions';track.src=path+'/timeline/'+pin+'/captions.vtt';video.append(track);el('timeline-mode').options[1].disabled=false;const link=el('timeline-delivery');link.href=path+'/timeline/delivery/'+pin+'/'+encodeURIComponent(data.draft_receipt_sha256);link.hidden=false;updateEmbedded();}for(const [i,scene] of data.scenes.entries())sceneRow(scene,data.cues[i],i);tick();}
  function updateEmbedded(){const link=el('timeline-embedded');if(!data?.draft_receipt_sha256){link.hidden=true;link.removeAttribute('href');return;}link.href=root()+'/timeline/embedded/'+encodeURIComponent(data.receipt_sha256)+'/'+encodeURIComponent(data.draft_receipt_sha256)+'/'+encodeURIComponent(el('timeline-caption-language').value);link.hidden=false;}
  el('timeline-caption-language').addEventListener('change',updateEmbedded);
  el('project').addEventListener('change',reset);
  el('timeline-mode').onchange=()=>{const next=active(),prior=next===audio?video:audio,t=prior.currentTime;prior.pause();audio.hidden=next!==audio;video.hidden=next!==video;if(Number.isFinite(t))next.currentTime=t;tick();};
  for(const player of [audio,video]){player.addEventListener('timeupdate',tick);player.addEventListener('seeked',tick);player.addEventListener('play',()=>{(player===audio?video:audio).pause();});}
  el('timeline-load').onclick=()=>run(el('timeline-load'),load);
  el('timeline-save').onclick=()=>run(el('timeline-save'),async()=>{
    if(!data||!rows.length)throw Error('Load the current timeline first');
    if(!el('timeline-confirm').checked||!el('confirm-owner').checked)throw Error('Confirm reviewed caption changes and owner approval');
    const cues=rows.map(cue);for(const [i,c] of cues.entries()){const s=rows[i].scene;if(!Number.isInteger(c.start_ms)||!Number.isInteger(c.end_ms)||c.start_ms<s.start_ms||c.end_ms>s.end_ms||c.start_ms>=c.end_ms||!c.text.trim())throw Error('Invalid caption bounds or text in scene '+(i+1));}
    const path=root(),ticket=epoch,body={expected_snapshot_sha256:data.receipt_sha256,cues,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,captions_confirmed:true};disarm();
    const result=await api(path+'/timeline/captions',body);if(ticket!==epoch||path!==root())return;
    el('project').dispatchEvent(new Event('change'));el('timeline-result').textContent=JSON.stringify(result,null,2)+'\nCaption revision saved. Reload timeline; review/reassign visuals and approve a new render if needed.';
  });
  reset();
})();
