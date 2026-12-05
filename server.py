from pathlib import Path
from threading import Lock, BoundedSemaphore
from time import time
import os, sys, json, secrets, hmac, subprocess, io
import qrcode
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT=Path(__file__).resolve().parent
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
lock=Lock(); workers=BoundedSemaphore(2); rooms={}
ADMIN=os.environ.get('NLP_HOST_KEY','')
@app.middleware('http')
async def safety(request, call_next):
    if request.method=='POST':
        try: size=int(request.headers.get('content-length','-1'))
        except ValueError: size=-1
        if not 0<=size<=120000: return Response(status_code=413)
        if not request.headers.get('content-type','').startswith('application/json'): return Response(status_code=415)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Permissions-Policy']='camera=(), geolocation=()'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; connect-src 'self' wss: ws:"
    if request.url.path=='/python-frame.html': response.headers['Content-Security-Policy']="default-src 'none'; script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; worker-src blob:; connect-src https://cdn.jsdelivr.net; frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
    elif request.url.path in ('/','/index.html'): response.headers['Content-Security-Policy']+="; frame-src 'self' https://www.youtube-nocookie.com"
    if request.url.path in ('/','/index.html','/sw.js'): response.headers['Cache-Control']='no-cache, must-revalidate'
    if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    return response

@app.get('/api/health')
def health(): return {'ok':True,'app':'NLP UNIVERSE'}

class Lab(BaseModel):
    docs:list[str]=Field(min_length=1,max_length=12)
    mode:str=Field(pattern='^(tfidf|bow|tokens)$')
@app.post('/api/python')
def lab(data:Lab):
    if any(len(s)>500 for s in data.docs): raise HTTPException(422,'Maximum 500 characters per document')
    if not workers.acquire(blocking=False): raise HTTPException(429,'Lab busy; retry shortly')
    try:
        env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
        p=subprocess.run([sys.executable,'-I',str(ROOT/'worker.py')],input=data.model_dump_json(),text=True,encoding='utf-8',capture_output=True,timeout=12,cwd=ROOT,env=env)
        if p.returncode: raise HTTPException(500,'Python worker unavailable')
        result=json.loads(p.stdout)
        if 'error' in result: raise HTTPException(422,result['error'])
        return result
    except subprocess.TimeoutExpired: raise HTTPException(504,'Python worker timed out')
    finally: workers.release()

@app.post('/api/session')
def create(request:Request):
    key=request.headers.get('x-host-key','')
    if ADMIN and not hmac.compare_digest(key.encode(),ADMIN.encode()): raise HTTPException(403,'Invalid presenter key')
    with lock:
        for code in list(rooms):
            if rooms[code]['expires']<=time(): del rooms[code]
        if len(rooms)>=32: raise HTTPException(429,'Room limit')
        while True:
            code=str(secrets.randbelow(900000)+100000)
            if code not in rooms: break
        token=secrets.token_urlsafe(24)
        rooms[code]={'host':token,'expires':time()+7200,'question':None,'answers':{},'seq':0}
        return {'code':code,'host':token}

def room(code):
    r=rooms.get(code)
    if not r or r['expires']<=time(): raise HTTPException(404,'Session not active')
    return r

class Question(BaseModel):
    text:str=Field(min_length=1,max_length=300)
    options:list[str]=Field(min_length=2,max_length=4)
    correct:int=Field(ge=0,le=3)
    seconds:int=Field(ge=10,le=300)
@app.post('/api/session/{code}/question')
def question(code:str,data:Question,request:Request):
    with lock:
        r=room(code)
        if not hmac.compare_digest(r['host'].encode(),request.headers.get('x-room-key','').encode()): raise HTTPException(403,'Presenter only')
        if data.correct>=len(data.options) or any(not x.strip() or len(x)>100 for x in data.options): raise HTTPException(422,'Invalid options')
        r['seq']+=1; r['question']={**data.model_dump(exclude={'seconds'}),'id':r['seq'],'until':time()+data.seconds}; r['answers']={}
        return {'id':r['seq']}

class Answer(BaseModel):
    student:str=Field(pattern='^[0-9a-f-]{32,36}$')
    choice:int=Field(ge=0,le=3)
    question_id:int
@app.post('/api/session/{code}/answer')
def answer(code:str,data:Answer):
    with lock:
        r=room(code); q=r['question']
        if not q or q['id']!=data.question_id or q['until']<=time(): raise HTTPException(409,'Question closed')
        if data.choice>=len(q['options']): raise HTTPException(422,'Invalid choice')
        if data.student not in r['answers'] and len(r['answers'])>=150: raise HTTPException(429,'Room full')
        r['answers'].setdefault(data.student,data.choice)
        return {'accepted':True}

@app.get('/api/session/{code}')
def status(code:str,request:Request):
    with lock:
        r=room(code); q=r['question']; host=hmac.compare_digest(r['host'].encode(),request.headers.get('x-room-key','').encode())
        if q is None: return {'question':None}
        seconds=max(0,round(q['until']-time()+0.49)); visible={k:v for k,v in q.items() if k not in ('until','correct')}; visible['seconds']=seconds
        if host or not seconds:
            visible['tally']=[list(r['answers'].values()).count(i) for i in range(len(q['options']))]; visible['correct']=q['correct']
        return {'question':visible}

@app.get('/api/qr')
def qr(value:str):
    if not 1<=len(value)<=400 or not value.startswith(('http://','https://')): raise HTTPException(422,'Invalid URL')
    image=qrcode.make(value,box_size=5); b=io.BytesIO(); image.save(b,format='PNG')
    return Response(b.getvalue(),media_type='image/png')

from nexus import r as nexus_router
app.include_router(nexus_router)
from explore import r as explore_router
app.include_router(explore_router)
from research_center import r as research_router
app.include_router(research_router)
from academy_api import r as academy_router
app.include_router(academy_router)
app.mount('/',StaticFiles(directory=ROOT/'public',html=True),name='web')
