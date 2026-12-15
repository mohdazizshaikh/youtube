import copy
import hashlib
import io
import struct
import wave
import pytest
from app.recovery_scene_audio import scene_clip


def fixture():
    parts = [struct.pack('<4h', 1, -2, 3, 4), struct.pack('<3h', -5, 6, -7)]
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b''.join(parts))
    raw = out.getvalue()
    receipt = {'voice': {'sample_rate': 22050}, 'sample_count': 7,
               'wav_sha256': hashlib.sha256(raw).hexdigest(), 'scene_timing': [
                   {'order_index': i, 'start_sample': start, 'end_sample': end,
                    'pcm_sha256': hashlib.sha256(parts[i]).hexdigest()}
                   for i, (start, end) in enumerate([(0, 4), (4, 7)])]}
    return raw, receipt, parts


@pytest.mark.parametrize('index', [0, 1])
def test_exact_pcm(index):
    raw, receipt, parts = fixture()
    before = copy.deepcopy(receipt)
    with wave.open(io.BytesIO(scene_clip(raw, receipt, index)), 'rb') as w:
        assert w.getframerate() == 22050
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        assert w.readframes(w.getnframes()) == parts[index]
    assert receipt == before


@pytest.mark.parametrize('index', [-1, 2, True, '0'])
def test_unknown_scene(index):
    raw, receipt, _ = fixture()
    with pytest.raises(ValueError):
        scene_clip(raw, receipt, index)


@pytest.mark.parametrize('fault', ['wav_hash', 'pcm_hash', 'gap', 'overlap', 'order', 'total', 'rate', 'missing', 'bad_type', 'truncated'])
def test_integrity_rejection(fault):
    raw, receipt, _ = fixture()
    t = receipt['scene_timing']
    if fault == 'wav_hash': receipt['wav_sha256'] = '0' * 64
    elif fault == 'pcm_hash': t[1]['pcm_sha256'] = '0' * 64
    elif fault == 'gap': t[1]['start_sample'] = 5
    elif fault == 'overlap': t[1]['start_sample'] = 3
    elif fault == 'order': t[1]['order_index'] = 0
    elif fault == 'total': receipt['sample_count'] = 8
    elif fault == 'rate': receipt['voice']['sample_rate'] = 16000
    elif fault == 'missing': del receipt['scene_timing']
    elif fault == 'bad_type': t[0]['end_sample'] = True
    elif fault == 'truncated':
        raw = raw[:-2]
        receipt['wav_sha256'] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError):
        scene_clip(raw, receipt, 1)
