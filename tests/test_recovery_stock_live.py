import pytest
from fastapi import HTTPException
from app import recovery_stock_live as live


class Reply:
    status=200
    def __init__(self,body=b'abc',headers=None):
        self.body=body;self.headers=headers or {'Content-Type':'image/png'}
    def getheader(self,k,default=None):return self.headers.get(k,default)
    def read1(self,n):out,self.body=self.body[:n],self.body[n:];return out


@pytest.mark.parametrize('status,headers,body',[(302,{'Content-Type':'image/png'},b'abc'),(200,{'Content-Type':'text/html'},b'abc'),(200,{'Content-Type':'image/png','Content-Length':'99'},b'abc'),(200,{'Content-Type':'image/png'},b'abcdef'),(200,{'Content-Type':'image/png','Content-Length':'4'},b'abc'),(200,{'Content-Type':'image/png','Content-Encoding':'gzip'},b'abc')])
def test_transport_rejects_bad_response(monkeypatch,status,headers,body):
    reply=Reply(body,headers);reply.status=status
    class Conn:
        def __init__(self,*a,**k):pass
        def request(self,*a,**k):pass
        def getresponse(self):return reply
        def close(self):pass
    monkeypatch.setattr(live.http.client,'HTTPSConnection',Conn)
    with pytest.raises(HTTPException) as exc:live.fetch('https://images.pexels.com/photos/1/a.png',4,('image/png',))
    assert exc.value.status_code==502


@pytest.mark.parametrize('url',['http://images.pexels.com/photos/a','https://images.pexels.com.evil.test/a','https://images.pexels.com@evil.test/a','https://images.pexels.com:443/a'])
def test_reject_unapproved_url(url):
    with pytest.raises(HTTPException) as exc:live.fetch(url,4,('image/png',))
    assert exc.value.status_code==422


def test_transport_key_is_api_only(monkeypatch):
    calls=[]
    class Conn:
        def __init__(self,host,**kw):calls.append(host)
        def request(self,method,path,headers):calls.append(headers)
        def getresponse(self):return Reply(b'abc',{'Content-Type':'application/json' if calls[-2]=='api.pexels.com' else 'image/png'})
        def close(self):pass
    monkeypatch.setattr(live.http.client,'HTTPSConnection',Conn)
    assert live.fetch('https://api.pexels.com/v1/search',4,('application/json',),'secret')==b'abc'
    assert live.fetch('https://images.pexels.com/photos/1/a.png',4,('image/png',))==b'abc'
    assert calls[1]['Authorization']=='secret' and 'Authorization' not in calls[3]
    with pytest.raises(HTTPException):live.fetch('https://images.pexels.com/photos/1/a.png',4,('image/png',),'secret')
