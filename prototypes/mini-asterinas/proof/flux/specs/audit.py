#!/usr/bin/env python3
"""Check declaration bookkeeping and source citations, not semantic soundness."""
from pathlib import Path
import collections,json,re,subprocess
root=Path(__file__).resolve().parents[1]
rows=json.loads((root/'specs/ledger.json').read_text())
sysroot=Path(subprocess.check_output(['rustc','+nightly-2026-11-23','--print','sysroot'],text=True).strip())/'lib/rustlib/src/rust'
ids=[]
for file in (root/'specs').glob('*/src/lib.rs'):
 ids+=re.findall(r'// (C\d+):',file.read_text())
assert collections.Counter(ids)==collections.Counter(r['id'] for r in rows)
assert len(set(ids))==len(ids)
for r in rows:
 assert set(r)=={'id','function','category','condition','source','note'}
 assert r['category'] in {'LIB','OSTD','FMT','GEN','MEM','CTX','UB'}
 for ref in r['source'].split('; '):
  file,lineno=ref.rsplit(':',1)
  if file.startswith('library/'):p=sysroot/file
  elif file.startswith('registry/'):
   matches=list(Path('/root/.cargo/registry/src').glob('*/'+file[len('registry/'):]))
   assert len(matches)==1,(r['id'],ref,matches)
   p=matches[0]
  else:p=root/file
  assert p.is_file(),(r['id'],ref)
  assert 1<=int(lineno)<=len(p.read_text().splitlines()),(r['id'],ref)
print(f'{len(rows)} unique ledger entries; every generated declaration marker and source location accounted for')
