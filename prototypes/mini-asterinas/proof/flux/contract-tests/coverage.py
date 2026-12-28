#!/usr/bin/env python3
"""Map every loaded declaration to its validation scope; never count external
ledger assumptions as machine-checked preconditions."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
rows=json.loads((root/'specs/ledger.json').read_text());cases=json.loads((root/'probes/cases.json').read_text())
byname={}
for c in cases:byname.setdefault(c['contract'],[]).append(c['name'])
coverage=[]
for r in rows:
 f=r['function'];src=r['source'];host=None
 if src.startswith('library/'):
  if f.startswith(('usize::','u64::','u32::','i32::','i64::','&u64::')):host='integers + random_structures'
  elif f.startswith(('Option','Result')):host='options_results + random_structures'
  elif f.startswith(('Vec','[T]','array::','vec::','SliceIndex','usize SliceIndex','ops::Range','Index','slice::Iter')):host='slices_and_vectors + random_structures'
  elif f.startswith(('Range','Step','usize Step','i32 Step','Iterator','Enumerate','TryFrom','TryInto')):host='remaining + slices_and_vectors (trait metadata exercised through supported implementations)'
  elif f.startswith(('Ordering','Atomic','mem::','String','Arc','Weak','Box','BTreeMap','str::')):host='remaining + random_structures'
  # Anything else, mostly the iterator adapters of specs/stage2.py, has no host comparison.
 probes=byname.get(f,[])
 validation='encoded precondition/effect has paired positive and negative Flux probes' if probes else 'no separate encoded-call precondition; see host comparisons or model/implementation probes'
 if r['condition']!='none' and not probes:
  validation='condition is an external ledger obligation or model restriction; it is NOT independently enforced by Flux'
 coverage.append(dict(id=r['id'],function=f,host=host,flux_probes=probes,condition_validation=validation))
(root/'contract-tests/coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
print(sum(r['host'] is not None for r in coverage),'core/alloc declarations mapped to host comparisons;',len(cases),'paired Flux probes')
