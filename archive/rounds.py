from logrun import *
import logrun as prev,openpyxl,zipfile,sys,ast
d=Path('execution')
out=Path('../outputs/ColumbusBench-Execution')
cases={t['Case']:t for t in read('../outputs/ColumbusBench-Occupations/Cases.csv') if t['Benchmark']=='Business Bench' and t['Case'] not in ['W01A','W01B','W05A','W06A']}
codes=dict(zip(cases,['007','006','012','032','047','022']))
def src(k):return base/'tasks/desk'/cases[k]['Source_ID']
def gold(k):return next((src(k)/'reference_solution').iterdir())
def folder(k):return Path('edition/local/CB3-'+codes[k])
def fp(k,i,t):return d/(k+'-%02d.'%i+t)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def prepare(k):
 p=src(k);ask=(p/'task.yaml').read_text().split('ask: |')[1].split('followup:')[0].strip()
 q=folder(k);w=q/'inputs';a=next(t for t in read('../outputs/ColumbusBench-Design/Inputs.csv') if t['ID']==q.name)
 assert sha(q/'prompt')==a['Prompt SHA256'] and hashlib.sha256(json.dumps({str(f.relative_to(w)):sha(f) for f in w.rglob('*') if f.is_file()},sort_keys=True).encode()).hexdigest()==a['Input set SHA256']
 for f in (p/'workspace').rglob('*'):
  if f.is_file():assert sha(f)==sha(w/f.relative_to(p/'workspace'))
 if gold(k).suffix=='.xlsx':
  prompt=(q/'prompt').read_text();maximum=8192;assert ask in prompt
 else:
  prompt='Complete the following business assignment. Your response will be saved directly as the requested CSV file. Return only the complete CSV including its header. Do not add explanations, Markdown or code fences. All source files follow. Workbook sheets are rendered as CSV, with dates in ISO format. PDF files are supplied as extracted text.\n\n'+ask;maximum=4096
  for f in sorted(w.rglob('*')):
   if not f.is_file() or f.suffix=='.pdf':continue
   prompt+='\n\n--- '+str(f.relative_to(w))+' ---\n'
   if f.suffix!='.xlsx':prompt+=f.read_text(encoding='utf-8-sig');continue
   for sheet in openpyxl.load_workbook(f):
    s=io.StringIO();writer=csv.writer(s,lineterminator='\n')
    for row in sheet.values:
     assert not any(str(x).startswith('=') for x in row)
     writer.writerow([x.date().isoformat() if isinstance(x,datetime.datetime) else x for x in row])
    prompt+='\nSheet: '+sheet.title+'\n'+s.getvalue()
  assert gold(k).read_text().strip() not in prompt
 save(d/(k+'.json'),json.dumps(dict(messages=[dict(role='user',content=[dict(text=prompt)])],inferenceConfig=dict(maxTokens=maximum)),indent=1).encode())
def strict(k,txt):
 ref=read(gold(k));cols=list(ref[0]);num={'amount','annual_value','each_occurrence','aggregate','renewal_months','amount_disallowed'}
 try:
  c=csv.DictReader(io.StringIO(txt.strip().lstrip('\ufeff')),strict=True);c.fieldnames=[re.sub(r'[ _]+','_',x.strip().lower()) for x in (c.fieldnames or [])]
  if sorted(c.fieldnames)!=sorted(cols):return False,0,'Header'
  by=collections.defaultdict(list)
  for r in c:
   if None in r or None in r.values():return False,0,'Malformed'
   by[r[cols[0]].strip()].append(r)
  count=0;errs=collections.Counter()
  for r in ref:
   v=by.pop(r[cols[0]],[])
   if len(v)!=1:errs['Missing or duplicate']+=1;continue
   good=True
   for col in cols[1:]:
    x=v[0][col].strip();y=r[col].strip()
    try:ok=Decimal(x)==Decimal(y) if col in num else bool(x) if col=='reason' else ' '.join(x.casefold().split())==' '.join(y.casefold().split())
    except InvalidOperation:ok=False
    if not ok:errs[col]+=1;good=False
   count+=good
  if by:errs['Extra']=len(by)
  return not errs,count,str(dict(errs))
 except csv.Error:return False,0,'Invalid CSV'
def grade(k,live=False):
 with tempfile.TemporaryDirectory(dir='/private/tmp') as td:
  root=Path(td);b=root/'bb';b.mkdir();shutil.copytree(base/'bench',b/'bench');shutil.copytree('v3/deps',root/'deps')
  shutil.copytree(src(k),b/'tasks/desk'/k);f=gold(k)
  def sample(n):
   p=b/'samples'/(k+'_'+n);p.mkdir(parents=True);return p/f.name
  sample('missing');shutil.copyfile(f,sample('reference'))
  if f.suffix=='.csv':
   assert strict(k,f.read_text())[0]
   for mode in ('drop','duplicate','cell','empty'):
    a=list(csv.reader(f.open()))
    if mode=='drop':a.pop()
    if mode=='duplicate':a.append(a[1])
    if mode=='cell':a[1][1]='WRONG'
    if mode=='empty':a=a[:1]
    p=sample(mode)
    with p.open('w') as dst:csv.writer(dst).writerows(a)
    assert not strict(k,p.read_text())[0]
  else:
   shutil.copytree('seven/xl',root/'xl');book=openpyxl.load_workbook(f)
   for sh in book:
    for cell in list(sh._cells.values()):
     if cell.data_type=='f':cell.value=0
   book.save(sample('broken'))
  if live:
   for i in range(15):
    file=fp(k,i,'response' if f.suffix=='.csv' else 'xlsx')
    if file.exists() and file.stat().st_size:shutil.copyfile(file,sample(str(i)))
  code=inspect.getsource(__import__('loggrade').grade).split('(b/\'test.py\').write_text("""')[1].split('""")')[0]
  (b/'test.py').write_text(code)
  (b/'run.sh').write_text((base/'run.sh').read_text().replace('env -i ','env -i BENCH_RECALC=formulas ').replace('PYTHONPATH="','PYTHONPATH="$PWD/../xl:'))
  r=subprocess.run(['bash','run.sh'],cwd=b,capture_output=True,timeout=700)
  assert not r.returncode,r.stderr[-150:]
  g={x.split('_')[1]:v for x,v in map(json.loads,(root/'tests').read_text().splitlines())}
  assert g['reference']['passed'] and not g['missing']['passed']
  for t in ('drop','duplicate','empty','broken'):
   if t in g:assert not g[t]['passed']
  (d/(k+'.grade')).write_text(json.dumps(g,indent=1))
  return g
if __name__=='__main__':
 for k in cases:
  prepare(k);g=grade(k);print(k,(d/(k+'.json')).stat().st_size,[(n,x['passed']) for n,x in g.items()],flush=True)
