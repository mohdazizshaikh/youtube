"""R019 read-only audition of exact persisted narration PCM scene ranges."""
import hashlib
import io
import wave


def scene_clip(raw, receipt, index):
    """Return standalone mono PCM WAV; reject inconsistent receipt or payload."""
    try:
        timing = receipt['scene_timing']
        rate = receipt['voice']['sample_rate']
        total = receipt['sample_count']
        if type(index) is not int or not isinstance(timing, list) or not 0 <= index < len(timing):
            raise ValueError('Unknown scene index')
        if type(rate) is not int or not 8000 <= rate <= 48000 or type(total) is not int or not 0 < total <= rate * 300:
            raise ValueError('Invalid narration dimensions')
        if len(raw) > total * 2 + 65536 or hashlib.sha256(raw).hexdigest() != receipt['wav_sha256']:
            raise ValueError('Narration hash mismatch')
        cursor = 0
        for i, item in enumerate(timing):
            start, end = item['start_sample'], item['end_sample']
            if type(start) is not int or type(end) is not int or start != cursor or not start < end <= total or item['order_index'] != i:
                raise ValueError('Invalid scene ranges')
            cursor = end
        if cursor != total:
            raise ValueError('Incomplete scene ranges')
        item = timing[index]
        start, end = item['start_sample'], item['end_sample']
        with wave.open(io.BytesIO(raw), 'rb') as src:
            if (src.getnchannels(), src.getsampwidth(), src.getframerate(), src.getnframes(), src.getcomptype()) != (1, 2, rate, total, 'NONE'):
                raise ValueError('Invalid narration PCM')
            src.setpos(start)
            pcm = src.readframes(end - start)
        if len(pcm) != 2 * (end - start) or hashlib.sha256(pcm).hexdigest() != item['pcm_sha256']:
            raise ValueError('Scene PCM hash mismatch')
        out = io.BytesIO()
        with wave.open(out, 'wb') as dst:
            dst.setnchannels(1)
            dst.setsampwidth(2)
            dst.setframerate(rate)
            dst.writeframes(pcm)
        return out.getvalue()
    except (KeyError, TypeError, IndexError, EOFError, wave.Error, OverflowError) as exc:
        raise ValueError('Invalid narration receipt or WAV') from exc
