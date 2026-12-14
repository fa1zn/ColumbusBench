import sys;sys.path.insert(0,".")
from retry.grade import *
import live40 as budget,attendance40 as att,handbook40 as book
B=R/'live';B.mkdir(exist_ok=True);h=B/'blind';h.mkdir(exist_ok=True)
book.folder=h
att.key=att.attendance();att.controls(att.key)
def fp(k,i,ext):return B/(i+'.'+ext)
for mod in (budget,att,book):mod.fp=fp
assert (R/'vm.ok').exists()
code,b=book.dav('GET',book.src)
assert code==200 and book.sha(P('routes/TAC_overview.md'))==sha(b)
assert obj(P('execution/W14A.json'))['messages'][0]['content'][0]['text'].endswith(b.decode())
import secrets
tags=pending();secrets.SystemRandom().shuffle(tags)
for j in tags:
 k=j[:4]
 if k not in ['W13B','W14A','W15B']:continue
 x=res[j];assert x['stop']=='stop'
 q=fp(k,j,'qa')
 if not q.exists():
  fp(k,j,'response').write_text(x['text'])
  write(fp(k,j,'usage'),dict(stop='end_turn',sha256=x['sha256']))
  try:val={'W13B':att.evaluate_att,'W14A':book.assess,'W15B':lambda i:budget.assesslive(k,i)}[k](j)
  except Exception as e:print('Review',j,type(e).__name__);continue
  write(q,val)
 val=obj(q)
 if val[0]!='review':store(j,val)
 print(k,val[0],flush=True)
