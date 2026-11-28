"""Join verified native/chart motion visuals and mastered audio from one original pair.

No render or DSP is repeated at mux time. Re-audit all parents, verify exact
video frames, 25fps presentation grid, decoded audio and captions, and generate
new per-language editorial packets. No inherited editorial/publication approval.
"""
from __future__ import annotations
import argparse
import shutil
from pathlib import Path
from tools import (native_flow_motion as nm,chart_scene_transition as ct,
                   paired_mastered_pilot as pm,pilot_run_verify as pv,pilot_snapshot as ps,
                   motion_review as mr,bilingual_review_dashboard as dash)
from tools.narration_qc import private_file
from tools.narration_prepare import pinned,sha
from tools.bilingual_pilot import json_bytes

SCHEMA='VIRALOS_MASTERED_MOTION_DELIVERY_V1'
PACKET='VIRALOS_MASTERED_MOTION_REVIEW_PACKET_V1'
REVIEW='VIRALOS_MASTERED_MOTION_REVIEW_V1'
RESULT='VIRALOS_MASTERED_MOTION_REVIEW_RESULT_V1'
CHECKS=('source_accuracy','narration_accuracy','caption_accuracy','asset_rights','originality',
        'translation_accuracy','typography','visual_readability','motion_timing','audio_intelligibility')
LANGS=pm.LANGS
MAX_VIDEO=nm.MAX_VIDEO


def timeline(manifest):
    return [(s['scene'],s['start_ms'],s['end_ms'],s['frames'],s['caption_text_sha256']) for s in manifest['scenes']]


def video_signature(path,manifest):
    exe,probe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    pv.require(exe and probe,'LOCAL_MEDIA_REQUIRED')
    pin=pv.file_hash(path,MAX_VIDEO)
    obj=pv.decode(nm.execute([probe,'-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_format','-of','json',str(path)],30))
    streams=obj['streams'];v=[x for x in streams if x['codec_type']=='video'];a=[x for x in streams if x['codec_type']=='audio']
    dims=(720,1280) if manifest['format']=='SHORT' else (1280,720)
    count=manifest['frames']
    pv.require(len(streams)==2 and len(v)==len(a)==1 and v[0]['codec_name']=='h264' and a[0]['codec_name']=='aac'
               and (v[0]['width'],v[0]['height'])==dims and v[0]['avg_frame_rate']=='25/1'
               and int(v[0]['nb_frames'])==count and abs(float(obj['format']['duration'])-count/25)<=.04,
               'DELIVERY_STREAMS')
    pts=pv.decode(nm.execute([probe,'-v','error','-protocol_whitelist','file,pipe','-select_streams','v:0',
                              '-show_frames','-show_streams','-show_entries','frame=pts:stream=time_base','-of','json',str(path)],30))
    ct.check_pts(pts,count)
    raw=nm.execute([exe,'-nostdin','-v','error','-protocol_whitelist','file,pipe','-i',str(path),
                    '-map','0:v:0','-frames:v',str(count+1),'-threads','1','-pix_fmt','yuv420p',
                    '-fps_mode','passthrough','-f','hash','-hash','sha256','pipe:1'],90)
    pv.require(raw.startswith(b'SHA256=') and len(raw.strip())==71 and pv.file_hash(path,MAX_VIDEO)==pin,'VIDEO_HASH')
    return {'video_sha256':pin,'decoded_frames_sha256':pv.pin(raw.strip()[7:].decode('ascii')),
            'frames':count,'fps':25,'width':dims[0],'height':dims[1]}


