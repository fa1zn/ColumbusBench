from sixrun import *
import tempfile,shutil,csv,io,sys
d=Path('wave');base=Path('v3/bb')
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def save(p,s):
 if p.exists():assert p.read_bytes()==s
 else:p.write_bytes(s)
cases={t['Case']:t for t in read('../outputs/ColumbusBench-Occupations/Cases.csv') if t['Workflow']=='W01'}
def src(k):return base/'tasks/desk'/cases[k]['Source_ID']
def gold(k):return next((src(k)/'reference_solution').glob('*.csv'))
def prepare(k):
 code={'W01A':'CB3-003','W01B':'CB3-027'}[k];path=Path('edition/local')/code/'inputs'
 ask=(src(k)/'task.yaml').read_text().split('ask: |')[1].split('followup:')[0].strip()
 prompt='Complete the following business assignment. Your response will be saved directly as the requested CSV file. Return only the complete CSV including its header. Do not add explanations, Markdown or code fences. All source files are provided below. PDF text is extracted in reading order.\n\n'+ask
 for f in sorted((src(k)/'workspace').iterdir()):
  a=f.read_bytes();assert (path/f.name).read_bytes()==a
  if f.suffix=='.pdf':
   import fitz
   doc=fitz.open(f);assert len(doc)==1;a=doc[0].get_text(sort=True).strip().encode()
  else:assert f.suffix in ('.csv','.txt')
  prompt+='\n\n--- '+f.name+' ---\n'+a.decode('utf-8-sig')
 obj=dict(messages=[dict(role='user',content=[dict(text=prompt)])],inferenceConfig=dict(maxTokens=4096))
 save(d/(k+'.json'),json.dumps(obj,indent=1).encode());print(k,len(prompt.encode()),len(read(gold(k))))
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
    if mode=='penny':a[1][2]=format(float(a[1][2])+.01,'.2f')
    if mode=='label':a[1][-1]='wrong'
    if mode=='type':a[1][1]='wrong'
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
if __name__=='__main__':
 for k in cases:prepare(k)
 grade()
