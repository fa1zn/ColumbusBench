from rescore40 import *
import batch,os
folder=Path('clarify')
codes=['16B','18B']
def slowaws(*args):
 return subprocess.run(['aws',*args,'--no-cli-pager','--output','json','--cli-read-timeout','600'],text=True,capture_output=True)
notes=Path('sensitivity/Template-note.md').read_text()
notes={'16B':notes.split('## Fulfillment analysis')[1].strip(),'18B':notes.split('## Production planning')[1].split('## Fulfillment analysis')[0].strip()}
if __name__=='__main__':
 lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert cap==40 and os.environ['AWS_PROFILE']=='columbusbench' and os.environ['AWS_MAX_ATTEMPTS']=='1'
 assert aws('sts','get-caller-identity').returncode==0
 batch.aws=slowaws
 protocol='One attempt per model per task at 8192 output tokens. Only the two previously proposed instruction notes change. Score the full replacement panels including all failures. Primary endpoint strict pass, secondary endpoints complete file sets and output limits. Preserve both earlier versions. No best of selection. No retries. Service errors unscored. Exclude no case based on performance.'
 jobs=[]
 for c in codes:
  old='C'+c;k='N'+c
  spec=obj(d/(old+'.plan'));q=obj(d/(old+'.json'))
  assert spec['input']==sha(d/(old+'.json')) and spec['models']==[m['Test_route'] for m in ms] and spec['policy']==policy
  assert spec['rubric']==sha(d/old/'rubric.json') and all(sha(d/old/'inputs'/n)==h for n,h in spec['files'].items())
  assert q['inferenceConfig']==dict(maxTokens=8192)
  q['messages'][0]['content'][0]['text']+='\n\n'+notes[c]
  save(d/(k+'.json'),json.dumps(q,indent=1).encode())
  spec.update(input=sha(d/(k+'.json')),baseline=old,trial=protocol,trial_ceiling=40.50)
  save(d/(k+'.plan'),json.dumps(spec,indent=2).encode())
  (d/k/'inputs').mkdir(parents=True,exist_ok=True)
  for f in (d/old/'inputs').iterdir():save(d/k/'inputs'/f.name,f.read_bytes())
  save(d/k/'rubric.json',(d/old/'rubric.json').read_bytes())
  for i in range(15):
   assert not fp(k,i,'attempt').exists()
   assert sha(fp(old,i,'response'))==obj(fp(old,i,'usage'))['sha256']
   jobs.append((k,i))
 maximum=spent()+reserve+sum(bound(*j) for j in jobs)
 assert maximum<40.50
 print('maximum incl holds',maximum,flush=True)
 save(folder/'protocol.json',json.dumps(dict(protocol=protocol,maximum=maximum,before=spent(),cap=cap,ceiling=40.50,notes=notes),indent=2).encode())
 jobs.sort(key=lambda j:-obj(fp('C'+j[0][1:],j[1],'usage'))['seconds'])
 with concurrent.futures.ThreadPoolExecutor(14) as ex:
  active={}
  while jobs or active:
   booked=spent()+reserve+sum(bound(*j) for j in active.values() if not fp(*j,'attempt').exists())
   while jobs and len(active)<14:
    possible=[j for j in jobs if booked+bound(*j)<=40]
    if not possible:
     if active:break
     if spent()>=40:print('STOP',spent());sys.exit(1)
     possible=[j for j in jobs if booked+bound(*j)<=40.50]
     assert possible
     print('temporary headroom',spent(),flush=True)
    j=possible[0];jobs.remove(j);booked+=bound(*j);active[ex.submit(call,j)]=j
   done,_=concurrent.futures.wait(active,return_when=concurrent.futures.FIRST_COMPLETED)
   for f in done:
    f.result();k,i=active.pop(f);assert fp(k,i,'usage').exists()
   print('completed',30-len(jobs)-len(active),flush=True)
 print('estimated with holds',spent())
