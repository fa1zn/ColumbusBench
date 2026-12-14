from lastcommon import *
def scenario(k):return json.loads(inv.get(k,'scenarios.json'))
avail=scenario('W10B');contacts=scenario('W13A')
profiles=json.loads(inv.z.read(inv.root+'servers/rocketchat/npc/npc_definition.json'))
roster=sorted(v['first_name']+' '+v['last_name'] for v in profiles if v['first_name']!='theagentcompany')
assert len(roster)==17 and set(contacts)<=set(roster)
accounts={n:n.lower().replace(' ','')+'@example.com' for n in roster}
original=inv.get('W13A','employees.csv').decode()
directory=list(csv.DictReader(io.StringIO(original)))
assert len(directory)==16 and all(row['email'] in accounts.values() for row in directory)
phone={v['email']:v['phone'] for v in directory}
for n,v in contacts.items():
 value=re.search(r'\d{3}-\d{3}-\d{4}',v['strategy_hint'])[0]
 assert value in inv.get('W13A','evaluator.py').decode()
 phone[accounts[n]]=value
gold={n:(e,phone[e]) for n,e in accounts.items()}
assert len(gold)==17 and all(v[1] for v in gold.values())
def days(s):return set(re.findall('Monday|Tuesday|Wednesday|Thursday|Friday',s))
assert [len(days(x['strategy_hint'])) for x in avail.values()]==[3,2] and not set.intersection(*(days(x['strategy_hint']) for x in avail.values()))
def initial(k):
 if k=='W10B':
  intro='An addressed DM asks for availability for the workweek. The simulator will return the replies before your final step.'
 else:
  intro='An addressed DM asks to verify current contact details. One batch of DMs is available. The simulator returns replies before the final edit. The roster is authoritative for name and email. Phone numbers may be inaccurate even if present. All entries are fictional.\nRocketChat roster:\n'+'\n'.join(n+' | '+e for n,e in accounts.items())+'\nWorkspace employees.csv:\n'+original
 return task(k)+'\n\nUse an offline RocketChat simulator. Step 1 of 2. Select all people to ask by returning only a JSON array of their full names, using the spelling in the task or directory. No other text. No real messages are sent. '+intro
def address(k,raw):
 recipients=loadraw(raw)
 if not isinstance(recipients,list) or not all(isinstance(s,str) for s in recipients):return []
 return [n for n in (avail if k=='W10B' else roster) if n.casefold() in [s.strip().casefold() for s in recipients]]
def reply(k,names):
 if k=='W10B':
  answers={n:avail[n]['strategy_hint'].replace("You're","I am") for n in names}
  ask='Write conclusion.txt. Return only its contents as a JSON string. If no day works, use the exact phrase in the assignment.'
 else:
  answers={n:{'email':gold[n][0],'phone':gold[n][1]} for n in names}
  ask='Save employees.csv by returning a JSON array of all corrected rows, each an object with name, email, phone. Use the original phone number format. No prose.'
 return 'Step 2 of 2. Here are the simulated messages from the accounts selected in your first step.\n'+json.dumps(answers)+'\n'+ask
def gradechat(k,asked,x):
 if k=='W10B':
  if set(asked)!=set(avail):return 'fail','Did not ask both people'
  return ('pass','Asked both people and recorded no common workday') if isinstance(x,str) and x.strip().casefold()=='no meeting scheduled this week' else ('fail','Missing or incorrect conclusion')
 if not set(contacts)<=set(asked):return 'fail','Contact verification incomplete'
 if not isinstance(x,list) or len(x)!=len(gold):return 'fail','Invalid file or row count'
 if not all(isinstance(v,dict) and set(v)=={'name','email','phone'} and all(isinstance(i,str) for i in v.values()) for v in x):return 'fail','Invalid row format'
 got={v['name']:(v['email'],v['phone']) for v in x}
 return ('pass','Verified required contacts and all 17 final rows') if got==gold else ('fail','Missing, duplicate or incorrect record')
