#!/usr/bin/env python3
"""Refresh exact active contracts and source citations; preserve per-body exclusions.
The evidence map below records the source audit, not a formal proof of libraries.
"""
import json,re,hashlib,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
RUST=Path('/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust')
oldpath=OUT/'trust-ledger-before-complete-audit.json'
if not oldpath.exists():oldpath.write_bytes((OUT/'trust-ledger.json').read_bytes())
old=json.loads(oldpath.read_text());items=json.loads((OUT/'active-spec-items.json').read_text())
# Item paths are fully qualified below; generic parameter spellings remain part of the identity.
names={'Option':'core::option::Option','Result':'core::result::Result','MaybeUninit':'core::mem::MaybeUninit','Range':'core::ops::Range','RangeTo':'core::ops::RangeTo','RangeFrom':'core::ops::RangeFrom','RangeFull':'core::ops::RangeFull','ControlFlow':'core::ops::ControlFlow','Vec':'alloc::vec::Vec','Rc':'alloc::rc::Rc','String':'alloc::string::String','Arc':'alloc::sync::Arc','LinkedList':'alloc::collections::LinkedList','CursorMut':'alloc::collections::linked_list::CursorMut','BTreeMap':'alloc::collections::BTreeMap','OccupiedEntry':'alloc::collections::btree_map::OccupiedEntry','Mutex':'ostd::sync::Mutex','MutexGuard':'ostd::sync::MutexGuard','RwMutex':'ostd::sync::RwMutex','RwMutexReadGuard':'ostd::sync::RwMutexReadGuard','RwMutexWriteGuard':'ostd::sync::RwMutexWriteGuard','SpinLock':'ostd::sync::SpinLock','SpinLockGuard':'ostd::sync::SpinLockGuard','Waiter':'ostd::sync::Waiter','Waker':'ostd::sync::Waker','RangedU32':'aster_util::ranged_integer::RangedU32','IdAlloc':'id_alloc::IdAlloc','Formatter':'core::fmt::Formatter','DebugStruct':'core::fmt::DebugStruct','CStr':'core::ffi::CStr','Ordering':'core::sync::atomic::Ordering','LevelFilter':'ostd::log::LevelFilter','Record':'ostd::log::Record','Flag':'bitflags::Flag','IterNames':'bitflags::iter::IterNames','Windows':'core::slice::Windows','VmIo':'ostd::mm::VmIo','Iterator':'core::iter::Iterator','IntoIterator':'core::iter::IntoIterator','FromIterator':'core::iter::FromIterator','Step':'core::iter::Step','Deref':'core::ops::Deref','DerefMut':'core::ops::DerefMut','Index':'core::ops::Index','IndexMut':'core::ops::IndexMut','PartialEq':'core::cmp::PartialEq','Ord':'core::cmp::Ord','Clone':'core::clone::Clone','TryFrom':'core::convert::TryFrom','TryInto':'core::convert::TryInto','Into':'core::convert::Into','From':'core::convert::From','Hash':'core::hash::Hash','SliceIndex':'core::slice::SliceIndex'}
for t in ['AtomicU8','AtomicU16','AtomicU64','AtomicUsize']:names[t]='core::sync::atomic::'+t

def qualify(s,file):
 s=re.sub(r'\s+',' ',s).strip()
 mp=names.copy();mp['Iter']='bitflags::iter::Iter' if 'stoic-ostd' in file else 'alloc::collections::linked_list::Iter' if '/list.rs' in file else 'core::slice::Iter';mp['IterMut']='alloc::collections::linked_list::IterMut';mp['IntoIter']='alloc::collections::linked_list::IntoIter'
 s=s.replace('fmt::','core::fmt::').replace('ops::','core::ops::') if not 'core::' in s else s
 return re.sub(r'(?<![\w:])\b('+ '|'.join(mp)+r')\b',lambda m:mp[m[0]],s)
