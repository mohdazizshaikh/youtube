"""Existing V2 workflow now dispatches real bilingual builds; no upload."""
import shutil
import pytest
from tools import production_workflow as w, workflow_resources as r, workflow_recovery as recovery
from test_bilingual_pilot import pair_inputs, values
from test_bilingual_compose import inputs, args, save

PIN='a'*64


def resource_policy():
    return {'min_cpu_count':1,'min_available_memory_mib':128,'min_workspace_free_mib':64,
            'min_temp_free_mib':64,'max_job_artifact_mib':128,'max_total_artifact_mib':256}


def original_job():
    return {'id':'render','kind':'BILINGUAL_BUILD','depends_on':[], 'input':{
        'root':'input','timing':'timing','timing_sha256':PIN,'captions':'captions','captions_sha256':PIN,
        'bundle':'bundle','bundle_sha256':PIN,'boards':'boards','boards_sha256':PIN,'artifact_budget_mib':64}}


def plan(jobs):return {'schema':w.PLAN_V2,'resources':resource_policy(),'jobs':jobs}


@pytest.mark.parametrize('field,value',[('root','../input'),('boards','timing'),('timing_sha256','bad'),
                                        ('artifact_budget_mib',True),('artifact_budget_mib',31),('extra',1)])
def test_bad_build_contract(field,value):
    job=original_job();job['input'][field]=value;raw=w.json_bytes(plan([job]))
    with pytest.raises(ValueError):w.validate(raw,w.sha(raw))


def test_master_requires_audit():
    job={'id':'master','kind':'MASTERED_PAIR_BUILD','depends_on':['render'],'input':{
        'job':'render','request':'request','request_sha256':PIN,'artifact_budget_mib':64}}
    raw=w.json_bytes(plan([job,original_job()]))
    with pytest.raises(ValueError,match='MASTERED_BUILD_DEPENDENCY'):w.validate(raw,w.sha(raw))


def make_workflow(pair_inputs,tmp_path):
    root,req,rp,cap,cp,bundle,bundle_pin,boards,board_pin,_=values(pair_inputs)
    source=tmp_path/'source';source.mkdir()
    shutil.copytree(root,source/'input');shutil.copytree(bundle,source/'bundle')
    for name,data in [('timing',req),('captions',cap),('boards',boards)]: (source/name).write_bytes(data)
    job=original_job();job['input'].update(timing_sha256=rp,captions_sha256=cp,bundle_sha256=bundle_pin,boards_sha256=board_pin)
    raw=w.json_bytes(plan([job]));dest=tmp_path/'workflow';pin=w.sha(raw)
    w.initialize(source,dest,raw,pin)
    return source,dest,pin


def test_build_failure_does_not_retry(pair_inputs,tmp_path,monkeypatch):
    from tools import workflow_build_adapters as b
    source,dest,pin=make_workflow(pair_inputs,tmp_path)
    monkeypatch.setattr(r,'observe',lambda *a:{'cpu_count':2,'available_memory_bytes':1024*r.MIB,
            'workspace_free_bytes':1024*r.MIB,'temp_free_bytes':1024*r.MIB})
    def fail(*a):raise RuntimeError('render failed')
    monkeypatch.setattr(b.bp,'build',fail)
    with pytest.raises(RuntimeError):w.step(source,dest,pin)
    assert (dest/'ACTIVE_JOB.json').exists()
    with pytest.raises(ValueError,match='INTERRUPTED_RENDER_REQUIRES_MANUAL_INSPECTION'):recovery.prepare(source,dest,pin)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='real CPU media required')
def test_real_workflow_bilingual_render(pair_inputs,tmp_path):
    source,dest,pin=make_workflow(pair_inputs,tmp_path)
    result=w.step(source,dest,pin)
    assert result['workflow_complete'] and not result['publication_eligible']
    tip=result['checkpoint_sha256'];assert w.status(source,dest,pin,tip)==result
    obj=w.pv.document(dest/'receipts'/'01.json')['report']
    assert obj['fresh_media_audit'] and obj['artifact_bytes']>0
    assert (dest/'artifacts'/'render'/'hindi'/'draft'/'draft.mp4').is_file()
    (source/'timing').write_bytes(b'changed')
    with pytest.raises(ValueError):w.status(source,dest,pin,tip)


@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='real CPU media required')
def test_real_workflow_mastered_render(inputs,tmp_path):
    import copy,json
    from tools import paired_mastered_pilot as pm,bilingual_pilot as bp
    from tools.domain_storyboard import demo_spec
    from test_phase15z import request
    from test_narration_prepare import tone
    root,timing,caps,bundle=inputs
    for row in timing['scenes']:
        for lang in pm.LANGS:
            raw=tone(seconds=2,frequency=270+row['scene']+(40 if lang=='english' else 0),
                     amplitude=7000 if lang=='hindi' else 10000)
            track=row[lang];(root/track['file']).write_bytes(raw);track['sha256']=bp.sha(raw)
    caps['timing_request_sha256']=bp.sha(json.dumps(timing).encode())
    saved=save(inputs);board=demo_spec('technology','SHORT').model_dump()
    boards=bp.json_bytes({'schema':bp.BOARD_SCHEMA,'bundle_manifest_sha256':saved['manifest_sha256'],
              'scenes':[{'scene':i,'hindi':copy.deepcopy(board),'english':copy.deepcopy(board),
                         'rights_attested':{'hindi':True,'english':True}} for i in (1,2)]})
    source=tmp_path/'source';source.mkdir();pair=source/'original'
    pair_pin=bp.build(*args(inputs),bundle,saved['manifest_sha256'],boards,bp.sha(boards),pair)['pair_sha256']
    obj=request();obj['pair_sha256']=pair_pin
    for lang in pm.LANGS:obj['audio_request']['tracks'][lang]['voice_sha256']=pm.sha((pair/lang/'draft'/'narration.wav').read_bytes())
    raw=pm.json_bytes(obj);(source/'request').write_bytes(raw)
    jobs=[{'id':'original','kind':'BILINGUAL_AUDIT','depends_on':[], 'input':{'run':'original','pair_sha256':pair_pin}},
          {'id':'mastered','kind':'MASTERED_PAIR_BUILD','depends_on':['original'], 'input':{
              'job':'original','request':'request','request_sha256':pm.sha(raw),'artifact_budget_mib':64}}]
    plan_raw=w.json_bytes(plan(jobs));pin=w.sha(plan_raw);dest=tmp_path/'workflow'
    w.initialize(source,dest,plan_raw,pin)
    before={l:pm.ps.inventory(pair/l) for l in pm.LANGS}
    tip=w.step(source,dest,pin)['checkpoint_sha256'];result=w.step(source,dest,pin,tip)
    assert result['workflow_complete'] and not result['publication_eligible']
    report=w.pv.document(dest/'receipts'/'02.json')['report'];assert report['parent_pair_sha256']==pair_pin
    assert report['fresh_media_audit'] and report['artifact_bytes']>0
    assert before=={l:pm.ps.inventory(pair/l) for l in pm.LANGS}
    assert w.status(source,dest,pin,result['checkpoint_sha256'])==result
