#!/usr/bin/env python3
"""Conservative accounting: classify only source-reviewed discharges, retain ambiguities."""
from pathlib import Path
import json,re,difflib,collections
OUT=Path(__file__).resolve().parent.parent
SEED=Path('/root/no-panic-tools/aster-seed');ROOT=Path('/root/no-panic-tools/aster-exp6')
base=json.loads((OUT/'logs/baseline-diagnostics.json').read_text())
final=json.loads((OUT/'logs/final-diagnostics.json').read_text())
def norm(s):return re.sub(r'\[[0-9a-f]+\]','',s)
map_cache={}
def new_line(file,line):
 if file not in map_cache:
  a=(SEED/file).read_text().splitlines();b=(ROOT/file).read_text().splitlines();m={}
  for tag,a0,a1,b0,b1 in difflib.SequenceMatcher(a=a,b=b).get_opcodes():
   if tag=='equal':
    for i in range(a0,a1):m[i+1]=b0+i-a0+1
  map_cache[file]=m
 return map_cache[file].get(line)
root_specs={
 'ostd::sync::mutex::':'guard/reference or constructor contract',
 'ostd::sync::rwmutex::':'guard/reference or constructor contract',
 'ostd::sync::spin::':'guard/reference contract',
 'core::slice::':'ported slice/iterator contracts',
 'core::sync::atomic::':'conditional atomic ordering contracts',
 'aster_util::ranged_integer::':'ranged ID representation and accessor contracts',
 'alloc::rcs::arc::':'Arc allocation/dereference contracts',
 'core::convert::num::':'lossless primitive conversion contract',
}
rows=[]
for e in base:
 line=new_line(e['file'],e['line']);callee=e.get('callee') or ''
 same=[f for f in final if f['file']==e['file'] and f['line']==line]
 callee_remains=any(callee and callee in norm(f['message']) for f in same)
 value_failure=any('refinement type error' in f['message'] or 'assertion might fail' in f['message'] for f in same)
 status='unresolved or changed diagnostic form';cls=None;technique=None;root=None
 if callee_remains or (value_failure and e['kind'] in ['callee-conditional','assert']):
  status='remaining obligation'
 elif callee=='core::ops::function::FnOnce::call_once':
  status='discharged conditionally';cls='J2';root='generic callback effect';technique='no_panic_if(F::no_panic()) with checked callback callers still required'
 elif (line is None and 'sem.rs' in e['file'] and any(k in callee for k in ['enumerate','::index','::any'])):
  status='discharged';cls='J1';root='iterator/index control flow';technique='explicit bounded loop'
 elif not value_failure:
  for prefix,category in root_specs.items():
   if callee.startswith(prefix):
    # Only these members have added contracts; do not infer safety of other family members.
    suffix=callee.split('::')[-1]
    allowed={'deref','deref_mut','new','get_mut','iter','next','load','store','get','try_from','from'}
    if suffix in allowed:
     status='discharged';cls='J3';root=category;technique='source-audited extern contract or ported standard-library spec'
    break
 row=dict(e,new_line=line,status=status,justification_class=cls,root_cause=root,technique=technique)
 rows.append(row)
(OUT/'logs/diagnostic-classification.json').write_text(json.dumps(rows,indent=2))
agg=collections.Counter((e['root_cause'],e['technique'],e['justification_class']) for e in rows if e['justification_class'])
(OUT/'logs/discharged-by-root.md').write_text('| Baseline diagnostics | Root cause | Technique | Class |\n|---:|---|---|---|\n'+''.join(f'| {n} | {root} | {technique} | {cls} |\n' for (root,technique,cls),n in sorted(agg.items())))
print('classification:',collections.Counter(e['status'] for e in rows))
print('classes:',collections.Counter(e['justification_class'] for e in rows))
