from fastapi import FastAPI, Header, HTTPException
from datetime import datetime,timezone
from uuid import uuid4
import json, hashlib
import logging
import sqlite3
from contextlib import asynccontextmanager
from backend.models import InstagramPayload,WebsitePayload
from backend.database import connect,init_db
from agents.qualifier import redact
from agents.service import qualify_with_retry
from agents.actions import route

logger=logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield
app=FastAPI(title='Prewise Lead Automation',version='0.1.0',lifespan=lifespan)
def now(): return datetime.now(timezone.utc).isoformat()
def asdict(row):
    d=dict(row); d['fields']=json.loads(d['fields']) if d.get('fields') else {}; return d
def create(source,text,supplied,idem):
    try:
        q=qualify_with_retry(text,supplied)
    except Exception as exc:
        # Never include the raw lead content in logs or error queue details.
        logger.error('Lead qualification failed (%s)',type(exc).__name__)
        try:
            from backend.database import record_error
            record_error(None,f'qualification:{type(exc).__name__}')
        except Exception:
            logger.error('Could not persist qualification error')
        raise HTTPException(503,'Lead qualification temporarily unavailable') from exc
    identity=(q.fields.email or (supplied.get('phone') or '').strip() or (supplied.get('username') or '').strip().lower())
    identity=identity.lower() if identity else None
    key=idem or hashlib.sha256((source+'|'+text.strip().lower()).encode()).hexdigest()
    try:
        with connect() as db:
            existing=db.execute('SELECT * FROM leads WHERE idem_key=? OR (? IS NOT NULL AND identity=?)',(key,identity,identity)).fetchone()
            if existing: return asdict(existing)
            status,action=route(q); lid=str(uuid4()); ts=now()
            db.execute('INSERT INTO leads VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(lid,source,identity,key,redact(text),q.fields.model_dump_json(),q.score,q.classification.value,q.explanation,q.confidence,status,None,ts,ts))
            db.execute('INSERT INTO activity(lead_id,kind,detail,created_at) VALUES(?,?,?,?)',(lid,'ROUTED',action,ts))
            db.execute('INSERT INTO activity(lead_id,kind,detail,created_at) VALUES(?,?,?,?)',(lid,'CAPTURED',f'Captured via {source}; raw content masked in logs.',ts))
            return asdict(db.execute('SELECT * FROM leads WHERE id=?',(lid,)).fetchone())
    except sqlite3.IntegrityError:
        # Concurrent duplicate webhook: resolve the winner and return it idempotently.
        with connect() as db:
            existing=db.execute('SELECT * FROM leads WHERE idem_key=? OR (? IS NOT NULL AND identity=?)',(key,identity,identity)).fetchone()
            if existing: return asdict(existing)
        raise HTTPException(409,'Conflicting duplicate lead')
    except sqlite3.Error as exc:
        logger.error('Lead persistence failed (%s)',type(exc).__name__)
        try:
            from backend.database import record_error
            record_error(None,f'database:{type(exc).__name__}')
        except Exception:
            logger.error('Could not persist database error')
        raise HTTPException(503,'Lead storage temporarily unavailable') from exc
@app.get('/health')
def health(): return {'ok':True}
@app.post('/leads/instagram')
def instagram(p:InstagramPayload,idempotency_key:str|None=Header(default=None,alias='Idempotency-Key')):
    return create('instagram',p.text,{'username':p.username},idempotency_key or p.message_id)
@app.post('/leads/website')
def website(p:WebsitePayload,idempotency_key:str|None=Header(default=None,alias='Idempotency-Key')):
    return create('website',p.message,{'name':p.name,'email':p.email,'phone':p.phone,'company':p.company},idempotency_key or p.form_id)
@app.get('/leads')
def leads():
    with connect() as d: return [asdict(r) for r in d.execute('SELECT * FROM leads ORDER BY created_at DESC')]
@app.get('/errors')
def errors():
    with connect() as d: return [dict(r) for r in d.execute('SELECT id,lead_id,error,created_at,resolved FROM errors WHERE resolved=0 ORDER BY id DESC')]
@app.get('/leads/{lead_id}')
def lead(lead_id:str):
    with connect() as d:
        r=d.execute('SELECT * FROM leads WHERE id=?',(lead_id,)).fetchone()
        if not r: raise HTTPException(404,'Lead not found')
        x=asdict(r); x['activity']=[dict(a) for a in d.execute('SELECT kind,detail,created_at FROM activity WHERE lead_id=? ORDER BY id',(lead_id,))]; return x
@app.patch('/leads/{lead_id}/status')
def status(lead_id:str,new_status:str):
    allowed={'NEW':{'HUMAN_REVIEW','NURTURE','OPTED_OUT'},'HUMAN_REVIEW':{'NEW','NURTURE','OPTED_OUT'},'MEETING_SIMULATED':{'HUMAN_REVIEW','OPTED_OUT'},'FOLLOW_UP_QUEUED':{'HUMAN_REVIEW','OPTED_OUT'},'NURTURE':{'HUMAN_REVIEW','OPTED_OUT'},'OPTED_OUT':set(),'FAILED':{'HUMAN_REVIEW'}}
    with connect() as d:
        r=d.execute('SELECT status FROM leads WHERE id=?',(lead_id,)).fetchone()
        if not r: raise HTTPException(404,'Lead not found')
        if new_status not in allowed.get(r['status'],set()): raise HTTPException(409,'Invalid status transition')
        ts=now(); d.execute('UPDATE leads SET status=?,updated_at=? WHERE id=?',(new_status,ts,lead_id)); d.execute('INSERT INTO activity(lead_id,kind,detail,created_at) VALUES(?,?,?,?)',(lead_id,'STATUS_CHANGED',new_status,ts)); return {'id':lead_id,'status':new_status}
