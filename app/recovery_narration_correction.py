"""R020: build a private, non-destructive single-scene narration candidate."""
import hashlib
import io
import json
import unicodedata
import wave
import zipfile

from .recovery_scene_audio import scene_clip


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf8')


def validate_spoken(text):
    if not isinstance(text, str) or not 1 <= len(text) <= 900 or text != text.strip() or any(unicodedata.category(c).startswith('C') for c in text):
        raise ValueError('Invalid corrected spoken text')
    return text


def pcm(raw, rate):
    try:
        with wave.open(io.BytesIO(raw), 'rb') as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getcomptype()) != (1, 2, rate, 'NONE') or not 0 < w.getnframes() <= rate * 300:
                raise ValueError('Invalid PCM format')
            frames = w.getnframes()
            data = w.readframes(frames)
            if len(data) != frames * 2:
                raise ValueError('Truncated PCM')
            return data
    except (wave.Error, EOFError, TypeError) as exc:
        raise ValueError('Invalid PCM WAV') from exc


def stamp(ms):
    seconds, milli = divmod(ms, 1000)
    minutes, sec = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return f'{hour:02}:{minute:02}:{sec:02},{milli:03}'


def build(raw, receipt, receipt_sha256, scenes, index, corrected, replacement, reviewer, note):
    """Verify all original scene bytes, splice one new clip, retime original SRT."""
    validate_spoken(corrected)
    if digest(canonical(receipt)) != receipt_sha256 or receipt.get('publication_authorized') is not False:
        raise ValueError('Source receipt mismatch')
    timing = receipt['scene_timing']
    rate = receipt['voice']['sample_rate']
    if type(index) is not int or not 0 <= index < len(timing) or len(scenes) != len(timing) or not 1 <= len(timing) <= 100:
        raise ValueError('Invalid scene selection')
    new_pcm = pcm(replacement, rate)
    parts, updated, cues = [], [], []
    cursor = 0
    for i, (old, scene) in enumerate(zip(timing, scenes)):
        text = json.loads(scene['spec_json'])['text']
        if scene['scene_id'] != old['scene_id'] or digest(text.encode('utf8')) != old['text_sha256']:
            raise ValueError('Canonical scene changed')
        previous = pcm(scene_clip(raw, receipt, i), rate)
        part = new_pcm if i == index else previous
        start = cursor
        cursor += len(part) // 2
        if cursor > rate * 300:
            raise ValueError('Corrected narration exceeds duration limit')
        start_ms, end_ms = start * 1000 // rate, cursor * 1000 // rate
        row = {**old, 'start_sample': start, 'end_sample': cursor, 'start_ms': start_ms,
               'end_ms': end_ms, 'duration_ms': end_ms - start_ms, 'pcm_sha256': digest(part)}
        if i == index:
            row['spoken_text_sha256'] = digest(corrected.encode('utf8'))
        parts.append(part)
        updated.append(row)
        cues.append(f'{i+1}\n{stamp(start_ms)} --> {stamp(end_ms)}\n' + ' '.join(text.split()) + '\n')
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(parts))
    files = {'narration.wav': out.getvalue(), 'captions.srt': ('\n'.join(cues)+'\n').encode('utf8')}
    doc = {'schema': 'VIRALOS_PRIVATE_NARRATION_CORRECTION_V1', 'project_id': receipt['project_id'],
           'source_receipt_sha256': receipt_sha256, 'source_wav_sha256': receipt['wav_sha256'],
           'scene_snapshot_sha256': receipt['scene_snapshot_sha256'], 'voice': receipt['voice'],
           'scene_index': index, 'corrected_spoken_text': corrected, 'scene_timing': updated,
           'sample_count': cursor, 'duration_ms': cursor * 1000 // rate,
           'files_sha256': {k: digest(v) for k,v in files.items()}, 'reviewer': reviewer, 'note': note,
           'timing': 'MEASURED_SCENE_PCM_NOT_WORD_ALIGNED', 'owner_voice_rights_attested': True,
           'owner_listening_review_required': True, 'active_narration_changed': False,
           'requires_new_dependent_render_if_adopted': True, 'publication_authorized': False}
    files['correction.json'] = canonical(doc)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return archive.getvalue()