def selection(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin):
    # Native flow inputs include (pair,pair pin,font,font pin,visual request,
    # visual pin,native,native pin,motion request,motion pin). Chart inputs
    # include (chart_inputs,chart_pair,chart_pin,transition request,request pin).
    original=ps.local_dir(master_inputs[0]);pair_pin=master_inputs[1]
    master_root=ps.local_dir(master_root);visual_root=ps.local_dir(visual_root)
    if mode=='NATIVE_FLOW':
        pv.require(ps.local_dir(visual_inputs[0])==original and visual_inputs[1]==pair_pin,'COMMON_PARENT')
        nm.verify(visual_inputs,visual_root,visual_pin)
        visual_runs={'hindi':ps.local_dir(visual_inputs[6])/'hindi','english':original/'english'}
        video_paths={'hindi':visual_root/'motion.mp4','english':master_root/'english'/'draft'/'draft.mp4'}
        caption_paths={'hindi':visual_root/'captions.vtt','english':original/'english'/'draft'/'captions.vtt'}
    elif mode=='CHART_TRANSITIONS':
        inputs,chart_pair,chart_pin,request,request_pin=visual_inputs
        pv.require(ps.local_dir(inputs[0])==original and inputs[1]==pair_pin,'COMMON_PARENT')
        ct.verify(*visual_inputs,visual_root,visual_pin)
        visual_runs={l:ps.local_dir(chart_pair)/l for l in LANGS}
        video_paths={l:visual_root/l/'motion.mp4' for l in LANGS}
        caption_paths={l:visual_root/l/'captions.vtt' for l in LANGS}
    else:raise ValueError('VISUAL_MODE')
    pm.verify(*master_inputs,master_root,master_pin)
    original_runs,duration=dash.select_runs(original,pair_pin)
    tracks={}
    for lang in LANGS:
        audio_run=master_root/lang;visual_run=visual_runs[lang]
        manifests=[pv.document(root/'draft'/'manifest.json') for root in (original_runs[lang][0],visual_run,audio_run)]
        o,v,a=manifests
        pv.require(all(row['duration_ms']==duration and row['fps']==25 and row['format']==o['format'] and
                       row['synthetic_demo']==o['synthetic_demo'] and timeline(row)==timeline(o) for row in manifests),'SCENE_TIMELINE')
        pv.require(75<=o['frames']<=1500,'DELIVERY_FRAME_BUDGET')
        audio_path=audio_run/'draft'/'draft.mp4'
        caps=pv.read(caption_paths[lang],128000)
        pv.require(caps.replace(b'\r\n',b'\n')==pv.read(audio_run/'draft'/'captions.vtt',128000).replace(b'\r\n',b'\n'),'CAPTION_BINDING')
        visual_packet=pv.document(visual_run/'review_packet.json');audio_packet=pv.document(audio_run/'review_packet.json')
        tracks[lang]={'manifest':o,'video':video_paths[lang],'audio':audio_path,'captions':caps,
                      'visual_packet':visual_packet,'audio_packet':audio_packet,
                      'visual_signature':video_signature(video_paths[lang],o),
                      'audio_sha256':pv.file_hash(audio_path,MAX_VIDEO)}
    return tracks,duration


def source_state(tracks,duration):
    return (duration,{l:{k:t[k] for k in ('manifest','captions','visual_packet','audio_packet','visual_signature','audio_sha256')} for l,t in tracks.items()})


def mux(track,output):
    exe=shutil.which('ffmpeg');pv.require(exe,'LOCAL_MEDIA_REQUIRED')
    nm.execute([exe,'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-i',str(track['video']),
                '-protocol_whitelist','file,pipe','-i',str(track['audio']),'-map','0:v:0','-map','1:a:0',
                '-map_metadata','-1','-c','copy','-movflags','+faststart',str(output)],90)


def audit_track(track,child):
    sig=video_signature(child/'video.mp4',track['manifest'])
    pv.require(all(sig[k]==track['visual_signature'][k] for k in ('decoded_frames_sha256','frames','fps','width','height')),'DELIVERY_VISUAL_CHANGED')
    audio=nm._decoded_track(child/'video.mp4',shutil.which('ffmpeg'))
    expected=nm._decoded_track(track['audio'],shutil.which('ffmpeg'))
    pv.require(audio==expected,'DELIVERY_AUDIO_CHANGED')
    pv.require(pv.read(child/'captions.vtt',128000)==track['captions'],'DELIVERY_CAPTIONS_CHANGED')
    return {**sig,'caption_sha256':sha(track['captions']),'visual_parent_video_sha256':track['visual_signature']['video_sha256'],
            'mastered_parent_video_sha256':track['audio_sha256'],'decoded_audio_samples':len(audio),
            'decoded_mastered_audio_equal':True,'decoded_visual_frames_equal':True,
            'visual_manifest_sha256':track['visual_packet']['manifest_sha256'],
            'mastered_manifest_sha256':track['audio_packet']['manifest_sha256']}


