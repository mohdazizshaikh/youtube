"""Real synthetic integration; not human acceptance."""
import copy,json,os,shutil
from pathlib import Path
import pytest
from PIL import features
from app.domain_draft_video import DraftPlan
from tools import mastered_motion_delivery as d,paired_mastered_pilot as pm,bilingual_pilot as bp,native_hindi_pilot as nh,native_flow_motion as nm,bilingual_chart_pilot as cp,chart_scene_transition as ct,motion_review as mr
from tools.domain_storyboard import demo_spec
from test_bilingual_compose import inputs,args,save
from test_phase15z import request as master_request
from test_native_hindi_pilot import request as native_request
from test_phase15p import data as chart_data,request as chart_request,SOURCE,SP
from test_narration_prepare import tone


def make_pair(inputs,tmp_path):
    root,timing,caps,bundle=inputs
    for row in timing["scenes"]:
        for lang in pm.LANGS:
            track=row[lang]
            raw=tone(seconds=2,frequency=270+row["scene"]+(40 if lang=="english" else 0),
                     amplitude=7000 if lang=="hindi" else 10000)
            (root/track["file"]).write_bytes(raw)
            track["sha256"]=bp.sha(raw)
    caps["timing_request_sha256"]=bp.sha(json.dumps(timing).encode())
    saved=save(inputs)
    board=demo_spec("technology","SHORT").model_dump()
    boards={"schema":bp.BOARD_SCHEMA,"bundle_manifest_sha256":saved["manifest_sha256"],
            "scenes":[{"scene":i,"hindi":copy.deepcopy(board),"english":copy.deepcopy(board),
                       "rights_attested":{"hindi":True,"english":True}} for i in (1,2)]}
    raw=bp.json_bytes(boards)
    pair=tmp_path/"master-parent"
    built=bp.build(*args(inputs),bundle,saved["manifest_sha256"],raw,bp.sha(raw),pair)
    obj=master_request()
    obj["pair_sha256"]=built["pair_sha256"]
    for lang in pm.LANGS:
        obj["audio_request"]["tracks"][lang]["voice_sha256"]=pm.sha(
            (pair/lang/"draft"/"narration.wav").read_bytes())
    raw=pm.json_bytes(obj)
    common=(pair,built["pair_sha256"],raw,pm.sha(raw))
    out=tmp_path/"mastered"
    result=pm.build(*common,out)
    return pair,built["pair_sha256"],common,out,result["mastered_pair_sha256"]


def native(pair,pin,font,tmp_path):
    obj=native_request();obj.update(schema=nh.FLOW_REQUEST,pair_sha256=pin,font_sha256=nh.sha(font))
    original=DraftPlan.model_validate(nh.pv.document(pair/'hindi'/'draft'/'plan.json'))
    for row,scene in zip(obj['scenes'],original.scenes):
        row.pop('claims');row['source_declaration_sha256']=nh.sha(json.dumps(scene.board.model_dump(),sort_keys=True,ensure_ascii=False).encode())
        row['nodes']=[{'step':1,'label':'जानकारी एकत्र करें'},{'step':2,'label':'तथ्य जाँच करें'},{'step':3,'label':'परिणाम समझाएँ'}]
    raw=bp.json_bytes(obj);out=tmp_path/'native';args=(pair,pin,font,nh.sha(font),raw,nh.sha(raw),out)
    checked=nh.build(*args);native_pin=checked['native_sha256']
    req=bp.json_bytes({'schema':nm.REQUEST,'native_sha256':native_pin,'effect':'STEP_HIGHLIGHT_V1'})
    args=(*args,native_pin,req,bp.sha(req));motion=tmp_path/'motion';report=nm.build(args,motion)
    return args,motion,report['motion_sha256']


