"""R025 local measured timeline and reviewed caption revision routes."""
import base64
import binascii
import subprocess
from fastapi import Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt
from . import db, local_jobs, recovery_research as r, recovery_narration as n
from . import recovery_visuals as visuals, recovery_caption_timeline as timeline
from . import recovery_narration_versions as versions, recovery_visual_batch as batch
from .recovery_narration_version_routes import require_schema
from .recovery_production_jobs import worker_lock


class Cue(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scene_id: str = Field(min_length=1,max_length=100)
    start_ms: StrictInt = Field(ge=0,le=300000)
    end_ms: StrictInt = Field(ge=1,le=300000)
    text: str = Field(min_length=1,max_length=900)


class Edit(r.Command):
    cues: list[Cue] = Field(min_length=1,max_length=timeline.MAX_CUES)
    captions_confirmed: StrictBool


class WordTiming(r.Command):
    scene_index: StrictInt = Field(ge=0,le=99)
    reference_text: str | None = Field(default=None,min_length=1,max_length=900)


class DubScene(r.Command):
    scene_index: StrictInt = Field(ge=0,le=99)
    target_locale: str = Field(min_length=5,max_length=5)
    reviewed_text: str = Field(min_length=1,max_length=900)
    voice_rights_confirmed: StrictBool
    wav_base64: str = Field(min_length=4,max_length=4*((5760064+2)//3))


class DubMix(BaseModel):
    model_config = ConfigDict(extra='forbid')
    voice_db: StrictInt = Field(default=0,ge=-18,le=12)
    music_db: StrictInt = Field(default=-18,ge=-36,le=0)
    duck_db: StrictInt = Field(default=-12,ge=-24,le=0)
    normalize: StrictBool = False
    music_base64: str | None = Field(default=None,min_length=4,max_length=4*((28865536+2)//3))
    music_rights_confirmed: StrictBool = False
    music_attribution: str | None = Field(default=None,min_length=5,max_length=500)


class Graphic(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scene_id: str = Field(min_length=1,max_length=100)
    start_ms: StrictInt = Field(ge=0,le=300000)
    end_ms: StrictInt = Field(ge=1,le=300000)
    text: str = Field(min_length=1,max_length=120)
    style: str = Field(min_length=1,max_length=20)


class Graphics(r.Command):
    draft_receipt_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    overlays: list[Graphic] = Field(min_length=1,max_length=8)
    graphics_confirmed: StrictBool


class QualityControl(r.Command):
    draft_receipt_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


class EditorialReview(QualityControl):
    media_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    qc_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    full_watch: StrictBool
    all_audio_reviewed: StrictBool
    captions_reviewed: StrictBool
    graphics_reviewed: StrictBool
    acknowledged_warnings: list[str] = Field(max_length=100)


class DubProject(r.Command):
    include_quality_control: StrictBool = False
    overlays: list[Graphic] = Field(default_factory=list,max_length=8)
    graphics_confirmed: StrictBool = False
    mix: DubMix | None = None
    embed_bilingual_subtitles: StrictBool = False
    target_locale: str = Field(min_length=5,max_length=5)
    scene_archives: list[str] = Field(min_length=1,max_length=100)
    voice_rights_confirmed: StrictBool
    listening_confirmed: StrictBool
    draft_receipt_sha256: str | None = Field(default=None,pattern=r'^[0-9a-f]{64}$')


def current(c,pid,pin):
    row,doc=n.saved(c,pid,n.source(c,pid))
    if not row or row['receipt_sha256']!=pin:r.fail('Narration version changed; reload',404)
    return row,doc


def register(app):
    root='/api/recovery/projects/{project_id}/timeline'
    @app.get(root)
    def inspect(project_id:str,response:Response):
        response.headers['Cache-Control']='no-store'
        with db.read() as c:
            c.execute('BEGIN');view,row,doc,_,_=visuals.state(c,project_id)
            try:bounds=timeline.scene_bounds(doc);cues=timeline.read_srt(doc,row['captions'])
            except (ValueError,KeyError,TypeError):r.fail('Unsupported or damaged caption timeline')
            return {'receipt_sha256':row['receipt_sha256'],'duration_ms':doc['duration_ms'],'sample_rate':doc['voice']['sample_rate'],'locale':doc['voice']['locale'],'scenes':bounds,'cues':cues,'missing_scene_ids':view['missing_scene_ids'],'draft_receipt_sha256':view['draft_receipt_sha256'],'publication_authorized':False}

    @app.get(root+'/delivery/{narration_pin}/{draft_pin}')
    def delivery(project_id:str,narration_pin:str,draft_pin:str):
        from . import recovery_caption_delivery as package
        with db.read() as c:
            c.execute('BEGIN');view,row,doc,_,draft=visuals.state(c,project_id)
            try:raw=package.delivery(project_id,view,row,doc,draft,narration_pin,draft_pin)
            except (ValueError,KeyError,TypeError):r.fail('Current draft or caption delivery integrity changed; reload timeline')
        return Response(raw,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="private-caption-delivery.zip"'})

    @app.get(root+'/embedded/{narration_pin}/{draft_pin}/{language}')
    def embedded(project_id:str,narration_pin:str,draft_pin:str,language:str):
        from . import recovery_subtitle_mux as mux
        if language not in mux.LANG:r.fail('Select Hindi or English subtitle language')
        with worker_lock():
            with db.read() as c:
                c.execute('BEGIN');view,row,doc,_,draft=visuals.state(c,project_id)
            try:
                raw=mux.package(project_id,view,row,doc,draft,narration_pin,draft_pin,language,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
            except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError):
                r.fail('Embedded subtitle export failed verification; use sidecar delivery or reload')
            with db.read() as c:
                c.execute('BEGIN');fresh,active,_,_,_=visuals.state(c,project_id)
                if active['receipt_sha256']!=narration_pin or fresh['draft_receipt_sha256']!=draft_pin:
                    r.fail('Current media changed during export; reload timeline')
        return Response(raw,media_type='video/mp4',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="private-captioned-draft.mp4"','X-Narration-Receipt-SHA256':narration_pin,'X-Draft-Receipt-SHA256':draft_pin,'X-Content-SHA256':timeline.sha(raw)})

    @app.post(root+'/quality-control')
    def quality_control(project_id:str,body:QualityControl,response:Response):
        from . import recovery_media_qc as qc, recovery_caption_delivery as package
        response.headers['Cache-Control']='no-store'
        if not body.owner_confirmed or not body.reviewer.strip() or len(body.note.strip())<5:
            r.fail('Explicit owner review required for media analysis')
        with worker_lock():
            try:
                with db.read() as c:
                    c.execute('BEGIN');view,row,doc,_,draft=visuals.state(c,project_id)
                    package.delivery(project_id,view,row,doc,draft,body.expected_snapshot_sha256,body.draft_receipt_sha256)
                report=qc.analyze(draft['mp4'],doc,row['captions'],None,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                with db.read() as c:
                    c.execute('BEGIN');fresh,active,_,_,_=visuals.state(c,project_id)
                    if active['receipt_sha256']!=body.expected_snapshot_sha256 or fresh['draft_receipt_sha256']!=body.draft_receipt_sha256:
                        r.fail('Current media changed; reload timeline')
                from . import recovery_editorial as editorial
                return {**report,'qc_sha256':editorial.digest(package.canonical(report)),'project_id':project_id,'narration_receipt_sha256':body.expected_snapshot_sha256,'draft_receipt_sha256':body.draft_receipt_sha256,'reviewer':body.reviewer,'note':body.note}
            except (ValueError,KeyError,TypeError,AttributeError,OSError,OverflowError,subprocess.SubprocessError):
                r.fail('Media quality analysis failed; check current media and local tools')

    @app.post(root+'/editorial-review')
    def editorial_review(project_id:str,body:EditorialReview,response:Response):
        from . import recovery_editorial as editorial, recovery_media_qc as qc, recovery_caption_delivery as package
        response.headers['Cache-Control']='no-store'
        if not body.owner_confirmed:
            r.fail('Explicit owner review required')
        with worker_lock():
            try:
                with db.read() as c:
                    c.execute('BEGIN');view,row,doc,_,draft=visuals.state(c,project_id)
                    package.delivery(project_id,view,row,doc,draft,body.expected_snapshot_sha256,body.draft_receipt_sha256)
                report=qc.analyze(draft['mp4'],doc,row['captions'],None,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                receipt=editorial.review(draft['mp4'],package.canonical(report),body.model_dump())
                with db.read() as c:
                    c.execute('BEGIN');fresh,active,_,_,_=visuals.state(c,project_id)
                    if active['receipt_sha256']!=body.expected_snapshot_sha256 or fresh['draft_receipt_sha256']!=body.draft_receipt_sha256:
                        r.fail('Current media changed; reload timeline')
                return {**receipt,'project_id':project_id,'narration_receipt_sha256':body.expected_snapshot_sha256,'draft_receipt_sha256':body.draft_receipt_sha256}
            except (ValueError,KeyError,TypeError,AttributeError,OSError,OverflowError,subprocess.SubprocessError):
                r.fail('Editorial review failed; refresh QC and confirm every review item')

    @app.post(root+'/graphics')
    def graphics(project_id:str,body:Graphics):
        from . import recovery_graphics as graphics_engine, recovery_caption_delivery as package
        if not body.owner_confirmed or not body.graphics_confirmed or not body.reviewer.strip() or len(body.note.strip())<5:
            r.fail('Explicit owner and graphics review required')
        with worker_lock():
            try:
                with db.read() as c:
                    c.execute('BEGIN');view,row,doc,_,draft=visuals.state(c,project_id)
                    package.delivery(project_id,view,row,doc,draft,body.expected_snapshot_sha256,body.draft_receipt_sha256)
                raw,report=graphics_engine.render(draft['mp4'],doc,[item.model_dump() for item in body.overlays],graphics_engine.configured_font(),visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                with db.read() as c:
                    c.execute('BEGIN');fresh,active,_,_,_=visuals.state(c,project_id)
                    if active['receipt_sha256']!=body.expected_snapshot_sha256 or fresh['draft_receipt_sha256']!=body.draft_receipt_sha256:
                        r.fail('Current media changed; reload timeline')
                files={'graphics.mp4':raw,'captions.srt':row['captions'],'captions.vtt':timeline.encode(doc,timeline.read_srt(doc,row['captions']),vtt=True)}
                report.update(project_id=project_id,narration_receipt_sha256=body.expected_snapshot_sha256,draft_receipt_sha256=body.draft_receipt_sha256,reviewer=body.reviewer,note=body.note,files_sha256={name:timeline.sha(value) for name,value in files.items()})
                archive=package.zip_bytes({**files,'graphics.json':package.canonical(report)})
            except (ValueError,KeyError,TypeError,AttributeError,OSError,ImportError,OverflowError,subprocess.SubprocessError):
                r.fail('Graphic export failed; verify local font configuration, text fit and current draft')
        return Response(archive,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="private-graphics.zip"'})

    @app.post(root+'/word-timing')
    def word_timing(project_id:str,body:WordTiming,response:Response):
        from . import recovery_word_timing as words, recovery_speech_review as review
        from .recovery_scene_audio import scene_clip
        import wave
        response.headers['Cache-Control']='no-store'
        if not body.owner_confirmed or not body.reviewer.strip() or len(body.note.strip())<5:
            r.fail('Explicit owner review required for speech analysis')
        with worker_lock():
            with db.read() as c:
                c.execute('BEGIN');row,doc=current(c,project_id,body.expected_snapshot_sha256)
                try:
                    bounds=timeline.scene_bounds(doc)
                    if body.scene_index>=len(bounds):raise ValueError('Unknown scene')
                    scene=bounds[body.scene_index]
                    clip=scene_clip(row['wav'],doc,body.scene_index)
                    locale=doc['voice']['locale']
                except (ValueError,KeyError,TypeError):r.fail('Scene audio or timing unavailable')
            try:
                if body.reference_text is not None:review.reference_tokens(body.reference_text)
                result=words.infer(clip,scene,locale)
                if body.reference_text is not None:
                    result['reference_review']=review.compare(body.reference_text,result['words'],scene)
            except (ValueError,KeyError,TypeError,AttributeError,OSError,OverflowError,EOFError,wave.Error,subprocess.SubprocessError):
                r.fail('Local word timing unavailable or invalid; check administrator model configuration')
            with db.read() as c:
                c.execute('BEGIN');current(c,project_id,body.expected_snapshot_sha256)
            return {**result,'scene_id':scene['scene_id'],'narration_receipt_sha256':body.expected_snapshot_sha256,'scene_wav_sha256':timeline.sha(clip)}

    @app.post(root+'/dub-scene')
    def dub_scene(project_id:str,body:DubScene):
        from . import recovery_speech_review as review
        from .recovery_scene_audio import scene_clip
        if not body.owner_confirmed or not body.voice_rights_confirmed:
            r.fail('Explicit owner and dubbed voice rights confirmation required')
        with worker_lock():
            with db.read() as c:
                c.execute('BEGIN');row,doc=current(c,project_id,body.expected_snapshot_sha256)
                try:
                    timeline.scene_bounds(doc)
                    scene_clip(row['wav'],doc,body.scene_index)
                    media=base64.b64decode(body.wav_base64,validate=True)
                    raw=review.dub_candidate(media,doc,body.expected_snapshot_sha256,body.scene_index,body.target_locale,body.reviewed_text,body.reviewer,body.note)
                except (ValueError,KeyError,TypeError,OverflowError,binascii.Error):
                    r.fail('Dub scene rejected; verify PCM format, language, duration and reviewed text')
            with db.read() as c:
                c.execute('BEGIN');current(c,project_id,body.expected_snapshot_sha256)
        return Response(raw,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="private-dub-scene.zip"'})

    @app.post(root+'/dub-project')
    def dub_project(project_id:str,body:DubProject):
        from . import recovery_dub_delivery as dub, recovery_caption_delivery as delivery
        from .recovery_scene_audio import scene_clip
        if not body.owner_confirmed or not body.voice_rights_confirmed or not body.listening_confirmed:
            r.fail('Fresh owner, voice rights and complete listening review required')
        if body.mix and body.mix.music_base64 is not None and (not body.mix.music_rights_confirmed or not body.mix.music_attribution or len(body.mix.music_attribution.strip())<5):
            r.fail('Confirm music rights and attribution for the exact supplied recording')
        if body.overlays and (not body.graphics_confirmed or not body.draft_receipt_sha256):
            r.fail('Combined graphics require a current draft and fresh graphics review')
        if body.graphics_confirmed and not body.overlays:
            r.fail('Select graphics before confirming')
        if body.include_quality_control and not body.draft_receipt_sha256:
            r.fail('Video quality control requires a current draft')
        if body.embed_bilingual_subtitles and not body.draft_receipt_sha256:
            r.fail('Bilingual embedded subtitles require a current draft')
        if sum(map(len,body.scene_archives))>4*((dub.MAX_BATCH+2)//3)+400 or any(len(x)>4*((dub.MAX_ARCHIVE+2)//3) for x in body.scene_archives):
            r.fail('Dub archive size limit')
        with worker_lock():
            try:
                with db.read() as c:
                    c.execute('BEGIN');row,doc=current(c,project_id,body.expected_snapshot_sha256)
                    for i in range(len(doc['scene_timing'])):scene_clip(row['wav'],doc,i)
                    archives=[base64.b64decode(x,validate=True) for x in body.scene_archives]
                    files,manifest=dub.assemble(archives,doc,body.expected_snapshot_sha256,body.target_locale,body.reviewer,body.note,True)
                    if body.draft_receipt_sha256:
                        view,narration,_,_,draft=visuals.state(c,project_id)
                        delivery.delivery(project_id,view,narration,doc,draft,body.expected_snapshot_sha256,body.draft_receipt_sha256)
                        mp4=draft['mp4']
                alternate=files['dub.wav']
                if body.mix:
                    from . import recovery_dub_mixer as mixer
                    settings=body.mix
                    bed=base64.b64decode(settings.music_base64,validate=True) if settings.music_base64 is not None else None
                    alternate,report=mixer.mix(alternate,bed,doc,settings.voice_db,settings.music_db,settings.duck_db,settings.normalize)
                    files['mixed-dub.wav']=alternate
                    if bed is not None:
                        report.update(music_attribution=settings.music_attribution,music_rights_attested=True)
                    manifest['mix']=report
                if body.draft_receipt_sha256:
                    if body.overlays:
                        from . import recovery_unified_delivery as unified, recovery_graphics as graphics_engine
                        name,rendered,report=unified.compose(mp4,alternate,row['captions'],files['dub.srt'],doc,body.target_locale,[item.model_dump() for item in body.overlays],graphics_engine.configured_font(),body.graphics_confirmed,body.embed_bilingual_subtitles,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                        files[name]=rendered
                        manifest['unified']=report
                    else:
                        files['dual-audio.mp4']=dub.mux(mp4,alternate,doc,body.target_locale,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                        if body.embed_bilingual_subtitles:
                            from . import recovery_multilingual_mux as multi
                            files['multilingual.mp4']=multi.mux(files.pop('dual-audio.mp4'),row['captions'],files['dub.srt'],doc,body.target_locale,visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                    manifest['draft_receipt_sha256']=body.draft_receipt_sha256
                    if body.embed_bilingual_subtitles or body.overlays:
                        files['original.srt']=row['captions']
                        files['original.vtt']=timeline.encode(doc,timeline.read_srt(doc,row['captions']),vtt=True)
                    if body.embed_bilingual_subtitles:
                        manifest['embedded_tracks']={'audio':[doc['voice']['locale'],body.target_locale],'subtitles':[doc['voice']['locale'],body.target_locale],'default_audio':'original','default_subtitles':'original'}
                    if body.include_quality_control:
                        from . import recovery_media_qc as qc
                        video_files=[name for name in files if name.endswith('.mp4')]
                        if len(video_files)!=1:raise ValueError('Expected one final video')
                        name=video_files[0]
                        quality=qc.analyze(files[name],doc,row['captions'],files['dub.srt'],visuals.executable('ffmpeg'),visuals.executable('ffprobe'))
                        quality.update(project_id=project_id,narration_receipt_sha256=body.expected_snapshot_sha256,draft_receipt_sha256=body.draft_receipt_sha256,media_file=name,reviewer=body.reviewer,note=body.note)
                        files['quality-control.json']=delivery.canonical(quality)
                        manifest['quality_control']={'file':'quality-control.json','media_sha256':quality['media_sha256'],'status':quality['status'],'warning_count':len(quality['warnings']),'publication_authorized':False}

                with db.read() as c:
                    c.execute('BEGIN');current(c,project_id,body.expected_snapshot_sha256)
                    if body.draft_receipt_sha256 and visuals.state(c,project_id)[0]['draft_receipt_sha256']!=body.draft_receipt_sha256:
                        r.fail('Current draft changed; reload')
                raw=dub.package(files,manifest)
            except (ValueError,KeyError,TypeError,AttributeError,OverflowError,OSError,ImportError,binascii.Error,subprocess.SubprocessError):
                r.fail('Dub assembly or media verification failed; inspect scene ZIPs, graphics/font configuration and current media')
        return Response(raw,media_type='application/zip',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Disposition':'attachment; filename="private-dub-project.zip"'})

    @app.post(root+'/captions')
    def edit(project_id:str,body:Edit,response:Response):
        response.headers['Cache-Control']='no-store'
        if not body.owner_confirmed or not body.captions_confirmed:r.fail('Explicit owner caption review required')
        with worker_lock(),db.transaction() as c:
            require_schema(c);_,old,doc,assets,draft=visuals.state(c,project_id)
            if old['receipt_sha256']!=body.expected_snapshot_sha256:r.fail('Narration version changed; reload')
            try:
                new,srt=timeline.revision(doc,old['receipt_sha256'],old['captions'],[cue.model_dump() for cue in body.cues],body.reviewer,body.note,body.captions_confirmed)
                return versions.switch(c,project_id,old,assets,draft,new,old['wav'],srt,local_jobs.now())
            except (ValueError,KeyError,TypeError) as exc:r.fail(str(exc) if isinstance(exc,ValueError) else 'Invalid caption revision')

    @app.get(root+'/{pin}/captions.vtt')
    def vtt(project_id:str,pin:str):
        with db.read() as c:
            c.execute('BEGIN');row,doc=current(c,project_id,pin)
            try:raw=timeline.encode(doc,timeline.read_srt(doc,row['captions']),vtt=True)
            except (ValueError,KeyError,TypeError):r.fail('Invalid saved captions')
        return Response(raw,media_type='text/vtt',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})

    @app.get(root+'/{pin}/narration.wav')
    def audio(project_id:str,pin:str,request:Request):
        with db.read() as c:
            c.execute('BEGIN');row,_=current(c,project_id,pin);media=row['wav']
        headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Accept-Ranges':'bytes'}
        size=len(media)
        try:bounds=batch.byte_range(request.headers.get('range'),size)
        except ValueError:return Response(status_code=416,headers={**headers,'Content-Range':f'bytes */{size}'})
        if bounds is None:return Response(media,media_type='audio/wav',headers=headers)
        start,end=bounds
        return Response(media[start:end+1],status_code=206,media_type='audio/wav',headers={**headers,'Content-Range':f'bytes {start}-{end}/{size}'})
