"""Owner-entered ledger and hardware quotes, never inferred from views.

Existing canonical revenue_entries table remains authoritative. Actual authorized
payout ingestion is a separate external gate; this route cannot assert it.
All amounts are integer minor units; no automatic exchange-rate conversion.
"""
from __future__ import annotations
import uuid
from datetime import date, datetime, timezone
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from . import db


class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,str_strip_whitespace=True)


def day(value):
    return date.fromisoformat(value)


def stamp(value):
    return day(value).isoformat()+'T00:00:00+00:00'


def now():return datetime.now(timezone.utc).isoformat(timespec='microseconds')


class Entry(Strict):
    period_start:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    period_end:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    currency:str=Field(pattern=r'^[A-Z]{3}$')
    amount_minor_units:int=Field(gt=0,le=10**12)
    kind:Literal['EARNED_REVENUE','EXPENSE','RESERVE','SAVINGS_TRANSFER']
    basis:Literal['OWNER_ENTERED_ACTUAL','ESTIMATE_SCENARIO']
    source_reference:str=Field(min_length=3,max_length=200)
    note:str=Field(min_length=3,max_length=500)

    @model_validator(mode='after')
    def valid_dates(self):
        if day(self.period_start)>day(self.period_end):raise ValueError('Period start must not follow end')
        if self.basis=='OWNER_ENTERED_ACTUAL' and day(self.period_end)>datetime.now(timezone.utc).date():raise ValueError('Actual entry cannot have a future period')
        return self


class Quote(Strict):
    currency:str=Field(pattern=r'^[A-Z]{3}$')
    amount_minor_units:int=Field(gt=0,le=10**12)
    quote_date:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    source_reference:str=Field(min_length=3,max_length=200)
    note:str=Field(min_length=3,max_length=500)

    @model_validator(mode='after')
    def valid_date(self):
        if day(self.quote_date)>datetime.now(timezone.utc).date():raise ValueError('Quote date cannot be future')
        return self


def channel(c,channel_id):
    if not db.one(c,'SELECT channel_id FROM channels WHERE channel_id=?',(channel_id,)):
        raise HTTPException(404,'Channel not found')


def summary(entries,quotes):
    currencies=sorted({r['currency'] for r in entries+quotes})
    out={}
    kinds=('EARNED_REVENUE','EXPENSE','RESERVE','SAVINGS_TRANSFER')
    for currency in currencies:
        rows=[r for r in entries if r['currency']==currency]
        actual=[r for r in rows if r['basis'] in ('OWNER_ENTERED_ACTUAL','ACTUAL_AUTHORIZED')]
        scenario=[r for r in rows if r['basis']=='ESTIMATE_SCENARIO']
        def aggregate(items):
            # Older adjustments and signed rows have no defined interpretation in
            # this operator flow. Expose them, block totals rather than guess.
            if any(r['kind'] not in kinds or type(r['amount_minor_units']) is not int or r['amount_minor_units']<=0 for r in items):return None
            if not items:return None
            t={k:sum(r['amount_minor_units'] for r in items if r['kind']==k) for k in kinds}
            t['NET_AFTER_EXPENSE_RESERVE']=t['EARNED_REVENUE']-t['EXPENSE']-t['RESERVE']
            t['UNALLOCATED_AFTER_TRANSFERS']=t['NET_AFTER_EXPENSE_RESERVE']-t['SAVINGS_TRANSFER']
            return t
        a=aggregate(actual);s=aggregate(scenario)
        latest=next((r for r in quotes if r['currency']==currency),None)
        # No savings observation is not a verified zero bank balance.
        saved=a['SAVINGS_TRANSFER'] if a is not None and any(r['kind']=='SAVINGS_TRANSFER' for r in actual) else None
        out[currency]={'actual_entry_count':len(actual),'scenario_entry_count':len(scenario),'recorded_actual_totals':a,
            'scenario_totals':s,'actual_status':'NO_RECORDS' if not actual else 'RECONCILIATION_REQUIRED' if a is None else 'RECORDED_NOT_BANK_VERIFIED',
            'recorded_savings_transfer_minor_units':saved,'latest_owner_quote':latest,
            'recorded_shortfall_minor_units':max(0,latest['amount_minor_units']-saved) if latest and saved is not None else None,
            'currency_conversion_performed':False}
    return {'currencies':out,'entries':entries,'quotes':quotes,'inferred_earnings':False,'bank_balance_verified':False,'authorized_revenue_import_performed':False}


def register_finance(app):
    @app.get('/api/channels/{channel_id}/finance')
    def get_finance(channel_id:str):
        with db.read() as c:
            channel(c,channel_id)
            entries=db.many(c,'SELECT * FROM revenue_entries WHERE channel_id=? ORDER BY period_start,created_at,ledger_entry_id',(channel_id,))
            quotes=db.many(c,'SELECT * FROM launch_hardware_quotes WHERE channel_id=? ORDER BY quote_date DESC,created_at DESC,quote_id DESC',(channel_id,))
        return summary(entries,quotes)

    @app.post('/api/channels/{channel_id}/finance/entries')
    def add_entry(channel_id:str,b:Entry):
        row={**b.model_dump(),'period_start':stamp(b.period_start),'period_end':stamp(b.period_end),'channel_id':channel_id}
        with db.transaction() as c:
            channel(c,channel_id)
            old=db.many(c,'SELECT * FROM revenue_entries WHERE channel_id=? AND currency=? AND kind=? AND basis=? AND source_reference=?',(channel_id,b.currency,b.kind,b.basis,b.source_reference))
            if old:
                if len(old)!=1 or any(old[0][key]!=val for key,val in row.items()):raise HTTPException(409,'Reference already recorded with different data; reconcile manually')
                return {'ledger_entry_id':old[0]['ledger_entry_id'],'already_exists':True,'basis':b.basis}
            ident=str(uuid.uuid4())
            c.execute('INSERT INTO revenue_entries(ledger_entry_id,channel_id,period_start,period_end,currency,amount_minor_units,kind,basis,source_reference,note,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(ident,channel_id,row['period_start'],row['period_end'],b.currency,b.amount_minor_units,b.kind,b.basis,b.source_reference,b.note,now()))
        return {'ledger_entry_id':ident,'already_exists':False,'basis':b.basis}

    @app.post('/api/channels/{channel_id}/finance/quotes')
    def add_quote(channel_id:str,b:Quote):
        with db.transaction() as c:
            channel(c,channel_id)
            old=db.one(c,'SELECT * FROM launch_hardware_quotes WHERE channel_id=? AND currency=? AND source_reference=?',(channel_id,b.currency,b.source_reference))
            if old:
                if any(old[key]!=val for key,val in b.model_dump().items()):raise HTTPException(409,'Quote reference already recorded with different data; use a new reference')
                return {'quote_id':old['quote_id'],'already_exists':True}
            ident=str(uuid.uuid4())
            c.execute('INSERT INTO launch_hardware_quotes VALUES (?,?,?,?,?,?,?,?)',(ident,channel_id,b.currency,b.amount_minor_units,b.quote_date,b.source_reference,b.note,now()))
        return {'quote_id':ident,'already_exists':False}
