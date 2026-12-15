"""R036 advisory, hash-bound quality measurements on actual decoded delivery media."""
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path
from . import recovery_caption_timeline as timeline
from . import recovery_subtitle_mux as media

LIMIT = 74 * 1024 * 1024
NUMBER = r'-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?'


def scan(executable, path, args):
    result = subprocess.run([executable, '-nostdin', '-hide_banner', '-nostats', '-v', 'info', '-xerror', '-protocol_whitelist', 'file,pipe', '-i', str(path), *args, '-f', 'null', '-'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90, check=True)
    if len(result.stderr) > 2*1024*1024:
        raise ValueError('QC log exceeds limit')
    return result.stderr.decode('utf8', errors='replace')


def loudness(log):
    blocks = re.findall(r'\{\s*"input_i"\s*:.*?\}', log, re.S)
    if len(blocks)!=1:raise ValueError('Loudness measurement unavailable')
    raw=json.loads(blocks[0]); result={}
    for key,label in [('input_i','integrated_lufs'),('input_tp','true_peak_dbtp'),('input_lra','loudness_range_lu')]:
        value=float(raw[key])
        if not math.isfinite(value):
            if value == -math.inf and key in ('input_i','input_tp'):value=None
            else:raise ValueError('Invalid loudness measurement')
        result[label]=value
    return result


def intervals(log, start_key, end_key, duration):
    events=re.findall(r'\b('+start_key+'|'+end_key+r'):\s*('+NUMBER+r')',log)
    pending=None; result=[]
    for kind,raw in events:
        value=float(raw)
        if not math.isfinite(value) or value < -.1 or value>duration+.25:raise ValueError('Invalid QC event time')
        value=min(duration,max(0.,value))
        if kind==start_key:
            if pending is not None:raise ValueError('Unexpected QC event order')
            pending=value
        elif pending is not None:
            if value<pending:raise ValueError('Invalid QC interval')
            result.append({'start_s':round(pending,3),'end_s':round(value,3)});pending=None
        else:raise ValueError('Unmatched QC interval')
    if pending is not None:result.append({'start_s':round(pending,3),'end_s':round(duration,3)})
    return result


def caption_metrics(doc,raw):
    cues=timeline.read_srt(doc,raw); issues=[]
    for i,cue in enumerate(cues,1):
        length=len(cue['text'].replace('\n',' ')); ms=cue['end_ms']-cue['start_ms']; cps=length*1000/ms
        flags=[]
        if cps>20:flags.append('FAST_READING')
        if ms<500:flags.append('SHORT_CUE')
        if any(len(line)>42 for line in cue['text'].split('\n')):flags.append('LONG_LINE')
        if len(cue['text'].split('\n'))>2:flags.append('MANY_LINES')
        if flags:issues.append({'cue':i,'scene_id':cue['scene_id'],'characters_per_second':round(cps,2),'flags':flags})
    return {'sha256':timeline.sha(raw),'cue_count':len(cues),'issues':issues}


def analyze(mp4,doc,original_srt,dub_srt,ffmpeg,ffprobe):
    if not 1<=len(mp4)<=LIMIT or mp4[4:8]!=b'ftyp':raise ValueError('Invalid QC media')
    timeline.scene_bounds(doc)
    captions={'original':caption_metrics(doc,original_srt)}
    if dub_srt is not None:captions['alternate']=caption_metrics({**doc,'captions_sha256':timeline.sha(dub_srt)},dub_srt)
    expected=doc['duration_ms']/1000; warnings=[]
    with tempfile.TemporaryDirectory(prefix='viralos-r036-') as folder:
        src=Path(folder)/'delivery.mp4';src.write_bytes(mp4); streams=media.probe(ffprobe,src)
        kinds=sorted(s['codec_type'] for s in streams)
        if kinds not in (['audio','video'],['audio','subtitle','video'],['audio','audio','video'],['audio','audio','subtitle','subtitle','video']):raise ValueError('Unsupported QC stream topology')
        video=next(s for s in streams if s['codec_type']=='video'); duration=float(video['duration'])
        if not math.isfinite(duration) or not 0<duration<=301 or not 160<=video['width']<=1920 or not 90<=video['height']<=1080:raise ValueError('Unsupported QC video bounds')
        log=scan(ffmpeg,src,['-map','0:v:0','-an','-sn','-vf','blackdetect=d=0.5:pix_th=0.10,freezedetect=n=-60dB:d=1'])
        black=intervals(log,'black_start','black_end',duration); freeze=intervals(log,'freeze_start','freeze_end',duration)
        if black:warnings.append('BLACK_INTERVALS')
        if freeze:warnings.append('FREEZE_INTERVALS')
        if abs(duration-expected)>.1:warnings.append('VIDEO_DURATION_MISMATCH')
        audio=[]
        for i,s in enumerate(s for s in streams if s['codec_type']=='audio'):
            length=float(s['duration']);start=float(s.get('start_time',0));vstart=float(video.get('start_time',0))
            if not all(math.isfinite(x) for x in (length,start,vstart)) or not 0<length<=301:raise ValueError('Invalid audio duration')
            log=scan(ffmpeg,src,['-map',f'0:a:{i}','-vn','-sn','-af','silencedetect=n=-50dB:d=0.5,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json'])
            levels=loudness(log); silence=intervals(log,'silence_start','silence_end',length); flags=[]
            if levels['integrated_lufs'] is None:flags.append('LOUDNESS_UNMEASURABLE')
            elif not -20<=levels['integrated_lufs']<=-12:flags.append('LOUDNESS_OUTSIDE_REVIEW_RANGE')
            if levels['true_peak_dbtp'] is not None and levels['true_peak_dbtp']>-1:flags.append('HIGH_TRUE_PEAK')
            if silence:flags.append('SILENCE_INTERVALS')
            if abs(length-duration)>.1 or abs(start-vstart)>.1:flags.append('AV_STREAM_TIMING_MISMATCH')
            audio.append({'track':i,'language':s.get('tags',{}).get('language','und'),'duration_s':length,'start_s':start,**levels,'silence':silence,'flags':flags})
            warnings.extend(f'AUDIO_{i}_{f}' for f in flags)
    for name,report in captions.items():
        if report['issues']:warnings.append('CAPTION_'+name.upper()+'_READABILITY')
    return {'schema':'VIRALOS_PRIVATE_MEDIA_QC_V1','media_sha256':timeline.sha(mp4),'video':{'width':video['width'],'height':video['height'],'duration_s':duration,'black':black,'freeze':freeze},'audio':audio,'captions':captions,'warnings':warnings,'status':'REVIEW_REQUIRED' if warnings else 'NO_CONFIGURED_WARNINGS','policy':{'lufs_review_range':[-20,-12],'true_peak_warning_dbtp':-1,'silence_threshold_dbfs':-50,'silence_min_s':.5,'black_min_s':.5,'freeze_min_s':1,'av_timing_tolerance_s':.1,'caption_cps_warning':20},'requires_final_review':True,'publication_authorized':False,'limitations':'Advisory decoded-media checks; not lip-sync, perceptual quality, clipping proof or publication approval.'}
