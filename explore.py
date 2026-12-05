from time import perf_counter
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.metrics import classification_report,confusion_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import make_pipeline
from threading import BoundedSemaphore
r=APIRouter(prefix='/api/explore'); gate=BoundedSemaphore(2)
class Bench(BaseModel):
    algorithm:str=Field(pattern='^(nb|logistic|svm)$'); train:str=Field(max_length=12000); test:str=Field(max_length=6000); query:str=Field(max_length=1000); ngram:int=Field(default=1,ge=1,le=3)
def parse(s):
    data=[]
    for line in s.splitlines():
        if not line.strip(): continue
        label,sep,text=line.partition('|'); label=label.strip();text=text.strip()
        if not sep or not label or not text or len(label)>25: raise ValueError('Each nonempty line must be label | text; label ≤ 25 characters')
        data.append((label,text))
    return data
@r.post('/classify')
def classify(x:Bench):
    if not gate.acquire(False): raise HTTPException(429,'Bench busy')
    t=perf_counter()
    try:
        tr,te=parse(x.train),parse(x.test); labels=sorted({a for a,_ in tr}); normal=lambda s:' '.join(s.casefold().split())
        if not 4<=len(tr)<=120 or not 2<=len(te)<=70 or not 2<=len(labels)<=8: raise ValueError('Training requires 4–120 rows and 2–8 classes; test requires 2–70 rows')
        if {normal(s) for _,s in tr}&{normal(s) for _,s in te}: raise ValueError('Exact test documents must not appear in training')
        if not {a for a,_ in te}<=set(labels): raise ValueError('Test labels must exist in training')
        clf={'nb':MultinomialNB(),'logistic':LogisticRegression(max_iter=300),'svm':LinearSVC(random_state=0)}[x.algorithm]; pipe=make_pipeline(TfidfVectorizer(ngram_range=(1,x.ngram),max_features=4000),clf)
        pipe.fit([s for _,s in tr],[a for a,_ in tr]); pred=pipe.predict([s for _,s in te]); out=classification_report([a for a,_ in te],pred,labels=labels,output_dict=True,zero_division=0)
        q=pipe.predict([x.query])[0] if x.query.strip() else None; prob=dict(zip(clf.classes_.tolist(),pipe.predict_proba([x.query])[0].tolist())) if q and hasattr(clf,'predict_proba') else None
        return {'source':'scikit-learn','algorithm':x.algorithm,'train_n':len(tr),'test_n':len(te),'labels':labels,'confusion':confusion_matrix([a for a,_ in te],pred,labels=labels).tolist(),'metrics':[{'label':a,**out[a]} for a in labels],'accuracy':out['accuracy'],'prediction':q,'probabilities':prob,'ms':round((perf_counter()-t)*1000,2)}
    except ValueError as e: raise HTTPException(422,str(e)) from None
    finally: gate.release()
