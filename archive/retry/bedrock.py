from plan import *
import fcntl,concurrent.futures as cf,time,re
assert __debug__
lock=(A/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
jobs={k:x for k,x in setup().items() if x['route']=='AWS'}
prior=obj(O/'ColumbusBench-AWS-v1/Budget.json')
budget=65-prior['estimate']-prior['holds_and_reserve']
out=R/'returned';out.mkdir(exist_ok=True)
def execute(tag):
 j=jobs[tag];p=A/(tag+'.request')
 assert sha(p.read_bytes())==j['digest']
 (A/(tag+'.attempt')).touch(exist_ok=False)
 start=time.monotonic()
 import subprocess
 r=subprocess.run(['aws','bedrock-runtime','converse','--model-id',j['target'],'--cli-input-json','file://'+str(p.resolve()),'--cli-read-timeout','720','--no-cli-pager','--output','json'],capture_output=True,text=True)
 if r.returncode:
  err=re.findall(r'\(([A-Za-z]+Exception)\)',r.stderr)
  print('Service error',tag,err)
  write(A/(tag+'.err'),err)
  return j['reserve']
 v=json.loads(r.stdout);u=v['usage'];t=''.join(x.get('text','') for x in v['output']['message']['content'])
 stop={'end_turn':'stop','max_tokens':'length'}.get(v['stopReason'],'service')
 cost=price(j['i'],u)
 write(out/(tag+'.json'),dict(text=t,sha256=sha(t.encode()),stop=stop,provider='Bedrock',model=j['target'],usage=u,usd=cost,seconds=round(time.monotonic()-start,2)))
 print(tag,stop,len(t),round(cost,6),flush=True)
 assert cost<=j['reserve']
 return cost
if __name__=='__main__':
 assert len(jobs)==112
 if 'run' not in sys.argv:quit()
 assert aws('sts','get-caller-identity').returncode==0
 assert sys.argv[1:]==['run','--direct-billing-25.06']
 budget=min(budget,25.06)
 spent=sum(jobs[p.stem]['reserve'] for p in A.glob('*.recovery'));todo=[]
 for tag,j in jobs.items():
  dest=out/(tag+'.json')
  if dest.exists():spent+=obj(dest)['usd']
  elif (A/(tag+'.attempt')).exists():spent+=j['reserve']
  else:todo.append(tag)
 todo.sort(key=lambda k:-jobs[k]['reserve'])
 pending={}
 with cf.ThreadPoolExecutor(12) as pool:
  while todo or pending:
   for tag in list(todo):
    if len(pending)>=12:break
    if spent+sum(pending.values())+jobs[tag]['reserve']>=budget:continue
    pending[pool.submit(execute,tag)]=jobs[tag]['reserve'];todo.remove(tag)
   if not pending:break
   for future in cf.wait(pending,return_when=cf.FIRST_COMPLETED).done:
    pending.pop(future);spent+=future.result()
   print('New costs and holds',spent,'remaining jobs',len(todo)+len(pending))
 print('Unsubmitted',len(todo))
