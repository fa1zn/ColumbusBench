from rounds import *
import random
baseline=obj(Path('logistics/previous.json'))['previous_USD']+sum(prev.paid(k,i) for k in prev.cases for i in range(15))
cap=obj(d/'budget40.json')['cumulative'];reserve=.2
def bound(k,i):
 p=d/(k+'.json');return price(i,dict(inputTokens=1.25*(p.stat().st_size+1000),outputTokens=obj(p)['inferenceConfig']['maxTokens']))
def spent():
 total=baseline+sum(float(p.read_text()) for p in d.glob("*.hold"))
 for f in d.glob('*.attempt'):
  k,x=f.stem.split('-');i=int(x)
  total+=price(i,obj(f.with_suffix('.usage'))['usage']) if f.with_suffix('.usage').exists() else bound(k,i)
 return total
def call(job):
 k,i=job;fp(k,i,'attempt').touch(exist_ok=False)
 t=time.monotonic();r=aws('bedrock-runtime','converse','--model-id',ms[i]['Test_route'],'--cli-input-json','file://execution/'+k+'.json')
 if r.returncode:
  e=re.findall(r'\(\w+Exception\)',r.stderr);fp(k,i,'err').write_text(str(e));print('ERROR',k,i,e,flush=True);return
 x=json.loads(r.stdout);text=''.join(v.get('text','') for v in x['output']['message']['content']);save(fp(k,i,'response'),text.encode())
 save(fp(k,i,'usage'),json.dumps(dict(usage=x['usage'],stop=x['stopReason'],seconds=round(time.monotonic()-t,3),sha256=sha(fp(k,i,'response')))).encode());print(k,i,x['stopReason'],round(price(i,x['usage']),5),flush=True)
def submit(k):
 jobs=[i for i in range(15) if not fp(k,i,'attempt').exists()]
 while jobs:
  remain=cap-reserve-spent();batch=[]
  for i in sorted(jobs,key=lambda i:-bound(k,i)):
   if bound(k,i)<=remain:
    remain-=bound(k,i);batch.append((k,i))
  if not batch:print('CAP',k,spent(),len(jobs),flush=True);break
  print(k,'batch',len(batch),'previous',spent(),flush=True)
  random.Random(18140).shuffle(batch)
  with concurrent.futures.ThreadPoolExecutor(6) as ex:list(ex.map(call,batch))
  jobs=[i for i in jobs if not fp(k,i,'attempt').exists()]
def evaluate(k):
 g=grade(k,True);rows=[]
 for i,m in enumerate(ms):
  if not fp(k,i,'usage').exists():continue
  meta=obj(fp(k,i,'usage'));p=fp(k,i,'response');assert sha(p)==meta['sha256']
  v=g.get(str(i));txt=p.read_text();flag=meta['stop']=='max_tokens'
  iscsv=gold(k).suffix=='.csv'
  correct,n,detail=strict(k,txt) if iscsv else (bool(v and v['passed']),None,fp(k,i,'run').read_text())
  errors=bool(v and v['grader_errors'])
  state='output_limit' if flag else 'unresolved' if errors and (correct or not iscsv) else 'pass' if v and v['passed'] and correct and meta['stop']=='end_turn' else 'fail'
  rows.append(dict(Model=m['Model_ID'],Case=k,Outcome=state,Checks='error' if errors else 'pass' if v and v['passed'] else 'fail' if v else 'no file',VerifiedRows=n,Details=detail,USD=price(i,meta['usage']),Seconds=meta['seconds'],Stop=meta['stop'],SHA256=meta['sha256']))
 (d/(k+'.results')).write_text(json.dumps(rows,indent=2))
 print('QA',k,collections.Counter(x['Outcome'] for x in rows),'spent',spent(),flush=True)
 return rows
if __name__=='__main__':
 lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for k in sys.argv[1:]:
  prepare(k);assert obj(d/(k+'.grade'))['reference']['passed']
  save(d/(k+'.plan'),json.dumps(dict(input=sha(d/(k+'.json')),models=[m['Test_route'] for m in ms],rates=rates,cap=cap,policy='First call only. Require all published checks and full CSV field validation. Free text reason must be nonempty. Incomplete output counts as limit. No answer repair.'),indent=2).encode())
  submit(k)
  if gold(k).suffix=='.xlsx':
   from bookrun import execute
   execute(k)
  rows=evaluate(k)
  if len(rows)<15 or any(r['Outcome']=='unresolved' for r in rows):break
