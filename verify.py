import platform,sys,importlib.metadata as md
from common import *
from task03 import selftest as positional
from task04 import selftest as codec
from task07 import shingles,jaccard,signature,sim
assert tokens('не превышает 2,5 мг/л и 50 мкг/м³, 25%')==['не','превышает','2,5мг/л','и','50мкг/м³','25%']
assert metrics(['a'],{'a':2})['P']==.2
assert positional()>=20;codec()
a=shingles('a b c d',2);b=shingles('a b c e',2);assert jaccard(a,b)==.5;assert sim(signature(a,64),signature(a,64))==1
info={'python':sys.version,'platform':platform.platform(),'processor':platform.processor(),'libraries':{}}
for p in ['requests','numpy','scipy','scikit-learn','nltk','pymorphy3','joblib']:
 try:info['libraries'][p]=md.version(p)
 except md.PackageNotFoundError:info['libraries'][p]='not installed'
save('environment.json',info);print('Базовые проверки: OK',info)
