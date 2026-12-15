"""R034 scene-bound private graphics derivative using shaped local text."""
import io
import json
import os
import tempfile
import unicodedata
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features
from . import recovery_caption_timeline as t
from . import recovery_subtitle_mux as media

STYLES = {'TITLE': 'top', 'LOWER_THIRD': 'bottom'}
LIMIT = 64 * 1024 * 1024


def font_bytes(path, pin):
    path = Path(path)
    if not path.is_absolute() or path.is_symlink() or not path.is_file() or not 1 <= path.stat().st_size <= 16*1024*1024:
        raise ValueError('Configured local font required')
    raw = path.read_bytes()
    if len(raw)>16*1024*1024 or t.sha(raw)!=pin:
        raise ValueError('Font fingerprint changed')
    return raw


def configured_font():
    return font_bytes(os.environ.get('VIRALOS_R034_FONT',''),os.environ.get('VIRALOS_R034_FONT_SHA256',''))


def validate(doc, overlays):
    scenes = {s['scene_id']:s for s in t.scene_bounds(doc)}
    if not 1 <= len(overlays) <= 8:
        raise ValueError('Select 1–8 graphics')
    seen=set()
    for item in overlays:
        scene=scenes.get(item['scene_id']); a,b=item['start_ms'],item['end_ms']; text=item['text']
        if scene is None or item['scene_id'] in seen or item['style'] not in STYLES or type(a) is not int or type(b) is not int or not scene['start_ms']<=a<b<=scene['end_ms'] or b-a<200:
            raise ValueError('One graphic per scene, at least 200 ms within bounds')
        if not isinstance(text,str) or not 1<=len(text)<=120 or text!=text.strip() or any(unicodedata.category(ch).startswith('C') and ch not in ('\u200c','\u200d') for ch in text):
            raise ValueError('Invalid graphic text')
        seen.add(item['scene_id'])
    return sorted(overlays,key=lambda x:x['start_ms'])


def graphic(text, width, height, raw):
    from fontTools.ttLib import TTFont
    if not features.check('raqm'):
        raise ValueError('Complex text shaping support required')
    with TTFont(io.BytesIO(raw)) as font:
        cmap=font.getBestCmap() or {}
        if any(ord(ch) not in cmap for ch in text if ch not in ('\u200c','\u200d')):
            raise ValueError('Font lacks required glyphs')
    size=max(12,round(height*.055)); pad=max(4,size//2)
    font=ImageFont.truetype(io.BytesIO(raw),size,layout_engine=ImageFont.Layout.RAQM)
    canvas=Image.new('RGBA',(width,height)); draw=ImageDraw.Draw(canvas)
    lines=[]; line=''; maxw=width-round(width*.12)-2*pad
    for word in text.split():
        candidate=(line+' '+word).strip()
        if draw.textlength(candidate,font=font)>maxw and line:
            lines.append(line);line=word
        else:line=candidate
    lines.append(line)
    if len(lines)>2 or any(draw.textlength(x,font=font)>maxw for x in lines):
        raise ValueError('Graphic does not fit; shorten text')
    text='\n'.join(lines); box=draw.multiline_textbbox((0,0),text,font=font,spacing=3)
    w,h=box[2]-box[0]+2*pad,box[3]-box[1]+2*pad
    if h>height*.42:raise ValueError('Graphic too tall')
    im=Image.new('RGBA',(w,h),(18,27,42,230));d=ImageDraw.Draw(im)
    d.multiline_text((pad-box[0],pad-box[1]),text,font=font,fill=(255,255,255,255),spacing=3)
    return im


def frames(ffprobe,path):
    return json.loads(media.run(ffprobe,['-protocol_whitelist','file,pipe','-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]))['frames']


def render(mp4,doc,overlays,font,ffmpeg,ffprobe):
    items=validate(doc,overlays)
    if not 1<=len(mp4)<=LIMIT or mp4[4:8]!=b'ftyp':raise ValueError('Invalid source draft')
    with tempfile.TemporaryDirectory(prefix='viralos-r034-') as folder:
        root=Path(folder); src=root/'source.mp4';out=root/'graphics.mp4';src.write_bytes(mp4)
        streams=media.probe(ffprobe,src)
        if sorted(s['codec_type'] for s in streams)!=['audio','video']:raise ValueError('Expected original audio and video')
        video=next(s for s in streams if s['codec_type']=='video');w,h=video['width'],video['height']
        if not 160<=w<=1920 or not 90<=h<=1080 or w%2 or h%2 or not 0<float(video['duration'])<=301:
            raise ValueError('Unsupported graphic render dimensions or duration')
        args=['-nostdin','-xerror','-protocol_whitelist','file,pipe','-i',str(src)]; filters=[]; prior='0:v:0'
        for i,item in enumerate(items,1):
            im=graphic(item['text'],w,h,font);path=root/f'overlay{i}.png';im.save(path)
            args+=['-i',str(path)]
            x=round(w*.06);y=round(h*.06) if item['style']=='TITLE' else h-im.height-round(h*.06)
            a,b=item['start_ms']/1000,item['end_ms']/1000
            filters.append(f"[{prior}][{i}:v]overlay={x}:{y}:enable='gte(t,{a:.3f})*lt(t,{b:.3f})'[g{i}]");prior=f'g{i}'
        media.run(ffmpeg,args+['-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map',f'[{prior}]','-map','0:a:0','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-threads','2','-fps_mode','passthrough','-c:a','copy','-movflags','+faststart',str(out)])
        if not 1<=out.stat().st_size<=LIMIT:raise ValueError('Graphics export size limit')
        result=media.probe(ffprobe,out)
        if sorted(s['codec_type'] for s in result)!=['audio','video']:raise ValueError('Output streams changed')
        new=next(s for s in result if s['codec_type']=='video')
        if (new['width'],new['height'])!=(w,h) or frames(ffprobe,src)!=frames(ffprobe,out):raise ValueError('Video frame timing changed')
        before=media.packets(ffprobe,src,'a:0')
        if not before or before!=media.packets(ffprobe,out,'a:0'):raise ValueError('Original audio changed')
        raw=out.read_bytes()
    return raw,dict(policy='SHAPED_SCENE_GRAPHICS_VIDEO_REENCODED_AUDIO_COPIED',source_sha256=t.sha(mp4),output_sha256=t.sha(raw),font_sha256=t.sha(font),overlays=items,requires_visual_review=True,publication_authorized=False)
