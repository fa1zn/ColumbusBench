from pathlib import Path as P
import sys,json,requests,time,csv,hashlib
sys.path.insert(0,'google')
import auth
R=P('retry');D=R/'batches';D.mkdir(exist_ok=True)
def load(p):return json.loads(p.read_bytes())
def write(p,x):
 tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(x));tmp.replace(p)
token=auth.key();url='https://openrouter.ai/api/v1/'
def api(path,body=None):
 r=requests.request('POST' if body else 'GET',url+path,json=body,headers={'Authorization':'Bearer '+token},timeout=120,allow_redirects=False)
 if r.status_code not in [200,202,201]:
  print(r.status_code,str(r.json().get('error',{}).get('message',''))[:220]);r.raise_for_status()
 return r.json()
catalog={x['id']:x for x in load(R/'catalog.json')['data']}
plans={};bill=0
for m in ['carbon','neon','hydrogen']:
 model='google/gemini-4-'+m
 rate=catalog[model+':batch']['pricing']
 req=[]
 for t in csv.DictReader(open('../outputs/ColumbusBench-Audit/Rerun-scenario.csv')):
  if t['Model']!='Gemini 4 '+m.title():continue
  k=t['Case'];x=load(P('google/data')/(m+'-'+k+'.json'))
  assert x['stop']=='length' and x['model']==model
  b=x['request'];b['max_tokens']*=2
  assert b['max_tokens']==int(t['Proposed_total_tokens']) and len(b['messages'])==1 and set(b)=={'messages','model','max_tokens','provider'}
  assert b.pop('provider')['data_collection']=='deny'
  req.append(dict(custom_id=k,body=b))
  bill+=float(rate['prompt'])*(x['usage']['prompt_tokens']+1024)+float(rate['completion'])*b['max_tokens']
 body=dict(endpoint='/v1/chat/completions',model=model,requests=req)
 p=D/(m+'.plan')
 if not p.exists():write(p,body)
 assert load(p)==body
 plans[m]=body
assert sum(len(x['requests']) for x in plans.values())==77 and bill<7.50
if 'submit' in sys.argv:
 s=auth.limits(token);c=api('credits')['data'];balance=c['total_credits']-c['total_usage']
 print('reserve',bill,'balance',balance)
 assert s['limit']==25 and s['limit_reset']==None and min(balance,s['limit_remaining'])>bill+.1
 for m,b in plans.items():
  dest=D/(m+'.status')
  if dest.exists():continue
  flag=D/(m+'.submitted');flag.touch(exist_ok=False)
  try:x=api('batches',b)
  except requests.HTTPError as e:
   if e.response.status_code in (400,402,403,404,422):flag.rename(D/(m+'.rejected'))
   raise
  write(dest,x);print(m,x['status'],x.get('provider'),x['request_counts'])
for m,b in plans.items():
 p=D/(m+'.status')
 if not p.exists():continue
 x=load(p)
 if x['status'] not in ('completed','failed','cancelled','expired'):
  x=api('batches/'+x['id']);write(p,x)
 print(m,x['status'],x.get('provider'),x.get('request_counts'),str(x.get('error'))[:160])
