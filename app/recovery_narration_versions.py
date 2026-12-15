"""R021 transaction primitives for server-generated, pinned narration corrections.
Call only inside a write transaction after current source/visual validation.
"""
import io
import json
import zipfile
from .recovery_narration_correction import canonical, digest, validate_spoken
from .recovery_scene_audio import scene_clip

LIMIT = 32 * 1024 * 1024


def unpack(raw, pid, source_pin):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= LIMIT:
        raise ValueError('Invalid correction archive size')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            entries = z.infolist()
            limits = {'narration.wav': LIMIT, 'captions.srt': 100000, 'correction.json': 262144}
            if len(entries) != 3 or {x.filename for x in entries} != set(limits):
                raise ValueError('Invalid correction archive members')
            if any(x.compress_type != zipfile.ZIP_STORED or not 1 <= x.file_size <= limits[x.filename] for x in entries):
                raise ValueError('Invalid correction member size or encoding')
            wav, captions, receipt = (z.read(k) for k in limits)
        doc = json.loads(receipt)
        if (doc['schema'] != 'VIRALOS_PRIVATE_NARRATION_CORRECTION_V1' or doc['project_id'] != pid or
                doc['source_receipt_sha256'] != source_pin or doc['publication_authorized'] is not False or
                doc['active_narration_changed'] is not False or doc['owner_voice_rights_attested'] is not True or
                doc['files_sha256'] != {'narration.wav': digest(wav), 'captions.srt': digest(captions)}):
            raise ValueError('Correction receipt mismatch')
        validate_spoken(doc['corrected_spoken_text'])
        timing = doc['scene_timing']
        if not 1 <= len(timing) <= 100 or type(doc['scene_index']) is not int or not 0 <= doc['scene_index'] < len(timing):
            raise ValueError('Invalid scene selection')
        for i in range(len(timing)):
            scene_clip(wav, {**doc, 'wav_sha256': digest(wav)}, i)
        return doc, wav, captions
    except (KeyError, TypeError, zipfile.BadZipFile, UnicodeError, RuntimeError, IndexError) as exc:
        raise ValueError('Invalid correction archive') from exc


def stage(c, pid, source_pin, raw, now):
    unpack(raw, pid, source_pin)
    pin = digest(raw)
    old = c.execute('SELECT archive,source_receipt_sha256 FROM recovery_narration_candidates WHERE project_id=? AND candidate_sha256=?', (pid,pin)).fetchone()
    if old:
        if tuple(old) != (raw,source_pin): raise ValueError('Candidate identity conflict')
        return pin
    if c.execute('SELECT count(*) FROM recovery_narration_candidates WHERE project_id=?',(pid,)).fetchone()[0] >= 6:
        raise ValueError('Correction candidate capacity reached')
    c.execute('INSERT INTO recovery_narration_candidates VALUES(?,?,?,?,?)',(pid,pin,source_pin,raw,now))
    return pin


def adopt(c, pid, old, old_doc, assets, draft, pin, reviewer, note, now, *, captions_confirmed=False):
    """Archive old media and switch active narration atomically; caller owns rollback."""
    if not c.in_transaction: raise ValueError('Write transaction required')
    if c.execute("SELECT 1 FROM recovery_production_jobs WHERE project_id=? AND status='RUNNING'",(pid,)).fetchone():
        raise ValueError('Reconcile running jobs before adoption')
    prior = old['receipt_sha256']
    row = c.execute('SELECT source_receipt_sha256,archive FROM recovery_narration_candidates WHERE project_id=? AND candidate_sha256=?',(pid,pin)).fetchone()
    if not row or row[0] != prior or digest(row[1]) != pin: raise ValueError('Candidate stale or unavailable')
    doc,wav,captions = unpack(row[1],pid,prior)
    if doc['scene_snapshot_sha256'] != old_doc['scene_snapshot_sha256'] or doc['source_wav_sha256'] != old_doc['wav_sha256'] or doc['voice'] != old_doc['voice']:
        raise ValueError('Candidate source changed')
    before, after = old_doc['scene_timing'], doc['scene_timing']
    if len(before) != len(after): raise ValueError('Scene count changed')
    for i,(a,b) in enumerate(zip(before,after)):
        if a['scene_id'] != b['scene_id'] or a['text_sha256'] != b['text_sha256'] or (i != doc['scene_index'] and a['pcm_sha256'] != b['pcm_sha256']):
            raise ValueError('Unaffected scene changed')
    new = {k:doc[k] for k in ('project_id','scene_snapshot_sha256','voice','scene_timing','sample_count','duration_ms','timing','owner_voice_rights_attested')}
    new.update(wav_sha256=digest(wav),captions_sha256=digest(captions),reviewer=reviewer,note=note,owner_listening_review_required=False,owner_listening_attested=True,publication_authorized=False,supersedes_receipt_sha256=prior,correction_candidate_sha256=pin)
    from . import recovery_caption_delivery as caption_delivery
    new.update(caption_delivery.check_adoption(old_doc,old['captions'],doc,captions,captions_confirmed))
    return switch(c,pid,old,assets,draft,new,wav,captions,now)


