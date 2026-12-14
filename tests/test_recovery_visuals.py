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


def test_large_media_migration_preserves_existing_bytes_and_history():
    import sqlite3
    from tools.build_recovery_runtime import ROOT, apply_r013
    from app.recovery_visuals import LIMIT
    with sqlite3.connect(':memory:') as c:
        c.execute('PRAGMA foreign_keys=ON')
        c.executescript("CREATE TABLE content_projects(project_id TEXT PRIMARY KEY);CREATE TABLE scenes(scene_id TEXT PRIMARY KEY);INSERT INTO content_projects VALUES('p');INSERT INTO scenes VALUES('s');")
        for name in ('R007_visual_draft.sql','R010_visual_revisions.sql'):
            c.executescript((ROOT/'sql/recovery'/name).read_text())
        c.execute("INSERT INTO recovery_visual_assets(rowid,project_id,scene_id,receipt_json,receipt_sha256,media) VALUES(17,'p','s','{}',?,?)",('a'*64,b'old'))
        c.execute("INSERT INTO recovery_visual_revisions(rowid,revision_id,project_id,scene_id,record_json,record_sha256,prior_asset) VALUES(31,'r','p','s','{}',?,?)",('b'*64,b'prior'))
        c.commit();apply_r013(c,ROOT)
        assert c.execute('SELECT rowid,media FROM recovery_visual_assets').fetchone()==(17,b'old')
        assert c.execute('SELECT rowid,prior_asset FROM recovery_visual_revisions').fetchone()==(31,b'prior')
        c.execute('UPDATE recovery_visual_assets SET media=?',(b'x'*LIMIT,))
        with pytest.raises(sqlite3.IntegrityError):c.execute('UPDATE recovery_visual_assets SET media=?',(b'x'*(LIMIT+1),))
        c.execute("INSERT INTO recovery_visual_revisions(revision_id,project_id,scene_id,record_json,record_sha256,prior_asset) VALUES('big','p','s','{}',?,?)",('c'*64,b'y'*LIMIT))
        with pytest.raises(sqlite3.IntegrityError):c.execute('DELETE FROM recovery_visual_revisions')
        assert not c.execute('PRAGMA foreign_key_check').fetchall()


@pytest.mark.parametrize('fmt,profile,size',[('LONG','FULL_HD',(1920,1080)),('SHORT','FULL_HD_CINEMATIC',(1080,1920))])
@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='Local FFmpeg required')
def test_full_hd_profiles(tmp_path,fmt,profile,size):
    wav=io.BytesIO()
    with wave.open(wav,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes(b'\x00\x01'*22050)
    image=io.BytesIO();Image.new('RGB',(96,64),'blue').save(image,'PNG')
    clip=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=red:s=96x64:r=25','-t','0.2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(clip)],check=True)
    raw,receipt=compose({'wav':wav.getvalue()},{'voice':{'sample_rate':22050},'sample_count':22050,'scene_timing':[{'scene_id':'a','end_sample':11025},{'scene_id':'b','end_sample':22050}]},[({'media':image.getvalue()},{'scene_id':'a','kind':'IMAGE'}),({'media':clip.read_bytes()},{'scene_id':'b','kind':'VIDEO'})],fmt,profile)
    assert (receipt['width'],receipt['height'])==size and receipt['frames']==25
    assert receipt['render_profile']==profile and receipt['full_decode_passed']
    out=tmp_path/'hd.mp4';out.write_bytes(raw)
    def pixel(t):
        return subprocess.check_output(['ffmpeg','-v','error','-ss',t,'-i',str(out),'-frames:v','1','-vf',f'crop=2:2:{size[0]//2}:{size[1]//2}','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert pixel('0.24')[2]>150 and pixel('0.76')[0]>150
    if profile=='FULL_HD_CINEMATIC':assert max(pixel('0'))<30 and receipt['in_shot_fades']


def test_profile_validation():
    from app.recovery_visuals import profile_settings,shot_filter,Render
    from pydantic import ValidationError
    assert profile_settings('SHORT','PREVIEW')==(360,640)
    assert 'fade=' not in shot_filter(1080,1920,2,'FULL_HD_CINEMATIC')
    with pytest.raises(ValueError):profile_settings('SHORT','unknown')
    with pytest.raises(ValidationError):Render(expected_snapshot_sha256='a'*64,reviewer='Owner',note='Review footage',owner_confirmed=True,render_profile='4K')


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='Local FFmpeg required')
def test_motion_zoom_and_freeze_dissolve(tmp_path):
    from PIL import ImageDraw
    wav=io.BytesIO()
    with wave.open(wav,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(22050);w.writeframes(b'\x00\x01'*44100)
    image=io.BytesIO();im=Image.new('RGB',(1920,1080),'blue');ImageDraw.Draw(im).rectangle((480,0,800,1079),fill='white');im.save(image,'PNG')
    clip=tmp_path/'clip.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=red:s=96x64:r=25','-t','0.2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(clip)],check=True)
    raw,receipt=compose({'wav':wav.getvalue()},{'voice':{'sample_rate':22050},'sample_count':44100,'scene_timing':[{'scene_id':'a','end_sample':22050},{'scene_id':'b','end_sample':44100}]},[({'media':image.getvalue()},{'scene_id':'a','kind':'IMAGE'}),({'media':clip.read_bytes()},{'scene_id':'b','kind':'VIDEO'})],'LONG','FULL_HD_MOTION')
    assert receipt['frames']==50 and receipt['motion_stills']==1 and receipt['freeze_dissolves']==1 and receipt['full_decode_passed']
    out=tmp_path/'motion.mp4';out.write_bytes(raw)
    def pixel(t,x=960):
        return subprocess.check_output(['ffmpeg','-v','error','-ss',t,'-i',str(out),'-frames:v','1','-vf',f'crop=2:2:{x}:540','-pix_fmt','rgb24','-f','rawvideo','-'])[:3]
    assert pixel('0.04',450)[0]<40 and pixel('0.92',450)[0]>180  # left edge moves outward
    start=pixel('1.00');mid=pixel('1.12');end=pixel('1.32')
    assert start[2]>170 and start[0]<50 and mid[0]>60 and mid[2]>60 and end[0]>170 and end[2]<50
