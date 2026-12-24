#!/usr/bin/env python3
from pathlib import Path
import json
import os
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
import check
os.environ['TMPDIR']=str(ROOT/'.work')
CASES={
 'p06_indexed_handle':('accepted','rejected'),
 'p07_owner_witness':('accepted','rust-error'),
 'p08_boot_token':('rejected',None),
 'p09_task_token':('rejected',None),
 'p10_borrow_token':('rejected',None),
 'p20_explicit_context':('accepted','rejected'),
 'p20_affine_capability':('accepted','rust-error'),
 'p19_boundary_specs':('accepted','rejected'),
 'p06_arc_unsize':('crash',None),
 'drop_glue':('rejected',None),
 'library_specs':('accepted',None),
 'p16_annotated_iterator':('rejected',None),
 'p17_assoc_sort_crash':('crash',None),
}
records={}
ok=True
for name,(positive,negative) in CASES.items():
 p=ROOT/'experiments'/f'{name}.rs'
 extra=['--cfg','flux_good'] if name=='p16_annotated_iterator' else []
 entry={'encoding':check.check(p,extra,label='encoding')}
 ok &= entry['encoding']['kind']==positive
 if negative:
  entry['negative']=check.check(p,['--cfg','counterexample'],label='negative')
  ok &= entry['negative']['kind']==negative
 records[name]=entry
 print(name+': '+', '.join(k+'='+v['kind'] for k,v in entry.items()))
(ROOT/'logs/experiments.json').write_text(json.dumps(records,indent=2)+'\n')
sys.exit(0 if ok else 1)
