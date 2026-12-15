"""R032 selectable bilingual subtitle tracks on a verified dual-audio derivative."""
import tempfile
from pathlib import Path
from . import recovery_caption_timeline as timeline
from . import recovery_subtitle_mux as media
from . import recovery_word_timing as timing


def mux(dual, original_srt, dub_srt, doc, locale, ffmpeg, ffprobe):
    original = timing.LANG.get(doc['voice']['locale'])
    target = timing.LANG.get(locale)
    if not original or not target or original == target:
        raise ValueError('Select different supported languages')
    if not 1 <= len(dual) <= media.LIMIT + 8*1024*1024 or dual[4:8] != b'ftyp':
        raise ValueError('Invalid dual-audio derivative')
    captions = [original_srt, dub_srt]
    docs = [doc, {**doc, 'captions_sha256': timeline.sha(dub_srt)}]
    cues = [timeline.read_srt(d, raw) for d,raw in zip(docs,captions)]
    if any(ch in cue['text'] for track in cues for cue in track for ch in '<>{}'):
        raise ValueError('Use plain captions or sidecar delivery')
    languages = [media.LANG[original], media.LANG[target]]
    with tempfile.TemporaryDirectory(prefix='viralos-r032-') as folder:
        root=Path(folder); src=root/'dual.mp4'; out=root/'multilingual.mp4'
        src.write_bytes(dual)
        paths=[root/'original.srt',root/'alternate.srt']
        for p,raw in zip(paths,captions): p.write_bytes(raw)
        streams=media.probe(ffprobe,src)
        audio=[s for s in streams if s['codec_type']=='audio']
        if sorted(s['codec_type'] for s in streams)!=['audio','audio','video'] or [s.get('tags',{}).get('language') for s in audio]!=languages or [s['disposition']['default'] for s in audio]!=[1,0]:
            raise ValueError('Unexpected dual-audio streams')
        media.run(ffmpeg,['-nostdin','-xerror','-protocol_whitelist','file,pipe','-i',str(src),'-f','srt','-i',str(paths[0]),'-f','srt','-i',str(paths[1]),'-map','0:v:0','-map','0:a:0','-map','0:a:1','-map','1:s:0','-map','2:s:0','-c:v','copy','-c:a','copy','-c:s','mov_text','-metadata:s:s:0','language='+languages[0],'-metadata:s:s:1','language='+languages[1],'-disposition:a:0','default','-disposition:a:1','0','-disposition:s:0','default','-disposition:s:1','0','-movflags','+faststart',str(out)])
        if not 1<=out.stat().st_size<=media.LIMIT+10*1024*1024:raise ValueError('Multilingual output size limit')
        streams=media.probe(ffprobe,out)
        audio=[s for s in streams if s['codec_type']=='audio']; subs=[s for s in streams if s['codec_type']=='subtitle']
        if sorted(s['codec_type'] for s in streams)!=['audio','audio','subtitle','subtitle','video'] or [s.get('tags',{}).get('language') for s in audio]!=languages or [s['disposition']['default'] for s in audio]!=[1,0] or [s.get('tags',{}).get('language') for s in subs]!=languages or any(s['codec_name']!='mov_text' for s in subs) or [s['disposition']['default'] for s in subs]!=[1,0]:
            raise ValueError('Multilingual stream verification failed')
        for selector in ('v:0','a:0','a:1'):
            before=media.packets(ffprobe,src,selector)
            if not before or before!=media.packets(ffprobe,out,selector):raise ValueError('Source packet content or timing changed')
        for i,d in enumerate(docs):
            decoded=media.run(ffmpeg,['-nostdin','-protocol_whitelist','file,pipe','-i',str(out),'-map',f'0:s:{i}','-f','srt','pipe:1'])
            if timeline.read_srt({**d,'captions_sha256':timeline.sha(decoded)},decoded)!=cues[i]:raise ValueError('Subtitle round-trip changed')
        return out.read_bytes()
