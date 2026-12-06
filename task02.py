from common import *
from preprocessing import terms
from collections import defaultdict,Counter
def build(docs,mode,remove):
 index=defaultdict(list)
 for d in sorted(docs,key=lambda d:d['doc_id']):
  for w in set(terms(d['title']+' '+d['text'],mode,remove)):index[w].append(d['doc_id'])
 return dict(index)
def search(q,index,mode,remove):
 c=Counter(i for w in set(terms(q,mode,remove)) for i in index.get(w,[]));return sorted(c,key=lambda i:(-c[i],i))
def main():
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--query')
 parser.add_argument('--mode',choices=('form','stem','lemma'),default='lemma')
 parser.add_argument('--stopwords',action='store_true')
 args=parser.parse_args()
 ds=corpus()
 if args.query is not None:
  index=build(ds,args.mode,args.stopwords)
  by_id={d['doc_id']:d['title'] for d in ds}
  print('Термины:',terms(args.query,args.mode,args.stopwords))
  for doc_id in search(args.query,index,args.mode,args.stopwords)[:10]:
   print(doc_id,by_id[doc_id])
  return
 qs=queries();test=[q for q in qs if q['split']=='test'];rows=[]
 for mode in ('form','stem','lemma'):
  for remove in (False,True):
   idx=build(ds,mode,remove);save(f'02_{mode}_{remove}.json',idx)
   oov=[set(terms(q['query'],mode,remove))-idx.keys() for q in test];row=dict(mode=mode,remove=remove,vocabulary=len(idx),oov=sum(bool(x) for x in oov)/len(test),**evaluate(test,lambda q:search(q,idx,mode,remove)));rows.append(row);print(row)
 save('02_metrics.json',rows)
if __name__=='__main__':main()
