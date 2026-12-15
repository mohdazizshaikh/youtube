import io
import shutil
import subprocess
from pathlib import Path
import pytest
from PIL import Image,features
from app import recovery_graphics as g
from test_recovery_caption_timeline import fixture
from test_recovery_subtitle_mux import source

FONT=Path('/usr/share/fonts/opentype/freefont/FreeSans.otf')

@pytest.fixture
def font():
    if not FONT.is_file() or not features.check('raqm'):pytest.skip('Shaping font unavailable')
    return FONT.read_bytes()


def overlays():
    return [dict(scene_id='a',start_ms=200,end_ms=800,text='नमस्ते',style='TITLE'),dict(scene_id='b',start_ms=1200,end_ms=2800,text='Hello',style='LOWER_THIRD')]


def test_font_pin(tmp_path,font):
    p=tmp_path/'font.otf';p.write_bytes(font)
    assert g.font_bytes(p,g.t.sha(font))==font
    with pytest.raises(ValueError):g.font_bytes(p,'wrong')


def test_shaped_graphics(font):
    img=g.graphic('नमस्ते Hello',640,360,font)
    assert img.mode=='RGBA' and img.width<640 and any(p==(255,255,255,255) for p in img.getdata())


@pytest.mark.parametrize('fault',['unknown','cross','duplicate','short','style','control','empty','boolean'])
def test_invalid(fault):
    doc,_,_=fixture();a=overlays()
    if fault=='unknown':a[0]['scene_id']='other'
    elif fault=='cross':a[0]['end_ms']=1001
    elif fault=='duplicate':a[1]=a[0]
    elif fault=='short':a[0]['end_ms']=300
    elif fault=='style':a[0]['style']='custom'
    elif fault=='control':a[0]['text']='bad\x00'
    elif fault=='empty':a[0]['text']=''
    else:a[0]['start_ms']=False
    with pytest.raises(ValueError):g.validate(doc,a)


def test_fit(font):
    with pytest.raises(ValueError):g.graphic('W'*120,160,90,font)


def test_real_render(source,font,tmp_path):
    mp4,ffmpeg,ffprobe=source;doc,_,_=fixture();out,report=g.render(mp4,doc,overlays(),font,ffmpeg,ffprobe)
    assert report['output_sha256']==g.t.sha(out) and out!=mp4
    path=tmp_path/'result.mp4';path.write_bytes(out)
    def frame(sec):
        raw=subprocess.check_output([ffmpeg,'-v','error','-ss',str(sec),'-i',str(path),'-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'])
        return Image.open(io.BytesIO(raw)).convert('RGB')
    # White text actually appears during both time windows, not in the gap.
    def bright(im):return sum(min(p)>160 for p in im.getdata())
    assert bright(frame(.4))>10 and bright(frame(1.6))>10 and bright(frame(1.0))==0
