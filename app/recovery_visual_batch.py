"""R024 exact reviewed batch recovery and bounded inline draft playback."""
import hashlib
import json
import re

PROFILES = ('PREVIEW', 'FULL_HD', 'FULL_HD_CINEMATIC', 'FULL_HD_MOTION')
MAX_BATCH_BYTES = 32 * 1024 * 1024


def prepare(pid, view, items, expected, reviewer, note, owner_confirmed, profile, load_asset):
    if owner_confirmed is not True or not reviewer.strip() or len(note.strip()) < 5:
        raise ValueError('Fresh owner review required')
    if view['project_id'] != pid or view['snapshot_sha256'] != expected or view['draft'] is not None:
        raise ValueError('Visual state changed; reload')
    if not 1 <= len(items) <= 8:
        raise ValueError('Select 1–8 archived visuals')
    ids = [item['scene_id'] for item in items]
    missing = set(view['missing_scene_ids'])
    if len(set(ids)) != len(ids) or not set(ids) <= missing:
        raise ValueError('Select unique missing scenes only')
    if profile is not None and (profile not in PROFILES or set(ids) != missing):
        raise ValueError('Render approval requires all remaining scenes and a valid profile')
    prepared, total = [], 0
    for item in items:
        if item['rights_confirmed'] is not True or item['rights_basis'] not in ('OWNER_ORIGINAL','OWNER_LICENSED') or len(item['attribution'].strip()) < 5:
            raise ValueError('Confirm rights and attribution for every visual')
        doc,pin,media = load_asset(pid,item['narration_sha256'],item['scene_id'])
        if pin != item['asset_receipt_sha256']:
            raise ValueError('Archived visual changed')
        total += len(media)
        if total > MAX_BATCH_BYTES:
            raise ValueError('Batch exceeds 32 MiB; select fewer visuals')
        prepared.append((item,doc,media))
    return prepared


def apply(c,pid,view,active,items,expected,reviewer,note,owner_confirmed,profile,load_asset,refresh,enqueue):
    """Caller owns write transaction and rollback; refresh/queue use that same connection."""
    if not c.in_transaction:
        raise ValueError('Write transaction required')
    if c.execute("SELECT 1 FROM recovery_production_jobs WHERE project_id=? AND status IN ('QUEUED','RUNNING')",(pid,)).fetchone() or c.execute("SELECT 1 FROM recovery_pipeline_steps WHERE project_id=? AND status='PENDING'",(pid,)).fetchone():
        raise ValueError('Cancel or reconcile pending production before batch recovery')
    prepared = prepare(pid,view,items,expected,reviewer,note,owner_confirmed,profile,load_asset)
    for item,doc,media in prepared:
        receipt = dict(project_id=pid,scene_id=item['scene_id'],kind=doc['kind'],media_sha256=hashlib.sha256(media).hexdigest(),narration_sha256=active,attribution=item['attribution'],rights_basis=item['rights_basis'],owner_rights_attested=True,reviewer=reviewer,note=note,publication_authorized=False,archive_provenance={'narration_sha256':item['narration_sha256'],'asset_receipt_sha256':item['asset_receipt_sha256']})
        raw=json.dumps(receipt,ensure_ascii=False,sort_keys=True,separators=(',',':'))
        c.execute('INSERT INTO recovery_visual_assets VALUES(?,?,?,?,?)',(pid,item['scene_id'],raw,hashlib.sha256(raw.encode('utf8')).hexdigest(),media))
    fresh=refresh()
    if set(fresh['missing_scene_ids']) != set(view['missing_scene_ids']) - {x['scene_id'] for x in items}:
        raise ValueError('Unexpected visual state after recovery')
    job=enqueue(fresh,profile) if profile is not None else None
    return {'reassigned_count':len(prepared),'visual':fresh,'render_job':job,'publication_authorized':False}


def byte_range(header, size):
    """Inclusive single-range bounds; None means full response, ValueError means 416."""
    if header is None:
        return None
    if not isinstance(header,str) or len(header)>80 or size<=0:
        raise ValueError('Invalid range')
    match=re.fullmatch(r'bytes=(\d*)-(\d*)',header,flags=re.ASCII)
    if not match or not any(match.groups()):
        raise ValueError('Invalid range')
    a,b=match.groups()
    if not a:
        count=int(b)
        if count<=0:raise ValueError('Invalid suffix')
        return max(0,size-count),size-1
    start=int(a);end=min(int(b),size-1) if b else size-1
    if start>=size or start>end:
        raise ValueError('Unsatisfiable range')
    return start,end
