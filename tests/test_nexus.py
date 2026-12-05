import math,os,time,uuid
import pytest
from fastapi.testclient import TestClient
import engines,nexus,server

@pytest.fixture
def clients(tmp_path,monkeypatch):
 monkeypatch.setattr(nexus,'DB',str(tmp_path/'nexus.db'));monkeypatch.setattr(nexus,'HOST','presenter-test-key');monkeypatch.setattr(nexus,'SECURE',False)
 return [TestClient(server.app) for _ in range(4)]

def test_identity_competition_storage_and_access(clients):
 h,a,b,c=clients; prefix='/api/nexus/'
 for client,name,key in [(h,'Teacher','presenter-test-key'),(a,'Phone-A',''),(b,'Phone-B',''),(c,'Outsider','')]:
  assert client.post(prefix+'register',json={'name':name,'password':'teaching-only123','presenter_key':key}).status_code==200
 assert a.post(prefix+'arenas',json={'title':'NLP match','mode':'teams'}).status_code==403
 assert a.post(prefix+'logout',json={}).is_success
 assert a.get(prefix+'projects').status_code==401
 assert a.post(prefix+'login',json={'name':'Phone-A','password':'teaching-only123'}).is_success
 p=a.post(prefix+'projects',json={'title':'Student experiment','payload':{'engine':'glove','loss':[2,1]}}).json()['id']
 assert b.get(prefix+'projects').json()==[]
 assert b.post(prefix+'projects',json={'id':p,'title':'Other','payload':{}}).status_code==404
 code=h.post(prefix+'arenas',json={'title':'NLP match','mode':'teams'}).json()['code']; u=prefix+'arenas/'+code
 for client,team in [(a,'A'),(b,'B')]: assert client.post(u+'/join',json={'team':team}).is_success
 assert a.post(u+'/share',json={'project':p}).is_success
 assert c.get(u+'/shared/'+p).status_code==403
 assert b.get(u+'/shared/'+p).json()['payload']['loss']==[2,1]
 base={'prompt':'Which method stores local order?','choices':['BoW','Bigram'],'correct':1,'seconds':10,'explanation':'adjacent sequence'}
 assert b.post(u+'/round',json=base).status_code==403
 q=h.post(u+'/round',json=base).json()['round']
 assert 'correct' not in a.get(u).json()['round']
 for client,choice in [(a,1),(b,0)]: assert client.post(u+'/vote',json={'round':q,'choice':choice}).is_success
 assert a.post(u+'/vote',json={'round':q,'choice':1}).status_code==409
 assert h.get(u).json()['round']['count']==2
 with nexus.db() as con: con.execute('UPDATE rounds SET deadline=? WHERE id=?',(int(time.time())-1,q))
 board=h.get(u).json(); assert board['round']['correct']==1 and board['leaderboard'][0]['score']==100 and board['leaderboard'][0]['badge']=='FIRST LIGHT'
 assert board['leaderboard'][1]['score']==0 and h.get('/api/qr',params={'value':'https://example.org/#arena-live/'+code}).is_success

@pytest.mark.parametrize('eng',['word2vec','glove','fasttext'])
def test_embeddings(eng):
 text=['language model learns words','language model learns context','word vector represents words']*12
 r=engines.train(text,eng,12,2,28,'models' if eng=='fasttext' else 'model',1)
 assert len(r['vector'])==12 and r['neighbors'] and all(math.isfinite(x) for x in r['vector'])
 if eng=='glove': assert r['loss'][-1]<r['loss'][0]
 if eng=='fasttext': assert r['oov']
 if eng=='word2vec': assert engines.train(text,eng,12,2,12,'model',0)['neighbors']

def test_real_bert():
 if not os.getenv('NLP_BERT_PATH'): pytest.skip('Local checkpoint missing')
 a=engines.bert('The bank approved a loan.',0,0); b=engines.bert('The bank of the river.',1,1)
 assert a['tokens'][2]=='bank' and b['tokens'][2]=='bank' and a['hidden'][2]!=b['hidden'][2]
 assert all(abs(sum(row)-1)<1e-6 for row in a['attention'])

def test_real_arabic():
 try:r=engines.arabic('يكتبون الدرس')
 except ValueError: pytest.skip('CAMeL database or package unavailable')
 assert r['words'][0]['analysis_count']>0 and any('ك.ت.ب'==v['root'] for v in r['words'][0]['alternatives'])

@pytest.mark.parametrize('role',[*nexus.ROLES,'crew'])
def test_local_agent(role):
 if not os.getenv('NLP_CHAT_PATH'): pytest.skip('Local generation checkpoint missing')
 c=TestClient(server.app); r=c.post('/api/nexus/agent',json={'role':role,'provider':'builtin','task':'Explain how token counts work.','corpus':'language models learn language'}); assert r.is_success,r.text
 steps=r.json()['steps'];assert len(steps)==(3 if role=='crew' else 1) and all(s['answer'] and s['tool_result'] and s['model']=='SmolLM2-135M-Instruct' for s in steps)

def test_external_consent(monkeypatch):
 monkeypatch.setenv('NLP_EXTERNAL_URL','https://example.org/v1');c=TestClient(server.app)
 assert c.post('/api/nexus/agent',json={'role':'tutor','provider':'external','task':'Explain text','consent':False}).status_code==400
