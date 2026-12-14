from sixfiles import *
def checkcode(raw):
 raw=raw.strip();match=re.fullmatch(r'```(?:python3?|py)?\s*(.+?)\s*```',raw,re.S|re.I)
 code=match[1] if match else raw
 if not code:raise SyntaxError
 for x in ast.walk(ast.parse(code)):
  if isinstance(x,(ast.Import,ast.ImportFrom)):
   for m in ([a.name for a in x.names] if isinstance(x,ast.Import) else [x.module or '']):
    if m.split('.')[0] in {'ctypes','subprocess','socket','http','urllib','requests','multiprocessing','resource','pty','boto3','importlib','pickle'}:raise ValueError(m)
  if isinstance(x,ast.Call) and getattr(x.func,'id',getattr(x.func,'attr',None)) in ('exec','eval','__import__','system','popen','execv','fork','spawn','symlink','symlink_to'):raise ValueError()
 return code
def verifyfile(p):
 assert p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=8_000_000
 if p.suffix=='.txt':return bool(p.read_text().strip())
 with zipfile.ZipFile(p) as z:
  assert sum(x.file_size for x in z.infolist())<40_000_000
  assert not any('externalLinks' in n or 'vbaProject' in n or '../' in n for n in z.namelist())
  key={'.xlsx':'xl/workbook.xml','.pptx':'ppt/presentation.xml','.docx':'word/document.xml'}[p.suffix]
  if key not in z.namelist():return False
  assert z.testzip() is None
  et.fromstring(z.read(key))
 return True
def local(k,i):
 p=fp(k,i,'response');meta=obj(fp(k,i,'usage'));assert sha(p)==meta['sha256']
 log=fp(k,i,'checked');dest=d/k/sha(p)
 if log.exists():return obj(log)
 state='unresolved';detail='';made=[]
 if meta['stop']=='max_tokens':state='output_limit';detail='Output limit'
 elif meta['stop']!='end_turn':detail='Check stop reason'
 else:
  try:
   code=checkcode(p.read_text())
   with tempfile.TemporaryDirectory(dir='/private/tmp') as td:
    q=Path(td);shutil.copytree(d/k/'inputs',q,dirs_exist_ok=True)
    x=run(q,code);assert x.returncode!=73
    for name in outputs[k]:
     f=q/name
     if f.is_file() and verifyfile(f):
      dest.mkdir(exist_ok=True);save(dest/name,f.read_bytes());made.append(name)
    if len(made)<len(outputs[k]):
     errors=re.findall(rb'(?m)^(\w+(?:Error|Exception)):',x.stderr)
     err=errors[-1].decode() if errors else 'No complete deliverable'
     state='unresolved' if err in ['PermissionError','ModuleNotFoundError','ImportError'] else 'fail'
     detail=err+'. Missing '+', '.join(n for n in outputs[k] if n not in made)
     if x.stderr:save(fp(k,i,'trace'),x.stderr[-600:])
    else:detail='File checks complete. Rubric review pending.'
  except SyntaxError:state='fail';detail='Missing or invalid Python'
  except (ValueError,AssertionError,zipfile.BadZipFile,et.ParseError,subprocess.TimeoutExpired) as ex:detail='Review '+type(ex).__name__
 record=dict(Model=ms[i]['Model_ID'],Case=k,Outcome=state,Details=detail,USD=price(i,meta['usage']),Seconds=meta['seconds'],Stop=meta['stop'],SHA256=meta['sha256'],Files={n:sha(dest/n) for n in made})
 save(log,json.dumps(record).encode());return record
def process(k):
 path=d/(k+'.results')
 old={r['Model']:r for r in obj(path)} if path.exists() else {}
 rows=[]
 for i in range(15):
  if fp(k,i,'usage').exists():
   x=local(k,i);rows.append(old.get(x['Model'],x))
 path.write_text(json.dumps(rows,indent=2))
 print(k,collections.Counter(r['Outcome'] for r in rows),flush=True)
if __name__=='__main__':
 for k in sys.argv[1:]:process(k)