def impl_tail(s):
 s=s.removeprefix('impl').strip()
 if s.startswith('<'):
  d=0
  for i,c in enumerate(s):
   if c=='<':d+=1
   if c=='>':d-=1
   if d==0: s=s[i+1:].strip();break
 return re.split(r'\s+where\s+',s)[0].strip()
def identity(x):
 c=x['context'];n=x['name'];f=x['spec_file']
 if x['kind']=='impl':c=n;n='@model'
 if c.startswith('impl'):
  c=impl_tail(c)
  if ' for ' in c:
   tr,ty=c.split(' for ',1);return '<'+qualify(ty,f)+' as '+qualify(tr,f)+'>::'+n
  return qualify(c,f)+'::'+n
 if c.startswith('trait'):return qualify(re.search(r'trait (\w+)',c)[1],f)+'::'+n
 if x['kind']!='fn':return qualify(n,f)
 ns={'from_utf8':'core::str','size_of':'core::mem','align_of':'core::mem','replace':'core::mem','forget':'core::mem','discriminant_value':'core::intrinsics','max_level':'ostd::log','__write_log_record':'ostd::log','__ipc_to_writer':'bitflags::parser','from_str':'bitflags::parser','__ipc_extend':'bitflags','box_assume_init_into_vec_unsafe':'alloc::boxed','mk_string':'flux_alloc::string'}
 return ns[n]+'::'+n

def source_path(x):
 f=x['spec_file'];id=identity(x);ctx=x['context'];name=x['name']
 if 'convert/num' in f:return 'library/core/src/convert/num.rs'
 if '/num/mod.rs' in f:return 'library/core/src/num/'+('uint_macros.rs' if 'impl u' in ctx else 'int_macros.rs')
 if 'stoic-core' in f:
  if 'Atomic' in id or name=='Ordering':return 'library/core/src/sync/atomic.rs'
  if 'Formatter' in id:return 'library/core/src/fmt/mod.rs'
  if 'DebugStruct' in id:return 'library/core/src/fmt/builders.rs'
  if name=='fmt':return 'library/core/src/fmt/num.rs'
  if name=='hash':return 'library/core/src/hash/mod.rs'
  if name=='discriminant_value':return 'library/core/src/intrinsics/mod.rs'
  if 'CStr' in id:return 'library/core/src/ffi/c_str.rs'
  if name=='from_utf8':return 'library/core/src/str/converts.rs'
  if name in ['rotate_left','is_power_of_two']:return 'library/core/src/num/uint_macros.rs'
  if name=='from_str_radix':return 'library/core/src/num/mod.rs'
  if 'for [T; N]' in ctx:return 'library/core/src/array/mod.rs'
  if name in ['replace','forget']:return 'library/core/src/mem/mod.rs'
  if name=='eq':return 'library/core/src/str/traits.rs'
  return 'library/core/src/convert/'+('num.rs' if 'From<i16>' in ctx else 'mod.rs')
 if 'stoic-ostd' in f:
  if 'RangedU32' in id:return 'kernel/libs/aster-util/src/ranged_integer.rs'
  if 'IdAlloc' in id:return 'ostd/libs/id-alloc/src/lib.rs'
  if 'bitflags' in id:return 'flux-vendor/bitflags/src/'+('parser.rs' if 'parser' in id else 'lib.rs' if '__ipc_extend' in id else 'traits.rs' if 'Flag<' in id else 'iter.rs')
  if 'Once' in id:return '/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/spin-0.9.9/src/once.rs'
  if 'VmIo' in id:return 'ostd/src/mm/io/mod.rs'
  if 'SpinLock' in id:return 'ostd/src/sync/spin.rs'
  if 'RwMutex' in id:return 'ostd/src/sync/rwmutex.rs'
  if 'Mutex' in id:return 'ostd/src/sync/mutex.rs'
  if 'Waiter' in id or 'Waker' in id:return 'ostd/src/sync/wait.rs'
  return 'ostd/src/log/'+('level.rs' if 'LevelFilter' in id else 'logger.rs')
 if '/list.rs' in f:return 'library/alloc/src/collections/linked_list.rs'
 if '/ipc.rs' in f:return 'library/alloc/src/'+('collections/btree/map/entry.rs' if 'OccupiedEntry' in id else 'collections/btree/map.rs' if 'BTreeMap' in id else 'rcs/arc.rs')
 if 'flux-alloc' in f:return 'library/alloc/src/'+({'rc.rs':'rcs/rc.rs','boxed.rs':'boxed.rs','slice.rs':'slice.rs','string.rs':'string.rs'}.get(Path(f).name,'vec/mod.rs'))
 rel=f.split('flux-core/src/')[1]
 if rel.startswith('iter/range'):return 'library/core/src/iter/range.rs'
 if rel.startswith('mem/') and 'MaybeUninit' in id:return 'library/core/src/mem/maybe_uninit.rs'
 if rel=='ops/index.rs':rel='ops/index.rs'
 return 'library/core/src/'+rel