def receipt(mode,pair_pin,visual_pin,master_pin,duration,rows):
    return {'schema':SCHEMA,'visual_mode':mode,'pair_sha256':pair_pin,'visual_sha256':visual_pin,
            'mastered_pair_sha256':master_pin,'duration_ms':duration,'tracks':rows,
            'caption_timing':'SCENE_LEVEL_ONLY','editorial_queue_created':False,
            'word_alignment_verified':False,'human_review_verified':False,'publication_eligible':False}


def packet(track,row,delivery_pin):
    scenes=[]
    for v,a in zip(track['visual_packet']['scenes'],track['audio_packet']['scenes']):
        pv.require((v['scene'],v['start_ms'],v['end_ms'])==(a['scene'],a['start_ms'],a['end_ms']),'REVIEW_TIMELINE')
        entry={'scene':v['scene'],'start_ms':v['start_ms'],'end_ms':v['end_ms'],
               'visual_source_declaration':v,'mastered_audio_declaration':a}
        entry['scene_sha256']=pv.canonical(entry);scenes.append(entry)
    return {'schema':PACKET,'motion_sha256':delivery_pin,'video_sha256':row['video_sha256'],
            'caption_sha256':row['caption_sha256'],'scenes':scenes,'checks':list(CHECKS),
            'duration_ms':track['manifest']['duration_ms'],'synthetic_demo':track['manifest']['synthetic_demo'],
            'human_review_verified':False,'publication_eligible':False}


def roots(mode,visual_inputs,visual_root,master_inputs,master_root):
    return [visual_root,master_root,master_inputs[0]]+([visual_inputs[6]] if mode=='NATIVE_FLOW' else [visual_inputs[1],visual_inputs[0][2]])


def build(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin,output):
    tracks,duration=selection(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin)
    before=source_state(tracks,duration)
    for root in roots(mode,visual_inputs,visual_root,master_inputs,master_root):output=ps.new_dir(output,ps.local_dir(root))
    output.mkdir(mode=0o700);marker=output/'INCOMPLETE';marker.touch(exist_ok=False)
    rows={}
    for lang,track in tracks.items():
        child=output/lang;child.mkdir(mode=0o700)
        mux(track,child/'video.mp4');mr.write_file(child/'captions.vtt',track['captions'])
        rows[lang]=audit_track(track,child)
    raw=json_bytes(receipt(mode,master_inputs[1],visual_pin,master_pin,duration,rows));tip=sha(raw)
    for lang,track in tracks.items():
        obj=packet(track,rows[lang],tip);mr.write_file(output/lang/'packet.json',json_bytes(obj))
        mr.write_file(output/lang/'review_template.json',json_bytes(mr.template(obj,checks=CHECKS,review_schema=REVIEW)))
    pv.require(source_state(*selection(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin))==before,'PARENT_CHANGED')
    mr.write_file(output/'delivery.json',raw);marker.unlink()
    return {'delivery_sha256':tip,'duration_ms':duration,'publication_eligible':False}


