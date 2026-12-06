from common import *
import hashlib,random,itertools
from collections import defaultdict
PRIME=2147483647
SEED=2026
def shingles(text,k):
 w=tokens(text);return set(tuple(w[i:i+k]) for i in range(len(w)-k+1))
def jaccard(a,b):return len(a&b)/len(a|b) if a and b else None
def signature(s,n):
 if not s:return None
 vals=[int.from_bytes(hashlib.blake2b(' '.join(x).encode(),digest_size=8).digest(),'big')%PRIME for x in s];rng=random.Random(SEED);return tuple(min((a*v+b)%PRIME for v in vals) for a,b in [(rng.randrange(1,PRIME),rng.randrange(PRIME)) for _ in range(n)])
def sim(a,b):return sum(x==y for x,y in zip(a,b))/len(a) if a and b else None
def generate(ds):
 rng=random.Random(SEED);ds=ds.copy();rng.shuffle(ds);cut=len(ds)//2;out=[]
 for split,group in [('dev',ds[:cut]),('test',ds[cut:])]:
  for i,d in enumerate(group[:20]):
   s=d['text'];w=s.split();kind=i%4
   if kind==0:t=s
   elif kind==1:t=' '.join(w[:len(w)//3]+w[len(w)//3+4:])
   elif kind==2:t=' '.join(w[:5]+['результаты','исследования']+w[5:])
   else:t=' '.join(w[:10]+w[13:]+['дополнительный','анализ'])
   out.append(dict(split=split,ids=[d['doc_id']],a=s,b=t,duplicate=True,kind=['copy','deletion','insertion','mixed'][kind],reviewed=True))
  for d in group[20:40]:
   same=len(out)%2==0;candidates=[x for x in group if x['doc_id']!=d['doc_id'] and (x['topic']==d['topic'])==same];other=rng.choice(candidates);out.append(dict(split=split,ids=[d['doc_id'],other['doc_id']],a=d['text'],b=other['text'],duplicate=False,kind='same_topic' if same else 'different_topic',reviewed=False))
  a,b=group[0],next(x for x in group if x['topic']!=group[0]['topic']);template='В настоящем исследовании проведена оценка состояния окружающей среды на основании результатов наблюдений и лабораторных измерений. '*4;out.append(dict(split=split,ids=[a['doc_id'],b['doc_id']],a=template+a['text'],b=template+b['text'],duplicate=False,kind='template',reviewed=False));out.append(dict(split=split,ids=[],a='вода',b='лес',duplicate=False,kind='short',reviewed=True))
 return out
def classification(rows,t,key):
 valid=[r for r in rows if r[key] is not None];tp=sum(r[key]>=t and r['duplicate'] for r in valid);fp=sum(r[key]>=t and not r['duplicate'] for r in valid);fn=sum(r[key]<t and r['duplicate'] for r in valid);p=tp/(tp+fp) if tp+fp else 0;r=tp/(tp+fn) if tp+fn else 0;return dict(precision=p,recall=r,f1=2*p*r/(p+r) if p+r else 0,tp=tp,fp=fp,fn=fn,invalid=len(rows)-len(valid))
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');a=p.parse_args();ds=corpus();assert len(ds)>=100
 if a.prepare:
  if not (DATA/'pairs.json').exists():save('pairs.json',generate(ds),DATA)
  print('Проверьте пары и отметьте reviewed=true до эксперимента');return
 pairs=load('pairs.json');assert len(pairs)>=60 and all(x['reviewed'] for x in pairs);groups={s:{i for x in pairs if x['split']==s for i in x['ids']} for s in ['dev','test']};assert not groups['dev']&groups['test'];results=[]
 for k,n in itertools.product([2,3,5],[64,128]):
  sets=[(shingles(x['a'],k),shingles(x['b'],k)) for x in pairs];sigs=[(signature(a,n),signature(b,n)) for a,b in sets];rows=[dict(**x,j=jaccard(*ab),m=sim(*uv)) for x,ab,uv in zip(pairs,sets,sigs)];dev=[r for r in rows if r['split']=='dev'];test=[r for r in rows if r['split']=='test'];res={'k':k,'n':n}
  for key in ['j','m']:
   threshold=max([i/100 for i in range(1,101)],key=lambda t:classification(dev,t,key)['f1']);res[key]=dict(threshold=threshold,**classification(test,threshold,key));res[key]['errors']=[{'kind':r['kind'],'ids':r['ids'],'score':r[key]} for r in test if r[key] is not None and (r[key]>=threshold)!=r['duplicate']]
  res['mae']=statistics.mean(abs(r['j']-r['m']) for r in test if r['j'] is not None);res['j_us']=bench(lambda:[jaccard(*x) for x in sets]);res['signature_us']=bench(lambda:[(signature(a,n),signature(b,n)) for a,b in sets]);res['compare_us']=bench(lambda:[sim(*x) for x in sigs]);results.append(res);print({k:v for k,v in res.items() if k not in ('j','m')},res['m']['f1'])
 save('07_metrics.json',results)
if __name__=='__main__':main()
