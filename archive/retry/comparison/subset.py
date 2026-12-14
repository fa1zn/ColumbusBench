from status import *
weights={x['Case']:x for x in read(O/'ColumbusBench-Gemini/Tasks.csv')}
base=read(O/'ColumbusBench-Audit/Attempts.csv')
final=[]
for m in dict.fromkeys(x['Model'] for x in base):
 original={x['Case']:x['Outcome'] for x in base if x['Model']==m}
 adjustments={t['Case']:t['State'] for t in detail if t['Model']==m}
 assert set(adjustments)=={k for k,s in original.items() if s=='output_limit'}
 if not all(v in ['pass','fail','output_limit'] for v in adjustments.values()):continue
 revised={**original,**adjustments}
 def pts(v,rule):
  return round(sum(float(weights[k][rule]) for k in v if v[k]=='pass')*100,3)
 rescued=[k for k,v in adjustments.items() if v=='pass']
 assert len(revised)==42 and sum(v=='pass' for v in revised.values())==sum(v=='pass' for v in original.values())+len(rescued)
 final.append(dict(Model=m,First_passes=sum(v=='pass' for v in original.values()),Retried=len(adjustments),New_passes=len(rescued),Still_limited=sum(v=='output_limit' for v in adjustments.values()),Failed_checks=sum(v=='fail' for v in adjustments.values()),Total_passes=sum(v=='pass' for v in revised.values()),Original_balanced=pts(original,'balanced'),Retry_balanced=pts(revised,'balanced'),Original_local=pts(original,'weight'),Retry_local=pts(revised,'weight')))
if final:
 table('Completed-models',final)
 print(final)
