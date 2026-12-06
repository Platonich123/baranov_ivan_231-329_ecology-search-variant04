from common import *
from preprocessing import terms
from collections import Counter
from itertools import product
class Field:
 def __init__(self,texts):
  self.tf={i:Counter(terms(s)) for i,s in texts.items()};self.df=Counter(w for c in self.tf.values() for w in c);self.dl={i:sum(c.values()) for i,c in self.tf.items()};self.avg=sum(self.dl.values())/len(texts) or 1;self.n=len(texts);self.vec={i:self.vector(c) for i,c in self.tf.items()}
 def vector(self,c):
  v={w:f*(math.log((self.n+1)/(self.df[w]+1))+1) for w,f in c.items() if w in self.df};norm=math.sqrt(sum(x*x for x in v.values())) or 1;return {w:x/norm for w,x in v.items()}
 def score(self,q,method,k,b):
  if method=='tfidf':
   v=self.vector(q);return {i:sum(x*d.get(w,0) for w,x in v.items()) for i,d in self.vec.items()}
  return {i:sum(math.log(1+(self.n-self.df[w]+.5)/(self.df[w]+.5))*c[w]*(k+1)/(c[w]+k*(1-b+b*self.dl[i]/self.avg)) for w in q if c[w]) for i,c in self.tf.items()}
def rank(q,body,title,method,k,b,weight):
 q=Counter(terms(q));s=body.score(q,method,k,b);t=title.score(q,method,k,b);return sorted([(i,v+weight*t[i]) for i,v in s.items() if v+weight*t[i]>0],key=lambda x:(-x[1],x[0]))
def main():
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--query')
 parser.add_argument('--method',choices=('tfidf','bm25'),default='bm25')
 parser.add_argument('--k1',type=float,choices=(.8,1.2,2),default=1.2)
 parser.add_argument('--b',type=float,choices=(0,.75,1),default=.75)
 parser.add_argument('--title-weight',type=int,choices=(0,1,2),default=1)
 args=parser.parse_args()
 ds=corpus()
 titles={d['doc_id']:d['title'] for d in ds}
 body=Field({d['doc_id']:d['text'] for d in ds});title=Field(titles)
 if args.query is not None:
  for doc_id,score in rank(args.query,body,title,args.method,args.k1,args.b,args.title_weight)[:10]:
   print(f'{doc_id} {score:.6f} {titles[doc_id]}')
  return
 qs=queries();dev=[q for q in qs if q['split']=='dev'];test=[q for q in qs if q['split']=='test'];rows=[]
 configs=[('tfidf',1.2,.75,w) for w in (0,1,2)]+[('bm25',k,b,w) for k,b,w in product((.8,1.2,2),(0,.75,1),(0,1,2))]
 for c in configs:
  m=evaluate(dev,lambda q:[i for i,s in rank(q,body,title,*c)]);rows.append(dict(config=c,dev=m))
 winners=[]
 for method in ('tfidf','bm25'):
  for weighted in (False,True):
   r=max((r for r in rows if r['config'][0]==method and bool(r['config'][3])==weighted),key=lambda r:r['dev']['nDCG']);c=r['config'];winners.append(dict(config=c,test=evaluate(test,lambda q:[i for i,s in rank(q,body,title,*c)]),examples=[{'query':q['query'],'top':rank(q['query'],body,title,*c)[:5]} for q in test]));print(c,winners[-1]['test'])
 d=max(ds,key=lambda d:len(tokens(d['text'])));q=' '.join(tokens(d['title'])[:3]);changes=[]
 for suffix in ('',' '+' '.join([q]*12),' '+('посторонняя информация '*150)):
  texts={x['doc_id']:x['text'] for x in ds};texts[d['doc_id']]+=suffix;f=Field(texts);r=rank(q,f,title,'bm25',1.2,.75,0);changes.append(dict(length=f.dl[d['doc_id']],position=next((j+1 for j,(i,s) in enumerate(r) if i==d['doc_id']),None),score=dict(r).get(d['doc_id'],0)))
 save('05_metrics.json',dict(settings=rows,final=winners,controlled=dict(doc_id=d['doc_id'],query=q,changes=changes)));save('05_statistics.json',{'body_df':body.df,'body_lengths':body.dl,'body_avg':body.avg,'title_df':title.df,'title_lengths':title.dl,'title_avg':title.avg})
if __name__=='__main__':main()
