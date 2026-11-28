"""Product-level source-to-claim and finance flows, no live data or real payouts."""
import hashlib
import json
import sqlite3
from datetime import date, timedelta
import pytest
from app import db
from app.launch_sport_evidence import derive
from app.launch_finance import summary
from test_launch import client, post, seed

CRICKET={'sport':'cricket','fixture_id':'test-match','season':2026,'match_date':'2026-11-01','team':'Test A','opponent':'Test B','innings':1,'runs':72,'wickets':2,'overs':'10.3'}
NFL={'sport':'nfl','fixture_id':'test-game','season':2026,'match_date':'2026-11-01','team':'Test A','opponent':'Test B','quarter':3,'clock':'08:22','team_score':21,'opponent_score':17,'possession':'team','down':2,'yards_to_go':7,'yards_to_opponent_goal':32}


def attach(c,p,obs):
    raw=json.dumps(obs,sort_keys=True)
    result=post(c,f'/api/projects/{p}/sources',{'url':'https://example.org/owner-transcribed-synthetic','publisher':'Synthetic test source','excerpt':raw})
    return {'source_version_id':result['source_version_id'],'source_sha256':hashlib.sha256(raw.encode()).hexdigest()}


@pytest.mark.parametrize('sport,obs,metric,value',[('cricket',CRICKET,'legal_balls',63),('nfl',NFL,'regulation_seconds_remaining',1402)])
def test_source_to_calculation_to_claim_and_script(client,sport,obs,metric,value):
    p=seed(client,sport=sport,locale='en-US');arg=attach(client,p,obs)
    route=f'/api/projects/{p}/sport-observations'
    listed=client.get(route).json();assert listed['sources'][0]['content_sha256']==arg['source_sha256']
    preview=post(client,route+'/preview',arg)
    assert preview['metrics'][metric]==value and not preview['claim_truth_verified']
    assert client.get(f'/api/projects/{p}').json()['claims']==[]
    rec=post(client,route,arg);again=post(client,route,arg)
    assert again['already_exists'] and again['claim_id']==rec['claim_id']
    data=client.get(f'/api/projects/{p}').json()
    assert data['claims'][0]['verification_status']=='UNREVIEWED'
    assert data['evidence'][0]['source_version_id']==arg['source_version_id']
    assert rec['claim_id'] in data['report']['unsupported_claims']
    text=preview['proposition']+' This is an owner-transcribed example, not verified live match data.'
    post(client,f'/api/projects/{p}/script',{'text':text,'claim_links':[{'claim_id':rec['claim_id'],'exact_quote':preview['proposition']}]})
    stored=client.get(route).json()['calculations'][0]
    assert stored['calculation']['metrics'][metric]==value and stored['verification_status']=='UNREVIEWED'
    assert not client.get(f'/api/projects/{p}').json()['report']['publish_ready']


def test_cricket_base_six_and_zero():
    assert derive(json.dumps(CRICKET),'cricket')['metrics']['runs_per_six_legal_balls']=='6.86'
    z=derive(json.dumps({**CRICKET,'overs':'0.0','runs':2}),'cricket')
    assert z['metrics']['legal_balls']==0 and z['metrics']['runs_per_six_legal_balls'] is None
    assert derive(json.dumps({**CRICKET,'overs':'4.5'}),'cricket')['metrics']['legal_balls']==29


def test_nfl_clock_and_possession():
    x=derive(json.dumps({**NFL,'quarter':4,'clock':'00:10','team_score':3,'opponent_score':7,'possession':'opponent'}),'nfl')['metrics']
    assert x['regulation_seconds_remaining']==10 and x['team_score_margin']==-4 and x['possession_team']=='Test B'


@pytest.mark.parametrize('obs,sport',[(dict(CRICKET,overs='10.6'),'cricket'),(dict(CRICKET,overs=10.3),'cricket'),(dict(CRICKET,runs=True),'cricket'),(dict(CRICKET,match_date='2024-11-01'),'cricket'),(dict(CRICKET,opponent='test a'),'cricket'),(dict(NFL,quarter=5),'nfl'),(dict(NFL,clock='15:01'),'nfl'),(dict(NFL,down=0),'nfl'),(dict(NFL,yards_to_go=33),'nfl'),(NFL,'cricket')])
def test_invalid_sport_input(obs,sport):
    with pytest.raises(ValueError):derive(json.dumps(obs),sport)


