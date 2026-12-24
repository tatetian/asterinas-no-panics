#!/usr/bin/env python3
import json,re,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
p=OUT/'diagnostic-disposition-pass1.json'
if not p.exists():p.write_bytes((OUT/'diagnostic-disposition.json').read_bytes())
first=json.loads(p.read_text());residual=json.loads((OUT/'logs/FINAL-owned.json').read_text());ledger=json.loads((OUT/'trust-ledger.json').read_text())
ids={r['id']:r for r in ledger};aliases={r.get('previous_ledger_id',r['id']):r['id'] for r in ledger}
def lookup(query):
 if query in aliases:return aliases[query]
 if query in ids:return query
 matches=[r['id'] for r in ledger if query in r['id'] and r['scope']!='inherited-outside-module']
 assert len(matches)==1,(query,matches)
 return matches[0]
def key(e):return(e['owner'],re.sub(r'\[[0-9a-f]+\]','',e['message']).split(' may panic:')[0])
used=collections.Counter();rows=[]
for i,e in enumerate(residual):
 m=key(e)[1];o=e['owner'];links=[];status='closed';tech=''
 def effect(q):
  global tech,links
  k=lookup(q);links=[k];tech='declared '+ids[k]['category']+' contract'
 if m=='use of unsupported associated function' or 'KnownLayout' in o:
  status='excluded';tech='DERIVE: unsafe macro-provider bodies'
  # The diagnostic omits projection owner; list candidate bodies for the invocation without inventing an exact match.
  exp=e.get('expansion_target') or {};loc=exp.get('line',e['line']);file=exp.get('file',e['file'])
  root='SemBuf' if file.endswith('sem.rs') else 'IpcPerm' if loc<70 else 'SemidDs'
  if 'IpcPerm' in o:root='IpcPerm'
  if 'SemidDs' in o:root='SemidDs'
  meth='project' if m=='use of unsupported associated function' else 'raw_from_ptr_len' if o.endswith('raw_from_ptr_len') else 'pointer_to_metadata'
  links=[r['id'] for r in ledger if r['category']=='DERIVE' and ('::'+root+'::derive') in r['id'] and r['id'].endswith('::'+meth)]
 elif 'AtomicStatus' in o:
  if any(o.endswith('::'+n) for n in ['swap','compare_exchange','update','try_update']):status='removed';tech='GEN: unused generated API removed'
  elif o.endswith('::load'):tech='atomic ordering proof plus isolated round-trip INV';links=[lookup('core::sync::atomic::AtomicU16::load'),lookup('AtomicStatus::decode_stored')]
  elif 'refinement type error' in m:tech='atomic ordering precondition proved';links=[lookup('core::sync::atomic::AtomicU16::store')]
  else:tech='concrete generated argument plus GEN conversion bound';links=[lookup('core::convert::Into<U> for T::into')]
 elif 'id_alloc::' in m:effect('id_alloc::IdAlloc::'+m.rsplit('::',1)[-1])
 elif 'refinement type error' in m and 'IpcIds' in o:tech='indexed allocator/fresh state and scalar field relations';links=[lookup('id_alloc::IdAlloc'),lookup('id_alloc::IdAlloc::alloc_specific'),lookup('id_alloc::IdAlloc::alloc')]
 elif 'spin::once::' in m:effect('spin::Once::call_once')
 elif '::wake_up' in m:effect('ostd::sync::Waker::wake_up')
 elif '::new_pair' in m:effect('ostd::sync::Waiter::new_pair')
 elif 'VmIo::' in m:effect('ostd::mm::VmIo::'+m.rsplit('::',1)[-1])
 elif '::from_residual' in m:effect('core::result::FromResidual::from_residual')
 elif 'btree::map::entry' in m:effect('alloc::collections::btree_map::OccupiedEntry::'+m.rsplit('::',1)[-1])
 elif 'btree::map::' in m:effect('alloc::collections::BTreeMap::'+m.rsplit('::',1)[-1])
 elif 'sync::spin::' in m and m.endswith('::lock'):effect('ostd::sync::SpinLock<T, PreemptDisabled>::lock')
 elif 'FnOnce::call_once' in m or ('aster_core::ipc::' in m and m.endswith('::get')):tech='checked callback effect via constant normalization / closure refactoring'
 elif 'debug_' in m:effect('core::fmt::Formatter::'+m.rsplit('::',1)[-1])
 elif 'intrinsics::discriminant_value' in m:effect('core::intrinsics::discriminant_value')
 elif 'linked_list::' in m and m.endswith('::retain'):effect('alloc::collections::LinkedList::retain')
 elif 'core::convert::' in m and m.endswith('::into'):effect('core::convert::Into<U> for T::into')
 elif 'PartialEq::ne' in m:tech='checked enum pattern match'
 elif '::hash' in m:effect('<u16 as core::hash::Hash>::hash' if 'semaphore' in o else '<u32 as core::hash::Hash>::hash')
 elif 'bitflags::parser::to_writer' in m:effect('bitflags::parser::__ipc_to_writer')
 elif 'bitflags::parser::from_str' in m:effect('bitflags::parser::from_str')
 elif 'bitflags::traits::' in m:effect('bitflags::Flag::value')
 elif 'out-of-bounds' in m and o.endswith('::all'):tech='generated bitflags bounds check'
 elif o.endswith('::from_name'):tech='explicit str comparison plus LIB contract';links=[lookup('<str as core::cmp::PartialEq>::eq')]
 elif 'core::fmt::num::' in m:
  fmt=next(n for n in ['Binary','Octal','LowerHex','UpperHex'] if '::'+n+'>' in o);effect('<'+('u16' if 'semaphore' in o else 'u32')+' as core::fmt::'+fmt+'>::fmt')
 elif 'Extend<' in o:effect('bitflags::__ipc_extend')
 elif '::__private_const_new' in m:effect('bitflags::iter::'+('IterNames' if o.endswith('iter_names') else 'Iter')+'::__private_const_new')
 assert tech,(i,m,o)
 for k in links:
  if ids[k]['category']!='DERIVE':used[k]+=1
 rows.append(dict(baseline_index=i,**e,status=status,technique=tech,ledger_ids=links,attribution_note='Invocation-level candidates: original diagnostic omits generated body identity.' if m=='use of unsupported associated function' else None))
