from wave_test import *
from decimal import Decimal,InvalidOperation
import time,random,unicodedata,fcntl
ms=read('../outputs/ColumbusBench-Lineup/Lineup.csv')
rates=[(8.8,44),(2.2,11),(1.1,5.5),(.11,.55),(4.4,22),(2.2,11),(.11,.55),(2.2,6.6),(.15,.65),(.06,.24),(.5,1.5),(.23,.38),(.62,1.85),(4.4,22),(.14,1.2)]
assert [m['Model_ID'].split('.')[0] for m in ms]==['openai']*4+['anthropic']*3+['xai','nvidia','nvidia','mistral','google','deepseek','moonshotai','qwen']
for m,(a,b) in zip(ms[:7],rates):
 t=json.loads((d/(m['Model_ID']+'.rates')).read_text());assert a==float(t['input_tokens_standard']) and b==float(t['output_tokens_standard'])
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def audit(k,txt):
 ref=read(gold(k));fields=list(ref[0])
 try:
  c=csv.DictReader(io.StringIO(txt.strip().lstrip('\ufeff')),strict=True);h=c.fieldnames or [];lst=list(c)
  if len(h)!=len(fields) or set(h)!=set(fields) or any(None in x or None in x.values() for x in lst):raise ValueError()
  z={x[hkey].strip():x for hkey in [fields[0]] for x in lst}
  def match(t,r):
   return all(Decimal(t[f].replace(',','').replace('$','').strip())==Decimal(r[f]) if j in (2,3,4) else norm(t[f])==norm(r[f]) if j==5 or (j==1 and k=='W01A') else t[f].strip()==r[f].strip() for j,f in enumerate(fields))
  good=0
  for r in ref:
   try:good+=int(r[fields[0]] in z and match(z[r[fields[0]]],r))
   except InvalidOperation:pass
  return [good==len(ref)==len(z)==len(lst),good,len(lst)]
 except (csv.Error,ValueError):return [False,0,0]
for k in cases:
 t=gold(k).read_text();assert audit(k,t)[0]
 for j in range(6):
  r=list(csv.reader(io.StringIO(t)));r[1][j]='wrong';s=io.StringIO();csv.writer(s).writerows(r);assert not audit(k,s.getvalue())[0]
 assert not audit(k,t+t.splitlines(True)[-1])[0]
prior=.61637395+sum(float(r['Estimated_USD']) for r in read('../outputs/ColumbusBench-Eight/Summary.csv'))
limit=5.0
def price(i,u):return (rates[i][0]*(u['inputTokens']+1.25*u.get('cacheWriteInputTokens',0)+u.get('cacheReadInputTokens',0))+rates[i][1]*u['outputTokens'])/1000000
def bound(k,i):return price(i,dict(inputTokens=(d/(k+'.json')).stat().st_size+1000,outputTokens=4096))
def path(k,i,s):return d/(k+'-%02d.'%i+s)
def paid(k,i):
 p=path(k,i,'usage')
 if p.exists():return price(i,json.loads(p.read_text())['usage'])
 return bound(k,i) if path(k,i,'attempt').exists() else 0
def run(job):
 k,i=job;f=path(k,i,'attempt');f.touch(exist_ok=False)
 t=time.monotonic();p=aws('bedrock-runtime','converse','--model-id',ms[i]['Test_route'],'--cli-input-json','file://wave/'+k+'.json')
 if p.returncode:
  e=re.findall(r'\(\w+Exception\)',p.stderr);print(k,i,e,flush=True);path(k,i,'err').write_text(str(e));return
 x=json.loads(p.stdout);v=''.join(t.get('text','') for t in x['output']['message']['content'])
 save(path(k,i,'response'),v.encode());save(path(k,i,'usage'),json.dumps(dict(usage=x['usage'],stop=x['stopReason'],seconds=round(time.monotonic()-t,3))).encode())
 print(k,i,x['stopReason'],x['usage']['totalTokens'],round(price(i,x['usage']),5),flush=True)
if __name__=='__main__':
 lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 protocol=dict(cases={k:sha.hexdigest() for k in cases for sha in [hashlib.sha256((d/(k+'.json')).read_bytes())]},models=[m['Test_route'] for m in ms],usd_per_million=rates,reference_limit=limit,prior=prior,reserve=.20,scoring='One raw CSV response, no tools or retries. Require normal end, published pass and audit of every field. Report each check separately. Max output 4096 tokens for a 20-21 row CSV. Pilot only.',audit_hash=hashlib.sha256(Path('wave_run.py').read_bytes()).hexdigest())
 save(d/'protocol.json',json.dumps(protocol,indent=2).encode())
 for k in cases:
  jobs=[(k,i) for i in range(15) if not path(k,i,'attempt').exists()]
  reserve=prior+.20+sum(paid(c,i) for c in cases for i in range(15));worst=sum(bound(*j) for j in jobs);print(k,reserve,worst,flush=True)
  if reserve+worst>limit:break
  if '--run' in sys.argv:
   random.Random(18140).shuffle(jobs)
   with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(run,jobs))
