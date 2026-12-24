from pathlib import Path
from collections import Counter
import json,re,gzip,difflib
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp5');SEED=Path('/root/no-panic-tools/aster-seed')
text=gzip.open(OUT/'logs/final-full.log.gz','rt').read()
normalize=lambda x: re.sub(r'\[[0-9a-f]{4,}\]','',x)
errors=[]
for line in text.splitlines():
 m=re.match(r'(kernel/core/src/sched/[^:]+):(\d+):(\d+): error(?:\[[^]]+\])?: (.*)',line)
 if m:
  file,lin,col,msg=m.groups();c=re.search(r'call to (.*?) may panic',msg)
  errors.append(dict(file=file,line=int(lin),column=int(col),message=msg,callee=normalize(c[1]) if c else None))
def reason(e):
 f,m=e['file'],e['message'];line=e['line']
 if 'fmt::' in m: return 'J2','Formatting may invoke an arbitrary panicking fmt::Write or element formatter.'
 if 'sync::atomic' in m or f.endswith('nice.rs') and line==17 or f.endswith('policy.rs') and line==90:
  return 'J2/J5','Generated wrapper permits invalid orderings/conversion callbacks; stored-range preservation and conditional effects are incomplete.'
 if 'possible division by zero' in m:
  return ('J1/J6','Clock factor positivity and initialized Once contents remain unproved.') if '/time.rs' in f else ('J5','The queued/current weight sum and its nonzero, nonwrapping shared-state invariant remain unproved.')
 if 'possible out-of-bounds' in m:
  return ('J5','Bitmap contents must be bounded and agree with the per-priority queues.') if 'real_time.rs' in f else ('J7','CPU identifier must index the scheduler runqueue allocation.')
 if 'precondition' in m:
  if 'scheduler_stats.rs' in f:return 'J6','The global scheduler statistics Once must have been initialized.'
  if 'real_time.rs' in f:return 'J5/J7','Priority range, bitmap/queue nonemptiness, or Task-to-Thread membership is not proved (see source location).'
  if 'fair.rs' in f:return 'J5/J7','Nonzero shared weight or Task-to-Thread membership is not proved (see source location).'
  return 'J2/J5','Library precondition or generated-wrapper state invariant is not proved.'
 if 'panicking::' in m:return 'J6/J7','Retained assertion requires initialization, enqueue-flag, or singleton-membership facts; debug assertions are included by the supplied build.'
 if 'FnOnce' in m or 'FnMut' in m or 'Fn::' in m:return 'J2','Callback panic effect remains unresolved, including propagation into a nested closure.'
 if 'sync::spin' in m or 'sync::rwlock' in m:return 'J3/J6','Lock acquisition calls guardian/context operations; no blanket total contract was assumed.'
 if 'once::' in m:return 'J3/J6','Once callback/poison/context effects are not modeled; get also lacks an external effect contract.'
 if 'bitvec' in m:return 'J3/J5','Missing bitvec contract; set/index/iteration also need a bounded bitmap-content invariant.'
 if 'binary_heap' in m or 'vec_deque' in m:return 'J3/J7','Collection effects require real capacity/comparison/element obligations; allocation failure alone is out of scope.'
 if 'internal compiler error' in m:return 'LIMIT','Flux failed internally; no proof claimed.'
 return 'J3','External or generic callee effect/relational contract is missing; its implementation has not been assumed total.'
for e in errors:e['required_class'],e['reason']=reason(e)
(OUT/'logs/residual-diagnostics.json').write_text(json.dumps(errors,indent=2)+'\n')
md=['# Residual scheduler diagnostics','', 'These are diagnostic instances from the final unfiltered run. Classes below identify the missing justification, not an established proof.','', '| Location | Required class | Diagnostic | Reason |','|---|---|---|---|']
for e in errors:md.append('| '+e['file'].removeprefix('kernel/core/src/')+':'+str(e['line'])+' | '+e['required_class']+' | '+e['message'].replace('|','\\|').replace('\n',' ')+' | '+e['reason']+' |')
(OUT/'logs/residual-diagnostics.md').write_text('\n'.join(md)+'\n')
base=json.loads(Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census/results/census.json').read_text())['runs'][0]
old=[e for e in base['errors'] if '/sched/' in e.get('file','')]
ledger=[]
for e in old:
 a=(SEED/e['file']).read_text().splitlines();b=(ROOT/e['file']).read_text().splitlines();mapped=None
 for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b).get_opcodes():
  if i<=e['line']-1<j:mapped=(k+e['line']-1-i if tag=='equal' else k)+1;break
 # Candidate evaluation moved out of select_cpu; map its obligations to the helper.
 if e['file'].endswith('sched_class/mod.rs') and e['line']==303:
  mapped=next(i+1 for i,line in enumerate(b) if 'self.rqs[candidate.as_usize()].lock().load_stats()' in line)
 at=[x for x in errors if x['file']==e['file'] and x['line']==mapped]
 # Conservatively retain any original obligation at a location still reporting errors.
 status='remaining_or_replaced' if at else 'no_final_diagnostic_at_mapped_site'
 kind='J3';tech='Callee effect/postcondition from active extern specifications or existing local contracts.'
 if e['kind']=='assert':
  kind='J4' if 'nice_to_weight' in e['function'] else 'J3'
  tech='Ranged integer invariant for the weight table; exact bool conversion or bounded collection length elsewhere.'
 if e['callee'] and ('FnOnce' in e['callee'] or 'Fn::' in e['callee']):kind='J2';tech='Conditional callback effect; all caller effects remain obligations.'
 if e['file'].endswith('real_time.rs') and e['line']==114 or e['file'].endswith('fair.rs') and e['line']==153:
  status='relocated_precondition';kind='J2';tech='Added helper precondition; unresolved caller obligation remains, so not counted as discharged end-to-end.'
 if status!='no_final_diagnostic_at_mapped_site':kind=None;tech='Unresolved or replaced; see final diagnostics and required classes.'
 ledger.append(dict(**e,mapped_final_line=mapped,status=status,justification_class=kind,technique=tech))
(OUT/'logs/baseline-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
timing=json.loads((OUT/'logs/final-full-timings.json').read_text())
checked=[x for x in timing['functions'] if x['def_path'].startswith(('sched::','<sched::'))]
(OUT/'logs/checked-sched-bodies.json').write_text(json.dumps(checked,indent=2)+'\n')
summary=dict(scheduler_diagnostics=len(errors),by_file=dict(Counter(e['file'] for e in errors)),timed_scheduler_bodies=len(checked),whole_crate_timed_bodies=len(timing['functions']),elapsed_seconds=float(re.search(r'ELAPSED_SECONDS: ([\d.]+)',text)[1]),exit=int(re.search(r'EXIT: (\d+)',text)[1]),ledger_status=dict(Counter(e['status'] for e in ledger)),mapped_absence_classes=dict(Counter(e['justification_class'] for e in ledger if e['justification_class'])),compiler_errors=re.findall(r'due to (\d+) previous errors',text)[-1:])
(OUT/'logs/final-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
