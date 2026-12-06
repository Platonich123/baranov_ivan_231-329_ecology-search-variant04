from common import *
from preprocessing import terms,normalize
from collections import Counter,defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans,AgglomerativeClustering
from sklearn.metrics import silhouette_score,adjusted_rand_score
import joblib
def sentences(s):return [terms(x) for x in re.split(r'(?<=[.!?])\s+|\n',s) if x.strip()]
def candidates(s):return {tuple(ws[i:i+n]) for ws in sentences(s) for n in (1,2,3) for i in range(len(ws)-n+1) if all(w not in STOP and any(c.isalpha() for c in w) for w in ws[i:i+n])}
def body(text):
 return re.split(r'(?:^|(?<=[.!?])\s+|\n)\s*(?:ключевые слова|keywords)\s*:',text,maxsplit=1,flags=re.I)[0].strip()
def textrank(s,window):
 graph=defaultdict(Counter)
 for ws in sentences(s):
  for i,w in enumerate(ws):
   if w in STOP:continue
   graph[w]
   for v in ws[i+1:i+window+1]:
    if v not in STOP and v!=w:graph[w][v]+=1;graph[v][w]+=1
 n=len(graph)
 if not n:return {}
 scores={w:1/n for w in graph}
 for _ in range(100):
  dangling=sum(scores[w] for w in graph if not graph[w])/n;new={w:.15/n+.85*(dangling+sum(scores[v]*weight/sum(graph[v].values()) for v,weight in graph[w].items())) for w in graph}
  if sum(abs(new[w]-scores[w]) for w in graph)<1e-8:return new
  scores=new
 return scores
def extract(s,score,average):
 return sorted([(' '.join(p),sum(score.get(w,0) for w in p)/(len(p) if average else 1)) for p in candidates(s)],key=lambda x:(-x[1],x[0]))[:10]
def main():
 ds=corpus();assert len(ds)>=120;refs=load('keyphrases.json');assert len(refs)==10 and all(5<=len(v)<=10 for v in refs.values());texts=[d['title'].rstrip('.')+'. '+body(d['text']) for d in ds];df=Counter(w for s in texts for w in set(terms(s,remove=True)));out={};metrics=defaultdict(list)
 for d,s in zip(ds,texts):
  c=Counter(terms(s,remove=True));score={w:f*(math.log((len(ds)+1)/(df[w]+1))+1) for w,f in c.items()};r={'tfidf':extract(s,score,False)};r.update({f'textrank_{w}':extract(s,textrank(s,w),True) for w in (2,4,8)});out[d['doc_id']]=r
  if d['doc_id'] in refs:
   ref={' '.join(terms(x)) for x in refs[d['doc_id']]}
   for m,v in r.items():metrics[m].append(len(ref&{x[0] for x in v})/10)
 save('12_phrases.json',out);vectorizer=TfidfVectorizer(tokenizer=lambda s:terms(s,remove=True),token_pattern=None,lowercase=False,norm='l2');X=vectorizer.fit_transform(texts);dense=X.toarray();rows=[];best={};models={}
 for name in ['kmeans','agglomerative']:
  for k in (3,4,5):
   model=KMeans(n_clusters=k,random_state=42,n_init=10) if name=='kmeans' else AgglomerativeClustering(n_clusters=k,metric='cosine',linkage='average');labels=model.fit_predict(X if name=='kmeans' else dense);sil=silhouette_score(X,labels,metric='cosine');rows.append(dict(method=name,k=k,silhouette=sil));
   if name not in best or sil>best[name]['silhouette']:best[name]=dict(k=k,silhouette=sil,labels=labels);models[name]=model
 names=vectorizer.get_feature_names_out();catalog={}
 for name,b in best.items():
  labels=b['labels'];b['ARI']=adjusted_rand_score([d['topic'] for d in ds],labels);b['labels']=labels.tolist();catalog[name]=[dict(cluster=int(k),terms=names[np.asarray(X[labels==k].mean(axis=0)).ravel().argsort()[-10:][::-1]].tolist(),documents=[d['doc_id'] for d,l in zip(ds,labels) if l==k]) for k in sorted(set(labels))];joblib.dump(models[name],OUT/f'12_{name}.joblib')
 # Save vocabulary and IDF rather than a pickle containing a lambda.
 save('12_vectorizer.json',{'vocabulary':{w:int(i) for w,i in vectorizer.vocabulary_.items()},'idf':vectorizer.idf_.tolist()});result=dict(phrases={k:statistics.mean(v) for k,v in metrics.items()},settings=rows,selected=best,catalog=catalog);save('12_metrics.json',result);print(result['phrases'],rows,[(k,v['k'],v['ARI']) for k,v in best.items()])
if __name__=='__main__':main()