def chart(pair,pin,fonts,tmp_path):
    pins={l:cp.sha(v) for l,v in fonts.items()}
    original={l:DraftPlan.model_validate(cp.pv.document(pair/l/'draft'/'plan.json')) for l in d.LANGS}
    root=tmp_path/'chart-inputs';root.mkdir();obj={'schema':cp.REQUEST,'pair_sha256':pin,'font_sha256':pins,'scenes':[]}
    for i,kind in enumerate(('BAR','LINE'),1):
        folder=root/f'scene_{i:02}';folder.mkdir();source=original['hindi'].scenes[i-1].board.sources[0]
        ds=chart_data(kind);ds['source_reference']=str(source.url);raw=cp.json_bytes(ds)
        visual=cp.json_bytes(chart_request(cp.sha(raw),pins,'SHORT'))
        for name,b in (('source.bin',SOURCE),('data.json',raw),('request.json',visual)):(folder/name).write_bytes(b)
        obj['scenes'].append({'scene':i,'source_id':source.source_id,'source_sha256':SP,'data_sha256':cp.sha(raw),
            'request_sha256':cp.sha(visual),'board_sha256':{l:cp.board_pin(original[l].scenes[i-1].board) for l in d.LANGS}})
    raw=cp.json_bytes(obj);inputs=(pair,pin,root,raw,cp.sha(raw),fonts,pins);out=tmp_path/'chart'
    chart_pin=cp.build(inputs,out)['chart_pair_sha256']
    req=cp.json_bytes({'schema':ct.REQUEST,'chart_pair_sha256':chart_pin,'effect':ct.EFFECT,'fade_frames':3})
    args=(inputs,out,chart_pin,req,cp.sha(req));transition=tmp_path/'transition';report=ct.build(*args,transition)
    return args,transition,report['transition_pair_sha256']


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='local media required')
def test_real_combined_mastered_motion(inputs,tmp_path):
    hi=Path(os.getenv('VIRALOS_CI_HINDI_FONT','/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf'))
    en=Path(os.getenv('VIRALOS_CI_ENGLISH_FONT','/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'))
    if not hi.is_file() or not en.is_file() or not features.check_feature('raqm'):
        if os.getenv('VIRALOS_REQUIRE_HINDI_PREVIEW')=='1':pytest.fail('required font/RAQM absent')
        pytest.skip('owner fonts required')
    fonts={'hindi':hi.read_bytes(),'english':en.read_bytes()}
    pair,pin,master,out,m_pin=make_pair(inputs,tmp_path)
    before={l:pm.ps.inventory(out/l) for l in d.LANGS}
    for mode,producer in (('NATIVE_FLOW',lambda:native(pair,pin,fonts['hindi'],tmp_path)),('CHART_TRANSITIONS',lambda:chart(pair,pin,fonts,tmp_path))):
        visual,root,vpin=producer();dest=tmp_path/mode
        common=(mode,visual,root,vpin,master,out,m_pin,dest)
        report=d.build(*common);tip=report['delivery_sha256'];assert report['duration_ms']==4000
        result=d.verify(*common,tip);assert result['fresh_media_audit'] and not result['publication_eligible']
        receipt=d.pv.document(dest/'delivery.json')
        assert all(r['decoded_mastered_audio_equal'] and r['decoded_visual_frames_equal'] for r in receipt['tracks'].values())
        for lang in d.LANGS:
            packet=result['packets'][lang];review=mr.template(packet,checks=d.CHECKS,review_schema=d.REVIEW)
            review['reviewer']='synthetic fixture'
            for scene in review['scenes']:scene['checks']=dict.fromkeys(d.CHECKS,'PASS')
            raw=bp.json_bytes(review);evaluated=d.evaluate(result,lang,raw,bp.sha(raw))
            assert not evaluated['self_attested_checklist_complete'] and not evaluated['publication_eligible']
        assert before=={l:pm.ps.inventory(out/l) for l in d.LANGS}
        (dest/'hindi'/'captions.vtt').write_bytes(b'tamper')
        with pytest.raises(ValueError):d.verify(*common,tip)
