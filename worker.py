import json, sys
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer

def run(docs, mode):
    if mode=='tokens':
        analyze=CountVectorizer().build_analyzer()
        return {'tokens':[analyze(s) for s in docs]}
    v=TfidfVectorizer() if mode=='tfidf' else CountVectorizer()
    x=v.fit_transform(docs)
    return {'terms':v.get_feature_names_out().tolist(),'matrix':x.toarray().tolist(),**({'idf':v.idf_.tolist()} if mode=='tfidf' else {})}

if __name__=='__main__':
    payload=json.load(sys.stdin)
    try: print(json.dumps(run(payload['docs'],payload['mode'])))
    except ValueError: print(json.dumps({'error':'No vocabulary: enter words with at least two alphanumeric characters.'}))
