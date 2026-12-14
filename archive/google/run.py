import auth,requests,sys,json,hashlib,csv,concurrent.futures as cf,time,fcntl
from pathlib import Path as P
sys.path.insert(0,'.')
import chats40 as chat
chat.qa()
D=P('google/data');D.mkdir(exist_ok=True)
lock=open('google/run.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
root=P('../outputs');f=root/'ColumbusBench-AWS-v1';d=P('execution')
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(p.read_bytes())
cases={}
for t in csv.DictReader((f/'Versions.csv').open(encoding='utf-8-sig')):
 k=t['Case'];z=t['Version'];p=d/(z+'.json')
 if not p.exists():
  old=root/('ColumbusBench-'+('Reconciliation' if k.startswith('W01') else 'Logistics-Pilot'))
  q=obj(old/'Inputs.json')[k];assert sha(json.dumps(q,sort_keys=True).encode())==t['Prompt_SHA256']
 else:
  q=obj(p);assert sha(p.read_bytes())==t['Prompt_SHA256']
 assert int(t['Final_max_tokens'])==q['inferenceConfig']['maxTokens']
 if t['First_turn']:
  j=t['First_turn'];a=d/(j+'.json');assert sha(a.read_bytes())==obj(d/(j+'.plan'))['input']
  cases[j]=obj(a);assert cases[j]['messages']==q['messages'][:1]
  assert chat.initial(k)==q['messages'][0]['content'][0]['text']
 cases[k]=q
assert len(cases)==44
rates={'hydrogen':1.5,'neon':3,'carbon':4}
def body(m,k,raw=None):
 q=cases[k];assert set(q)=={'messages','inferenceConfig'} and set(q['inferenceConfig'])=={'maxTokens'}
 msgs=[]
 for v in q['messages']:
  assert len(v['content'])==1 and list(v['content'][0])==['text']
  msgs.append(dict(role=v['role'],content=v['content'][0]['text']))
 if len(msgs)>1:
  assert k in ('W10B','W13A')
  if raw is not None:
   names=chat.address(k,raw)
   msgs[1]['content']=json.dumps(names);msgs[2]['content']=chat.reply(k,names)
 return dict(model='google/gemini-4-'+m,messages=msgs,max_tokens=q['inferenceConfig']['maxTokens'],provider=dict(data_collection='deny',max_price=dict(prompt=rates[m],completion=5*rates[m])))
def estimate(b,m):return (len(json.dumps(b).encode())+1500+5*b['max_tokens'])*rates[m]/1e6
jobs=[(m,k) for k in cases for m in rates]
print('Validated',len(jobs),'requests, conservative reservation',sum(estimate(body(m,k),m) for m,k in jobs))
if len(sys.argv)<2:quit()
token=auth.key()
def file(m,k):return D/(m+'-'+k+'.json')
def get(m,k):
 raw=None
 if len(cases[k]['messages'])>1:raw=obj(file(m,'Q'+k[1:]))['text']
 b=body(m,k,raw);p=file(m,k)
 if p.exists():
  assert obj(p)['request']==b
  return
 p.with_suffix('.attempt').touch(exist_ok=False)
 r=requests.post('https://openrouter.ai/api/v1/chat/completions',headers={'Authorization':'Bearer '+token},json=b,timeout=420,allow_redirects=False)
 v=r.json()
 if 'error' in v or r.status_code!=200:
  print(m,k,r.status_code,str(v.get('error',{}).get('message',''))[:150]);raise RuntimeError()
 c=v['choices'][0];x=c['message'].get('content') or ''
 record=dict(request=b,text=x,sha256=sha(x.encode()),usage=v['usage'],stop=c['finish_reason'],model=v['model'],provider=v['provider'],id=v['id'])
 p.write_text(json.dumps(record))
 print(m,k,record['model'],record['stop'],len(x),record['usage']['cost'])
 assert record['model'].startswith(b['model']) and record['stop'] in ['stop','length'] and record['usage']['cost']<=estimate(b,m)
def spent():return sum(obj(p)['usage']['cost'] for p in D.glob('*.json'))
state=auth.limits(token);print(state)
assert state['limit']==12 and not state['limit_reset']
offset=max(0,state['usage']-spent())
assert not [p for p in D.glob('*.attempt') if not p.with_suffix('.json').exists()]
with cf.ThreadPoolExecutor(18) as pool:
 todo=[(m,k) for m,k in jobs if not file(m,k).exists()]
 pending={}
 while todo or pending:
  for m,k in todo[:]:
   if len(pending)>=18:break
   if len(cases[k]['messages'])>1 and not file(m,'Q'+k[1:]).exists():continue
   reserve=estimate(body(m,k),m)
   if spent()+offset+sum(pending.values())+reserve>=11.90:continue
   pending[pool.submit(get,m,k)]=reserve
   todo.remove((m,k))
  if not pending:raise RuntimeError('budget')
  for future in cf.wait(pending,return_when=cf.FIRST_COMPLETED).done:
   pending.pop(future);future.result()
  print('Subtotal',spent())
