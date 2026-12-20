/* R028: multi-cue scene editor with explicit split and merge. */
(() => {
  const el=id=>document.getElementById(id);
  const root=()=>'/api/recovery/projects/'+encodeURIComponent(el('project').value);
  const audio=el('timeline-audio'),video=el('timeline-video');
  let epoch=0,data=null,groups=[],editorialQC=null,editorialVersion=0;const dubUrls=new Set();
  const active=()=>el('timeline-mode').value==='video'?video:audio;
  function stop(player){player.pause();player.removeAttribute('src');player.replaceChildren();player.load();}
  function disarm(){el('timeline-confirm').checked=false;el('confirm-owner').checked=false;}
  function reset(){epoch++;for(const url of dubUrls)URL.revokeObjectURL(url);dubUrls.clear();data=null;groups=[];resetGraphics();resetEditorial();el('qc-result').replaceChildren();el('qc-run').disabled=true;el('dub-project-qc').checked=false;el('dub-project-qc').disabled=true;el('dub-project-files').value='';el('dub-mix-enable').checked=false;el('dub-mix-fields').disabled=true;el('dub-mix-voice').value='0';el('dub-mix-music').value='-18';el('dub-mix-duck').value='-12';el('dub-mix-normalize').checked=false;el('dub-mix-file').value='';el('dub-mix-rights').checked=false;el('dub-mix-attribution').value='';el('dub-project-review').checked=false;el('dub-project-video').checked=false;el('dub-project-video').disabled=true;el('dub-project-subtitles').checked=false;el('dub-project-subtitles').disabled=true;el('dub-project-graphics').checked=false;el('dub-project-graphics').disabled=true;el('dub-project-result').replaceChildren();el('dub-project-locale').replaceChildren();for(const id of ['timeline-embedded','timeline-delivery']){el(id).hidden=true;el(id).removeAttribute('href');}stop(audio);stop(video);video.hidden=true;audio.hidden=false;el('timeline-mode').value='audio';el('timeline-mode').options[1].disabled=true;for(const id of ['timeline-bars','timeline-cues','timeline-live','timeline-clock','timeline-result'])el(id).replaceChildren();el('timeline-confirm').checked=false;}
  const cue=row=>({scene_id:row.scene.scene_id,start_ms:row.start.valueAsNumber,end_ms:row.end.valueAsNumber,text:row.text.value});
  const allCues=()=>groups.flatMap(group=>group.rows.map(cue));
  function tick(){if(!data)return;const ms=Math.floor(active().currentTime*1000);const group=groups.find(g=>g.scene.start_ms<=ms&&ms<g.scene.end_ms);for(const g of groups)g.bar.setAttribute('aria-current',g===group?'true':'false');const current=group?.rows.map(cue).find(c=>c.start_ms<=ms&&ms<c.end_ms);el('timeline-live').textContent=current?.text||'';el('timeline-clock').textContent=(ms/1000).toFixed(2)+' / '+(data.duration_ms/1000).toFixed(2)+' s';}
  function input(parent,name,value,min,max){const l=document.createElement('label'),n=document.createElement('input');n.type='number';n.min=String(min);n.max=String(max);n.step='1';n.value=String(value);l.append(document.createTextNode(name+' '),n);parent.append(l);return n;}
  function button(parent,label,click){const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=click;parent.append(b);return b;}
  function change(){disarm();tick();}
  function valid(c,s){return Number.isInteger(c.start_ms)&&Number.isInteger(c.end_ms)&&c.start_ms>=s.start_ms&&c.end_ms<=s.end_ms&&c.start_ms<c.end_ms&&c.text.trim()===c.text&&!!c.text&&Array.from(c.text).length<=900;}
  function fail(message){el('timeline-result').textContent=message;}
  function renderGroup(group,cues){const s=group.scene;group.container.replaceChildren();group.rows=[];
    for(const [i,c] of cues.entries()){
      const field=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Cue '+(i+1);field.append(legend);
      const start=input(field,'Start (ms)',c.start_ms,s.start_ms,s.end_ms-1),end=input(field,'End (ms)',c.end_ms,s.start_ms+1,s.end_ms);
      const l=document.createElement('label'),text=document.createElement('textarea');text.rows=2;text.maxLength=900;text.value=c.text;l.append(document.createTextNode('Caption text '),text);field.append(l);
      const row={scene:s,start,end,text};group.rows.push(row);for(const node of [start,end,text])node.addEventListener('input',change);
      button(field,'Split at text cursor',()=>{const values=group.rows.map(cue),v=values[i],at=text.selectionStart;const left=v.text.slice(0,at).trim(),right=v.text.slice(at).trim();if(!valid(v,s)||!left||!right||!(/\s/u.test(v.text[at-1]||'')||/\s/u.test(v.text[at]||''))||v.end_ms-v.start_ms<2||values.length>=20||allCues().length>=500){fail('Place the cursor between words; split requires two nonempty parts, at least 2 ms and available cue capacity.');return;}const play=Math.floor(active().currentTime*1000),mid=play>v.start_ms&&play<v.end_ms?play:Math.floor((v.start_ms+v.end_ms)/2);values.splice(i,1,{...v,end_ms:mid,text:left},{...v,start_ms:mid,text:right});renderGroup(group,values);change();});
      const merge=button(field,'Merge with next cue',()=>{const values=group.rows.map(cue),a=values[i],b=values[i+1];if(!b||!valid(a,s)||!valid(b,s)||a.end_ms>b.start_ms){fail('Fix cue timing before merging.');return;}const joined={...a,end_ms:b.end_ms,text:a.text+' '+b.text};if(!valid(joined,s)){fail('Merged caption exceeds text limit.');return;}values.splice(i,2,joined);renderGroup(group,values);change();});merge.disabled=i===cues.length-1;group.container.append(field);
    }
  }
  function wordTools(group,index,field){
    const label=document.createElement('label'),reference=document.createElement('textarea');reference.rows=2;reference.maxLength=900;label.append(document.createTextNode('Optional reviewed spoken reference (not automatically the saved captions) '),reference);field.append(label);
    const output=document.createElement('pre'),apply=button(field,'Use suggested cues (replace this scene draft)',()=>{});
    apply.disabled=true;let proposal=null,sequence=0;
    reference.oninput=()=>{sequence++;proposal=null;apply.disabled=true;output.textContent='';disarm();};
    const analyze=button(field,'Analyze actual scene speech (local model)',()=>run(analyze,async()=>{
      if(!data||!el('confirm-owner').checked)throw Error('Confirm owner review before local speech analysis');
      const ticket=epoch,request=++sequence,path=root(),pin=data.receipt_sha256;
      proposal=null;apply.disabled=true;output.textContent='';
      const body={expected_snapshot_sha256:pin,scene_index:index,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,reference_text:reference.value.trim()||null};
      disarm();
      const result=await api(path+'/timeline/word-timing',body);
      if(ticket!==epoch||request!==sequence||path!==root()||data?.receipt_sha256!==pin)return;
      if(result.narration_receipt_sha256!==pin||result.scene_id!==group.scene.scene_id)throw Error('Word suggestion binding changed');
      proposal=result.reference_review?result.reference_review.reference_cues:result.cues;output.textContent=JSON.stringify(result,null,2);apply.disabled=!proposal;if(result.reference_review&&!proposal)fail('Reference differs from recognized speech. Review the reported word errors; no reference cue import offered.');
    }));
    apply.onclick=()=>{if(!proposal||!data)return;if(allCues().length-group.rows.length+proposal.length>500){fail('Maximum 500 cues');return;}renderGroup(group,proposal);proposal=null;apply.disabled=true;change();fail('Unsaved ASR suggestions loaded. Verify recognized text against original script and audio before saving.');};
    field.append(output);
  }
  function dubTools(group,index,field){
    const section=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Prepare alternate-language scene audio';section.append(legend);
    const add=(name,node)=>{const l=document.createElement('label');l.append(document.createTextNode(name+' '),node);section.append(l);};
    const locale=document.createElement('select');for(const [value,label] of (data.locale==='hi-IN'?[['en-IN','English (India)'],['en-US','English (US)']]:[['hi-IN','Hindi']])){const o=document.createElement('option');o.value=value;o.textContent=label;locale.append(o);}add('Dub language',locale);
    const text=document.createElement('textarea');text.maxLength=900;text.rows=2;add('Reviewed translated spoken text (supplied by you)',text);
    const file=document.createElement('input');file.type='file';file.accept='.wav,audio/wav';add('Mono PCM16 WAV at '+data.sample_rate+' Hz, no longer than '+(group.scene.end_ms-group.scene.start_ms)/1000+' s',file);
    const rights=document.createElement('input');rights.type='checkbox';rights.style.width='auto';add('I confirm rights to this exact voice recording and reviewed its translation',rights);
    const result=document.createElement('div');let revision=0,url=null;
    function invalidate(){revision++;rights.checked=false;disarm();if(url){URL.revokeObjectURL(url);dubUrls.delete(url);url=null;}result.replaceChildren();}
    for(const node of [locale,text,file])node.addEventListener('input',invalidate);
    const create=button(section,'Prepare private dubbed-scene ZIP',()=>run(create,async()=>{
      const selected=file.files[0];if(!data||!selected||selected.size>5760064||!text.value.trim()||!rights.checked||!el('confirm-owner').checked)throw Error('Select a bounded WAV, reviewed translation, and confirm owner and voice rights');
      const ticket=epoch,path=root(),pin=data.receipt_sha256,version=++revision;
      const body={expected_snapshot_sha256:pin,scene_index:index,target_locale:locale.value,reviewed_text:text.value,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,voice_rights_confirmed:true};
      rights.checked=false;disarm();if(url){URL.revokeObjectURL(url);dubUrls.delete(url);url=null;}result.replaceChildren();
      const bytes=new Uint8Array(await selected.arrayBuffer());if(ticket!==epoch||version!==revision||path!==root())return;let encoded='';for(let i=0;i<bytes.length;i+=16384)encoded+=String.fromCharCode(...bytes.subarray(i,i+16384));body.wav_base64=btoa(encoded);
      const response=await fetch(path+'/timeline/dub-scene',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),cache:'no-store'});
      if(!response.ok){const error=await response.json();throw Error(typeof error.detail==='string'?error.detail:'Dub preparation failed');}
      const blob=await response.blob();if(ticket!==epoch||version!==revision||path!==root()||data?.receipt_sha256!==pin)return;
      url=URL.createObjectURL(blob);dubUrls.add(url);const a=document.createElement('a');a.href=url;a.download='private-dub-scene.zip';a.textContent='Download prepared scene WAV and receipt (not adopted)';result.append(a);
    }));section.append(result);field.append(section);
  }
  function sceneRow(scene,i){const bar=button(el('timeline-bars'),String(i+1),()=>{active().currentTime=scene.start_ms/1000;tick();});bar.style.flexBasis=((scene.end_ms-scene.start_ms)/data.duration_ms*100)+'%';bar.title='Scene '+(i+1)+' — '+(scene.end_ms-scene.start_ms)+' ms';bar.setAttribute('aria-label','Seek to '+bar.title);const field=document.createElement('fieldset'),legend=document.createElement('legend'),container=document.createElement('div');legend.textContent='Scene '+(i+1)+' | '+scene.start_ms+'–'+scene.end_ms+' ms | '+(data.missing_scene_ids.includes(scene.scene_id)?'Visual missing':'Visual assigned');field.append(legend,container);el('timeline-cues').append(field);const group={scene,bar,container,rows:[]};groups.push(group);renderGroup(group,data.cues.filter(c=>c.scene_id===scene.scene_id));wordTools(group,i,field);dubTools(group,i,field);}
  function updateEmbedded(){const link=el('timeline-embedded');if(!data?.draft_receipt_sha256){link.hidden=true;link.removeAttribute('href');return;}link.href=root()+'/timeline/embedded/'+encodeURIComponent(data.receipt_sha256)+'/'+encodeURIComponent(data.draft_receipt_sha256)+'/'+encodeURIComponent(el('timeline-caption-language').value);link.hidden=false;}
  async function load(){reset();const ticket=epoch,path=root(),result=await api(path+'/timeline');if(ticket!==epoch||path!==root())return;data=result;const pin=encodeURIComponent(data.receipt_sha256);audio.src=path+'/timeline/'+pin+'/narration.wav';if(data.draft_receipt_sha256){video.src=path+'/visuals/preview/'+encodeURIComponent(data.draft_receipt_sha256)+'/draft.mp4';const track=document.createElement('track');track.kind='subtitles';track.label='Saved captions';track.src=path+'/timeline/'+pin+'/captions.vtt';video.append(track);el('timeline-mode').options[1].disabled=false;const link=el('timeline-delivery');link.href=path+'/timeline/delivery/'+pin+'/'+encodeURIComponent(data.draft_receipt_sha256);link.hidden=false;updateEmbedded();}data.scenes.forEach(sceneRow);loadGraphics();el('qc-run').disabled=!data.draft_receipt_sha256;for(const [value,label] of (data.locale==='hi-IN'?[['en-IN','English (India)'],['en-US','English (US)']]:[['hi-IN','Hindi']])){const o=document.createElement('option');o.value=value;o.textContent=label;el('dub-project-locale').append(o);}el('dub-project-video').disabled=!data.draft_receipt_sha256;tick();}
  el('timeline-caption-language').addEventListener('change',updateEmbedded);el('project').addEventListener('change',reset);
  el('timeline-mode').onchange=()=>{const next=active(),prior=next===audio?video:audio,t=prior.currentTime;prior.pause();audio.hidden=next!==audio;video.hidden=next!==video;if(Number.isFinite(t))next.currentTime=t;tick();};
  for(const player of [audio,video]){player.addEventListener('timeupdate',tick);player.addEventListener('seeked',tick);player.addEventListener('play',()=>{(player===audio?video:audio).pause();});}
  let graphicsRevision=0,graphicsUrl=null,graphicsRows=[];
  function resetGraphics(){graphicsRevision++;graphicsUrl=null;graphicsRows=[];el('graphics-rows').replaceChildren();el('graphics-result').replaceChildren();el('graphics-confirm').checked=false;el('graphics-export').disabled=true;}
  function invalidateGraphics(){invalidateProjectDub();graphicsRevision++;el('graphics-confirm').checked=false;disarm();if(graphicsUrl){URL.revokeObjectURL(graphicsUrl);dubUrls.delete(graphicsUrl);graphicsUrl=null;}el('graphics-result').replaceChildren();}
  function loadGraphics(){
    if(!data?.draft_receipt_sha256)return;
    data.scenes.forEach((scene,i)=>{
      const field=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Scene '+(i+1)+' ('+scene.start_ms+'–'+scene.end_ms+' ms)';field.append(legend);
      const enabled=document.createElement('input');enabled.type='checkbox';
      const style=document.createElement('select');for(const [value,label] of [['TITLE','Title (top)'],['LOWER_THIRD','Lower third']]){const o=document.createElement('option');o.value=value;o.textContent=label;style.append(o);}
      const text=document.createElement('input');text.maxLength=120;
      const start=document.createElement('input'),end=document.createElement('input');
      for(const [node,value] of [[start,scene.start_ms],[end,scene.end_ms]]){node.type='number';node.min=scene.start_ms;node.max=scene.end_ms;node.step=1;node.value=value;}
      for(const [label,node] of [['Include graphic',enabled],['Style',style],['Reviewed local-language text',text],['Start (ms)',start],['End (ms)',end]]){const l=document.createElement('label');l.append(document.createTextNode(label+' '),node);field.append(l);node.addEventListener('input',invalidateGraphics);}
      if(scene.end_ms-scene.start_ms<200){enabled.disabled=true;field.disabled=true;}
      graphicsRows.push({scene,enabled,style,text,start,end});el('graphics-rows').append(field);
    });
    el('graphics-export').disabled=false;
  }
  el('graphics-export').onclick=()=>run(el('graphics-export'),async()=>{
    if(!data?.draft_receipt_sha256||!el('graphics-confirm').checked||!el('confirm-owner').checked)throw Error('Load current draft and confirm graphics and owner review');
    const overlays=graphicsRows.filter(r=>r.enabled.checked).map(r=>({scene_id:r.scene.scene_id,start_ms:r.start.valueAsNumber,end_ms:r.end.valueAsNumber,style:r.style.value,text:r.text.value.trim()}));
    if(overlays.length<1||overlays.length>8||overlays.some(x=>!x.text||!Number.isInteger(x.start_ms)||!Number.isInteger(x.end_ms)||x.end_ms-x.start_ms<200))throw Error('Select 1–8 valid graphics, each at least 200 ms');
    const ticket=epoch,path=root(),pin=data.receipt_sha256,version=++graphicsRevision;
    const body={expected_snapshot_sha256:pin,draft_receipt_sha256:data.draft_receipt_sha256,overlays,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,graphics_confirmed:true};
    el('graphics-confirm').checked=false;disarm();if(graphicsUrl){URL.revokeObjectURL(graphicsUrl);dubUrls.delete(graphicsUrl);graphicsUrl=null;}el('graphics-result').replaceChildren();
    const response=await fetch(path+'/timeline/graphics',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),cache:'no-store'});
    if(!response.ok){const error=await response.json();throw Error(typeof error.detail==='string'?error.detail:'Graphics export failed');}
    const blob=await response.blob();if(ticket!==epoch||version!==graphicsRevision||path!==root()||data?.receipt_sha256!==pin)return;
    graphicsUrl=URL.createObjectURL(blob);dubUrls.add(graphicsUrl);const link=document.createElement('a');link.href=graphicsUrl;link.download='private-graphics.zip';link.textContent='Download rendered private graphics package';el('graphics-result').append(link);
  });
  const editorialChecks=['full_watch','all_audio_reviewed','captions_reviewed','graphics_reviewed'];
  function resetEditorial(){
    editorialVersion++;editorialQC=null;
    el('editorial-fields').disabled=true;
    for(const key of editorialChecks)el('editorial-'+key).checked=false;
    el('editorial-warnings').replaceChildren();
    el('editorial-result').replaceChildren();
  }
  el('editorial-submit').onclick=()=>run(el('editorial-submit'),async()=>{
    const qc=editorialQC;
    if(!qc||!data||!el('confirm-owner').checked||editorialChecks.some(k=>!el('editorial-'+k).checked))throw Error('Confirm all review items and owner review');
    const warnings=Array.from(el('editorial-warnings').querySelectorAll('input'));
    if(warnings.some(x=>!x.checked))throw Error('Acknowledge every QC warning');
    const ticket=epoch,path=root(),version=editorialVersion,pin=data.receipt_sha256,draft=data.draft_receipt_sha256;
    const body={expected_snapshot_sha256:pin,draft_receipt_sha256:draft,media_sha256:qc.media_sha256,qc_sha256:qc.qc_sha256,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,acknowledged_warnings:warnings.map(x=>x.value)};
    for(const key of editorialChecks){body[key]=true;el('editorial-'+key).checked=false;}
    for(const input of warnings)input.checked=false;
    disarm();el('editorial-result').replaceChildren();
    const receipt=await api(path+'/timeline/editorial-review',body);
    if(ticket!==epoch||version!==editorialVersion||path!==root()||data?.receipt_sha256!==pin||data?.draft_receipt_sha256!==draft)return;
    if(receipt.media_sha256!==qc.media_sha256||receipt.qc_sha256!==qc.qc_sha256||receipt.publication_authorized!==false||receipt.narration_receipt_sha256!==pin||receipt.draft_receipt_sha256!==draft)throw Error('Editorial receipt mismatch');
    const pre=document.createElement('pre');pre.textContent=JSON.stringify(receipt,null,2);
    const link=document.createElement('a');link.href='data:application/json;charset=utf-8,'+encodeURIComponent(pre.textContent);link.download='private-editorial-review.json';link.textContent='Download private editorial receipt';
    el('editorial-result').append(pre,link);
  });
  el('qc-run').onclick=()=>run(el('qc-run'),async()=>{
    if(!data?.draft_receipt_sha256||!el('confirm-owner').checked)throw Error('Load current draft and confirm owner review');
    const ticket=epoch,path=root(),pin=data.receipt_sha256,draft=data.draft_receipt_sha256;
    const body={expected_snapshot_sha256:pin,draft_receipt_sha256:draft,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true};
    resetEditorial();const version=editorialVersion;disarm();el('qc-result').replaceChildren();
    const result=await api(path+'/timeline/quality-control',body);
    if(ticket!==epoch||path!==root()||data?.receipt_sha256!==pin||data?.draft_receipt_sha256!==draft)return;
    if(result.narration_receipt_sha256!==pin||result.draft_receipt_sha256!==draft)throw Error('Quality report version changed');
    if(version!==editorialVersion)return;
    el('qc-result').textContent=JSON.stringify(result,null,2);
    if(!/^[0-9a-f]{64}$/.test(result.qc_sha256)||!Array.isArray(result.warnings))throw Error('Invalid QC report');
    editorialQC=result;
    for(const warning of result.warnings){
      const label=document.createElement('label'),input=document.createElement('input');
      input.type='checkbox';input.value=warning;label.append(input,document.createTextNode(' Acknowledge '+warning));el('editorial-warnings').append(label);
    }
    el('editorial-fields').disabled=false;
  });
  let projectDubRevision=0,projectDubUrl=null;
  function invalidateProjectDub(){projectDubRevision++;el('dub-project-review').checked=false;disarm();if(projectDubUrl){URL.revokeObjectURL(projectDubUrl);dubUrls.delete(projectDubUrl);projectDubUrl=null;}el('dub-project-result').replaceChildren();}
  for(const id of ['dub-project-files','dub-project-locale','dub-project-video','dub-project-subtitles','dub-project-graphics','dub-project-qc'])el(id).addEventListener('change',invalidateProjectDub);
  el('dub-project-video').addEventListener('change',()=>{el('dub-project-subtitles').disabled=!el('dub-project-video').checked;if(el('dub-project-subtitles').disabled)el('dub-project-subtitles').checked=false;el('dub-project-graphics').disabled=!el('dub-project-video').checked;if(el('dub-project-graphics').disabled)el('dub-project-graphics').checked=false;el('dub-project-qc').disabled=!el('dub-project-video').checked;if(el('dub-project-qc').disabled)el('dub-project-qc').checked=false;});
  el('dub-mix-enable').addEventListener('change',()=>{el('dub-mix-fields').disabled=!el('dub-mix-enable').checked;invalidateProjectDub();});
  for(const id of ['dub-mix-voice','dub-mix-music','dub-mix-duck','dub-mix-normalize','dub-mix-file','dub-mix-attribution','dub-mix-rights'])el(id).addEventListener('input',invalidateProjectDub);
  for(const id of ['dub-mix-file','dub-mix-attribution'])el(id).addEventListener('input',()=>{el('dub-mix-rights').checked=false;});
  el('dub-project-create').onclick=()=>run(el('dub-project-create'),async()=>{
    const selected=Array.from(el('dub-project-files').files);
    if(!data||selected.length!==data.scenes.length||selected.some(f=>f.size>6*1024*1024)||selected.reduce((n,f)=>n+f.size,0)>32*1024*1024||!el('dub-project-review').checked||!el('confirm-owner').checked)throw Error('Supply one bounded reviewed ZIP per scene and confirm owner and listening/voice rights');
    const ticket=epoch,path=root(),pin=data.receipt_sha256,version=++projectDubRevision;
    const body={expected_snapshot_sha256:pin,target_locale:el('dub-project-locale').value,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,voice_rights_confirmed:true,listening_confirmed:true,draft_receipt_sha256:el('dub-project-video').checked?data.draft_receipt_sha256:null,scene_archives:[],include_quality_control:el('dub-project-video').checked&&el('dub-project-qc').checked,embed_bilingual_subtitles:el('dub-project-video').checked&&el('dub-project-subtitles').checked};
    if(el('dub-project-graphics').checked){
      if(!el('graphics-confirm').checked)throw Error('Confirm selected graphics in the graphics editor first');
      body.overlays=graphicsRows.filter(r=>r.enabled.checked).map(r=>({scene_id:r.scene.scene_id,start_ms:r.start.valueAsNumber,end_ms:r.end.valueAsNumber,style:r.style.value,text:r.text.value.trim()}));
      if(body.overlays.length<1||body.overlays.length>8||body.overlays.some(x=>!x.text||!Number.isInteger(x.start_ms)||!Number.isInteger(x.end_ms)||x.end_ms-x.start_ms<200))throw Error('Select 1–8 valid graphics');
      body.graphics_confirmed=true;
    }
    const music=el('dub-mix-enable').checked?el('dub-mix-file').files[0]:null;
    if(el('dub-mix-enable').checked){
      const voice=el('dub-mix-voice').valueAsNumber,bed=el('dub-mix-music').valueAsNumber,duck=el('dub-mix-duck').valueAsNumber;
      if(!Number.isInteger(voice)||voice<-18||voice>12||!Number.isInteger(bed)||bed<-36||bed>0||!Number.isInteger(duck)||duck<-24||duck>0)throw Error('Check integer gain settings');
      if(music&&(music.size>28865536||!el('dub-mix-rights').checked||el('dub-mix-attribution').value.trim().length<5))throw Error('Confirm bounded music WAV rights and attribution');
      body.mix={voice_db:voice,music_db:bed,duck_db:duck,normalize:el('dub-mix-normalize').checked,music_rights_confirmed:!!music,music_attribution:music?el('dub-mix-attribution').value:null,music_base64:null};
    }
    el('graphics-confirm').checked=false;
    el('dub-mix-rights').checked=false;
    el('dub-project-review').checked=false;disarm();if(projectDubUrl){URL.revokeObjectURL(projectDubUrl);dubUrls.delete(projectDubUrl);projectDubUrl=null;}el('dub-project-result').replaceChildren();
    for(const file of selected){const bytes=new Uint8Array(await file.arrayBuffer());if(ticket!==epoch||version!==projectDubRevision||path!==root())return;let encoded='';for(let i=0;i<bytes.length;i+=16384)encoded+=String.fromCharCode(...bytes.subarray(i,i+16384));body.scene_archives.push(btoa(encoded));}
    if(music){const bytes=new Uint8Array(await music.arrayBuffer());if(ticket!==epoch||version!==projectDubRevision||path!==root())return;let encoded='';for(let i=0;i<bytes.length;i+=16384)encoded+=String.fromCharCode(...bytes.subarray(i,i+16384));body.mix.music_base64=btoa(encoded);}
    const response=await fetch(path+'/timeline/dub-project',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),cache:'no-store'});
    if(!response.ok){const error=await response.json();throw Error(typeof error.detail==='string'?error.detail:'Dub project export failed');}
    const blob=await response.blob();if(ticket!==epoch||version!==projectDubRevision||path!==root()||data?.receipt_sha256!==pin)return;
    projectDubUrl=URL.createObjectURL(blob);dubUrls.add(projectDubUrl);const link=document.createElement('a');link.href=projectDubUrl;link.download='private-dub-project.zip';link.textContent='Download private full-project dub package';el('dub-project-result').append(link);
  });
  el('timeline-load').onclick=()=>run(el('timeline-load'),load);
  el('timeline-save').onclick=()=>run(el('timeline-save'),async()=>{
    if(!data||!groups.length)throw Error('Load current timeline first');if(!el('timeline-confirm').checked||!el('confirm-owner').checked)throw Error('Confirm reviewed captions and owner approval');
    let previous=0;for(const group of groups){if(!group.rows.length||group.rows.length>20)throw Error('Each scene needs 1–20 cues');for(const row of group.rows){const c=cue(row);if(!valid(c,group.scene)||c.start_ms<previous)throw Error('Fix invalid or overlapping cues');previous=c.end_ms;}}
    const cues=allCues();if(cues.length>500)throw Error('Maximum 500 cues');const path=root(),ticket=epoch,body={expected_snapshot_sha256:data.receipt_sha256,cues,reviewer:el('reviewer').value,note:el('review-note').value,owner_confirmed:true,captions_confirmed:true};disarm();
    const result=await api(path+'/timeline/captions',body);if(ticket!==epoch||path!==root())return;el('project').dispatchEvent(new Event('change'));el('timeline-result').textContent=JSON.stringify(result,null,2)+'\nCaption revision saved. Reload timeline; review/reassign visuals and approve a new render if needed.';
  });reset();
})();