def switch(c,pid,old,assets,draft,new,wav,captions,now):
    """Shared archive-and-switch transaction; all input bindings validated by caller."""
    if not c.in_transaction: raise ValueError('Write transaction required')
    if c.execute("SELECT 1 FROM recovery_production_jobs WHERE project_id=? AND status='RUNNING'",(pid,)).fetchone():
        raise ValueError('Reconcile running jobs before narration change')
    prior = old['receipt_sha256']
    if c.execute('SELECT count(*) FROM recovery_narration_versions WHERE project_id=?',(pid,)).fetchone()[0]>=6:
        raise ValueError('Narration history capacity reached')
    if draft and c.execute('SELECT count(*) FROM recovery_render_versions WHERE project_id=?',(pid,)).fetchone()[0]>=6:
        raise ValueError('Render history capacity reached')
    if c.execute('SELECT receipt_sha256 FROM recovery_fresh_narration WHERE project_id=?',(pid,)).fetchone()[0]!=prior:
        raise ValueError('Active narration changed')
    c.execute('INSERT INTO recovery_narration_versions VALUES(?,?,?,?,?,?)',(pid,prior,old['receipt_json'],old['wav'],old['captions'],old['created_at']))
    for asset,_ in assets:
        c.execute('INSERT INTO recovery_narration_invalidated_assets VALUES(?,?,?,?,?,?)',(pid,prior,asset['scene_id'],asset['receipt_json'],asset['receipt_sha256'],asset['media']))
    if draft:
        c.execute('INSERT INTO recovery_render_versions VALUES(?,?,?,?,?)',(pid,draft['receipt_sha256'],draft['receipt_json'],draft['mp4'],draft['created_at']))
    c.execute('DELETE FROM recovery_visual_drafts WHERE project_id=?',(pid,))
    c.execute('DELETE FROM recovery_visual_assets WHERE project_id=?',(pid,))
    queued = c.execute("SELECT job_id FROM recovery_production_jobs WHERE project_id=? AND status='QUEUED'",(pid,)).fetchall()
    for (jid,) in queued:
        c.execute("UPDATE recovery_production_jobs SET status='CANCELLED',error=NULL,result_sha256=NULL,updated_at=? WHERE job_id=?",(now,jid))
        c.execute('INSERT INTO recovery_production_events(job_id,status,detail,created_at) VALUES(?,?,?,?)',(jid,'CANCELLED','Narration changed; new approval required',now))
    pending = c.execute("UPDATE recovery_pipeline_steps SET status='CANCELLED' WHERE project_id=? AND status='PENDING'",(pid,)).rowcount
    raw = canonical(new).decode('utf8'); new_pin=digest(raw.encode('utf8'))
    c.execute('UPDATE recovery_fresh_narration SET receipt_json=?,receipt_sha256=?,wav=?,captions=?,created_at=? WHERE project_id=?',(raw,new_pin,wav,captions,now,pid))
    return {'receipt_sha256':new_pin,'supersedes_receipt_sha256':prior,'invalidated_visuals':len(assets),'archived_render':bool(draft),'cancelled_jobs':len(queued),'cancelled_checkpoints':pending,'publication_authorized':False}