def test_wrong_project_and_tampered_source(client):
    p=seed(client);other=seed(client);arg=attach(client,p,CRICKET)
    assert client.post(f'/api/projects/{other}/sport-observations',json=arg).status_code==404
    assert client.post(f'/api/projects/{p}/sport-observations',json={**arg,'source_sha256':'0'*64}).status_code==409
    # Canonical storage is already immutable; exercise its protection rather
    # than disabling a production trigger to manufacture tampering.
    with pytest.raises(sqlite3.IntegrityError,match='source versions are immutable'):
        with db.transaction() as c:c.execute('UPDATE source_versions SET text_excerpt=? WHERE source_version_id=?',('changed',arg['source_version_id']))
    assert client.post(f'/api/projects/{p}/sport-observations/preview',json=arg).status_code==200
    assert client.get(f'/api/projects/{p}').json()['claims']==[]


def chan(c,p):return c.get(f'/api/projects/{p}').json()['project']['channel_id']


def ledger_entry(ref,amount,kind='EARNED_REVENUE',currency='INR',basis='OWNER_ENTERED_ACTUAL'):
    d=(date.today()-timedelta(days=1)).isoformat()
    return {'period_start':d,'period_end':d,'currency':currency,'amount_minor_units':amount,'kind':kind,'basis':basis,'source_reference':ref,'note':'Synthetic ledger test record, not real money'}


def quote(ref,amount,currency='INR'):
    return {'currency':currency,'amount_minor_units':amount,'quote_date':(date.today()-timedelta(days=1)).isoformat(),'source_reference':ref,'note':'Synthetic hardware quote test'}


def test_finance_records_fund_and_isolation(client):
    a=chan(client,seed(client));b=chan(client,seed(client));route=f'/api/channels/{a}/finance'
    assert client.get(route).json()['currencies']=={}
    post(client,route+'/quotes',quote('quote-one',20000))
    x=client.get(route).json()['currencies']['INR'];assert x['actual_status']=='NO_RECORDS' and x['recorded_shortfall_minor_units'] is None
    for body in [ledger_entry('payment',10000),ledger_entry('expense',1500,'EXPENSE'),ledger_entry('reserve',500,'RESERVE'),ledger_entry('savings',6000,'SAVINGS_TRANSFER'),ledger_entry('scenario',999999,'SAVINGS_TRANSFER',basis='ESTIMATE_SCENARIO'),ledger_entry('dollar',500,currency='USD')]:post(client,route+'/entries',body)
    data=client.get(route).json();x=data['currencies']['INR'];t=x['recorded_actual_totals']
    assert t['NET_AFTER_EXPENSE_RESERVE']==8000 and t['UNALLOCATED_AFTER_TRANSFERS']==2000
    assert x['recorded_savings_transfer_minor_units']==6000 and x['recorded_shortfall_minor_units']==14000
    assert x['scenario_totals']['SAVINGS_TRANSFER']==999999 and data['currencies']['USD']['recorded_savings_transfer_minor_units'] is None
    assert data['inferred_earnings'] is False and not data['bank_balance_verified']
    assert client.get(f'/api/channels/{b}/finance').json()['currencies']=={}
    db.initialize();assert client.get(route).json()==data


def test_finance_idempotent_and_conflicting_reference(client):
    a=chan(client,seed(client));route=f'/api/channels/{a}/finance';body=ledger_entry('payment',100)
    first=post(client,route+'/entries',body);second=post(client,route+'/entries',body)
    assert first['ledger_entry_id']==second['ledger_entry_id'] and second['already_exists']
    assert client.post(route+'/entries',json={**body,'amount_minor_units':200}).status_code==409
    q=quote('quote-one',3000);first=post(client,route+'/quotes',q);second=post(client,route+'/quotes',q)
    assert first['quote_id']==second['quote_id'] and second['already_exists']
    assert client.post(route+'/quotes',json={**q,'amount_minor_units':4000}).status_code==409
    assert len(client.get(route).json()['entries'])==1


