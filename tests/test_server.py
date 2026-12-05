import math
from fastapi.testclient import TestClient
import server
from worker import run
client=TestClient(server.app)
D=['الذكاء الاصطناعي مفيد','التعلم العميق جزء من الذكاء الاصطناعي']

def test_tfidf():
 result=run(D,'tfidf'); j=result['terms'].index('مفيد'); k=result['terms'].index('الذكاء'); w=1+math.log(3/2)
 assert math.isclose(result['idf'][j],w)
 assert result['idf'][k]==1
 assert math.isclose(result['matrix'][0][j],w/math.sqrt(2+w*w))
 assert all(math.isclose(math.hypot(*row),1) for row in result['matrix'])

def test_worker_api_and_errors():
 assert client.get('/api/health').json()['ok']
 r=client.post('/api/python',json={'docs':D,'mode':'tfidf'}); assert r.status_code==200 and r.json()==run(D,'tfidf')
 assert client.post('/api/python',json={'docs':['a'],'mode':'tfidf'}).status_code==422
 assert client.post('/api/python',json={'docs':['a'*501],'mode':'bow'}).status_code==422
 assert client.post('/api/python',json={'docs':D,'mode':'eval'}).status_code==422
 assert client.post('/api/python',content='x').status_code==415

def test_classroom_privacy_and_limits(monkeypatch):
 monkeypatch.setattr(server,'ADMIN','test-room-secret')
 assert client.post('/api/session',json={}).status_code==403
 room=client.post('/api/session',json={},headers={'x-host-key':'test-room-secret'}).json(); url='/api/session/'+room['code']; auth={'x-room-key':room['host']}
 data={'text':'Test question','options':['A','B'],'correct':1,'seconds':10}
 assert client.post(url+'/question',json=data).status_code==403
 q=client.post(url+'/question',json=data,headers=auth).json()['id']
 assert 'correct' not in client.get(url).json()['question']
 vote={'student':'a'*32,'choice':1,'question_id':q}
 assert client.post(url+'/answer',json=vote).is_success
 assert client.post(url+'/answer',json={**vote,'choice':0}).is_success
 assert client.get(url,headers=auth).json()['question']['tally']==[0,1]
 client.post(url+'/question',json=data,headers=auth)
 assert client.post(url+'/answer',json=vote).status_code==409
 assert client.get('/api/qr',params={'value':'http://localhost:8000/#students/'+room['code']}).content.startswith(b'\x89PNG')

def test_assets():
 for path in ['/', '/app.js','/manifest.webmanifest','/owner.jpg','/sw.js','/icon-192.png','/icon-512.png']:
  assert client.get(path).is_success