def local(p):return (RUST/p if p.startswith('library/') else ROOT/p if not p.startswith('/') else Path(p))
def locate(x,p):
 s=local(p).read_text();s=re.sub(r'//[^\n]*|/\*[\s\S]*?\*/',lambda m:re.sub(r'[^\n]',' ',m[0]),s);name=x['name'];n=name
 if x['kind']=='impl':
  # Model corresponds to trait impl; cite implementation header by last type name.
  ty=impl_tail(name).split(' for ')[-1];m=re.search(r'impl[^\n]*\b'+re.escape(ty.split('<')[0])+r'\b',s)
 elif x['kind'] in ['struct','enum','trait']:m=re.search(r'\b'+x['kind']+r'\s+'+re.escape(n)+r'\b',s)
 else:m=re.search(r'\bfn\s+'+re.escape(n)+r'\s*(?:<|\()',s)
 if not m and 'convert/num' in p and n=='try_from':m=re.search(r'fn try_from',s)
 if not m and 'fmt/num' in p:m=re.search(r'fn fmt',s)
 if not m:return 1
 return s[:m.start()].count('\n')+1

def tokens(s):return set(re.findall(r'\w+',s)) - {'impl','fn','core','alloc','T','A','I','K','V','Self','for','as','a','b','where','mut','const','pub','G','B'}
def match_old(x,id):
 fn=x['name'];sc=[]
 forced={'__ipc_to_writer':'bitflags::parser::to_writer'}
 if fn=='from_residual' and 'result.rs' in x['spec_file']:forced[fn]='core::result::FromResidual::from_residual'
 if fn=='call_once':forced[fn]='spin::Once::call_once'
 if fn in forced:return next(r for r in old if r['id']==forced[fn])
 for r in old:
  if r['category']=='DERIVE' or 'PartialEq<&B>' in r['id'] or r['id'].endswith('decode_stored'):continue
  a=r['id'];an=a.split('::')[-1].split('<')[0]
  if an!=fn and not (fn=='__ipc_to_writer' and an=='to_writer'):continue
  overlap=len(tokens(a)&tokens(id));union=len(tokens(a)|tokens(id))
  sc.append((overlap/max(1,union),r))
 if not sc:return None
 score,r=max(sc,key=lambda y:y[0]);return r if score>=0.65 else None

