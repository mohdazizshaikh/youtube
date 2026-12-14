import json
import pytest
from fastapi import HTTPException
from app.recovery_stock import parse


def photo(i, width, height, alt='mountain river'):
    return dict(id=i,width=width,height=height,alt=alt,url=f'https://www.pexels.com/photo/river-{i}/',photographer='Example creator',photographer_url='https://www.pexels.com/@example',src={'medium':f'https://images.pexels.com/photos/{i}/a.jpg'})


def test_rank_orientation_relevance_dedup_and_host():
    rows=[photo(1,1600,900),photo(2,900,1600),photo(3,900,1600,'office'),photo(2,900,1600),{**photo(4,900,1600),'src':{'medium':'https://images.pexels.com.evil.test/photos/4/a.jpg'}}]
    result=parse(json.dumps({'photos':rows}),'IMAGE','mountain river','mountain river','SHORT',2000)
    assert [r['result_id'] for r in result]==[2,1,3]
    assert all(r['reported_licence_url']=='https://www.pexels.com/license/' for r in result)


@pytest.mark.parametrize('data',['[]','{}','{"photos":true}',json.dumps({'photos':[{}]*25})])
def test_bad_documents(data):
    with pytest.raises(HTTPException) as exc:parse(data,'IMAGE','river','river','SHORT',1000)
    assert exc.value.status_code==422


def test_video_variants_and_duration():
    file={'id':1,'width':320,'height':180,'file_type':'video/mp4','quality':'sd','link':'https://videos.pexels.com/video-files/1/a.mp4'}
    row={'id':1,'duration':5,'url':'https://www.pexels.com/video/river-1/','user':{'name':'Creator','url':'https://www.pexels.com/@creator'},'video_files':[{**file,'id':3,'width':640,'height':360},file,{**file,'id':2,'width':16,'height':16,'file_size':9999999}]}
    result=parse(json.dumps({'videos':[row,{**row,'id':2,'duration':16}]}),'VIDEO','river','river','LONG',4000)
    assert len(result)==1 and result[0]['width']==320 and result[0]['scene_token_matches']==1


def test_hindi_tokens_and_ranking():
    rows=[photo(1,900,1600,'समुद्र'),photo(2,900,1600,'पर्वत और नदी')]
    result=parse(json.dumps({'photos':rows}),'IMAGE','पर्वत नदी','पर्वत और नदी','SHORT',2000)
    assert result[0]['result_id']==2 and result[0]['scene_token_matches']==3
