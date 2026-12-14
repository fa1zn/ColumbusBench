from batch import *
from routes import inventory as inv
from seven.sandbox import RT,limit
import ast,contextlib
from officedeliveries import checkcode
dev=Path('dev40').resolve()
def readsrc(n):return (dev/n).read_text()
ops=readsrc('file_ops.py');original=readsrc('orig.py')
mod='openhands/runtime/plugins/agent_skills/file_ops/file_ops.py'
drafts={'W20A':'append_file','W20B':'search_file'}
def sandbox(q,k):
 env=dict(HOME=str(q),TMPDIR=str(q),PATH='/bin:/usr/bin',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1')
 a=subprocess.run([str(RT/'bin/python'),'-IB',str(dev/'bootstrap.py'),k],env=env,cwd=q,capture_output=True,timeout=30,preexec_fn=limit)
 if a.returncode:raise RuntimeError(a.stderr[-650:])
 return json.loads(a.stdout.splitlines()[-1])
def unit(k,code,mut=False):
 with tempfile.TemporaryDirectory(dir='/private/tmp') as td:
  q=Path(td)
  file=q/mod
  file.parent.mkdir(parents=True)
  variant=ops
  if mut:
   node=next(x for x in ast.parse(ops).body if isinstance(x,ast.FunctionDef) and x.name==drafts[k])
   ls=ops.splitlines(True);variant=''.join(ls[:node.lineno]+['    return None\n']+ls[node.end_lineno:])
  file.write_text(variant)
  for p in file.parents:
   if p==q:break
   (p/'__init__.py').touch()
  (q/'openhands/linter.py').write_text('class DefaultLinter:pass\nclass LintResult: pass')
  (file.parent.parent/'agentskills.py').write_text('CURRENT_FILE=None')
  (file.parent.parent/'file_reader').mkdir()
  (file.parent.parent/'file_reader/file_readers.py').write_text('parse_docx=parse_latex=parse_pdf=parse_pptx=None')
  (q/'pytest.ini').write_text('[pytest]\n')
  (q/'test_agent_skill.py').write_text(original+'\n'+code)
  return sandbox(q,k)
def validate(k,code,base):
 test='test_'+drafts[k]
 try:c=checkcode(code)
 except SyntaxError:return 'fail','Invalid Python'
 except ValueError:return 'unresolved','Check imports'
 tree=ast.parse(c)
 if sum(isinstance(t,ast.FunctionDef) and t.name==test for t in tree.body)!=1:return 'fail','Required test missing or duplicated'
 if any(not isinstance(t,(ast.FunctionDef,ast.Import,ast.ImportFrom,ast.ClassDef)) for t in tree.body):return 'unresolved','Module-level statements'
 status,tests,lines,arcs,detail=unit(k,c)
 if status:
  if any(x in detail for x in ['PermissionError','ModuleNotFoundError','ImportError','Sandbox']):return 'unresolved',detail[-380:]
  return 'fail','Test file did not pass: '+detail[-300:]
 ran=[x for x in tests if x[0].split('::')[-1].split('[')[0]==test and x[1]=='passed']
 if not ran or not all(v in tests for v in base[1]):return 'fail','Test skipped or regression'
 added=set(lines)-set(base[2]);branches=set(map(tuple,arcs))-set(map(tuple,base[3]))
 if not added or not branches:return 'fail','No new coverage'
 mutant=unit(k,c,True)
 killed=any(x[0].split('::')[-1].split('[')[0]==test and x[1]=='failed' for x in mutant[1])
 if not killed:return 'fail','Test still passed when the function did nothing'
 return 'pass',f'{len(added)} new lines, {len(branches)} new execution arcs. Detected missing behavior.'
controls={'W20A':"""def test_append_file(tmp_path):
 p=tmp_path/'a.txt'
 p.write_text('first')
 append_file(str(p),'second')
 assert p.read_text()=='first\\nsecond\\n'""",'W20B':"""def test_search_file(tmp_path,capsys):
 p=tmp_path/'a.txt'
 p.write_text('word')
 search_file('word',str(p))
 assert 'Line 1: word' in capsys.readouterr().out"""}
def checkunit():
 base=unit('W20A','')
 print('Base',base[0],base[1],len(base[2]),base[-1][-450:],flush=True)
 assert base[0]==0 and len(base[1])==2
 for k,code in controls.items():
  result=validate(k,code,base);print(k,result,flush=True)
  assert result[0]=='pass'
  for bad in [code.split(' assert')[0]+' assert True',code.replace('assert ','assert False and '),'def test_'+drafts[k]+'():\n    pass']:
   assert validate(k,bad,base)[0]=='fail'
 return base
if __name__=='__main__':checkunit()
