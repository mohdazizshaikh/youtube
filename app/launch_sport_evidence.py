"""Calculate from an exact owner-transcribed, project-bound source version.

The input is a single JSON observation, not a remote feed or verified match.
Calculations do not confirm its authenticity, completeness or current status.
"""
from __future__ import annotations
import hashlib
import json


from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from . import db


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True)


class Observation(Strict):
    fixture_id: str = Field(min_length=2, max_length=100)
    season: int = Field(ge=1900, le=2100)
    match_date: str = Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    team: str = Field(min_length=2, max_length=80)
    opponent: str = Field(min_length=2, max_length=80)

    @model_validator(mode='after')
    def identity(self):
        d = date.fromisoformat(self.match_date)
        if not self.season <= d.year <= self.season + 1 or self.team.casefold() == self.opponent.casefold():
            raise ValueError('Distinct teams and match date within declared season or following year required')
        for x in (self.fixture_id, self.team, self.opponent):
            if any(ord(c) < 32 or ord(c) == 127 for c in x):
                raise ValueError('Control characters are not permitted')
        return self


class Cricket(Observation):
    sport: Literal['cricket']
    innings: int = Field(ge=1, le=4)
    runs: int = Field(ge=0, le=2000)
    wickets: int = Field(ge=0, le=10)
    overs: str = Field(pattern=r'^(0|[1-9][0-9]{0,2})\.[0-5]$')


class NFL(Observation):
    sport: Literal['nfl']
    quarter: int = Field(ge=1, le=4)
    clock: str = Field(pattern=r'^(0[0-9]|1[0-5]):[0-5][0-9]$')
    team_score: int = Field(ge=0, le=150)
    opponent_score: int = Field(ge=0, le=150)
    possession: Literal['team','opponent']
    down: int = Field(ge=1, le=4)
    yards_to_go: int = Field(ge=1, le=99)
    yards_to_opponent_goal: int = Field(ge=1, le=99)

    @model_validator(mode='after')
    def clock_distance(self):
        if self.clock > '15:00' or self.yards_to_go > self.yards_to_opponent_goal:
            raise ValueError('Regulation clock and distance to goal/first down must be consistent')
        return self


class CalculateIn(Strict):
    source_version_id: str = Field(min_length=1, max_length=100)
    source_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError('Duplicate source observation field')
        out[key] = value
    return out


def derive(excerpt: str, sport: str) -> dict:
    if not isinstance(excerpt,str) or len(excerpt) > 10000:
        raise ValueError('Bounded JSON observation required')
    raw=json.loads(excerpt,object_pairs_hook=_unique)
    cls={'cricket':Cricket,'nfl':NFL}.get(sport)
    if cls is None:
        raise ValueError('Unsupported project sport')
    obs=cls.model_validate(raw)
    base=f'{obs.team} vs {obs.opponent}, fixture {obs.fixture_id}, season {obs.season}, {obs.match_date}'
    if isinstance(obs,Cricket):
        overs, balls=map(int,obs.overs.split('.'))
        legal_balls=overs*6+balls
        rate=None if not legal_balls else str((Decimal(obs.runs*6)/Decimal(legal_balls)).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP))
        metrics={'legal_balls':legal_balls,'overs':obs.overs,'runs_per_six_legal_balls':rate}
        text=f'{base}: innings {obs.innings}, {obs.runs}/{obs.wickets} in {obs.overs} overs ({legal_balls} legal balls).'
        if rate is not None:text+=f' Calculated run rate: {rate} runs per six legal balls.'
        else:text+=' Run rate is undefined before a legal ball.'
    else:
        minute,second=map(int,obs.clock.split(':'))
        remaining=(4-obs.quarter)*900+minute*60+second
        margin=obs.team_score-obs.opponent_score
        possession=obs.team if obs.possession=='team' else obs.opponent
        metrics={'regulation_seconds_remaining':remaining,'team_score_margin':margin,'possession_team':possession,'down':obs.down,'yards_to_go':obs.yards_to_go,'yards_to_opponent_goal':obs.yards_to_opponent_goal}
        text=f'{base}: {obs.team_score}–{obs.opponent_score}, Q{obs.quarter} {obs.clock}, {remaining} regulation seconds remaining; {possession} possession, down {obs.down}, {obs.yards_to_go} yards to go, {obs.yards_to_opponent_goal} yards to opponent goal.'
    return {'schema':'VIRALOS_OWNER_SPORT_CALCULATION_V1','observation':obs.model_dump(),'metrics':metrics,
            'proposition':text,'source_transcription_verified':False,'claim_truth_verified':False,
            'human_review_required':True,'publication_eligible':False}


