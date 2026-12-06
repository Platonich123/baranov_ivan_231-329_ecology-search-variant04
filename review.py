from common import *
import argparse

def main():
 p=argparse.ArgumentParser();p.add_argument('kind',choices=['queries','phrases','pairs']);a=p.parse_args();ds=corpus();by={d['doc_id']:d for d in ds}
 if a.kind=='queries':
  rows=load('queries.json')
  print('Откройте data/documents_for_review.csv и изучите документы. Ввод: D0001:2 D0020:1. 0 = нерелевантно; пустая строка только для запроса без ответа. q = выход.')
  for row in rows:
   if row['reviewed']:continue
   while True:
    s=input(row['query']+' > ').strip()
    if s=='q':return
    try:
     rel={i:int(v) for i,v in (x.split(':') for x in s.split())};assert all(i in by and v in (0,1,2) for i,v in rel.items());assert any(rel.values()) or row is rows[-1]
    except (ValueError,AssertionError):print('Проверьте ID, оценки и наличие релевантных документов');continue
    row.update(relevance=rel,reviewed=True);save('queries.json',rows,DATA);break
 elif a.kind=='phrases':
  rows=load('keyphrases.json')
  for i,v in rows.items():
   if v:continue
   print(i,by[i]['title'],by[i]['text'],sep='\n')
   while True:
    s=input('5–10 фраз через ; (q = выход): ')
    if s=='q':return
    v=[x.strip() for x in s.split(';') if x.strip()]
    if 5<=len(v)<=10 and all(1<=len(tokens(x))<=3 for x in v):rows[i]=v;save('keyphrases.json',rows,DATA);break
    print('Нужно 5–10 фраз длиной 1–3 слова')
 else:
  rows=load('pairs.json')
  for row in rows:
   if row['reviewed']:continue
   print(row['kind'],row['a'],row['b'],sep='\n---\n')
   while True:
    s=input('Дубликат? 1/0 (q = выход): ')
    if s=='q':return
    if s in ('1','0'):row.update(duplicate=s=='1',reviewed=True);save('pairs.json',rows,DATA);break
if __name__=='__main__':main()
