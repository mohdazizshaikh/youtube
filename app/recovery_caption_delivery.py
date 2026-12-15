"""R026: preserve reviewed captions across correction and package pinned delivery."""
import io
import json
import zipfile
from . import recovery_caption_timeline as t

POLICY = 'SCENE_RELATIVE_RETIMING_NOT_WORD_ALIGNED'


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf8')


def retime(old, old_srt, new):
    """Keep caption text; map cue edges proportionally to new measured scene bounds."""
    previous = t.read_srt(old, old_srt)
    before, after = t.scene_bounds(old), t.scene_bounds(new)
    if [x['scene_id'] for x in before] != [x['scene_id'] for x in after]:
        raise ValueError('Caption scene identity changed')
    cues = []
    old_bounds = {x['scene_id']: x for x in before}
    new_bounds = {x['scene_id']: x for x in after}
    prior_end = 0
    for cue in previous:
        a, b = old_bounds[cue['scene_id']], new_bounds[cue['scene_id']]
        old_len = a['end_ms'] - a['start_ms']
        new_len = b['end_ms'] - b['start_ms']
        start = b['start_ms'] + (cue['start_ms'] - a['start_ms']) * new_len // old_len
        end = b['start_ms'] + ((cue['end_ms'] - a['start_ms']) * new_len + old_len - 1) // old_len
        # Resolve rounding overlap without dropping text; reject collapsed cues.
        start = max(start, prior_end)
        if start >= end:
            raise ValueError('Corrected scene too short for existing caption cues')
        cues.append({**cue, 'start_ms': start, 'end_ms': end})
        prior_end = end
    return t.encode(new, cues)


def zip_bytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in files.items():
            z.writestr(name, raw)
    return out.getvalue()


def preserve(archive, old, old_srt, source_pin):
    """Wrap a freshly generated internal R020 candidate, before export/staging."""
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if sorted(z.namelist()) != ['captions.srt', 'correction.json', 'narration.wav']:
            raise ValueError('Unexpected correction members')
        doc = json.loads(z.read('correction.json'))
        wav, prior_srt = z.read('narration.wav'), z.read('captions.srt')
    if doc['source_receipt_sha256'] != source_pin or doc['files_sha256'] != {'narration.wav': t.sha(wav), 'captions.srt': t.sha(prior_srt)}:
        raise ValueError('Correction binding changed')
    srt = retime(old, old_srt, doc)
    doc.update(source_captions_sha256=t.sha(old_srt), caption_timing=POLICY, caption_review_required=True)
    doc['files_sha256']['captions.srt'] = t.sha(srt)
    return zip_bytes({'narration.wav': wav, 'captions.srt': srt, 'correction.json': canonical(doc)})


def check_adoption(old, old_srt, candidate, captions, confirmed=False):
    """Reject stale legacy candidates on editorial-caption bases; verify new retiming."""
    if 'source_captions_sha256' not in candidate:
        if old.get('caption_revision') or old.get('caption_timing'):
            raise ValueError('Regenerate candidate to preserve current captions')
        return {}
    if confirmed is not True:
        raise ValueError('Explicit retimed caption review required')
    if (candidate['source_captions_sha256'] != t.sha(old_srt) or candidate.get('caption_timing') != POLICY or
            candidate.get('caption_review_required') is not True or captions != retime(old, old_srt, candidate)):
        raise ValueError('Correction caption retiming changed')
    return {'caption_timing': POLICY, 'caption_revision': True, 'source_captions_sha256': t.sha(old_srt)}


def delivery(pid, view, narration, doc, draft, narration_pin, draft_pin):
    """Package exact current draft and sidecars; caller validates current visual state."""
    if (not draft or view['project_id'] != pid or view['missing_scene_ids'] or
            narration['receipt_sha256'] != narration_pin or draft['receipt_sha256'] != draft_pin or view['draft_receipt_sha256'] != draft_pin):
        raise ValueError('Delivery inputs changed; reload timeline')
    srt, mp4 = narration['captions'], draft['mp4']
    if not 1 <= len(mp4) <= 64 * 1024 * 1024:
        raise ValueError('Draft exceeds delivery limit')
    d = json.loads(draft['receipt_json'])
    if (t.sha(draft['receipt_json'].encode('utf8')) != draft_pin or d['project_id'] != pid or
            d['snapshot_sha256'] != view['snapshot_sha256'] or d['publication_authorized'] is not False or d['mp4_sha256'] != t.sha(mp4) or
            doc['project_id'] != pid or doc['publication_authorized'] is not False or t.sha(narration['receipt_json'].encode('utf8')) != narration_pin or json.loads(narration['receipt_json']) != doc):
        raise ValueError('Delivery receipt integrity changed')
    vtt = t.encode(doc, t.read_srt(doc, srt), vtt=True)
    files = {'draft.mp4': mp4, 'captions.srt': srt, 'captions.vtt': vtt}
    manifest = dict(schema='VIRALOS_PRIVATE_CAPTION_DELIVERY_V1', project_id=pid, narration_receipt_sha256=narration_pin, draft_receipt_sha256=draft_pin, files_sha256={k:t.sha(v) for k,v in files.items()}, caption_format='SIDECAR_NOT_EMBEDDED', publication_authorized=False)
    files['delivery.json'] = canonical(manifest)
    return zip_bytes(files)