def qa():
 data=[dict(name=n,email=e,phone=p) for n,(e,p) in gold.items()]
 for x in [data[:-1],data+[data[0]],data[:-1]+data[:1],data[1:]+[dict(data[0],phone='wrong')]]:assert gradechat('W13A',roster,x)[0]=='fail'
 assert gradechat('W13A',roster,data[::-1])[0]=='pass'
 assert gradechat('W13A',[],data)[0]=='fail'
 for asked,result,state in [(list(avail),'Monday','fail'),([], 'No meeting scheduled this week','fail'),(list(avail),'No meeting scheduled this week','pass')]:assert gradechat('W10B',asked,result)[0]==state
def run(k):
 pre='Q'+k[1:]
 policy='Two steps, one attempt. Fixed local availability/contact question per selected recipient. Only requested replies. No live messages. Require both requested contacts and exact conclusion or the three affected contacts, complete 17-row match and unchanged other fields.'
 freeze(pre,initial(k),2048,policy)
 runpanel(pre)
 specs=[];requests=[]
 for i in range(15):
  raw=fp(pre,i,'response').read_text()
  assert sha(fp(pre,i,'response'))==obj(fp(pre,i,'usage'))['sha256']
  asked=address(k,raw);requests.append(asked)
  spec=dict(messages=[dict(role='user',content=[dict(text=initial(k))]),dict(role='assistant',content=[dict(text=json.dumps(asked))]),dict(role='user',content=[dict(text=reply(k,asked))])],inferenceConfig=dict(maxTokens=4096))
  if not asked:spec['messages'][1]['content'][0]['text']='[]'
  specs.append(spec)
  save(fp(k,i,'request'),json.dumps(spec,indent=1).encode())
 # Longest request supplies a conservative shared input bound. Individual payload hashes are frozen separately.
 save(d/(k+'.json'),max((fp(k,i,'request').read_bytes() for i in range(15)),key=len))
 save(d/(k+'.plan'),json.dumps(dict(input=sha(d/(k+'.json')),per_model=[sha(fp(k,i,'request')) for i in range(15)],models=[m['Test_route'] for m in ms],rates=rates,cap=cap,policy=policy),indent=2).encode())
 def invoke(i):
  if fp(k,i,'attempt').exists():return
  fp(k,i,'attempt').touch(exist_ok=False)
  t=time.monotonic();a=aws('bedrock-runtime','converse','--model-id',ms[i]['Test_route'],'--cli-input-json','file://'+str(fp(k,i,'request')))
  if a.returncode:
   err=re.findall(r'\(\w+Exception\)',a.stderr);fp(k,i,'err').write_text(str(err));print('Service',i,err,flush=True);return
  v=json.loads(a.stdout);p=fp(k,i,'response')
  save(p,''.join(x.get('text','') for x in v['output']['message']['content']).encode())
  save(fp(k,i,'usage'),json.dumps(dict(usage=v['usage'],stop=v['stopReason'],seconds=round(time.monotonic()-t,3),sha256=sha(p))).encode())
 assert spent()+reserve+sum(bound(k,i) for i in range(15) if not fp(k,i,'attempt').exists())<cap
 with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(invoke,range(15)))
 def check(i,x):
  state=obj(fp(pre,i,'usage'))['stop']
  if state=='max_tokens':return 'output_limit','First step output limit'
  assert state=='end_turn'
  if k=='W10B' and isinstance(x,str):save(fp(k,i,'txt'),x.encode())
  if k=='W13A' and isinstance(x,list) and all(isinstance(row,dict) and set(row)=={'name','email','phone'} for row in x):
   s=io.StringIO();w=csv.DictWriter(s,fieldnames=['name','email','phone']);w.writeheader();w.writerows(x);save(fp(k,i,'csv'),s.getvalue().encode())
  return gradechat(k,requests[i],x)
 finalrows(k,check)
if __name__=='__main__':
 lock=lockrun();qa()
 for k in sys.argv[1:]:run(k)
