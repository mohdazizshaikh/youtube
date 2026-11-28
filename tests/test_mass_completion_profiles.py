import pytest
from app import db
from test_launch import client,post


def channel(c,name='Test profile'):
    return post(c,'/api/channels',{'name':name,'sport_id':'cricket','locale':'hi-IN','market':'India','timezone':'Asia/Kolkata'})['channel_id']


def patch(c,p,changes,rev=1):
    return c.patch('/api/channels/'+p+'/profile',json={'contract_version':'2.0.0','expected_revision':rev,'changes':changes})


def test_profile_revision_and_formats(client):
    a=channel(client);b=channel(client,'Other profile');url='/api/channels/'+a+'/profile'
    assert client.get(url).json()['revision']==1
    assert patch(client,a,{'name':'Updated profile','locale':'en-IN','market':'India English','timezone':'Asia/Kolkata','content_formats':['LONG']}).status_code==200
    data=client.get(url).json();assert data['revision']==2 and data['locale']=='en-IN' and data['content_formats']==['LONG']
    assert not data['publishing_authorized_by_profile']
    assert patch(client,a,{'name':'Stale'},1).status_code==409
    assert patch(client,a,{'name':'Updated profile'},2).json()['already_current']
    assert client.get('/api/channels/'+b+'/profile').json()['revision']==1
    body={'channel_id':a,'title':'Test original cricket analysis','original_angle':'A synthetic original angle for project testing','format':'SHORT'}
    assert client.post('/api/projects',json=body).status_code==409
    body['format']='LONG';post(client,'/api/projects',body)
    assert client.get(url).json()['identity_settings_locked']
    assert patch(client,a,{'locale':'hi-IN'},2).status_code==409
    assert patch(client,a,{'content_formats':['SHORT']},2).status_code==409
    assert patch(client,a,{'name':'Display rename only'},2).status_code==200
    with db.read() as c:
        rows=db.many(c,"SELECT * FROM audit_events WHERE resource_id=? AND event_type='CHANNEL_PROFILE_EDIT'",(a,))
        assert len(rows)==2 and all(r['before_sha256']!=r['after_sha256'] for r in rows)
    assert 'Edit selected channel profile' in client.get('/').text


@pytest.mark.parametrize('changes',[{}, {'name':None},{'approval_mode':'TRUSTED_LOW_RISK'},{'voice_profile_id':'x'},
    {'status':'ACTIVE'},{'youtube_channel_id':'UCfake'},{'sport_id':'nfl'},{'content_formats':[]},
    {'content_formats':['LONG','LONG']},{'timezone':'Fake/Timezone'},{'locale':'xx-ZZ'},{'name':'  '}])
def test_unsupported_profile_changes(client,changes):
    a=channel(client);assert patch(client,a,changes).status_code==422
    assert client.get('/api/channels/'+a+'/profile').json()['revision']==1


def test_finance_locks_identity(client):
    a=channel(client)
    with db.transaction() as c:
        c.execute('INSERT INTO launch_hardware_quotes VALUES(?,?,?,?,?,?,?,?)',('quote',a,'INR',1000,'2026-11-01','test','fixture','2026-11-01'))
    assert patch(client,a,{'market':'Other market'}).status_code==409
