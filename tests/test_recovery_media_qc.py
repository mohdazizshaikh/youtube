import math
import subprocess
import pytest
from app import recovery_media_qc as q, recovery_caption_timeline as t, recovery_dub_delivery as d
from test_recovery_caption_timeline import fixture
from test_recovery_subtitle_mux import source
from test_recovery_dub_delivery import inputs, assemble


def test_real_qc(source):
    raw,ffmpeg,ffprobe=source;doc,_,srt=fixture()
    report=q.analyze(raw,doc,srt,None,ffmpeg,ffprobe)
    assert report['media_sha256']==t.sha(raw) and len(report['audio'])==1
    assert math.isfinite(report['audio'][0]['integrated_lufs']) and math.isfinite(report['audio'][0]['true_peak_dbtp'])
    assert report['video']['freeze'] and not report['video']['black']
    assert report['requires_final_review'] and not report['publication_authorized']


def test_real_dual(source):
    raw,ffmpeg,ffprobe=source;doc,archives=inputs();files,_=assemble(doc,archives);_,_,srt=fixture()
    dual=d.mux(raw,files['dub.wav'],doc,'en-US',ffmpeg,ffprobe)
    result=q.analyze(dual,doc,srt,files['dub.srt'],ffmpeg,ffprobe)
    assert len(result['audio'])==2 and result['captions']['alternate']['cue_count']==2
    assert result['audio'][1]['silence']


def test_real_black_silence(source,tmp_path):
    _,ffmpeg,ffprobe=source;doc,_,srt=fixture();p=tmp_path/'black.mp4'
    subprocess.run([ffmpeg,'-v','error','-f','lavfi','-i','color=c=black:s=160x90:r=25:d=3','-f','lavfi','-i','anullsrc=r=22050:cl=mono','-t','3','-c:v','libx264','-threads','1','-c:a','aac',str(p)],check=True)
    report=q.analyze(p.read_bytes(),doc,srt,None,ffmpeg,ffprobe)
    assert report['video']['black'] and report['audio'][0]['silence'] and report['audio'][0]['integrated_lufs'] is None


def test_caption_metrics():
    doc,cues,_=fixture();cues[0].update(end_ms=100,text='x'*50);raw=t.encode(doc,cues);doc['captions_sha256']=t.sha(raw)
    assert set(q.caption_metrics(doc,raw)['issues'][0]['flags'])=={'FAST_READING','SHORT_CUE','LONG_LINE'}


@pytest.mark.parametrize('log',['','{"input_i":"nan","input_tp":"-2","input_lra":"1"}','{"input_i":"-16","input_tp":"inf","input_lra":"1"}'])
def test_bad_loudness(log):
    with pytest.raises(ValueError):q.loudness(log)


@pytest.mark.parametrize('log',['freeze_end: 1','freeze_start: 1 freeze_start: 2','freeze_start: 2 freeze_end: 1','freeze_start: 9'])
def test_bad_intervals(log):
    with pytest.raises(ValueError):q.intervals(log,'freeze_start','freeze_end',3)


def test_end_interval():
    assert q.intervals('freeze_start: 1','freeze_start','freeze_end',3)==[{'start_s':1.,'end_s':3.}]


def test_bad_media():
    doc,_,srt=fixture()
    with pytest.raises(ValueError):q.analyze(b'bad',doc,srt,None,'ffmpeg','ffprobe')


def test_real_five_stream(source):
    from app import recovery_multilingual_mux as multi
    raw,ffmpeg,ffprobe=source;doc,archives=inputs();files,_=assemble(doc,archives);_,_,srt=fixture()
    dual=d.mux(raw,files['dub.wav'],doc,'en-US',ffmpeg,ffprobe)
    final=multi.mux(dual,srt,files['dub.srt'],doc,'en-US',ffmpeg,ffprobe)
    report=q.analyze(final,doc,srt,files['dub.srt'],ffmpeg,ffprobe)
    assert [x['language'] for x in report['audio']]==['hin','eng']
    assert report['media_sha256']==t.sha(final)


def test_real_timing_and_peak(source,tmp_path):
    _,ffmpeg,ffprobe=source;doc,_,srt=fixture();p=tmp_path/'offset.mp4'
    subprocess.run([ffmpeg,'-v','error','-f','lavfi','-i','color=c=blue:s=160x90:r=25:d=3','-f','lavfi','-i','aevalsrc=0.99*sin(2*PI*440*t):s=22050:d=2','-c:v','libx264','-threads','1','-c:a','aac',str(p)],check=True)
    report=q.analyze(p.read_bytes(),doc,srt,None,ffmpeg,ffprobe)
    assert 'AV_STREAM_TIMING_MISMATCH' in report['audio'][0]['flags']
    assert 'HIGH_TRUE_PEAK' in report['audio'][0]['flags']
