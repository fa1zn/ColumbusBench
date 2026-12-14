from logtest import *
import random
def obj(p):return json.loads(p.read_text())
def fp(k,i,t):return d/(k+'-%02d.'%i+t)
def bound(k,i):return price(i,dict(inputTokens=1.25*((d/(k+'.json')).stat().st_size+1000),outputTokens=4096))
def paid(k,i):
 if fp(k,i,'usage').exists():return price(i,obj(fp(k,i,'usage'))['usage'])
 return bound(k,i) if fp(k,i,'attempt').exists() else 0
def call(pair):
 k,i=pair;fp(k,i,'attempt').touch(exist_ok=False);start=time.monotonic()
 p=aws('bedrock-runtime','converse','--model-id',ms[i]['Test_route'],'--cli-input-json','file://logistics/'+k+'.json')
 if p.returncode:
  err=re.findall(r'\(\w+Exception\)',p.stderr);fp(k,i,'err').write_text(str(err));print(k,i,err,flush=True);return
 x=json.loads(p.stdout);t=''.join(v.get('text','') for v in x['output']['message']['content'])
 save(fp(k,i,'response'),t.encode());save(fp(k,i,'usage'),json.dumps(dict(usage=x['usage'],stop=x['stopReason'],seconds=round(time.monotonic()-start,3))).encode())
 print(k,i,x['stopReason'],paid(k,i),flush=True)
if __name__=='__main__':
 lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 past=obj(d/'previous.json')['previous_USD'];reserve=.2
 order=sorted(range(15),key=lambda i:(sum(bound(k,i) for k in cases),ms[i]['Model_ID']))
 protocol=dict(previous=past,reserve=reserve,cap=5,models=[ms[i]['Test_route'] for i in order],rules='Both tasks per model. One CSV response each, no retries, 4096 output tokens. Lowest conservative cost per pair first. Ties by model ID. No score-based selection. Stop when the next pair exceeds estimate cap. Score requires normal end, published checks and exact values, with header capitalization and spaces normalized. No model repairs.',rates={m['Test_route']:r for m,r in zip(ms,rates)},hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path('logtest.py'),Path('loggrade.py'),Path('logrun.py'),d/'W05A.json',d/'W06A.json']})
 assert check_original()['total_shipping']=='2183.14' and all(obj(d/'grades.json')[k+'_reference']['passed'] for k in cases)
 save(d/'protocol.json',json.dumps(protocol,indent=2).encode())
 while True:
  total=past+reserve+sum(paid(k,i) for i in order for k in cases)
  batch=[]
  for i in order:
   if any(fp(k,i,'attempt').exists() for k in cases):continue
   amt=sum(bound(k,i) for k in cases)
   if total+amt>5:break
   batch.extend((k,i) for k in cases);total+=amt
  if not batch:print('stop',total,flush=True);break
  print('batch',len(batch),'ceiling',total,flush=True)
  random.Random(18140).shuffle(batch)
  with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(call,batch))
