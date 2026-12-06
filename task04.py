from common import *
from collections import defaultdict
import struct,random,bisect
STEP=32
def encode(n):
 if n<0:raise ValueError(n)
 a=[n&127];n>>=7
 while n:a.append(n&127);n>>=7
 a[0]|=128;return bytes(reversed(a))
def pack(ids):
 ids=sorted(set(ids));buf=bytearray();skips=[];prev=0
 for j,i in enumerate(ids):
  if j%STEP==0:skips.append((i,len(buf),prev))
  buf.extend(encode(i-prev));prev=i
 return bytes(buf),skips
def decode(buf,offset=0,prev=0):
 n=0;pending=False
 for b in memoryview(buf)[offset:]:
  n=(n<<7)|(b&127);pending=True
  if b&128:prev+=n;yield prev;n=0;pending=False
 if pending:raise ValueError('Обрезанный поток')
def intersect(a,b,skip=False):
 i=j=0;out=[]
 while i<len(a) and j<len(b):
  if a[i]==b[j]:out.append(a[i]);i+=1;j+=1
  elif a[i]<b[j]:
   if skip and i+STEP<len(a) and a[i+STEP]<=b[j]:i+=STEP
   else:i+=1
  else:
   if skip and j+STEP<len(b) and b[j+STEP]<=a[i]:j+=STEP
   else:j+=1
 return out
class Cursor:
 def __init__(self,p):self.buf,self.skips=p;self.keys=[x[0] for x in self.skips];self.gen=decode(self.buf);self.current=next(self.gen,None)
 def advance(self,target):
  j=bisect.bisect_right(self.keys,target)-1
  if j>=0 and self.current is not None and self.skips[j][0]>self.current:
   _,offset,prev=self.skips[j];self.gen=decode(self.buf,offset,prev);self.current=next(self.gen,None)
  while self.current is not None and self.current<target:self.current=next(self.gen,None)
def packed_intersect(a,b):
 x,y=Cursor(a),Cursor(b);out=[]
 while x.current is not None and y.current is not None:
  if x.current==y.current:out.append(x.current);t=x.current+1;x.advance(t);y.advance(t)
  elif x.current<y.current:x.advance(y.current)
  else:y.advance(x.current)
 return out
def measure(a,b):
 pa,pb=pack(a),pack(b);want=sorted(set(a)&set(b));assert list(decode(pa[0]))==a and list(decode(pb[0]))==b;assert intersect(a,b)==intersect(a,b,True)==packed_intersect(pa,pb)==want
 raw=len(struct.pack(f'<{len(a)+len(b)}I',*(a+b)));vb=len(pa[0])+len(pb[0]);skip=12*(len(pa[1])+len(pb[1]));return dict(n1=len(a),n2=len(b),intersection=len(want),uint32=raw,vb=vb,skip_bytes=skip,ratio=raw/(vb+skip) if vb+skip else 0,decode_us=bench(lambda:(list(decode(pa[0])),list(decode(pb[0])))),plain_us=bench(lambda:intersect(a,b)),skip_us=bench(lambda:intersect(a,b,True)),full_vb_us=bench(lambda:intersect(list(decode(pa[0])),list(decode(pb[0])))),packed_skip_us=bench(lambda:packed_intersect(pa,pb)))
def selftest():
 for a in [[],[0],[0,127,128,4294967295],[3,10,11,25]]:assert list(decode(pack(a)[0]))==a
 try:list(decode(b'\x01'))
 except ValueError:pass
 else:raise AssertionError('truncated')
 rng=random.Random(42)
 for _ in range(100):
  a=sorted(rng.sample(range(1000),rng.randrange(100)));b=sorted(rng.sample(range(1000),rng.randrange(100)));assert packed_intersect(pack(a),pack(b))==intersect(a,b)==intersect(a,b,True)
def main():
 selftest();ds=corpus();assert len(ds)>=200;idx=defaultdict(list)
 for i,d in enumerate(ds):
  for w in set(tokens(d['title']+' '+d['text'])):idx[w].append(i)
 for a in idx.values():assert list(decode(pack(a)[0]))==a
 save('04_index.json',{w:{'vb':pack(a)[0].hex(),'skips':pack(a)[1]} for w,a in idx.items()});rows=[]
 for x,y in [('вода','загрязнение'),('лес','ресурсы'),('отходы','переработка'),('воздух','атмосфера')]:rows.append(dict(dataset='corpus',case=x+'/'+y,**measure(idx[x],idx[y])))
 for n,p in [(1000,0),(10000,.1),(100000,.1),(100000,.5),(100000,1)]:
  k=int(n*p);a=list(range(n));b=list(range(n-k,2*n-k));rows.append(dict(dataset='synthetic',case=f'{n}, overlap={p}',**measure(a,b)))
 rows.append(dict(dataset='synthetic',case='sparse',**measure(list(range(100000)),list(range(0,100000,1000)))));save('04_metrics.json',rows);print(*rows,sep='\n')
if __name__=='__main__':main()
