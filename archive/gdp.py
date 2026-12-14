from batch import *
import bookrun
from seven.sandbox import run
def prep(k):
 import duckdb
 a=next(x for x in read('../outputs/ColumbusBench-Occupations/Cases.csv') if x['Case']==k)
 prompt,rub,files=duckdb.execute("select prompt,rubric_json,reference_files from 'data.parquet' where task_id=?",[a['Source_ID']]).fetchone()
 assert not files and hashlib.sha256((prompt+rub).encode()).hexdigest()==a['Record_SHA256']
 ext={'W21A':'docx','W04A':'xlsx'}[k]
 test='from docx import Document; Document().save("answer.docx")' if ext=='docx' else 'import openpyxl;openpyxl.Workbook().save("answer.xlsx")'
 with tempfile.TemporaryDirectory(dir='/private/tmp') as t:
  q=Path(t);assert run(q,test).returncode==0 and zipfile.is_zipfile(q/('answer.'+ext))
 root=d/k;(root/'inputs').mkdir(parents=True,exist_ok=True)
 assert not list((root/'inputs').iterdir())
 save(root/'rubric.json',rub.encode())
 query='Return only one complete Python 3.12 script. It runs once offline in an empty directory. Use the standard library, python-docx, openpyxl, pandas or numpy. No network or subprocesses. Save your requested deliverable as answer.'+ext+'.\n\n'+prompt
 save(d/(k+'.json'),json.dumps(dict(messages=[dict(role='user',content=[dict(text=query)])],inferenceConfig=dict(maxTokens=8192)),indent=1).encode())
 save(d/(k+'.plan'),json.dumps(dict(input=sha(d/(k+'.json')),models=[m['Test_route'] for m in ms],rates=rates,cap=cap,policy='One offline script. Source rubric scored item by item. No output repair. Incomplete responses recorded separately. Report partial credit separately from binary checks.',rubric=sha(root/'rubric.json')),indent=2).encode())
 print(k,len(json.loads(rub)),max(bound(k,i) for i in range(15)),flush=True)
 return ext
def assess(k,ext):
 bookrun.folder=lambda k:d/k
 bookrun.gold=lambda k:Path('answer.'+ext)
 bookrun.execute(k)
 rows=[]
 for i,m in enumerate(ms):
  if not fp(k,i,'usage').exists():continue
  meta=obj(fp(k,i,'usage'));assert sha(fp(k,i,'response'))==meta['sha256']
  file=fp(k,i,'xlsx');detail=fp(k,i,'run').read_text()
  if ext=='docx' and file.exists():file.rename(fp(k,i,'docx'))
  state='output_limit' if meta['stop']=='max_tokens' else 'unresolved' if detail in ['Workbook created','Sandbox review','Execution timeout'] else 'fail'
  rows.append(dict(Model=m['Model_ID'],Case=k,Outcome=state,Details=detail.replace('Workbook created','File produced, rubric review required'),USD=price(i,meta['usage']),Seconds=meta['seconds'],Stop=meta['stop'],SHA256=meta['sha256']))
 (d/(k+'.results')).write_text(json.dumps(rows,indent=2))
 print(k,collections.Counter(r['Outcome'] for r in rows),spent(),flush=True)
 return rows
if __name__=='__main__':
 for k in sys.argv[2:]:
  ext=prep(k)
  if sys.argv[1]=='run':
   lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX)
   submit(k);rows=assess(k,ext);lock.close()
   if len(rows)<15:break
