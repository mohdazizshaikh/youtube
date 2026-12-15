"""R027: private selectable subtitle MP4 derivative; no audio/video re-encode."""
import json
import subprocess
import tempfile
from pathlib import Path
from . import recovery_caption_timeline as timeline
from . import recovery_caption_delivery as delivery

LIMIT = 64 * 1024 * 1024
LANG = {'en': 'eng', 'hi': 'hin'}


def run(executable, args):
    return subprocess.run([executable, '-v', 'error', *args], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=45).stdout


def probe(executable, path):
    return json.loads(run(executable, ['-protocol_whitelist','file,pipe','-show_streams','-of','json',str(path)]))['streams']


def packets(executable, path, selector):
    return json.loads(run(executable, ['-protocol_whitelist','file,pipe','-select_streams',selector,'-show_packets','-show_data_hash','sha256','-show_entries','packet=pts_time,dts_time,duration_time,data_hash','-of','json',str(path)]))['packets']


def mux(mp4, srt, doc, language, ffmpeg, ffprobe):
    if language not in LANG or not 1 <= len(mp4) <= LIMIT or mp4[4:8] != b'ftyp':
        raise ValueError('Unsupported language or draft media')
    cues = timeline.read_srt(doc,srt)
    # SRT markup can be interpreted as formatting rather than literal text.
    if any(any(ch in cue['text'] for ch in ('<','>','{','}')) for cue in cues):
        raise ValueError('Embedded export requires plain caption text; use sidecars for markup')
    with tempfile.TemporaryDirectory(prefix='viralos-r027-') as folder:
        root=Path(folder); source=root/'draft.mp4'; captions=root/'captions.srt'; output=root/'captioned.mp4'
        source.write_bytes(mp4); captions.write_bytes(srt)
        streams=probe(ffprobe,source)
        if sorted(s['codec_type'] for s in streams)!=['audio','video']:
            raise ValueError('Expected one video and one audio stream')
        run(ffmpeg,['-nostdin','-xerror','-protocol_whitelist','file,pipe','-i',str(source),'-f','srt','-i',str(captions),'-map','0:v:0','-map','0:a:0','-map','1:s:0','-c:v','copy','-c:a','copy','-c:s','mov_text','-metadata:s:s:0','language='+LANG[language],'-disposition:s:0','0','-movflags','+faststart',str(output)])
        if not 1 <= output.stat().st_size <= LIMIT+1024*1024:
            raise ValueError('Captioned output size limit')
        out=probe(ffprobe,output)
        subs=[s for s in out if s['codec_type']=='subtitle']
        if sorted(s['codec_type'] for s in out)!=['audio','subtitle','video'] or subs[0]['codec_name']!='mov_text' or subs[0].get('tags',{}).get('language')!=LANG[language]:
            raise ValueError('Subtitle stream verification failed')
        for selector in ('v:0','a:0'):
            before=packets(ffprobe,source,selector); after=packets(ffprobe,output,selector)
            if not before or before!=after:
                raise ValueError('Audio/video packet content or timing changed')
        decoded=run(ffmpeg,['-nostdin','-protocol_whitelist','file,pipe','-i',str(output),'-map','0:s:0','-f','srt','pipe:1'])
        # Reject conversions that strip literal markup or alter cue text/timing.
        if timeline.read_srt({**doc,'captions_sha256':timeline.sha(decoded)},decoded)!=cues:
            raise ValueError('Embedded captions differ from reviewed captions')
        raw=output.read_bytes()
    return raw


def package(pid,view,narration,doc,draft,narration_pin,draft_pin,language,ffmpeg,ffprobe):
    # Existing delivery validator checks both receipts and every source digest.
    delivery.delivery(pid,view,narration,doc,draft,narration_pin,draft_pin)
    raw=mux(draft['mp4'],narration['captions'],doc,language,ffmpeg,ffprobe)
    return raw
