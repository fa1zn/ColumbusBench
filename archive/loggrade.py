from logtest import *
def grade():
 with tempfile.TemporaryDirectory(dir='/private/tmp') as td:
  r=Path(td);b=r/'bb';b.mkdir();shutil.copytree(base/'bench',b/'bench');shutil.copytree('v3/deps',r/'deps')
  for k in cases:
   shutil.copytree(src(k),b/'tasks/desk'/k)
   for mode in ('reference','missing','header','drop','duplicate','penny','label','type'):
    f=b/'samples'/(k+'_'+mode);f.mkdir(parents=True)
    if mode=='missing':continue
    a=list(csv.reader(gold(k).open()))
    if mode=='header':a=a[:1]
    if mode=='drop':a.pop()
    if mode=='duplicate':a.append(a[1])
    if mode=='penny':
     j=3 if k=='W05A' else 2;a[1][j]=format(float(a[1][j])+.01,'.2f')
    if mode=='label':a[1][-1]='999991'
    if mode=='type':a[1][1]='999991'
    with (f/gold(k).name).open('w') as s:csv.writer(s).writerows(a)
   for p in d.glob(k+'-*.response'):
    f=b/'samples'/p.stem.replace('-','_');f.mkdir()
    (f/gold(k).name).write_bytes(p.read_bytes())
  (b/'test.py').write_text("""from pathlib import Path
import sys,json,tempfile,shutil
from grade import grade
for f in sorted(Path('samples').resolve().iterdir()):
 t=(Path('tasks/desk')/f.name.split('_')[0]).resolve()
 with tempfile.TemporaryDirectory(dir='scratch') as tmp:
  w=Path(tmp).resolve();shutil.copytree(t/'workspace',w,dirs_exist_ok=True);shutil.copytree(f,w,dirs_exist_ok=True)
  sys.modules.pop('check',None);v=grade(str(t),str(w))
  print(json.dumps([f.name,v]),flush=True)
""")
  shutil.copyfile(base/'run.sh',b/'run.sh');x=subprocess.run(['bash','run.sh'],cwd=b,capture_output=True,timeout=150)
  if x.returncode:raise RuntimeError(x.stderr[-300:])
  g=dict(json.loads(l) for l in (r/'tests').read_text().splitlines());(d/'grades.json').write_text(json.dumps(g,indent=1))
  for key,v in g.items():
   if v['passed'] or v['grader_errors']:print(key,v['passed'],len(v['grader_errors']))
  for k in cases:assert g[k+'_reference']['passed'] and not g[k+'_missing']['passed']
if __name__=='__main__':grade()