def verify(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin,output,delivery_pin):
    output=ps.local_dir(output)
    pv.require({p.name for p in output.iterdir()}==set(LANGS)|{'delivery.json'},'DELIVERY_INVENTORY')
    raw=pinned(pv.read(output/'delivery.json',pv.MAX_JSON),delivery_pin,pv.MAX_JSON)
    tracks,duration=selection(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin)
    before=source_state(tracks,duration);rows={};packets={}
    for lang,track in tracks.items():
        child=ps.local_dir(output/lang)
        pv.require({p.name for p in child.iterdir()}=={'video.mp4','captions.vtt','packet.json','review_template.json'},'TRACK_INVENTORY')
        rows[lang]=audit_track(track,child)
        obj=packet(track,rows[lang],delivery_pin);packets[lang]=obj
        pv.require(pv.read(child/'packet.json',pv.MAX_JSON)==json_bytes(obj) and
                   pv.read(child/'review_template.json',pv.MAX_JSON)==json_bytes(mr.template(obj,checks=CHECKS,review_schema=REVIEW)),'REVIEW_PACKET_CHANGED')
    pv.require(raw==json_bytes(receipt(mode,master_inputs[1],visual_pin,master_pin,duration,rows)),'DELIVERY_RECEIPT')
    pv.require(source_state(*selection(mode,visual_inputs,visual_root,visual_pin,master_inputs,master_root,master_pin))==before,'PARENT_CHANGED')
    return {'delivery_sha256':delivery_pin,'duration_ms':duration,'fresh_media_audit':True,'packets':packets,'publication_eligible':False}


def evaluate(checked,lang,raw,pin):
    pv.require(lang in LANGS,'LANGUAGE')
    return mr.evaluate_packet(checked['packets'][lang],raw,pin,required_checks=CHECKS,review_schema=REVIEW,result_schema=RESULT)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=('build','verify','evaluate'))
    p.add_argument('--mode',required=True,choices=('NATIVE_FLOW','CHART_TRANSITIONS'))
    for name in ('pair','master-request','mastered','visual','visual-request','output'):
        p.add_argument('--'+name,type=Path,required=True)
        if name!='output':p.add_argument('--'+name+'-sha256',required=True)
    for name in ('font','native','motion-request','chart-inputs','chart-pair','hindi-font','english-font','transition-request'):
        p.add_argument('--'+name,type=Path)
        if name!='chart-inputs':p.add_argument('--'+name+'-sha256')
    p.add_argument('--delivery-sha256');p.add_argument('--language',choices=LANGS);p.add_argument('--review',type=Path);p.add_argument('--review-sha256')
    a=p.parse_args()
    try:
        master=(a.pair,a.pair_sha256,private_file(a.master_request,pm.MAX_REQUEST),a.master_request_sha256)
        if a.mode=='NATIVE_FLOW':
            visual=(a.pair,a.pair_sha256,private_file(a.font,nm.nh.ht.MAX_FONT),a.font_sha256,
                    private_file(a.visual_request,nm.nh.MAX_REQUEST),a.visual_request_sha256,a.native,a.native_sha256,
                    private_file(a.motion_request,nm.MAX_REQUEST),a.motion_request_sha256)
        else:
            fonts={l:private_file(getattr(a,l+'_font'),ct.cp.chart.ht.MAX_FONT) for l in LANGS}
            pins={l:getattr(a,l+'_font_sha256') for l in LANGS}
            visual=((a.pair,a.pair_sha256,a.chart_inputs,private_file(a.visual_request,ct.cp.MAX_REQUEST),a.visual_request_sha256,fonts,pins),
                    a.chart_pair,a.chart_pair_sha256,private_file(a.transition_request,ct.MAX_REQUEST),a.transition_request_sha256)
        args=(a.mode,visual,a.visual,a.visual_sha256,master,a.mastered,a.mastered_sha256,a.output)
        result=build(*args) if a.operation=='build' else verify(*args,a.delivery_sha256)
        if a.operation=='evaluate':result=evaluate(result,a.language,private_file(a.review,mr.MAX_REVIEW),a.review_sha256)
        else:result.pop('packets',None)
    except Exception as exc:
        print(json_bytes({'completed':False,'error_type':type(exc).__name__,'publication_eligible':False}).decode());return 1
    print(json_bytes(result).decode());return 0

if __name__=='__main__':raise SystemExit(main())
