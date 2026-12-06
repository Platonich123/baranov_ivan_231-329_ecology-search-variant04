import json,re,math,statistics,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
UNIT = r"(?:мкг|мг|кг|г|мл|л|км|см|мм|м|га|мкм|т)(?:[²³23])?"
MEASURE = rf"(?:{UNIT}(?:\s*/\s*{UNIT})?|°\s*[cfсф]?|%)"
TOKEN = re.compile(
    rf"(?<!\w)[−+-]?\d+(?:[.,]\d+)?(?:\s*{MEASURE}(?![а-яёa-z0-9]))?"
    rf"|{UNIT}\s*/\s*{UNIT}(?![а-яёa-z0-9])"
    r"|[а-яёa-z]+(?:[0-9]+)?(?:[-‑][а-яёa-z0-9]+)*", re.I
)
STOP=set('и в на с к по из у о об для от до за при а но или это как что который также же был быть'.split())
def tokens(s): return [re.sub(r'\s+','',m.group().lower()).replace('−','-') for m in TOKEN.finditer(s)]
def load(name): return json.loads((DATA/name).read_text(encoding='utf-8'))
def save(name,obj,folder=OUT):
 p=folder/name;p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8');return p
def corpus():
 d=load('corpus.json');assert d and len({x['doc_id'] for x in d})==len(d);return d
def queries():
 q=load('queries.json');assert len(q)==30 and sum(x['split']=='dev' for x in q)==10 and sum(x['split']=='test' for x in q)==20
 ids={d['doc_id'] for d in corpus()};assert all(set(x['relevance'])<=ids for x in q)
 assert all(x.get('reviewed') for x in q), 'Сначала завершите разметку queries.json (reviewed=true)'
 empty=[x for x in q if not any(x['relevance'].values())]
 assert len(empty)==1 and empty[0]['split']=='test'
 return q
def metrics(ranked,rel,k=5):
 r=[rel.get(i,0) for i in ranked[:k]];n=sum(v>0 for v in rel.values());hits=sum(v>0 for v in r)
 dcg=lambda a:sum((2**v-1)/math.log2(i+2) for i,v in enumerate(a))
 ideal=dcg(sorted(rel.values(),reverse=True)[:k]);return dict(P=hits/k,R=hits/n if n else 0,MRR=next((1/(i+1) for i,v in enumerate(r) if v>0),0),nDCG=dcg(r)/ideal if ideal else 0)
def evaluate(qs,search):
 rows=[];empty=[]
 for q in qs:
  r=search(q['query']); rel=q['relevance']
  if any(rel.values()):rows.append(metrics(r,rel))
  else:empty.append({'query':q['query'],'empty':not r})
 return {**{k:statistics.mean([r[k] for r in rows]) if rows else 0 for k in ['P','R','MRR','nDCG']},'no_answer':empty}
def bench(fn,n=7):
 a=[]
 for _ in range(n):
  t=time.perf_counter_ns();fn();a.append(time.perf_counter_ns()-t)
 return statistics.median(a)/1000
