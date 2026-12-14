from plan import *
jobs=setup()
D=O/'ColumbusBench-Comparison';D.mkdir(exist_ok=True)
def table(n,rows):
 with (D/(n+'.csv')).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def status(tag):
 j=jobs[tag];p=R/'returned'/(tag+'.json')
 state='queued locally'
 if j['route']=='OpenRouter':
  b=obj(R/'batches'/(j['target'].split('-')[-1]+'.status'));state=b['status']
 elif (A/(tag+'.attempt')).exists():state='service error' if (A/(tag+'.err')).exists() else 'submitted'
 if not p.exists():return state,'','',''
 x=obj(p)
 assert x['sha256']==sha(x['text'].encode())
 g=R/'grades'/(tag+'.json');state='awaiting review';reason=''
 if g.exists():
  v=obj(g);assert v['sha256']==x['sha256']
  state=v['state'];reason=v['reason']
  if state=='pass' and str(reason)=='{}':reason='All row checks passed'
  if reason.startswith('Missing deliverable'):
   import re
   q=R/'files'/tag[:4]/x['sha256'][:12]/'trace'
   if q.exists():
    errors=re.findall(r'^([a-zA-Z]+(?:Error|Exception)):',q.read_text(errors='ignore'),re.M)
    if errors:reason+=' ('+errors[-1]+')'
  if reason=='Workbook created':
   k=tag[:4];record=obj(R/'files'/k/(k+'.grade'))[str(int(tag[-2:]))]
   assert record['passed']==(state=='pass')
   failed=[t['name'] for t in record['checks'] if t.get('required') and not t['passed']]
   reason='Failed workbook checks: '+', '.join(failed) if failed else 'All required workbook checks passed'
  assert (x['stop']=='length')==(state=='output_limit')
 return state,x['sha256'],reason,x['usage'].get('completion_tokens',x['usage'].get('outputTokens'))
detail=[];summary=[]
for tag,j in jobs.items():
 state,h,reason,used=status(tag)
 detail.append(dict(Route=j['route'],Model=j['model'],Case=j['case'],Original_limit=j['limit']//2,Retry_limit=j['limit'],Output=used,State=state,Reason=reason,SHA256=h))
for route in ['AWS','OpenRouter']:
 a=[x for x in detail if x['Route']==route]
 summary.append(dict(Route=route,Eligible=len(a),Returned=sum(bool(x['SHA256']) for x in a),Passed=sum(x['State']=='pass' for x in a),Failed=sum(x['State']=='fail' for x in a),Output_limit=sum(x['State']=='output_limit' for x in a),Unresolved=sum(x['State'] not in ['pass','fail','output_limit'] for x in a)))
table('Coverage',summary);table('Attempts',detail)
print(summary)
print('pending',collections.Counter(x['Case'] for x in detail if x['State']=='awaiting review'))
for m in ('carbon','hydrogen','neon'):
 b=obj(R/'batches'/(m+'.status'));print(m,b['status'],(b.get('usage') or {}).get('cost'))
(D/'Readme.md').write_text("""# Columbus Bench | Retry comparison

This is a separate run. The original scores stay fixed. Only the 189 model-task pairs that previously reached their output limit qualify. Each gets one new attempt with twice the original limit. No changes to reasoning settings or assignment text. The original checks still apply. Every other pair retains its first result, including completed failures. The smaller diagnostic plays no part in the score. This policy tests access to one extra attempt and more output space together.

The Google retries use OpenRouter Batch with the same model slugs. Batching changes the service route. Exact infrastructure and sampling can vary. These results cannot isolate a causal effect of increasing the limit.

Coverage.csv tracks returns and final decisions. Attempts.csv lists eligible pairs only. Unresolved entries receive no score and are not counted as wrong. A comparison across all 18 models requires final decisions for all 189 entries.
""")
