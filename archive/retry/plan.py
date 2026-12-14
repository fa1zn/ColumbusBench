import sys,json,hashlib,csv,collections
from pathlib import Path as P
sys.path.insert(0,'.')
from batch import ms,price,aws
R=P('retry');A=R/'aws';A.mkdir(exist_ok=True);O=P('../outputs')
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def obj(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,data):
 b=json.dumps(data).encode()
 if p.exists():assert p.read_bytes()==b
 else:
  f=p.with_suffix(p.suffix+'.tmp');f.write_bytes(b);f.rename(p)
def setup():
 targets=read(O/'ColumbusBench-Audit/Rerun-scenario.csv')
 outcomes=read(O/'ColumbusBench-Audit/Attempts.csv')
 assert len(targets)==189 and {(x['Model'],x['Case']) for x in targets}=={(x['Model'],x['Case']) for x in outcomes if x['Outcome']=='output_limit'}
 versions={x['Case']:x for x in read(O/'ColumbusBench-Gemini/Versions.csv')}
 scores=read(O/'ColumbusBench-Gemini/Scores.csv');names=[x['Name'] for x in scores]
 jobs={}
 for t in targets:
  k=t['Case'];s=versions[k];name=t['Model'];tag=f"{k}-{names.index(name):02}"
  q=P('execution')/(s['Version']+'.json')
  if q.exists():
   assert sha(q.read_bytes())==s['Prompt_SHA256'];req=obj(q)
  else:
   req=obj(O/('ColumbusBench-Reconciliation' if k.startswith('W01') else 'ColumbusBench-Logistics-Pilot')/'Inputs.json')[k]
   assert sha(json.dumps(req,sort_keys=True).encode())==s['Prompt_SHA256']
  assert req['inferenceConfig']==dict(maxTokens=int(s['Final_max_tokens'])) and not s['First_turn']
  limit=2*req['inferenceConfig']['maxTokens'];assert limit==int(t['Proposed_total_tokens'])
  req['inferenceConfig']['maxTokens']=limit
  job=dict(model=name,case=k,version=s['Version'],route=t['Route'],limit=limit)
  if t['Route']=='AWS':
   i,=[i for i,m in enumerate(ms) if m['Name']==name]
   p=A/(tag+'.request');write(p,req)
   assert obj(p)==req
   job.update(i=i,target=ms[i]['Test_route'],reserve=price(i,dict(inputTokens=1.25*(len(p.read_bytes())+1024),outputTokens=limit)),digest=sha(p.read_bytes()))
  else:
   m=name.split()[-1].lower();b=obj(R/'batches'/(m+'.plan'))
   body,=[x['body'] for x in b['requests'] if x['custom_id']==k]
   assert body['max_tokens']==limit and body['messages']==[dict(role=a['role'],content=a['content'][0]['text']) for a in req['messages']]
   assert 'reasoning' not in body
   job.update(target=body['model'],digest=sha(json.dumps(body).encode()))
  jobs[tag]=job
 assert len(jobs)==189 and sum(x['route']=='AWS' for x in jobs.values())==112
 write(R/'jobs.json',jobs)
 return jobs
if __name__=='__main__':
 j=setup();print(len(j),sum(x.get('reserve',0) for x in j.values()))