@pytest.mark.parametrize('change',[{'basis':'ACTUAL_AUTHORIZED'},{'amount_minor_units':True},{'amount_minor_units':1.2},{'amount_minor_units':0},{'currency':'inr'},{'kind':'ADJUSTMENT'},{'period_start':'9999-01-01'},{'period_end':'9999-12-31'}])
def test_invalid_finance_entry(client,change):
    route=f'/api/channels/{chan(client,seed(client))}/finance'
    assert client.post(route+'/entries',json={**ledger_entry('test-entry',100),**change}).status_code==422
    assert client.get(route).json()['entries']==[]


def test_legacy_adjustment_does_not_guess():
    rows=[{'currency':'INR','basis':'OWNER_ENTERED_ACTUAL','kind':'ADJUSTMENT','amount_minor_units':-100}]
    x=summary(rows,[])['currencies']['INR'];assert x['actual_status']=='RECONCILIATION_REQUIRED' and x['recorded_actual_totals'] is None


def test_additive_migration_preserves_existing_db(tmp_path,monkeypatch):
    monkeypatch.setenv('VIRALOS_DB',str(tmp_path/'prior.sqlite'))
    migrations=db.MIGRATIONS
    with monkeypatch.context() as m:
        m.setattr(db,'MIGRATIONS',migrations[:-1]);db.initialize()
    with db.read() as c:old=db.many(c,'SELECT * FROM schema_migrations ORDER BY version')
    db.initialize();db.initialize()
    with db.read() as c:
        assert db.many(c,'SELECT * FROM schema_migrations ORDER BY version')[:-1]==old
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert c.execute('SELECT count(*) FROM launch_hardware_quotes').fetchone()[0]==0


def compare_request(**overrides):
    d=date.today()-timedelta(days=10)
    return {'hypothesis':'Observe differences in the two recorded publishing windows','format':'SHORT','provenance':'OWNER_ENTERED_NOT_VERIFIED','baseline_start':d.isoformat(),'comparison_start':(d+timedelta(days=3)).isoformat(),'days':2,**overrides}


def test_observed_window_comparison_and_historical_snapshot(client):
    a=chan(client,seed(client));other=chan(client,seed(client));route=f'/api/channels/{a}/observation-comparisons';req=compare_request()
    empty=post(client,route+'/preview',req)
    assert empty['status']=='INCOMPLETE_OBSERVATIONS' and empty['changes']['views']['absolute_change'] is None
    for start,values in [(req['baseline_start'],(100,200)),(req['comparison_start'],(300,400))]:
        for i,views in enumerate(values):
            payload={'channel_id':a,'report_date':(date.fromisoformat(start)+timedelta(days=i)).isoformat(),'format':'SHORT','views':views,'watch_hours':None,'subscribers_gained':2}
            post(client,'/api/analytics/owner-entry',payload)
            post(client,'/api/analytics/owner-entry',{**payload,'channel_id':other,'views':999999})
            post(client,'/api/analytics/owner-entry',{**payload,'format':'LONG','views':999999})
    result=post(client,route,req);again=post(client,route,req)
    assert result['baseline']['metrics']['views']['total']==300
    assert result['comparison']['metrics']['views']['total']==700
    assert result['changes']['views']['absolute_change']==400
    assert result['changes']['watch_hours']['absolute_change'] is None
    assert result['record_status']=='COMPLETED' and not result['causal_inference_supported']
    assert again['already_exists'] and again['experiment_id']==result['experiment_id']
    assert client.get(f'/api/channels/{other}/observation-comparisons').json()['records']==[]
    post(client,'/api/analytics/owner-entry',{'channel_id':a,'report_date':req['baseline_start'],'format':'SHORT','views':999})
    history=client.get(route).json()['records']
    assert history[0]['historical_snapshot']['baseline']['metrics']['views']['total']==300
    assert post(client,route+'/preview',req)['baseline']['metrics']['views']['total']==1199
    assert post(client,route+'/preview',{**req,'provenance':'AUTHORIZED_API'})['status']=='INCOMPLETE_OBSERVATIONS'


def test_comparison_rejects_overlap_and_preserves_missing(client):
    a=chan(client,seed(client));route=f'/api/channels/{a}/observation-comparisons';req=compare_request()
    assert client.post(route,json={**req,'comparison_start':req['baseline_start']}).status_code==422
    assert client.post(route,json={**req,'days':91}).status_code==422
    result=post(client,route,req)
    assert result['record_status']=='BLOCKED' and result['baseline']['metrics']['views']['total'] is None
    assert client.get(route).json()['records'][0]['status']=='BLOCKED'