def register_sport_evidence(app):
    # Import lazily to use the existing project/source/claim model, not a parallel registry.
    from .main import from_project, _plan, must, now, j, uid

    def calculate(c,project_id,b):
        p=from_project(c,project_id)
        row=must(db.one(c,'SELECT sv.* FROM source_versions sv JOIN m1_project_sources ps ON ps.source_version_id=sv.source_version_id WHERE ps.project_id=? AND sv.source_version_id=?',(project_id,b.source_version_id)), 'Source is not bound to this project')
        excerpt=row['text_excerpt'] or ''
        digest=hashlib.sha256(excerpt.encode('utf8')).hexdigest()
        if digest!=b.source_sha256 or row['content_sha256']!=digest:
            raise HTTPException(409,'Source version hash mismatch')
        try:report=derive(excerpt,p['sport_id'])
        except (ValueError,TypeError,ValidationError) as exc:
            raise HTTPException(422,'Invalid structured observation: '+str(exc)[:600]) from exc
        return p,report,excerpt

    @app.get('/api/projects/{project_id}/sport-observations')
    def list_sources(project_id:str):
        with db.read() as c:
            from_project(c,project_id)
            sources=db.many(c,'SELECT sv.source_version_id,sv.content_sha256,s.canonical_url,s.original_publisher FROM source_versions sv JOIN m1_project_sources ps ON ps.source_version_id=sv.source_version_id JOIN sources s ON s.source_id=sv.source_id WHERE ps.project_id=? ORDER BY sv.retrieved_at DESC',(project_id,))
            records=db.many(c,'SELECT sc.*,cl.verification_status FROM launch_sport_calculations sc JOIN claims cl ON cl.claim_id=sc.claim_id WHERE sc.project_id=? ORDER BY sc.created_at',(project_id,))
        for row in records:row['calculation']=json.loads(row.pop('calculation_json'))
        return {'sources':sources,'calculations':records,'source_truth_verified':False}

    @app.post('/api/projects/{project_id}/sport-observations/preview')
    def preview(project_id:str,b:CalculateIn):
        with db.read() as c:
            _,report,_=calculate(c,project_id,b)
        return {**report,'source_version_id':b.source_version_id,'source_sha256':b.source_sha256}

    @app.post('/api/projects/{project_id}/sport-observations')
    def record(project_id:str,b:CalculateIn):
        with db.transaction() as c:
            p,report,excerpt=calculate(c,project_id,b)
            old=db.one(c,'SELECT * FROM launch_sport_calculations WHERE project_id=? AND source_version_id=?',(project_id,b.source_version_id))
            if old:
                if old['source_sha256']!=b.source_sha256 or json.loads(old['calculation_json'])!=report:
                    raise HTTPException(409,'Recorded calculation changed; attach a new source version')
                return {'calculation_id':old['calculation_id'],'claim_id':old['claim_id'],'already_exists':True,'publication_eligible':False}
            plan=_plan(c,p);claim_id=uid();calculation_id=uid();t=now()
            c.execute('INSERT INTO claims(claim_id,research_plan_id,proposition,claim_type,verification_status,created_at,updated_at) VALUES (?,?,?,?,?,?,?)',(claim_id,plan['research_plan_id'],report['proposition'],'FACT','UNREVIEWED',t,t))
            c.execute('INSERT INTO evidence_edges(evidence_edge_id,claim_id,source_version_id,relation,locator,excerpt_or_value,human_review_required) VALUES (?,?,?,?,?,?,?)',(uid(),claim_id,b.source_version_id,'SUPPORTS','Owner-transcribed structured observation; review original source and calculation',excerpt,1))
            c.execute('INSERT INTO launch_sport_calculations VALUES (?,?,?,?,?,?,?)',(calculation_id,project_id,b.source_version_id,b.source_sha256,claim_id,j(report),t))
        return {'calculation_id':calculation_id,'claim_id':claim_id,'already_exists':False,'verification_status':'UNREVIEWED','publication_eligible':False}
