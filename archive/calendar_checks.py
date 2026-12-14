from batch import *
from datetime import date,timedelta
import calendar
path=d/'W04A'
rub=obj(path/'rubric.json');assert len(rub)==48 and sum(x['score'] for x in rub)==125
save(path/'review-rule.txt',b'Use the 48 published rubric items, worth 125 possible points. A complete pass requires all applicable checks, one working file and a normal stop. Output limits are unsuccessful. Hold uncertain layout, dates or visual judgments for blinded review. No inference from model identity. No resubmissions.')
days={date(2025,12,1)+timedelta(days=i) for i in range(151)}
def detect(w):
 month={};valid=set()
 for s in w:
  hits=[m for m in [12,1,2,3,4] if calendar.month_abbr[m].lower() in s.title.lower()]
  if len(hits)==1:month[hits[0]]=s
  for row in s.values:
   for v in row:
    if isinstance(v,date):valid.add(v.date() if hasattr(v,'date') else v)
 return list(month)==[12,1,2,3,4],len(w.sheetnames),len(days-valid)
w=openpyxl.Workbook();w.remove(w.active)
for m in [12,1,2,3,4]:
 s=w.create_sheet(calendar.month_name[m])
 for dt in sorted(days):
  if dt.month==m:s.append([dt])
w.create_sheet('Time Off Requests')
assert detect(w)==(True,6,0)
w['April']['A1']=None
assert detect(w)==(True,6,1)
w.remove(w['April'])
assert detect(w)==(False,5,30)
print('Month order and date coverage controls OK')
