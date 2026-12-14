from plan import *
import subprocess,tempfile,shutil,inspect,traceback
import wave_test,wave_run,loggrade,logtest,rounds,bookrun,devtest40 as dev
from rescore40 import check312,of,run,recalc
jobs=setup()
res={p.stem:obj(p) for p in (R/'returned').glob('*.json')}
grade=R/'grades';grade.mkdir(exist_ok=True)
work=R/'files';work.mkdir(exist_ok=True)
def store(tag,value):
 assert value[0] in ('pass','fail','output_limit','review')
 write(grade/(tag+'.json'),dict(state=value[0],reason=str(value[1])[:280],sha256=res[tag]['sha256']))
def pending():return [j for j in res if not (grade/(j+'.json')).exists()]
for j in pending():
 x=res[j];assert sha(x['text'].encode())==x['sha256']
 if x['stop']=='length':store(j,['output_limit','Partial text' if x['text'] else 'No text'])
 else:assert x['stop']=='stop'
def early():
 for k,mod,checker in [('W01A',wave_test,wave_run.audit),('W01B',wave_test,wave_run.audit),('W05A',loggrade,logtest.strict),('W06A',loggrade,logtest.strict)]:
  a=[j for j in pending() if j.startswith(k)]
  if not a:continue
  d=work/k;d.mkdir(exist_ok=True);mod.d=d
  for j in a:(d/(j+'.response')).write_text(res[j]['text'])
  mod.grade();g=obj(d/'grades.json')
  for j in a:
   x=g[j.replace('-','_')];good,n,_=checker(k,res[j]['text'])
   if good and x['grader_errors']:continue
   store(j,['pass' if good and x['passed'] else 'fail',str(n)+' matching rows'])
def business():
 for k in rounds.cases:
  a=[j for j in pending() if j.startswith(k)]
  if not a:continue
  d=work/k;d.mkdir(exist_ok=True);rounds.d=d
  for j in a:(d/(j+'.response')).write_text(res[j]['text'])
  xl=rounds.gold(k).suffix=='.xlsx'
  if xl:bookrun.execute(k)
  g=rounds.grade(k,True)
  for j in a:
   i=int(j[-2:]);v=g.get(str(i))
   if xl:
    detail=rounds.fp(k,i,'run').read_text()
    if detail in ['Sandbox review','Execution timeout']:continue
    ok=True
   else:ok,n,detail=rounds.strict(k,res[j]['text'])
   if v and v['grader_errors'] and ok:continue
   store(j,['pass' if v and v['passed'] and ok else 'fail',detail])
def tech():
 base=None
 for j in pending():
  if j[:3]!='W20':continue
  if base is None:base=dev.checkunit()
  state,reason=dev.validate(j[:4],res[j]['text'],base)
  if state in ('pass','fail'):store(j,[state,reason])
def crm():
 subprocess.run(['bash','crmpy.sh','retry/crmgrade.py'],check=True)
 for j,v in obj(R/'crm.json').items():
  if v[0]!='review':store(j,v)
def files():
 for j in pending():
  k=j[:4];v=jobs[j]['version'];x=res[j]
  if k not in 'W02B W03B W04A W04B W05B W06B W16A W16B W17B W18A W18B W21A W21B'.split():continue
  d=work/k/x['sha256'][:12];d.mkdir(parents=True,exist_ok=True)
  plan=obj(P('execution')/(v+'.plan'));inputs=P('execution')/v/'inputs'
  for n,h in plan.get('files',{}).items():assert sha((inputs/n).read_bytes())==h
  names=plan.get('deliverables') or ['answer.docx' if k=='W21A' else 'answer.xlsx']
  if (d/'ready').exists():continue
  try:
   code=check312(x['text'])
   with tempfile.TemporaryDirectory(dir='/private/tmp') as td:
    q=P(td);shutil.copytree(inputs,q,dirs_exist_ok=True)
    a=run(q,code);assert a.returncode!=73
    for n in names:
     if (q/n).is_file() and of.verifyfile(q/n):shutil.copyfile(q/n,d/n)
    if not all((d/n).is_file() for n in names):
     (d/'trace').write_bytes(a.stderr[-650:])
     if any(err in a.stderr for err in [b'PermissionError',b'ImportError',b'ModuleNotFoundError']):continue
     store(j,['fail','Missing deliverable: '+', '.join(n for n in names if not (d/n).is_file())]);continue
   (d/'ready').touch()
  except SyntaxError:store(j,['fail','Invalid Python script'])
  except Exception as e:print('Review',j,type(e).__name__)
if __name__=='__main__':
 for f in [early,business,crm,tech,files]:
  try:f()
  except Exception:traceback.print_exc()
 print('responses',len(res),'pending',collections.Counter(j[:4] for j in pending()))
