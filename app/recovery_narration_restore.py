"""R023 reviewed historical narration and archived visual recovery primitives."""
import json
from .recovery_narration_correction import digest, canonical
from .recovery_narration_versions import switch
from .recovery_scene_audio import scene_clip


def restore(c, pid, old, old_doc, assets, draft, target, reviewer, note, now):
    if not c.in_transaction:
        raise ValueError('Write transaction required')
    row = c.execute('SELECT receipt_json,wav,captions FROM recovery_narration_versions WHERE project_id=? AND receipt_sha256=?', (pid,target)).fetchone()
    if not row:
        raise ValueError('Historical narration unavailable')
    raw,wav,captions = row
    try:
        doc = json.loads(raw)
        if (digest(raw.encode('utf8')) != target or doc['project_id'] != pid or
                doc['publication_authorized'] is not False or doc['owner_voice_rights_attested'] is not True or
                doc['scene_snapshot_sha256'] != old_doc['scene_snapshot_sha256'] or
                doc['wav_sha256'] != digest(wav) or doc['captions_sha256'] != digest(captions)):
            raise ValueError('Historical narration binding changed')
        before,after = old_doc['scene_timing'],doc['scene_timing']
        if not 1 <= len(after) <= 100 or [(x['scene_id'],x['text_sha256']) for x in before] != [(x['scene_id'],x['text_sha256']) for x in after]:
            raise ValueError('Canonical scenes changed')
        for i in range(len(after)):
            scene_clip(wav,doc,i)
        if doc['wav_sha256'] == old_doc['wav_sha256'] and doc['captions_sha256'] == old_doc['captions_sha256']:
            raise ValueError('Selected media already active')
        new = {k:doc[k] for k in ('project_id','scene_snapshot_sha256','voice','scene_timing','sample_count','duration_ms','timing','wav_sha256','captions_sha256')}
    except (KeyError,TypeError,UnicodeError) as exc:
        raise ValueError('Invalid historical narration') from exc
    new.update(reviewer=reviewer,note=note,owner_voice_rights_attested=True,owner_listening_attested=True,owner_listening_review_required=False,publication_authorized=False,supersedes_receipt_sha256=old['receipt_sha256'],restored_from_receipt_sha256=target)
    for key in ('caption_revision','caption_timing','source_captions_sha256'):
        if key in doc:new[key]=doc[key]
    return switch(c,pid,old,assets,draft,new,wav,captions,now)


def archived_asset(c,pid,prior,scene):
    row = c.execute('SELECT receipt_json,receipt_sha256,media FROM recovery_narration_invalidated_assets WHERE project_id=? AND narration_sha256=? AND scene_id=?',(pid,prior,scene)).fetchone()
    if not row:
        raise ValueError('Archived visual unavailable')
    raw,pin,media = row
    try:
        doc = json.loads(raw)
        if (digest(raw.encode('utf8')) != pin or doc['project_id'] != pid or doc['scene_id'] != scene or
                doc['narration_sha256'] != prior or doc['media_sha256'] != digest(media) or
                doc['publication_authorized'] is not False or doc['owner_rights_attested'] is not True or
                doc['kind'] not in ('IMAGE','VIDEO') or not 1 <= len(media) <= 8388608):
            raise ValueError('Archived visual integrity changed')
    except (KeyError,TypeError,UnicodeError) as exc:
        raise ValueError('Invalid archived visual') from exc
    return doc,pin,media


def reassign(c,pid,view,active,prior,scene,pin,expected,reviewer,note,attribution,rights_basis,rights_confirmed):
    """Caller validates current visual state and decodes selected archive before write."""
    if not c.in_transaction or not rights_confirmed or not reviewer.strip() or len(note.strip())<5 or len(attribution.strip())<5 or rights_basis not in ('OWNER_ORIGINAL','OWNER_LICENSED'):
        raise ValueError('Fresh owner rights and review required')
    if view['snapshot_sha256'] != expected or view['project_id'] != pid or view['draft'] or scene not in view['missing_scene_ids']:
        raise ValueError('Visual assignment changed; inspect again')
    doc,actual,media = archived_asset(c,pid,prior,scene)
    if actual != pin:
        raise ValueError('Archived asset changed')
    new = dict(project_id=pid,scene_id=scene,kind=doc['kind'],media_sha256=digest(media),narration_sha256=active,attribution=attribution,rights_basis=rights_basis,owner_rights_attested=True,reviewer=reviewer,note=note,publication_authorized=False,archive_provenance={'narration_sha256':prior,'asset_receipt_sha256':actual})
    raw=canonical(new).decode('utf8')
    c.execute('INSERT INTO recovery_visual_assets VALUES(?,?,?,?,?)',(pid,scene,raw,digest(raw.encode('utf8')),media))
    return new
