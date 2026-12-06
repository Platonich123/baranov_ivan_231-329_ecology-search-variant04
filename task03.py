from common import *
from collections import defaultdict
LEX=re.compile(r'"[^"]+"|NEAR/\d+|\(|\)|[^\s()"]+',re.I)
class Parser:
 def __init__(self,s):
  self.a=LEX.findall(s);self.i=0
  if re.sub(r'\s+','', ''.join(self.a))!=re.sub(r'\s+','',s):raise ValueError('Некорректные кавычки')
 def peek(self):return self.a[self.i].upper() if self.i<len(self.a) else ''
 def pop(self):
  if self.i>=len(self.a):raise ValueError('Ожидался термин')
  v=self.a[self.i];self.i+=1;return v
 def parse(self):
  if not self.a:return ('EMPTY',)
  x=self.or_()
  if self.peek():raise ValueError('Лишний токен')
  return x
 def or_(self):
  x=self.and_()
  while self.peek()=='OR':self.pop();x=('OR',x,self.and_())
  return x
 def and_(self):
  x=self.not_()
  while self.peek()=='AND':self.pop();x=('AND',x,self.not_())
  return x
 def not_(self):
  if self.peek()=='NOT':self.pop();return ('NOT',self.not_())
  if self.peek()=='(': 
   self.pop();x=self.or_()
   if self.pop()!=')':raise ValueError('Ожидалась )')
   return x
  x=self.atom()
  while self.peek().startswith('NEAR/'):
   k=int(self.pop().split('/')[1]);
   if k<1:raise ValueError('k > 0')
   x=('NEAR',k,x,self.atom())
  return x
 def atom(self):
  s=self.pop();t=tokens(s)
  if s.upper() in ('AND','OR','NOT','(',')') or s.upper().startswith('NEAR/') or not t or (not s.startswith('"') and len(t)!=1):raise ValueError('Некорректный термин')
  return ('PHRASE',t)
class Index:
 def __init__(self,docs=()):
  self.docs={};self.idx=defaultdict(dict)
  for d in docs:self.add(d['doc_id'],d['title']+' '+d['text'])
 def remove(self,i):
  for w in set(tokens(self.docs.pop(i,''))):
   self.idx[w].pop(i,None)
   if not self.idx[w]:del self.idx[w]
 def add(self,i,s):
  self.remove(i);self.docs[i]=s
  for p,w in enumerate(tokens(s)):self.idx[w].setdefault(i,[]).append(p)
 def spans(self,n):
  if n[0]=='PHRASE':
   ws=n[1];return {i:[(p,p+len(ws)-1) for p in ps if all(p+j in self.idx.get(w,{}).get(i,[]) for j,w in enumerate(ws))] for i,ps in self.idx.get(ws[0],{}).items()}
  _,k,a,b=n;left=self.spans(a);right=self.spans(b);return {i:[(s,v) for s,t in left[i] for u,v in right[i] if 0<u-t<=k] for i in left.keys()&right.keys()}
 def eval(self,n):
  op=n[0]
  if op=='EMPTY':return set()
  if op=='NOT':return self.docs.keys()-self.eval(n[1])
  if op=='AND':return self.eval(n[1])&self.eval(n[2])
  if op=='OR':return self.eval(n[1])|self.eval(n[2])
  return {i for i,s in self.spans(n).items() if s}
 def search(self,q):return sorted(self.eval(Parser(q).parse()))
def brute(n,ts):
 op=n[0]
 def spans(x):
  if x[0]=='PHRASE':
   w=x[1];return [(p,p+len(w)-1) for p in range(len(ts)) if ts[p:p+len(w)]==w]
  return [(a,d) for a,b in spans(x[2]) for c,d in spans(x[3]) if 0<c-b<=x[1]]
 if op=='EMPTY':return False
 if op=='NOT':return not brute(n[1],ts)
 if op=='AND':return brute(n[1],ts) and brute(n[2],ts)
 if op=='OR':return brute(n[1],ts) or brute(n[2],ts)
 return bool(spans(n))
CASES={'вода':['A','B'],'лес':['B','C'],'вода AND лес':['B'],'вода OR лес':['A','B','C'],'NOT вода':['C','D'],'вода AND NOT лес':['A'],'"вода чистая"':['A'],'"вода вода"':['B'],'вода NEAR/1 лес':['B'],'лес NEAR/1 вода':[],'вода NEAR/2 чистая':['A'],'(вода OR лес) AND NOT чистая':['B','C'],'несуществующее':[],'':[],'NOT NOT вода':['A','B'],'вода OR лес AND чистая':['A','B'],'"лес лес"':['C'],'"не превышает"':['D'],'не NEAR/2 превышает':['D'],'NOT (вода OR лес)':['D']}
def selftest():
 ix=Index();
 for i,s in {'A':'вода чистая','B':'вода вода лес','C':'лес лес','D':'не превышает 5 мг/л'}.items():ix.add(i,s)
 assert ix.idx['вода']=={'A':[0],'B':[0,1]}
 for q,want in CASES.items():assert ix.search(q)==want,(q,ix.search(q),want)
 for q in ['вода AND','(вода','"вода','NEAR/2 вода']:
  try:ix.search(q)
  except ValueError:continue
  raise AssertionError(q)
 return len(CASES)+4

def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--query');a=p.parse_args();ix=Index(corpus());print('Ручных проверок:',selftest());
 if a.query is not None:
  tree=Parser(a.query).parse()
  print('Дерево запроса:',tree)
  print('Документы:',ix.search(a.query))
  if tree[0] in ('PHRASE','NEAR'):
   print('Позиции (с нуля):',{i:spans for i,spans in ix.spans(tree).items() if spans})
  return
 checks=list(CASES)+['отходы','"сточные воды"','загрязнение NEAR/5 воздух','вода AND NOT отходы','не NEAR/4 превышает']
 for q in checks:assert ix.search(q)==sorted(i for i,s in ix.docs.items() if brute(Parser(q).parse(),tokens(s)))
 for op in ['add','change','delete']:
  if op=='delete':ix.remove('NEW')
  else:ix.add('NEW','вода не превышает 5 мг/л' if op=='add' else 'лес')
  fresh=Index();[fresh.add(i,s) for i,s in ix.docs.items()];assert fresh.idx==ix.idx
 save('03_index.json',{term:dict(sorted(postings.items())) for term,postings in sorted(ix.idx.items())})
 save('03_documents.json',{i:{'text':s,'tokens':tokens(s)} for i,s in sorted(ix.docs.items())})
 save('03_checks.json',{'manual':selftest(),'scan':len(checks),'updates':3,'queries':{q:ix.search(q) for q in checks}});print('Все проверки пройдены:',len(checks),'сравнений, 3 обновления')
if __name__=='__main__':main()
