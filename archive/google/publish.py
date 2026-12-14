import csv,hashlib,json,math,shutil,collections,zipfile
from pathlib import Path as P
D=P('../../outputs/ColumbusBench-Gemini');A=D.parent/'ColumbusBench-AWS-v1'
def read(n):return list(csv.DictReader((D/(n+'.csv')).open()))
r=read('Decisions');usage=read('Requests')
s=(A/'Index.html').read_text()
pre,rest=s.split('const [models,tasks,icons]=')
(models,tasks,icons),n=json.JSONDecoder().raw_decode(rest)
assert len(r)==126 and len(usage)==132
assert len({(t['Model'],t['Turn']) for t in usage})==132
for m in ['carbon','neon','hydrogen']:
 v={x['Case']:x['Outcome'] for x in r if x['Model']==m}
 assert set(v)=={t['Case'] for t in tasks} and set(v.values())<={'pass','fail','output_limit'}
 models.append(dict(name='Gemini 4 '+m.title(),label='Gemini 4|'+m.title(),brand='Google',states=v,color='#3976da'))
for t in tasks:t['Passes']=str(sum(m['states'][t['Case']]=='pass' for m in models))
scores=[]
for m in models:
 v=m['states'];c=collections.Counter(v.values())
 def score(key):return round(100*sum(t[key] for t in tasks if v[t['Case']]=='pass'),3)
 scores.append(dict(Name=m['name'],Balanced_pct=score('balanced'),Columbus_pct=score('weight'),Pass_rate=round(100*c['pass']/42,3),Passed=c['pass'],Failed=c['fail'],Output_limit=c['output_limit']))
assert [dict((k,str(v)) for k,v in x.items()) for x in scores[:15]]==list(csv.DictReader((A/'Scores.csv').open(encoding='utf-8-sig')))
print(scores[-3:])
with (D/'Scores.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(scores[0]));w.writeheader();w.writerows(sorted(scores,key=lambda x:-x['Balanced_pct']))
total=sum(float(x['USD']) for x in usage)
stops=sum(x['Output_limit'] for x in scores[-3:])
empty=sum(t['Characters']=='0' and t['Stop']=='length' and t['Turn'].startswith('W') for t in usage)
note=f'Gemini hit the output limit on {stops} of 126 assignments. On {empty}, it returned no final text. The limit includes reasoning, so these scores measure what each model delivered within the allowance.'
s=pre+'const [models,tasks,icons]='+json.dumps([models,tasks,icons])+rest[n:]
s=s.replace('15 models','18 models').replace('/15</td>','/18</td>').replace('<small>Revised</small>','<small>Gemini update</small>').replace('850px','1050px').replace('100% / 15','100% / 18')
s=s.replace('How scores work</button>', 'How scores work</button><div style="margin-top:8px;color:#394553">'+note+'</div>')
s=s.replace('<h3>File-based tasks','<h3>Google Gemini</h3><p>'+note+' We used OpenRouter with default reasoning settings and the same task limits as the 15 AWS models. The providers may allocate tokens differently. Google models received the final prompts once.</p><h3>File-based tasks').replace('for every model','for the original 15 models').replace('repeated them for every model','repeated them for the original 15 models')
(D/'Index.html').write_text(s)
for a in ['Versions','Occupations']:shutil.copyfile(A/(a+'.csv'),D/(a+'.csv'))
with (D/'Tasks.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(tasks[0]));w.writeheader();w.writerows(tasks)
(D/'Readme.md').write_text(f"""# Columbus Bench · Gemini update

The 15 original AWS scores are unchanged. The three Google models ran through OpenRouter with provider defaults, data collection denied, no tools and the same 42 task versions and token allowances. Each model received one attempt. Two assignments have an additional simulated conversation turn. The pilot counts. OpenRouter reported ${total:.6f} across 132 requests.

{note} A completed answer can still fail its task checks. We do not infer how often an unconstrained model would succeed. The differences in providers and reasoning defaults limit comparisons.

Scores.csv lists all 18 models. Decisions.csv contains the 126 Google results. Requests.csv contains usage and hashes for all 132 Google responses. The two Q rows per model are first turns. Versions.csv uses representative final prompts for the two conversations. The original benchmark materials document the selection of tasks and the AWS run. Each business function contributes one eighth of the balanced score. The Columbus score uses employment weights across 14 selected occupations. These weights do not estimate the proportion of jobs that AI can automate.
""")
