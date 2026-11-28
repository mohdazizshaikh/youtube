"""Owner-attested manual handoff of the exact reviewed local domain video.

This is not the Studio publication gate or a YouTube upload adapter. Review
identity, rights, source truth and owner decisions are human declarations.
"""
from __future__ import annotations
import io
import json
import zipfile
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from . import domain_draft_review as editorial, domain_review_queue as queue
from .domain_draft_video import digest

MAX_BODY=128_000
MAX_VIDEO=128*1024*1024

class Handoff(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version: Literal['VIRALOS_DOMAIN_MANUAL_HANDOFF_REQUEST_V1']
    revision: int=Field(ge=1)
    review: editorial.Review
    owner: str=Field(min_length=1,max_length=120)
    title: str=Field(min_length=1,max_length=100)
    description: str=Field(min_length=1,max_length=5000)
    language: Literal['hi-IN','en-IN','en-US','en-GB']
    category: Literal['EDUCATION','SCIENCE_TECH','SPORTS','NEWS_POLITICS','ENTERTAINMENT','OTHER']
    made_for_kids: bool
    altered_or_synthetic_disclosure_required: bool
    watched_full_video: Literal[True]
    facts_sources_reviewed: Literal[True]
    rights_originality_reviewed: Literal[True]
    narration_captions_reviewed: Literal[True]
    metadata_disclosure_reviewed: Literal[True]
    private_manual_handoff_only: Literal[True]

    @field_validator('owner','title','description')
    @classmethod
    def text(cls,value):
        if not value.strip() or any(ord(c)<32 and c not in '\n\t' for c in value):
            raise ValueError('nonempty plain text required')
        return value

    @field_validator('watched_full_video','facts_sources_reviewed','rights_originality_reviewed',
                     'narration_captions_reviewed','metadata_disclosure_reviewed','private_manual_handoff_only',mode='before')
    @classmethod
    def true_only(cls,value):
        if value is not True:raise ValueError('explicit owner confirmation required')
        return value


def encode(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8')


def read_pinned(draft,name,expected,limit):
    path=Path(draft)/name
    if path.is_symlink() or not path.is_file():raise ValueError('invalid export input')
    with path.open('rb') as f:raw=f.read(limit+1)
    if not raw or len(raw)>limit or digest(raw)!=expected:raise ValueError('export input pin mismatch')
    return raw


def current(db,pin,revision,review_pin):
    state=queue.status(db)
    rows=[x for x in state['drafts'] if x['manifest_sha256']==pin]
    if len(rows)!=1:raise ValueError('draft not registered')
    row=rows[0]
    if row['revision']!=revision or row['state']!='SELF_ATTESTED' or row['synthetic_demo']!=0:
        raise ValueError('current non-demo self-attested review required')
    history=[x for x in state['history'] if x['manifest_sha256']==pin and x['revision']==revision]
    if len(history)!=1 or history[0]['state']!='SELF_ATTESTED' or history[0]['blocker_count']!=0 or history[0]['review_sha256']!=review_pin:
        raise ValueError('review does not match current submission')
    return row,history[0]


def build(db,draft,assets,pin,body):
    request=Handoff.model_validate(body)
    review=request.review.model_dump()
    review_pin=editorial._canonical(review)
    before=current(db,pin,request.revision,review_pin)
    result=editorial.evaluate(draft,assets,pin,review)
    packet=editorial.review_packet(draft,assets,pin)
    row=before[0]
    if (result['synthetic_demo'] or result['blockers'] or not result['self_attested_editorial_checklist_complete']
        or result['review_sha256']!=review_pin or packet['synthetic_demo']
        or editorial._canonical(packet)!=row['packet_sha256'] or packet['video_sha256']!=row['video_sha256']):
        raise ValueError('review or media mismatch')
    manifest_raw=read_pinned(draft,'manifest.json',pin,MAX_BODY)
    manifest=json.loads(manifest_raw)
    files={'manifest.json':manifest_raw,
           'video.mp4':read_pinned(draft,'draft.mp4',row['video_sha256'],MAX_VIDEO),
           'captions.vtt':read_pinned(draft,'captions.vtt',manifest['files_sha256']['captions.vtt'],MAX_BODY),
           'plan.json':read_pinned(draft,'plan.json',manifest['files_sha256']['plan.json'],256000),
           'review_packet.json':encode(packet),'submitted_review.json':encode(review),
           'owner_handoff.json':encode(request.model_dump(exclude={'review'}))}
    receipt={'schema':'VIRALOS_DOMAIN_MANUAL_HANDOFF_V1','purpose':'OWNER_ATTESTED_PRIVATE_MANUAL_HANDOFF',
             'manifest_sha256':pin,'video_sha256':row['video_sha256'],'review_sha256':review_pin,
             'packet_sha256':row['packet_sha256'],'queue_revision':request.revision,'synthetic_demo':False,
             'files_sha256':{name:digest(raw) for name,raw in files.items()},
             'publication_eligible':False,'youtube_uploaded':False,'studio_upload_authorized':False,
             'reviewer_identity_verified':False,'claims_independently_verified':False,'rights_legally_certified':False,
             'owner_decisions_self_attested':True,'privacy':'LOCAL_FILE_ONLY'}
    files['handoff.json']=encode(receipt)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for name,raw in files.items():z.writestr(name,raw)
    if current(db,pin,request.revision,review_pin)!=before:raise ValueError('review changed')
    return out.getvalue()
