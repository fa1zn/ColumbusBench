import sys
sys.path.insert(0,'.')
import rounds,bookrun,logtest,wave_run,json
from pathlib import Path as P
D=P('google/data');R=P('google/business');R.mkdir(exist_ok=True)
rounds.d=R
grades={}
for k in list(rounds.cases)+list(wave_run.cases)+list(logtest.cases):
 mod=wave_run if k in wave_run.cases else logtest if k in logtest.cases else rounds
 assert mod is rounds or not list(p for p in D.glob('*-'+k+'.json') if rounds.obj(p)['stop']=='stop')
 if mod is not rounds:continue
 pp=[p for p in sorted(D.glob("*-"+k+".json"),key=lambda p:p.stat().st_mtime) if rounds.obj(p)['stop']=='stop']
 if not pp:continue
 for i,p in enumerate(pp):
  t=rounds.obj(p)['text'];f=rounds.fp(k,i,'response')
  if f.exists() and f.read_text()!=t:raise RuntimeError()
  f.write_text(t)
 if rounds.gold(k).suffix=='.xlsx':bookrun.execute(k)
 g=rounds.grade(k,True)
 for i,p in enumerate(pp):
  v=g.get(str(i));valid=rounds.strict(k,rounds.obj(p)['text'])[0] if rounds.gold(k).suffix=='.csv' else True
  grades[p.stem]='review' if v and v['grader_errors'] and valid else 'pass' if v and v['passed'] and valid else 'fail'
print(grades)
P('google/business.json').write_text(json.dumps(grades))