records=[];missing=[];snippets=[]
for x in items:
 id=identity(x);p=source_path(x)
 if not local(p).is_file():missing.append((id,p));continue
 ln=locate(x,p);prior=match_old(x,id);contract=x['contract'];cat='LIB';tier=3 if re.search(r'refined_by|assoc|->.*\[|ensures',contract,re.S) else 2 if re.search(r'requires|in_bounds|no_panic_if',contract) else 1;cond=None
 sentence='The source implements the stated value/discriminant/length relation; no additional panic effect is claimed unless explicitly present in the contract.'
 if '/num/' in p and 'int_macros' in p:sentence='The intrinsic or checked arithmetic branch implements this bounded, saturating, wrapping or checked result; abs has no no_panic promise.'
 if 'convert/num' in p:sentence='The integer conversion compares the source with the destination limits, returning Err on failure and the unchanged integer on success.'
 if 'stoic-ostd' in x['spec_file'] and p.startswith('ostd/src/'):cat='OSTD';sentence='Construction/access uses the stored fields or valid guard without invoking a user callback.'
 if 'specs/flux-core/src/iter/traits/iterator' in x['spec_file']:
  cat='GEN';cond='The concrete iterator admits a finite remaining-size model until the first None, and its next method preserves the stated size/done/step law. Infinite or resumable iterators are outside this model; no blanket no_panic effect is declared.'
 if x['name'] in ['unwrap_or','and','or','ok_or','ok','err'] and ('option.rs' in p or 'result.rs' in p):cat='GEN';cond='Drop of the discarded T, U, or E value does not panic; the body has no other panic branch.'
 if 'no_panic_if' in contract:cat='GEN';cond='The callback effect is checked by no_panic_if; dropping an unused closure or discarded value does not panic.'
 if prior:
  cat=prior['category'];tier=prior['tier'];cond=prior['condition_not_modelled'];sentence=prior['evidence'].split(';',1)[-1].strip()
 if 'Once' in id:cat='GEN';cond='No prior poisoning of this Once; RelaxStrategy::relax and drops do not panic. The initializer FnOnce effect is checked by no_panic_if.'
 if 'SpinLock<' in id and id.endswith('::lock'):
  cat='CTX';tier=2;cond='G::guard and guard destruction do not panic. IPC instantiates PreemptDisabled: CPU-local preemption state is initialized, the nesting increment does not overflow, and scheduling/preemption callbacks are nonpanicking.';sentence='SpinLock::lock calls G::guard then uses fixed Acquire/Relaxed atomic operations; task/preempt/guard.rs:41 and cpu_local.rs:46 implement the IPC guardian.'
 if id.startswith('core::sync::atomic::Atomic'):
  sentence='The integer wrapper forwards to atomic_load/store; load rejects Release/AcqRel and store rejects Acquire/AcqRel, exactly as encoded, while new initializes UnsafeCell.';tier=2 if x['name']!='new' else 1
 if 'RangedU32' in id:sentence='The type stores a u32; new asserts MIN <= value <= MAX, get returns it, and TryFrom checks the same bounds and returns Err otherwise.'
 if 'VmIo' in id:
  cat='GEN';tier=2
  cond='Self::read or Self::write and Pod byte projections are nonpanicking; IPC uses checked CurrentUserSpace I/O. Short transfers return errors. Implementations overriding the default method must satisfy this effect.'
 if id=='bitflags::__ipc_extend':sentence='The helper calls IntoIterator::into_iter, Iterator::next and the explicit insert callback, with no indexing or arithmetic.';cond='IntoIterator::into_iter, Iterator::next, F::call_mut and destruction of iterator/items do not panic; these generic effect bounds are declared, not checked at the forwarding generated method.'
 if x['name']=='hash':cat='GEN';tier=2;cond='Hasher::write_u16 or Hasher::write_u32, respectively, does not panic.'
 if x['name']=='fmt' and 'fmt::' in id:cat='FMT';tier=2;cond='The formatting sink does not panic or invent errors; fixed primitive radix formatting stays within its digit buffer.'
 if 'Arc' in id and x['name']=='new':cat='GEN';tier=2;cond='Allocation succeeds and the global allocator does not panic.';sentence='Allocates a fixed-sized ArcInner<T> and initializes its two counters.'
 if 'box_assume_init' in id:cond='The input Box contains initialized valid T values, as required by this unsafe internal helper; this initialization precondition is not encoded by this legacy signature.'
 if x['name'] in ['as_ptr','as_mut_ptr']:cond='The pointer indices describe the borrowed slice extent, not provenance, allocation identity, initialization, or lifetime; no memory-safety proof is claimed.'
 if x['kind'] in ['struct','enum','trait','impl'] and not prior:tier=3
 if cat in ['GEN','CTX','FMT'] and tier==1:tier=2
 if '/option.rs' in p or '/result.rs' in p:sentence='The body matches the enum discriminant and returns/moves the corresponding value; the signature restricts unwrap/expect to the nonpanicking variant. Discarded-value effects, when promised, are stated separately.'
 if '/slice/' in p:sentence='The valid slice supplies its length; this operation tests bounds or delegates to a sealed SliceIndex/iterator implementation, with the required bounds encoded in the signature.'
 if x['kind']=='trait' and 'Iterator' not in id and 'VmIo' not in id:sentence='This trait declaration introduces default unconstrained associated relations (true where defined), not a blanket no-panic promise; concrete implementation refinements supply additional facts.'
 if x['context'].startswith('trait') and 'no_panic' not in contract:sentence='The generic trait method is constrained only by its declared associated relations; no generic no-panic effect is promised.'
 if prior:
  original_site=re.match(r'([^;]+);',prior['evidence'])
  if original_site:
   site=original_site[1]
   if re.fullmatch(re.escape(p)+r':\d+',site):ln=int(site.rsplit(':',1)[1])
 if 'convert/num' in p and x.get('origin'):
  ln=next((v for k,v in {'try_from_unbounded':341,'try_from_lower_bounded':360,'try_from_upper_bounded':383,'try_from_both_bounded':406}.items() if k in x['origin']),ln)
 if 'Atomic' in id:ln={'new':2882,'load':3141,'store':3220}.get(x['name'],ln)
 if 'FromResidual' in id and 'result.rs' in p:ln=2194
 if x['kind']=='impl' and '/array/' in p:ln=380
 if x['kind']=='impl' and '/slice/index' in p:ln=9
 if x['name']=='MaybeUninit':ln=349
 if x['name']=='RangedU32':ln=11
 if x['name']=='position' and '/slice/iter' in p:p='library/core/src/slice/iter/macros.rs';ln=locate(x,p)
 if x['name']=='mk_string':ln=3015;sentence='mk_string calls str::to_string, which copies the valid UTF-8 bytes; the returned String has the same text. This record only promises its returned value, not an effect.'
 r=dict(id=id,category=cat,tier=tier,contract=contract,evidence=f'{p}:{ln}; {sentence}',condition_not_modelled=cond,used_by=prior.get('used_by',0) if prior else 0,audit_status='source-reviewed declaration; library body trusted',spec_file=x['spec_file'],spec_line=x['spec_line'],macro_expansion=x['origin'],source_sha256=hashlib.sha256(local(p).read_bytes()).hexdigest())
 if prior:r['previous_ledger_id']=prior['id']
 if x['context']:r['declaration_context']=x['context']
 records.append(r)
 snippets.append((id,p,ln))
assert not missing,missing
for r in old:
 if r['category']=='DERIVE' or r['id'].endswith('decode_stored'):records.append(r)
assert len({r['id'] for r in records})==len(records),[k for k,v in collections.Counter(r['id'] for r in records).items() if v>1]
(OUT/'trust-ledger.json').write_text(json.dumps(records,indent=2)+'\n')
(OUT/'logs/source-audit-locations.json').write_text(json.dumps(snippets,indent=2)+'\n')
print(len(records),dict(collections.Counter(r['category'] for r in records)))
print('matched previous',sum('previous_ledger_id' in r for r in records))
print('unmatched old',[r['id'] for r in old if r['category']!='DERIVE' and r['id'] not in {x.get('previous_ledger_id',x['id']) for x in records}])
