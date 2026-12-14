from wave_run import *
import openpyxl,datetime,math,collections,inspect
d=Path('logistics')
cases={t['Case']:t for t in read('../outputs/ColumbusBench-Occupations/Cases.csv') if t['Case'] in ['W05A','W06A']}
def src(k):return base/'tasks/desk'/cases[k]['Source_ID']
def gold(k):return next((src(k)/'reference_solution').glob('*.csv'))
def check_original():
 a=src('W05A')/'workspace';b=src('W06A')/'workspace'
 wb=openpyxl.load_workbook(next(a.glob('*.xlsx')))
 zone={j:n for rg,n in list(wb['Zones from 972'].values)[3:] for j in range(int(rg[:3]),int(rg[-3:])+1)}
 rates={r[0]:r[1:] for r in list(wb['Ground 2026'].values)[2:]}
 ship={}
 for r in read(next(a.glob('*.csv'))):
  z=zone[int(r['ZIP'].split('-')[0].zfill(5)[:3])]
  large=max(map(int,r['Dims (in)'].split(' x ')))>48
  lbs=r['Weight (lb)'];w=max(30 if large else 1,math.ceil(float(lbs.split()[0])/(16 if 'oz' in lbs else 1)))
  res=r['Ship To Company'].strip().lower() in {'','n/a','-','none'}
  ship[r['Order #']]=(z,w,Decimal(str(rates[w][z-2]))+28*large+Decimal('4.95')*res)
 ref={r['order_id']:(int(r['zone']),int(r['billable_weight']),Decimal(r['shipping_cost'])) for r in read(gold('W05A'))}
 assert ship==ref and len(ref)==62,[(i,ref[i],ship.get(i)) for i in ref if ref[i]!=ship.get(i)]
 units={r['Item']:int(r['Units per Purchase UoM']) for r in read(b/'item_master.csv')}
 def count(item,qty,u):
  assert u.lower() in ('ea','each','bx','box')
  return int(qty)*(1 if u.lower() in ('ea','each') else units[item])
 received=collections.Counter()
 for date,ty,po,it,q,u,*_ in list(openpyxl.load_workbook(next(b.glob('*.xlsx'))).active.values)[2:]:
  num,line=map(int,re.findall('[0-9]+',po));received[(f'{num}-{line:02d}',it)]+=count(it,q,u)*(-1 if ty=='Return' else 1)
 pos={}
 for r in csv.DictReader(next(b.glob('open*.csv')).read_text().splitlines()[2:]):
  line,it=r['PO Line'],r['Item']
  if line in ('4461-02','4470-02'):continue
  x=count(it,r['Qty Ordered'],r['UoM']);y=received[line,it]
  if x!=y:pos[line]=(it,x,y,max(0,x-y),'OVER' if y>x else '')
 ref={r['po_line']:(r['item'],int(r['ordered']),int(r['received']),int(r['open']),r['flag']) for r in read(gold('W06A'))}
 assert pos==ref and len(ref)==23,[(i,ref.get(i),pos.get(i)) for i in set(ref)|set(pos) if ref.get(i)!=pos.get(i)]
 return dict(total_shipping=str(sum(r[-1] for r in ship.values())),lines_due=sum(v[3]>0 for v in pos.values()),over_received=sum(v[-1]=='OVER' for v in pos.values()),open_units=sum(v[3] for v in pos.values()))
def prep(k):
 p=src(k);ask=(p/'task.yaml').read_text().split('ask: |')[1].split('followup:')[0].strip()
 prompt='Complete the following business assignment. Your response will be saved directly as the requested CSV file. Return only the complete CSV including its header. Do not add explanations, Markdown or code fences. All source files follow. Workbook sheets are rendered as CSV, with dates in ISO format.\n\n'+ask
 for f in sorted((p/'workspace').iterdir()):
  manifest=read('../outputs/ColumbusBench-v3/Pilot-files.csv')
  t,=[r for r in manifest if r['id']==('CB3-021' if k=='W05A' else 'CB3-013') and r['path']==f.name]
  assert hashlib.sha256(f.read_bytes()).hexdigest()==t['sha256']
  prompt+='\n\n--- '+f.name+' ---\n'
  if f.suffix!='.xlsx':prompt+=f.read_text(encoding='utf-8-sig');continue
  for w in openpyxl.load_workbook(f):
   s=io.StringIO();writer=csv.writer(s,lineterminator='\n')
   for row in w.values:
    assert not any(str(v).startswith('=') for v in row)
    writer.writerow([v.date().isoformat() if isinstance(v,datetime.datetime) else v for v in row])
   prompt+='\nSheet: '+w.title+'\n'+s.getvalue()
 assert gold(k).read_text().strip() not in prompt
 save(d/(k+'.json'),json.dumps(dict(messages=[dict(role='user',content=[dict(text=prompt)])],inferenceConfig=dict(maxTokens=4096)),indent=1).encode())
def strict(k,txt):
 ref=read(gold(k));cols=list(ref[0]);numeric=cols[1:] if k=='W05A' else cols[2:5]
 try:
  c=csv.DictReader(io.StringIO(txt.strip().lstrip('\ufeff')),strict=True)
  c.fieldnames=[re.sub(r"[ _]+","_",x.lower().strip()) for x in (c.fieldnames or [])]
  if sorted(c.fieldnames or [])!=sorted(cols):return False,0,'Header'
  rs=list(c)
  if any(None in r or None in r.values() for r in rs):return False,0,'Malformed'
  by=collections.defaultdict(list)
  for r in rs:by[r[cols[0]].strip()].append(r)
  correct=0;errs=collections.Counter()
  for r in ref:
   v=by.pop(r[cols[0]],[])
   if len(v)!=1:errs['Duplicate' if v else 'Missing']+=1;continue
   good=True
   for field in cols[1:]:
    x=v[0][field].strip();y=r[field]
    try:same=Decimal(x)==Decimal(y) if field in numeric else x==y
    except InvalidOperation:same=False
    if not same:errs[field]+=1;good=False
   correct+=good
  if by:errs['Extra']=len(by)
  return not errs,correct,', '.join(f'{k} {n}' for k,n in errs.items())
 except csv.Error:return False,0,'Invalid CSV'
if __name__=='__main__':
 print(check_original())
 for k in cases:
  prep(k)
  t=gold(k).read_text();assert strict(k,t)[0] and not strict(k,t+t.splitlines(True)[1])[0]
  for j in range(len(read(gold(k))[0])):
   rr=list(csv.reader(io.StringIO(t)));rr[1][j]='999991';s=io.StringIO();csv.writer(s).writerows(rr);assert not strict(k,s.getvalue())[0]
  print(k,(d/(k+'.json')).stat().st_size)
