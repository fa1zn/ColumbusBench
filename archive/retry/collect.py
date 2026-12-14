from plan import *
jobs=setup();out=R/'returned';out.mkdir(exist_ok=True)
for m in ('carbon','neon','hydrogen'):
 p=R/'batches'/(m+'.status');x=obj(p)
 if x['status']!='completed':print(m,x['status']);continue
 assert x['usage']['is_byok']==False
 index={v['case']:k for k,v in jobs.items() if v['target']=='google/gemini-4-'+m}
 assert len(index)==len(x['results']) and set(index)=={v['custom_id'] for v in x['results']}
 for r in x['results']:
  k=r['custom_id'];tag=index[k]
  if r.get('error') or r['response']['status_code']!=200:print('service error',tag);continue
  b=r['response']['body'];c=b['choices'][0];t=c['message']['content'] or '';u=b['usage']
  assert b['model'].split(':')[0] in [jobs[tag]['target'],x['model']] and x['model'].startswith(jobs[tag]['target']) and c['finish_reason'] in ['length','stop']
  if u['completion_tokens']>jobs[tag]['limit']:
   assert c['finish_reason']=='length' and not t and u['completion_tokens_details']['reasoning_tokens']==u['completion_tokens']
   write(R/(tag+'.overrun'),dict(requested=jobs[tag]['limit'],reported=u['completion_tokens'],state='length',visible=0))
  write(out/(tag+'.json'),dict(text=t,sha256=sha(t.encode()),stop=c['finish_reason'],provider=x['provider'],model=b['model'],usage=u,usd=u.get('cost')))
 print(m,x['request_counts'],x['usage']['cost'])
print('received',len(list(out.glob('*.json'))))
