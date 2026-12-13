"""R007 CPU media contracts; independent of external Increment 093 fixtures."""
import io
from pathlib import Path
import shutil
import subprocess
import wave
import pytest
from PIL import Image
from app.recovery_visuals import compose, input_media


@pytest.mark.parametrize('kind,raw',[('IMAGE',b'not an image'),('VIDEO',b'not an mp4')])
def test_invalid_local_media(tmp_path,kind,raw):
    with pytest.raises((ValueError,OSError)):
        input_media(raw,kind,tmp_path)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='Local FFmpeg required')
def test_landscape_image_video_composition(tmp_path):
    wav=io.BytesIO()
    with wave.open(wav,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes(b'\x00\x01'*22050)
    image=io.BytesIO();Image.new('RGB',(96,64),'blue').save(image,'JPEG')
    clip=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=red:s=96x64:r=25','-t','0.2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(clip)],check=True)
    timing=[{'scene_id':'a','end_sample':11025},{'scene_id':'b','end_sample':22050}]
    # Separate image/video inputs and exact cumulative frame rounding (13 + 12).
    raw,receipt=compose({'wav':wav.getvalue()},{'voice':{'sample_rate':22050},'sample_count':22050,'scene_timing':timing},[({'media':image.getvalue()},{'scene_id':'a','kind':'IMAGE'}),({'media':clip.read_bytes()},{'scene_id':'b','kind':'VIDEO'})],'LONG')
    assert receipt['full_decode_passed'] and (receipt['width'],receipt['height'],receipt['frames'])==(640,360,25)
    out=tmp_path/'draft.mp4';out.write_bytes(raw)
    for t,channel in [('0.2',2),('0.8',0)]:
        rgb=subprocess.check_output(['ffmpeg','-v','error','-ss',t,'-i',str(out),'-frames:v','1','-vf','crop=2:2:320:180','-pix_fmt','rgb24','-f','rawvideo','-'])
        assert rgb[channel]>150 and rgb[(channel+2)%3]<80
