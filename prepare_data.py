from common import *
import csv,random
QUERIES=['очистка сточных вод','загрязнение рек тяжелыми металлами','лесные пожары','восстановление лесов','переработка пластика','утилизация промышленных отходов','выбросы предприятий','качество атмосферного воздуха','очистка питьевой воды','лесные экосистемы','не превышает концентрация загрязняющих веществ','содержание нитратов в воде','очистка воды сорбентами','биологическая очистка стоков','мониторинг водных ресурсов','лесовосстановление после пожара','биоразнообразие лесов','запасы древесины','влияние засухи на лес','раздельный сбор отходов','переработка твердых коммунальных отходов','захоронение отходов','токсичность промышленных отходов','снижение выбросов транспорта','мелкодисперсные частицы воздуха','мониторинг загрязнения атмосферы','выбросы оксидов азота','концентрация загрязнителей мг/л','загрязнение воды и почвы отходами','квантовый телепортатор на поверхности Нептуна']
def main():
 docs=corpus();assert len(docs)>=200,'Нужно минимум 200 документов';
 if not (DATA/'queries.json').exists():save('queries.json',[dict(query=q,split='dev' if i<10 else 'test',relevance={},reviewed=False) for i,q in enumerate(QUERIES)],DATA)
 if not (DATA/'keyphrases.json').exists():save('keyphrases.json',{d['doc_id']:[] for d in random.Random(42).sample(docs,10)},DATA)
 with (DATA/'documents_for_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(['doc_id','topic','title','text','source']);w.writerows([d[k] for k in ('doc_id','topic','title','text','source')] for d in docs)
 print('Разметьте queries.json и keyphrases.json ДО просмотра поисковой выдачи. CSV содержит все документы.')
if __name__=='__main__':main()
