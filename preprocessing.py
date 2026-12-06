from common import tokens,STOP
from functools import lru_cache
@lru_cache(None)
def normalize(word,mode='lemma'):
 if not word.isalpha():return word
 if mode=='form':return word
 if mode=='stem':
  from nltk.stem.snowball import RussianStemmer
  return stemmer().stem(word)
 return analyzer().parse(word)[0].normal_form
@lru_cache(None)
def stemmer():
 from nltk.stem.snowball import RussianStemmer
 return RussianStemmer()
@lru_cache(None)
def analyzer():
 import pymorphy3
 return pymorphy3.MorphAnalyzer()
def terms(text,mode='lemma',remove=False):return [normalize(w,mode) for w in tokens(text) if not remove or w not in STOP]
