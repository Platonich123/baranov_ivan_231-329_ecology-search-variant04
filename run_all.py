import subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
for script in ['verify.py','task02.py','task03.py','task04.py','task05.py','task07.py','task12.py']:
 print('\n===',script,'===',flush=True);subprocess.run([sys.executable,str(root/script)],cwd=root,check=True)