(OUT/'diagnostic-disposition-pass2.json').write_text(json.dumps(rows,indent=2)+'\n')
# Carry pass-one closures forward; match its open multiset to the second-pass baseline.
queues=collections.defaultdict(list)
for r in rows:queues[key(r)].append(r)
combined=[]
for r in first:
 r=r.copy()
 if r['status']=='open':
  assert queues[key(r)],r
  new=queues[key(r)].pop(0);r.update(status=new['status'],technique=new['technique'],ledger_ids=new['ledger_ids'],pass2_baseline_index=new['baseline_index'])
 else:
  r['ledger_ids']=[lookup(k) for k in r['ledger_ids']]
  for k in r['ledger_ids']:used[k]+=1
 combined.append(r)
for r in ledger:
 if r['category']=='DERIVE':r['used_by']=1 if r['id'].endswith('::project') else 2 if r['id'].endswith('::raw_from_ptr_len') else 1
 else:r['used_by']=used[r['id']]
(OUT/'trust-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
(OUT/'diagnostic-disposition.json').write_text(json.dumps(combined,indent=2)+'\n')
for name,rs in [('round3',combined),('pass2',rows)]:
 counts=dict(collections.Counter(r['technique'] for r in rs));(OUT/'logs'/f'{name}-technique-counts.json').write_text(json.dumps(counts,indent=2)+'\n');print(name,len(rs),counts)
 (OUT/f'diagnostic-disposition-{name}.md').write_text('| Index | Original location | Owner | Disposition | Technique |\n|---|---|---|---|---|\n'+''.join(f"| {r['baseline_index']} | {r['file']}:{r['line']} | {r['owner']} | {r['status']} | {r['technique']} |\n" for r in rs))
