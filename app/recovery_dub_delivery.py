"""R031 private full-project dub assembly and selectable audio export."""
import io
import json
import tempfile
import wave
import zipfile
from pathlib import Path
from . import recovery_caption_timeline as timeline
from . import recovery_caption_delivery as delivery
from . import recovery_speech_review as review
from . import recovery_subtitle_mux as media
from . import recovery_word_timing as timing

MAX_ARCHIVE = 6 * 1024 * 1024
MAX_BATCH = 32 * 1024 * 1024


def scene_archive(raw, doc, pin, locale):
    if not 1 <= len(raw) <= MAX_ARCHIVE:
        raise ValueError('Scene ZIP size limit')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries = z.infolist()
            limits = {'dub-scene.wav':5760064,'dub-scene.json':16384}
            if len(entries)!=2 or {e.filename for e in entries}!=set(limits) or any(e.compress_type!=zipfile.ZIP_STORED or not 1<=e.file_size<=limits[e.filename] for e in entries):
                raise ValueError('Unexpected scene ZIP members')
            receipt=json.loads(z.read('dub-scene.json')); wav=z.read('dub-scene.wav')
        i=receipt['scene_index']; scenes=doc['scene_timing']; rate=doc['voice']['sample_rate']
        if type(i) is not int or not 0<=i<len(scenes):raise ValueError('Unknown scene')
        scene=scenes[i]; count=scene['end_sample']-scene['start_sample']; spoken=receipt['spoken_samples']; padding=receipt['padding_samples']
        expected=dict(schema='VIRALOS_PRIVATE_DUB_SCENE_V1',project_id=doc['project_id'],narration_receipt_sha256=pin,source_wav_sha256=doc['wav_sha256'],scene_id=scene['scene_id'],target_locale=locale,sample_rate=rate,start_sample=scene['start_sample'],end_sample=scene['end_sample'],wav_sha256=timeline.sha(wav),owner_voice_rights_attested=True,owner_listening_review_required=True,publication_authorized=False)
        if any(receipt.get(k)!=v for k,v in expected.items()) or type(spoken) is not int or type(padding) is not int or not 0<spoken<=count or padding!=count-spoken or count>rate*60:
            raise ValueError('Scene ZIP receipt mismatch')
        review.reference_tokens(receipt['reviewed_text'])
        with wave.open(io.BytesIO(wav),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes(),w.getcomptype())!=(1,2,rate,count,'NONE'):
                raise ValueError('Scene PCM format changed')
            pcm=w.readframes(count)
        if len(pcm)!=count*2 or not any(pcm[:spoken*2]) or any(pcm[spoken*2:]):raise ValueError('Scene PCM or padding changed')
        return i,receipt,pcm
    except (KeyError,TypeError,UnicodeError,EOFError,wave.Error,zipfile.BadZipFile,RuntimeError) as exc:
        raise ValueError('Invalid scene archive') from exc


def assemble(archives,doc,pin,locale,reviewer,note,confirmed):
    bounds=timeline.scene_bounds(doc)
    if confirmed is not True or not reviewer.strip() or len(note.strip())<5 or locale not in timing.LANG or timing.LANG[locale]==timing.LANG.get(doc['voice']['locale']):
        raise ValueError('Fresh dub review and different target language required')
    if len(archives)!=len(bounds) or sum(map(len,archives))>MAX_BATCH:raise ValueError('Supply exactly one bounded scene ZIP per scene')
    by_index={}
    for raw in archives:
        i,receipt,pcm=scene_archive(raw,doc,pin,locale)
        if i in by_index:raise ValueError('Duplicate scene ZIP')
        by_index[i]=(receipt,pcm,timeline.sha(raw))
    cues=[]; manifest_scenes=[]; out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(doc['voice']['sample_rate'])
        for i,scene in enumerate(bounds):
            receipt,pcm,archive_pin=by_index[i]; w.writeframesraw(pcm)
            end=(receipt['start_sample']+receipt['spoken_samples'])*1000//doc['voice']['sample_rate']
            cues.append(dict(scene_id=scene['scene_id'],start_ms=scene['start_ms'],end_ms=end,text=' '.join(receipt['reviewed_text'].split())))
            manifest_scenes.append(dict(scene_id=scene['scene_id'],archive_sha256=archive_pin,wav_sha256=receipt['wav_sha256'],spoken_samples=receipt['spoken_samples'],padding_samples=receipt['padding_samples']))
    wav=out.getvalue();srt=timeline.encode(doc,cues);vtt=timeline.encode(doc,cues,vtt=True)
    manifest=dict(schema='VIRALOS_PRIVATE_DUB_PROJECT_V1',project_id=doc['project_id'],narration_receipt_sha256=pin,target_locale=locale,sample_count=doc['sample_count'],sample_rate=doc['voice']['sample_rate'],scenes=manifest_scenes,reviewer=reviewer,note=note,owner_review_attested=True,publication_authorized=False,timing='SCENE_BOUNDED_NOT_WORD_ALIGNED',provenance='OWNER_SUPPLIED_ARCHIVES_NOT_AUTHENTICATED')
    return {'dub.wav':wav,'dub.srt':srt,'dub.vtt':vtt},manifest


def mux(mp4,wav,doc,locale,ffmpeg,ffprobe):
    if not 1<=len(mp4)<=media.LIMIT or mp4[4:8]!=b'ftyp':raise ValueError('Invalid source video')
    with tempfile.TemporaryDirectory(prefix='viralos-r031-') as folder:
        root=Path(folder);src=root/'source.mp4';dub=root/'dub.wav';out=root/'dual.mp4'
        src.write_bytes(mp4);dub.write_bytes(wav)
        streams=media.probe(ffprobe,src)
        if sorted(s['codec_type'] for s in streams)!=['audio','video']:raise ValueError('Expected one source audio and video stream')
        language=media.LANG[timing.LANG[locale]]; original=media.LANG[timing.LANG[doc['voice']['locale']]]
        media.run(ffmpeg,['-nostdin','-xerror','-protocol_whitelist','file,pipe','-i',str(src),'-i',str(dub),'-map','0:v:0','-map','0:a:0','-map','1:a:0','-c:v','copy','-c:a:0','copy','-c:a:1','aac','-b:a:1','128k','-metadata:s:a:0','language='+original,'-metadata:s:a:1','language='+language,'-disposition:a:0','default','-disposition:a:1','0','-movflags','+faststart',str(out)])
        if not 1<=out.stat().st_size<=media.LIMIT+8*1024*1024:raise ValueError('Dual audio export size limit')
        streams=media.probe(ffprobe,out);audio=[s for s in streams if s['codec_type']=='audio']
        if sorted(s['codec_type'] for s in streams)!=['audio','audio','video'] or audio[1]['codec_name']!='aac' or [s.get('tags',{}).get('language') for s in audio]!=[original,language] or audio[0]['disposition']['default']!=1 or audio[1]['disposition']['default']!=0:
            raise ValueError('Alternate audio stream verification failed')
        if abs(float(audio[1]['duration'])-doc['sample_count']/doc['voice']['sample_rate'])>0.05:raise ValueError('Alternate audio duration changed')
        for selector in ('v:0','a:0'):
            before=media.packets(ffprobe,src,selector)
            if not before or before!=media.packets(ffprobe,out,selector):raise ValueError('Original audio/video packets changed')
        return out.read_bytes()


def package(files,manifest):
    manifest={**manifest,'files_sha256':{name:timeline.sha(raw) for name,raw in files.items()}}
    return delivery.zip_bytes({**files,'delivery.json':delivery.canonical(manifest)})
