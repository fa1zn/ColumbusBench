from nextfiles import *
from seven.sandbox import RT,run
import os
base=Path('repair')
changes={
'04B':"""Include a short audit note in the workbook. Name the source fields, period, capacity assumption, overhead treatment and matching keys. Explain what you do with unmatched projects on both sides, including budgeted projects without logged time. Show their actual hours if included. Reconcile total project hours across employee, department and project views. Use unrounded utilization for flags. Show capacity, actual hours, utilization and risk status in the relevant views. Answer each of the three questions explicitly.""",
'05B':"""Additional packing slip supplied for this local exercise. The first ticket (A-1001) was packed in one carton. B-5005 goes on one pallet via less-than-truckload freight, with XPO available for that service. C-2001 was packed in two cartons of equal weight. In each Shipment Details entry, give the carrier or freight service, package type, count and weight per package. Use the ticket's total weight for the rate decision. Keep tracking numbers blank unless provided. Complete the existing manifest with numeric charges and savings per shipment and labeled grand totals.""",
'06B':"""Use two formal filterable Excel tables with account, PO number, date fields, ordered and shipped cost values, numeric percentages and shortfall. Include labeled totals. The short narrative must name the full June reporting window, both dollar totals, the exact actual shipment date or dates for delayed orders, and the month in which those delayed shipments count for reporting. Distinguish ordered cost from shipped cost.""",
'16B':"""For the weekday analysis, use only recorded Monday through Friday observations. Do not interpolate absent dates. Use the full January 4 through March 1, 2025 window for the A3 chart, ANOVA, one-sample test and capability assessment. Also show the pre-Analyze I-MR series through February 21 separately. Label each window, derive its sample size from the file and show both I and MR panels with three-sigma limits. Use the time-of-day sheet for regression. Use 95% confidence and a two-sided test. A performance target alone does not establish two specification limits. If unavailable, explain why Cp and Cpk cannot be identified and quantify observed performance relative to target. Include legible plots with actual data rather than placeholders.""",
'18B':"""Use the supplied plan's existing rows. Each day has one shift per press, subject to Test Rules. No separate Shift field or shift validation is required. Record the assigned press for every scheduled run and restrict press entries to Press 1 and Press 2. Show day and sequence for each press on a supporting sheet if needed. Use the provided quantities, rates, staffing, inventory and changeover rules. State assumptions for any missing parameters. If the full plan cannot fit, quantify any unmet demand and explain the binding constraint in your email. Do not invent reference data.""",
'21B':"""Additional administrative requirements for this exercise. The workflow must include confirming and documenting the current physical location and call-back number, verbal consent and reason for the visit. Name the system used to signal readiness to the provider. Keep the workflow to two or three pages and the branching roadmap to one page. Address a 100 to 150 word draft to all medical assistants and include a clear action, feedback request and reply channel. Use only the fictional setting, with no real contact details."""}
policy="""Replace the full 15-model panel for each revised prompt, never select the better attempt. Original source checklist, binary strict pass for all applicable requirements, one independently verifiable failure suffices. Apply the clarifications as written. No credit for incomplete responses or missing deliverables. Preserve originals and output limits. Recalculate formulas before judging values. Do not penalize a missing input or use hidden answers as assumptions. W16B items 28,30,31,32,33,40,42,43,44 use actual weekday rows per stated window and allow justified non-identifiability of capability indices. W18B item 14 is inapplicable, evaluate press/day capacity instead of fictional shift windows. Do not require fields absent from supplied sources. Page count by LibreOffice. Hold ambiguous outputs without ranking until resolved. W18A retains the R18A panel."""
def prepare():
 assert cap==40 and len(ms)==15
 for code,note in changes.items():
  old='W'+code;k='C'+code;p,r,ff=source(old);spec=obj(d/(old+'.plan'));q=obj(d/(old+'.json'))
  assert spec['input']==sha(d/(old+'.json')) and spec['models']==[m['Test_route'] for m in ms]
  assert spec['rubric']==sha(d/old/'rubric.json') and json.loads(r)==obj(d/old/'rubric.json')
  assert all(sha(d/old/'inputs'/n)==h for n,h in spec['files'].items())
  assert all(sha(f)==sha(d/old/'inputs'/n) for n,f in ff.items())
  m=q['messages'][0]['content'][0];assert p.strip() in m['text']
  m['text']=re.sub(r'(?m)^Sheet (.+) ([A-Z]+\d+:[A-Z]+\d+)$',r'Worksheet name "\1" | Used range \2',m['text'])
  m['text']+='\n\nLocal assignment clarification (takes precedence over any conflict):\n'+note
  assert q['inferenceConfig']=={'maxTokens':8192}
  save(d/(k+'.json'),json.dumps(q,indent=1).encode())
  spec.update(input=sha(d/(k+'.json')),policy=policy,source=old,original=sha(d/(old+'.plan')),cap=cap,rates=rates)
  save(d/(k+'.plan'),json.dumps(spec,indent=2).encode())
  (d/k/'inputs').mkdir(exist_ok=True,parents=True)
  for f in (d/old/'inputs').iterdir():save(d/k/'inputs'/f.name,f.read_bytes())
  save(d/k/'rubric.json',(d/old/'rubric.json').read_bytes())
 save(base/'protocol.json',json.dumps(dict(changes=changes,policy=policy),indent=2).encode())
 print('reserved maximum',spent()+reserve+sum(bound('C'+c,i) for c in changes for i in range(15) if not fp('C'+c,i,'attempt').exists()),flush=True)
if __name__=='__main__':
 lock=(d/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 prepare()
 if 'run' in sys.argv:
  assert (base/'controls.ok').read_text()==sha(base/'protocol.json')
  assert aws('sts','get-caller-identity').returncode==0
  for c in changes:
   k='C'+c
   assert spent()+reserve+sum(bound(k,i) for i in range(15) if not fp(k,i,'attempt').exists())<cap
   submit(k)
   for i in range(15):assert sha(fp(k,i,'response'))==obj(fp(k,i,'usage'))['sha256']
   print(k,'verified',spent(),flush=True)
