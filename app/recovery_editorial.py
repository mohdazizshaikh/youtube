"""Private editorial receipt; never grants publication authority."""
import hashlib
import json


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def review(media, qc_bytes, decision):
    if not 8 <= len(media) <= 74*1024*1024 or media[4:8] != b'ftyp':
        raise ValueError('Invalid media')
    if not 1 <= len(qc_bytes) <= 1024*1024:
        raise ValueError('Invalid QC size')
    qc = json.loads(qc_bytes)
    if qc['schema'] != 'VIRALOS_PRIVATE_MEDIA_QC_V1' or qc['media_sha256'] != digest(media) or qc['publication_authorized'] is not False:
        raise ValueError('QC does not match media')
    warnings = qc['warnings']
    if not isinstance(warnings, list) or any(not isinstance(w, str) for w in warnings):
        raise ValueError('Invalid warnings')
    if decision['media_sha256'] != digest(media) or decision['qc_sha256'] != digest(qc_bytes):
        raise ValueError('Stale review')
    for key in ('full_watch', 'all_audio_reviewed', 'captions_reviewed', 'graphics_reviewed'):
        if decision[key] is not True:
            raise ValueError('Incomplete review: '+key)
    if sorted(decision['acknowledged_warnings']) != sorted(warnings):
        raise ValueError('Acknowledge every QC warning')
    for key in ('reviewer', 'note'):
        if not isinstance(decision[key], str) or not 5 <= len(decision[key].strip()) <= 1000:
            raise ValueError('Review metadata required')
    return {'schema':'VIRALOS_PRIVATE_EDITORIAL_V1', 'media_sha256':digest(media), 'qc_sha256':digest(qc_bytes), 'reviewer':decision['reviewer'], 'note':decision['note'], 'acknowledged_warnings':warnings, 'status':'OWNER_REVIEW_ATTESTED', 'publication_authorized':False}
