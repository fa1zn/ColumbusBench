import sys
sys.path.insert(0,'.')
import csv,json,collections,hashlib,subprocess
from pathlib import Path as P
import chats40 as chat, rooms40, retail,api40,devtest40 as dev,rounds,logtest,wave_run
D=P('google/data');G=P('google');O=P('../outputs/ColumbusBench-Gemini');O.mkdir(exist_ok=True)
def obj(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def read(n):return list(csv.DictReader((P('../outputs/ColumbusBench-AWS-v1')/(n+'.csv')).open(encoding='utf-8-sig')))
subprocess.run(['bash','crmpy.sh','google/crm.py'],check=True)
grades=obj(G/'crm.json')
grades.update(obj(G/'business.json'))
grades.update(obj(G/'reviewed.json'))
grades.update(obj(G/'letter-decisions.json'))
rows=[];usage=[];base=None
tasks={x['Case']:x for x in read('Tasks')}
def score(p,k,x,m):
 global base
 if x['stop']=='length':return 'output_limit'
 assert x['stop']=='stop'
 t=x['text']
 if k in ['W10B','W13A']:
  first=obj(D/(m+'-Q'+k[1:]+'.json'))
  if first['stop']=='length':return 'output_limit'
  asked=chat.address(k,first['text'])
  assert x['request']['messages'][2]['content']==chat.reply(k,asked)
  return chat.gradechat(k,asked,chat.loadraw(t))[0]
 if p.stem in grades:return grades[p.stem]
 if k=='W07B':return 'pass' if retail.verify(t) else 'fail'
 if k=='W10A':return rooms40.check(0,chat.loadraw(t))[0]
 if k.startswith('W19'):return api40.scoreapi(k,t)[0]
 if k.startswith('W20'):
  if base is None:base=dev.checkunit()
  return dev.validate(k,t,base)[0]
 if k in wave_run.cases or k in logtest.cases or k in rounds.cases:
  module=wave_run if k in wave_run.cases else logtest if k in logtest.cases else rounds
  if module.gold(k).suffix=='.csv':
   valid=(wave_run.audit if module==wave_run else module.strict)(k,t)[0]
   if not valid:return 'fail'
 return 'pending'
for p in sorted(D.glob('*.json')):
 m,k=p.stem.split('-');x=obj(p);u=x['usage']
 assert x['sha256']==sha(x['text'].encode()) and x['model']==x['request']['model']=='google/gemini-4-'+m
 assert not u['is_byok'] and x['stop'] in ('length','stop')
 usage.append(dict(Model=m,Turn=k,Stop=x['stop'],Provider=x['provider'],Input=u['prompt_tokens'],Output=u['completion_tokens'],Reasoning=u['completion_tokens_details'].get('reasoning_tokens',0),Characters=len(x['text']),USD=u['cost'],SHA256=x['sha256']))
 if k.startswith('Q'):continue
 v=score(p,k,x,m)
 rows.append(dict(Model=m,Case=k,Task=tasks[k]['Task'],Outcome=v))
def write(n,a):
 with (O/(n+'.csv')).open('w') as f:
  w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
write('Requests',usage);write('Decisions',rows)
print(len(usage),sum(x['USD'] for x in usage),len(rows),collections.Counter(x['Outcome'] for x in rows))
print([x['Model']+'-'+x['Case'] for x in rows if x['Outcome'] not in ('pass','fail','output_limit')])
