import os,re,math
from collections import defaultdict
from functools import lru_cache
import numpy as np

def tokens(s): return re.findall(r"[^\W_]+",s.lower())

def glove(docs,dim,window,epochs):
    vocab=sorted(set(sum(docs,[]))); ix={w:i for i,w in enumerate(vocab)}; co=defaultdict(float)
    for d in docs:
        for i,w in enumerate(d):
            for j in range(max(0,i-window),min(len(d),i+window+1)):
                if j!=i: co[ix[w],ix[d[j]]]+=1/abs(i-j)
    if not co: raise ValueError('Need adjacent tokens')
    a,b=np.array(list(co)).T; count=np.array(list(co.values())); weights=np.minimum((count/10)**.75,1); target=np.log(count)
    rng=np.random.default_rng(7); w=rng.normal(0,.1,(len(ix),dim)); c=rng.normal(0,.1,w.shape); u=np.zeros(len(ix)); v=u.copy(); losses=[]; accum=[np.ones_like(x) for x in (w,c,u,v)]
    for _ in range(epochs):
        err=np.einsum('ij,ij->i',w[a],c[b])+u[a]+v[b]-target; losses.append(float(np.mean(weights*err**2))); d=2*weights*err
        grads=[np.zeros_like(x) for x in (w,c,u,v)]
        for g,ind,val in zip(grads,(a,b,a,b),(d[:,None]*c[b],d[:,None]*w[a],d,d)): np.add.at(g,ind,val)
        for x,g,h in zip((w,c,u,v),grads,accum): h+=g*g; x-=.08*g/np.sqrt(h)
    return vocab,w+c,losses

def train(docs,kind,dim,window,epochs,query,sg):
    from gensim.models import Word2Vec,FastText
    ds=[tokens(d) for d in docs]; t=sum(ds,[])
    if len(set(t))<2 or len(t)>7000 or not any(len(d)>1 for d in ds): raise ValueError('Provide 2 distinct terms in at least one multiword line; cap 7,000 tokens')
    losses=[]; oov=False
    if kind=='glove': vocab,vec,losses=glove(ds,dim,window,epochs); lookup=dict(zip(vocab,vec)); use=query if query in lookup else vocab[0]; target=lookup[use]
    else:
        cls=FastText if kind=='fasttext' else Word2Vec
        kw={'bucket':20000,'min_n':3,'max_n':6} if kind=='fasttext' else {}
        m=cls(sentences=ds,vector_size=dim,window=window,epochs=epochs,min_count=1,workers=1,seed=7,sg=sg,negative=5,sample=0,**kw); vocab=m.wv.index_to_key; vec=m.wv.vectors; use=query or vocab[0]
        oov=use not in m.wv.key_to_index
        if oov and kind!='fasttext': use=vocab[0]; oov=False
        target=m.wv[use]
    sims=(vec@target)/np.maximum(np.linalg.norm(vec,axis=1)*np.linalg.norm(target),1e-10)
    neighbors=[[vocab[i],float(sims[i])] for i in np.argsort(-sims) if vocab[i]!=use][:12]
    from sklearn.decomposition import PCA
    limit=min(38,len(vocab)); ix=[int(i) for i in np.argsort(-sims)[:limit]]; pca=PCA(n_components=min(3,limit,dim)); coords=pca.fit_transform(vec[ix]); projection=[{"word":vocab[i],"xyz":np.pad(co,(0,3-len(co))).tolist()} for i,co in zip(ix,coords)]
    return {'engine':kind,'projection':projection,'query':use,'oov':oov,'vector':target.tolist(),'neighbors':neighbors,'loss':losses,'vocabulary':len(vocab),'tokens':len(t),'dimensions':dim,'epochs':epochs}

@lru_cache(maxsize=1)
def load_bert():
    from transformers import AutoTokenizer,AutoModel
    import torch
    torch.set_num_threads(2)
    path=os.environ.get('NLP_BERT_PATH')
    if not path: raise ValueError('Set NLP_BERT_PATH to a local safetensors BERT checkpoint')
    return AutoTokenizer.from_pretrained(path,local_files_only=True),AutoModel.from_pretrained(path,local_files_only=True,attn_implementation='eager',use_safetensors=True).eval()

def bert(text,layer,head):
    import torch
    tok,model=load_bert(); data=tok(text,return_tensors='pt',truncation=True,max_length=40)
    with torch.inference_mode(): out=model(**data,output_attentions=True,output_hidden_states=True)
    layer=min(layer,len(out.attentions)-1); head=min(head,out.attentions[layer].shape[1]-1)
    return {'engine':model.config.name_or_path.split('/')[-1],'tokens':tok.convert_ids_to_tokens(data['input_ids'][0]),'attention':out.attentions[layer][0,head].tolist(),'layers':len(out.attentions),'heads':out.attentions[0].shape[1],'layer':layer,'head':head,'dimensions':out.last_hidden_state.shape[-1],'hidden':out.hidden_states[layer+1][0,:,:8].tolist()}

@lru_cache(maxsize=1)
def chat_local():
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM
    torch.set_num_threads(2); path=os.environ['NLP_CHAT_PATH']; tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    m=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,use_safetensors=True,dtype=torch.bfloat16).eval()
    return tok,m

def generate(provider,messages):
    if provider=='builtin':
        import torch
        tok,m=chat_local(); enc=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True); d=tok(enc,return_tensors='pt',truncation=True,max_length=1300)
        with torch.inference_mode(): y=m.generate(**d,max_new_tokens=95,do_sample=False,repetition_penalty=1.13,no_repeat_ngram_size=5,pad_token_id=tok.eos_token_id)
        return tok.decode(y[0,d['input_ids'].shape[1]:],skip_special_tokens=True), 'SmolLM2-135M-Instruct'
    import urllib.request,json
    prefix='NLP_LOCAL' if provider=='local' else 'NLP_EXTERNAL'
    url=os.environ[prefix+'_URL'].rstrip('/')+'/chat/completions'; model=os.environ[prefix+'_MODEL']; key=os.environ.get(prefix+'_KEY','')
    req=urllib.request.Request(url,data=json.dumps({'model':model,'messages':messages,'max_tokens':280,'temperature':.2}).encode(),headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+key} if key else {})})
    with urllib.request.urlopen(req,timeout=35) as r: data=json.loads(r.read(500000))
    return data['choices'][0]['message']['content'],model

@lru_cache(maxsize=1)
def camel_analyzer():
    # Real optional CAMeL Tools morphology; normal operation never downloads models by a user request.
    try: from camel_tools.morphology.database import MorphologyDB; from camel_tools.morphology.analyzer import Analyzer
    except ImportError: raise ValueError('Install CAMeL Tools and its morphology DB first') from None
    try: a=Analyzer(MorphologyDB.builtin_db('calima-msa-r13'),backoff='NONE')
    except (OSError,ValueError): raise ValueError('CAMeL morphology database not installed') from None
    return a

def arabic(text):
    a=camel_analyzer()
    words=re.findall(r'[\u0621-\u064a\u064b-\u065f]+',text)[:12]; return {'engine':'CAMeL calima-msa-r13','words':[{'word':w,'analysis_count':len(rows),'alternatives':[{k:r.get(k,'') for k in ('diac','lex','root','pos','bw','gloss')} for r in rows[:8]]} for w in words if (rows:=a.analyze(w)) is not None]}
