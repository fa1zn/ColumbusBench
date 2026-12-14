from rounds import *
from seven.sandbox import run as sandbox
def execute(k):
 for i in range(15):
  path=fp(k,i,'response')
  if not path.exists() or fp(k,i,'run').exists():continue
  raw=path.read_text().strip();match=re.fullmatch(r'```(?:python3?|py)?\s*(.+?)\s*```',raw,re.S|re.I)
  code=match[1] if match else raw
  status='No file'
  try:
   if not code:raise SyntaxError()
   for x in ast.walk(ast.parse(code)):
    if isinstance(x,(ast.Import,ast.ImportFrom)):
     for m in ([a.name for a in x.names] if isinstance(x,ast.Import) else [x.module or '']):
      if m.split('.')[0] in {'ctypes','subprocess','socket','http','urllib','requests','multiprocessing','resource','pty','boto3','importlib','pickle'}:raise ValueError()
    if isinstance(x,ast.Call) and getattr(x.func,'id',getattr(x.func,'attr',None)) in ('exec','eval','__import__','system','popen','execv','fork','spawn','symlink','symlink_to'):raise ValueError()
   with tempfile.TemporaryDirectory(dir='/private/tmp') as tmp:
    q=Path(tmp);shutil.copytree(folder(k)/'inputs',q,dirs_exist_ok=True)
    r=sandbox(q,code);assert r.returncode!=73
    p=q/gold(k).name
    if p.is_file() and not p.is_symlink() and p.stat().st_nlink==1:
     with zipfile.ZipFile(p) as z:
      if sum(f.file_size for f in z.infolist())>30000000 or any('externalLinks' in x or 'vbaProject' in x for x in z.namelist()):raise ValueError()
     save(fp(k,i,'xlsx'),p.read_bytes());status='Workbook created'
    elif r.returncode:status='Script error'
  except SyntaxError:status='Missing or invalid code'
  except subprocess.TimeoutExpired:status='Execution timeout'
  except zipfile.BadZipFile:status='Invalid workbook'
  except ValueError:status='Sandbox review'
  save(fp(k,i,'run'),status.encode())
