import os,hashlib,json,subprocess,re,concurrent.futures
from pathlib import Path
os.environ.update(AWS_CONFIG_FILE=str(Path('columbus-sso.config').resolve()),AWS_PROFILE='columbusbench',AWS_MAX_ATTEMPTS='1',AWS_REGION='us-east-1')
models={'openai.gpt-oss-120b-1:0':('GPT-OSS 120B',.15,.6),'qwen.qwen3-32b-v1:0':('Qwen3 32B',.15,.6),'openai.gpt-oss-20b-1:0':('GPT-OSS 20B',.07,.30),'us.amazon.nova-2-lite-v1:0':('Nova 2 Lite',.33,2.75)}
hashes={'shipment':'720b73eadb61783d6972570dcfeac1a0b573ab236a55e8716b0ed7a56e48808d','inventory':'4aa3a7f8953baa9c0108e4773ece143e7b9898b09b6c08c55c81eb0d316c60c8'}
def aws(*args):
 return subprocess.run(['aws',*args,'--no-cli-pager','--output','json','--cli-read-timeout','240'],text=True,capture_output=True)
def run(m):
 check=aws('bedrock','get-foundation-model-availability','--model-id',m.removeprefix('us.'))
 if check.returncode:print(m,'access check failed');return
 a=json.loads(check.stdout)
 if not (a['agreementAvailability']['status']=='AVAILABLE' and a['authorizationStatus']=='AUTHORIZED' and a['entitlementAvailability']=='AVAILABLE'):print(m,'skip');return
 for t in hashes:
  dest=Path('six/'+m+'-'+t+'.json')
  if dest.exists():continue
  req=json.load(open(t+'-run.json'))
  assert hashlib.sha256(req['messages'][0]['content'][0]['text'].encode()).hexdigest()==hashes[t] and req['inferenceConfig']['maxTokens']<=6000
  res=aws('bedrock-runtime','converse','--model-id',m,'--cli-input-json','file://'+t+'-run.json')
  if res.returncode:
   print(m,t,re.sub(r'arn:[^ ]+|\d{12}','[redacted]',res.stderr)[:380],flush=True);continue
  dest.write_text(res.stdout);v=json.loads(res.stdout)
  print(m,t,v['usage']['totalTokens'],v['stopReason'],flush=True)
if __name__=='__main__':
 assert .172+sum((12000*b+12000*c)/1e6 for _,b,c in models.values())<1
 with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(run,models))
