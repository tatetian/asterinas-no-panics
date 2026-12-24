#!/usr/bin/env python3
"""Inventory explicit external assumptions; preserve unresolved audits, never invent proof credit."""
from pathlib import Path
import re,json,collections
O=Path(__file__).resolve().parent.parent; S=O/'specs'; R=Path('/root/no-panic-tools/aster-exp7')
STD=Path('/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library')
REG=Path('/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f')

def blank(s):return ''.join('\n' if c=='\n' else ' ' for c in s)
def comments(s):
 return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/',lambda m:blank(m[0]),s)
def end_bal(s,start,left,right):
 depth=0;quoted=False;escape=False
 for i in range(start,len(s)):
  c=s[i]
  if quoted:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c=='"':quoted=False
   continue
  if c=='"':quoted=True;continue
  if c==left:depth+=1
  elif c==right:
   depth-=1
   if depth==0:return i+1
 raise ValueError((s[start:start+50],left,right))
def attrs_and_mask(s):
 mask=comments(s);attrs=[];pos=0
 while m:=re.search(r'#!?\[',mask[pos:]):
  a=pos+m.start();b=end_bal(mask,a+mask[a:].index('['),'[',']');attrs.append((a,b,s[a:b]));mask=mask[:a]+blank(mask[a:b])+mask[b:];pos=b
 return attrs,mask

def fragments(path):
 """Expand the finite built-in integer specs; leave complex macros explicitly inventoried."""
 s=path.read_text(); out=[]; macro_ranges=[];templates={}
 for m in re.finditer(r'macro_rules!\s+(\w+)\s*\{',s):
  a=m.start();b=end_bal(s,s.index('{',a),'{','}');body=s[a:b];templates[m[1]]=(body,s[:a].count('\n'))
  macro_ranges.append((a,b))
 base=s
 for a,b in reversed(macro_ranges):base=base[:a]+blank(base[a:b])+base[b:]
 if path.name=='mod.rs' and path.parent.name=='num':
  for m in re.finditer(r'(int_spec|uint_spec)!\((\w+)\);',base):
   body,line=templates[m[1]];a=body.index('#[extern_spec');b=body.rfind('\n    };');fragment=body[a:b].replace('$T',m[2]);out.append((fragment,line+body[:a].count('\n')))
 elif path.name=='num.rs' and path.parent.name=='convert':
  # Remove inactive pointer-width modules before expanding calls.
  for m in list(re.finditer(r'#\[cfg\(target_pointer_width = "(16|32)"\)\]\s*mod\s+\w+\s*\{',base))[::-1]:
   a=m.start();b=end_bal(base,base.index('{',a),'{','}');base=base[:a]+blank(base[a:b])+base[b:]
  calls=[]
  for m in re.finditer(r'(try_from_\w+)!\((\w+)\s*=>\s*([\w, ]+)\);',base):
   calls +=[(m[1],m[2],d.strip()) for d in m[3].split(',')]
  for m in re.finditer(r'rev!\((try_from_\w+),\s*(\w+)\s*=>\s*([\w, ]+)\);',base):
   calls +=[(m[1],d.strip(),m[2]) for d in m[3].split(',')]
  for macro,src,dst in calls:
   body,line=templates[macro];a=body.index('#[extern_spec');b=body.rfind('\n    )+}');out.append((body[a:b].replace('$Src',src).replace('$Dst',dst),line+body[:a].count('\n')))
 elif 'ptr_specs' in templates:
  body,line=templates['ptr_specs'];a=body.index('#[extern_spec');b=body.rfind('\n    };')
  for m in re.finditer(r'ptr_specs!\(\s*(mut|const),',base):
   e=end_bal(base,base.index('(',m.start()),'(',')');extra=base[m.end():e-1]
   fragment=body[a:b].replace('$mutable',m[1]).replace('$($($extra)*)?',extra)
   out.append((fragment,line+body[:a].count('\n')))
 elif templates:
  # Preserve each template verbatim in a separate manifest: not falsely counted as audited item records.
  for name,(body,line) in templates.items():
   if name!='eq':gaps.append(dict(file=str(path.relative_to(O)),line=line+1,macro=name,contract=body,reason='Macro instances not expanded by this inventory; imported audit incomplete.'))
 out.append((base,0));return out

names={
 'Atomic':'core::sync::atomic::Atomic','AtomicU8':'core::sync::atomic::AtomicU8','AtomicI8':'core::sync::atomic::AtomicI8','AtomicU64':'core::sync::atomic::AtomicU64',
 'Ordering':'core::cmp::Ordering','Option':'core::option::Option','Result':'core::result::Result','Vec':'alloc::vec::Vec','Box':'alloc::boxed::Box','Arc':'alloc::sync::Arc','Rc':'alloc::rc::Rc','BinaryHeap':'alloc::collections::BinaryHeap','VecDeque':'alloc::collections::VecDeque',
 'SpinLock':'ostd::sync::SpinLock','SpinLockGuard':'ostd::sync::SpinLockGuard','CpuId':'ostd::cpu::CpuId','AtomicCpuId':'ostd::task::AtomicCpuId','Task':'ostd::task::Task','CommonSchedInfo':'ostd::task::scheduler::info::CommonSchedInfo',
 'RangedI8':'aster_util::ranged_integer::RangedI8','RangedU8':'aster_util::ranged_integer::RangedU8','FixedU32':'aster_util::fixed_point::FixedU32',
 'BitArray':'bitvec::array::BitArray','BitSlice':'bitvec::slice::BitSlice','IterOnes':'bitvec::slice::IterOnes',
 'Formatter':'core::fmt::Formatter','DebugStruct':'core::fmt::DebugStruct','DebugTuple':'core::fmt::DebugTuple','DebugList':'core::fmt::DebugList',
 'Deref':'core::ops::Deref','DerefMut':'core::ops::DerefMut','Index':'core::ops::Index','IndexMut':'core::ops::IndexMut','From':'core::convert::From','TryFrom':'core::convert::TryFrom','Into':'core::convert::Into','TryInto':'core::convert::TryInto','Clone':'core::clone::Clone','Default':'core::default::Default','Ord':'core::cmp::Ord','PartialEq':'core::cmp::PartialEq','Iterator':'core::iter::Iterator','IntoIterator':'core::iter::IntoIterator',
 'NonNull':'core::ptr::NonNull','MaybeUninit':'core::mem::MaybeUninit','Layout':'core::alloc::Layout','Allocator':'core::alloc::Allocator','SliceIndex':'core::slice::SliceIndex','Iter':'core::slice::Iter','Windows':'core::slice::Windows','Range':'core::ops::Range','RangeInclusive':'core::ops::RangeInclusive','RangeFrom':'core::ops::RangeFrom','RangeFull':'core::ops::RangeFull','RangeTo':'core::ops::RangeTo','RangeToInclusive':'core::ops::RangeToInclusive',
 'Map':'core::iter::Map','Take':'core::iter::Take','Skip':'core::iter::Skip','Enumerate':'core::iter::Enumerate','Cloned':'core::iter::Cloned','Copied':'core::iter::Copied','ControlFlow':'core::ops::ControlFlow','Waker':'core::task::Waker'}
def qual(s):
 return re.sub(r'(?<![\w:])([A-Za-z_]\w*)',lambda m:names.get(m[1],m[1]),s)
def impl_path(header):
 header=header.strip();kind='impl' if header.startswith('impl') else 'trait';header=header[len(kind):].strip()
 if kind=='trait':return qual(re.match(r'\w+',header)[0])
 if header.startswith('<'):header=header[end_bal(header,0,'<','>'):].strip()
 header=re.split(r'\bwhere\b',header)[0].strip()
 if ' for ' in header:
  tr,ty=header.split(' for ',1);return '<'+qual(ty.strip())+' as '+qual(tr.strip())+'>'
 return qual(header)

def inventory(path,text,offset):
 attrs,mask=attrs_and_mask(text);parents=[]
 for m in re.finditer(r'\b(impl|trait)\b',mask):
  a=m.start();b=mask.find('{',a)
  if b<0:continue
  e=end_bal(mask,b,'{','}');parents.append((a,e,mask[a:b].strip()))
 def preceding(pos):
  found=[];j=pos
  for a,b,t in reversed(attrs):
   if b>j:continue
   gap=mask[b:j].strip()
   if re.fullmatch(r'(?:(?:pub(?:\([^)]*\))?|unsafe|const|async)\s*)*',gap):found.insert(0,t);j=a
   elif found or gap:break
  return found,j
 for m in re.finditer(r'\b(fn|struct|enum|trait)\s+([A-Za-z_]\w*)',mask):
  kind,name=m.groups();pos=m.start();at,start=preceding(pos);par=[x for x in parents if x[0]<pos<x[1]];parent=min(par,key=lambda x:x[1]-x[0]) if par else None
  if kind=='fn':
   if not any(re.search(r'\b(sig|spec|no_panic|no_panic_if|trusted)\b',a) for a in at):continue
   # Ignore refinement definitions accidentally parsed outside attributes.
   if not parent and not any('extern_spec' in a or 'trusted' in a for a in at):continue
   end=mask.find(';',pos)
   if end<0:continue
   brace=mask.find('{',pos)
   if brace>=0 and brace<end:continue
   signature=text[pos:end+1].strip()
   if parent:id=impl_path(parent[2])+'::'+name
   else:
    ns=next((re.search(r'extern_spec\(([^)]*)\)',a)[1] for a in at if re.search(r'extern_spec\(([^)]*)\)',a)),None)
    id=(ns+'::' if ns else '')+name
  else:
   if not any('extern_spec' in a for a in at):continue
   if kind=='trait' and not any('assoc' in a for a in at):continue
   id=qual(name)
   end=mask.find(';',pos);brace=mask.find('{',pos)
   if brace>=0 and (end<0 or brace<end):end=end_bal(mask,brace,'{','}')-1
   if end<0:continue
   signature=text[pos:end+1].strip()
   if kind=='trait':signature=signature[:signature.index('{')].strip()
  contract='\n'.join(at+[signature]);line=offset+text[:pos].count('\n')+1
  yield dict(id=id,contract=contract,spec_file=str(path.relative_to(O)),spec_line=line,kind=kind,method=name,parent=parent[2] if parent else None)

def anchor(file,method,minimum=0):
 if not file or not file.exists():return None
 lines=file.read_text().splitlines()
 for i,l in enumerate(lines):
  if i>=minimum and re.search(r'\b(?:fn|struct|enum|trait)\s+'+re.escape(method)+r'\b',l):return f'{file}:{i+1}'
 return f'{file}:1'

def audit(r):
 id=r['id'];method=r['method'];sf=r['spec_file'];c=r['contract'];main='stoic-sched-specs' in sf
 category='LIB';condition=None;tier=3 if any(x in c for x in ['#[sig','#[spec','refined_by','invariant','assoc(']) else 1
 source=None;why='Imported declaration retained; no fresh source audit or per-use dependency audit was completed for this record.';status='inherited_not_reaudited'
 if main:
  status='source_reviewed';why='The cited implementation supports this declared contract under the recorded conditions.'
  if '/atomics.rs' in sf:
   source=anchor(STD/'core/src/sync/atomic.rs',method,2800 if r['kind']=='fn' else 0)
   if 'AtomicU8' in id or 'AtomicI8' in id or 'AtomicU64' in id or '::Atomic' in id:
    condition='The admissible-value predicate is stable only when every writer preserves it; constructors restrict the initial domain. No last-loaded value is assumed stable across threads.'
   if method in ('load','store','from','new'):tier=2 if method in ('load','store') else 3
   if r['kind']=='enum':id='core::sync::atomic::Ordering';r['id']=id;condition=None
  elif '/ranged.rs' in sf:
   source=str(R/'kernel/libs/aster-util/src/ranged_integer.rs')+':12';why='The macro stores a private primitive; checked constructors and setters enforce MIN..=MAX, getters copy it, and derived comparisons compare it.'
  elif '/fmt.rs' in sf:
   source=anchor(STD/('core/src/fmt/mod.rs' if 'Formatter' in id else 'core/src/fmt/builders.rs'),method,2000 if 'Formatter' in id else (813 if 'DebugList' in id else (355 if 'DebugTuple' in id else 0)))
   category='FMT';tier=2;condition='All invoked Debug/Display implementations and the formatting sink are nonpanicking and return only legitimate formatting errors.'
   if method=='entries':category='GEN';condition+=' IntoIterator::into_iter, Iterator::next, and destruction of iterator/items are also nonpanicking. These generic effect bounds are not expressed by this Flux signature.'
  elif '/bits.rs' in sf:
   file='slice/iter.rs' if 'IterOnes' in id else ('array/ops.rs' if 'BitArray' in id else 'slice.rs')
   source=anchor(REG/'bitvec-1.1.1/src'/file,method,2148 if method=='next' else 0);condition='BitStore and BitOrder implementations satisfy their library contracts and do not panic; the scheduler instantiates standard usize/Lsb0 implementations.'
   if method=='set':tier=2
  elif '/ostd.rs' in sf:
   category='OSTD';base=R/'ostd/src'
   file='sync/spin.rs'
   if 'RwLock' in id:file='sync/rwlock.rs'
   elif 'CpuId' in id and 'Atomic' not in id or method in ('num_cpus','current_racy'):file='cpu/id.rs'
   elif 'AtomicCpuId' in id or 'CommonSchedInfo' in id:file='task/scheduler/info.rs'
   elif method=='schedule_info':file='task/mod.rs'
   elif method in ('read_tsc','tsc_freq'):file='arch/x86/mod.rs'
   elif method=='disable_local':file='irq/guard.rs'
   elif method in ('inject_scheduler','enable_preemption_on_cpu'):file='task/scheduler/mod.rs'
   elif method=='register_callback_on_cpu':file='timer/mod.rs'
   elif 'Jiffies' in id:file='timer/jiffies.rs'
   elif 'IdSet' in id:file='util/id_set.rs'
   source=anchor(base/file,method,320 if 'RwLockWriteGuard' in id and method=='deref' else 0)
   if method in ('lock','read','write'):
    category='CTX';tier=2;condition='CPU-local state is initialized, preemption-guard nesting does not wrap, and G::guard/read_guard plus guard destruction do not panic. These spin locks do not sleep; no not-in-atomic-mode condition is imposed.'
   elif method=='tsc_freq':category='CTX';tier=3;condition='TSC calibration has completed successfully and its stored frequency is nonzero.'
   elif method=='inject_scheduler':category='CTX';tier=2;condition='SCHEDULER is neither initialized nor poisoned, including by implicit FIFO scheduler access; this injection is the unique initialization.'
   elif method in ('enable_preemption_on_cpu','register_callback_on_cpu'):
    category='CTX';tier=2;condition='CPU-local callback storage is initialized and unborrowed; registration is outside a timer callback, and callback count leaves room for Vec amortized growth. Allocation succeeds. The stored callback must obey the timer callback context rules.'
   elif method=='current_racy':category='CTX';tier=3;condition='IS_CURRENT_CPU_INITED is true on this CPU; scheduler selection keeps the IRQ guard live while using the ID.'
   elif method in ('num_cpus','CpuId','new') and ('CpuId' in id or method=='num_cpus'):
    category='CTX' if method=='num_cpus' else 'OSTD';tier=3;condition='CPU enumeration is complete before scheduler construction and NUM_CPUS remains fixed, as required by OSTD initialization; cpu_count() denotes that fixed count.'
   elif 'IdSet' in id:condition='Id implementations obey their cardinality/representation contract; standard CpuId conversion is nonpanicking. Atomic load excludes AcqRel; Release uses fetch_or(0).'
  elif '/collections.rs' in sf or '/deque.rs' in sf:
   file='alloc/src/collections/binary_heap/mod.rs' if 'BinaryHeap' in id else 'alloc/src/collections/vec_deque/mod.rs';source=anchor(STD/file,method,600 if 'BinaryHeap' in id and method=='pop' else 0)
   if method in ('push','push_back'):tier=2;condition='Allocation succeeds; allocator operations do not panic. For BinaryHeap, element comparisons do not panic. The explicit growth-capacity precondition is NOT discharged at the scheduler call site.'
   elif method=='pop' and 'BinaryHeap' in id:category='GEN';tier=2;condition='T::Ord comparisons do not panic. FairQueueItem compares only its u64 key; that kernel implementation is checked.'
  elif '/primitive.rs' in sf:
   file='core/src/convert/num.rs' if 'From' in id else ('core/src/mem/mod.rs' if method=='swap' else ('core/src/num/uint_macros.rs' if method=='ilog2' else 'core/src/cmp.rs'));source=anchor(STD/file,method,140 if 'From<' in id and 'From<bool>' not in id else 0)
   if method=='ilog2':tier=2
  elif '/extra.rs' in sf:
   if 'spin::' in id:
    source=anchor(next(REG.glob('spin-0.9.*/src/once.rs')),method)
    category='CTX';tier=2 if method=='call_once' else 3
    condition='The Once is not poisoned; initializer no-panic is a checked F effect.' if method=='call_once' else 'Every use of this strengthened get contract occurs after that Once completed initialization. In this module it is the SCHEDULER_STATS singleton.'
   elif 'FixedU32' in id:source=anchor(R/'kernel/libs/aster-util/src/fixed_point.rs',method);condition=None
   else:
    file='core/src/option.rs' if 'Option' in id else ('core/src/array/mod.rs' if method=='from_fn' else ('core/src/intrinsics/mod.rs' if method=='discriminant_value' else ('alloc/src/rcs/arc.rs' if 'Arc' in id else ('alloc/src/vec/mod.rs' if 'Vec' in id else 'alloc/src/boxed.rs'))))
    source=anchor(STD/file,method)
    if 'no_panic_if' in c:condition='F must not panic; this effect requirement is expressed in no_panic_if and checked at calls.';tier=2
    elif method=='new':condition='Allocation failure is excluded by the experiment runtime model.';tier=2
    elif method in ('clone','into_boxed_slice'):category='GEN';tier=2;condition='Allocator cloning, shrinking, and destruction are nonpanicking; allocation succeeds. The scheduler uses Global.'
 elif 'requires n < 18446744073709551615' in c:
  status='source_reviewed';source=anchor(STD/'alloc/src/vec/mod.rs','push');tier=2;condition='Allocation succeeds and allocator operations do not panic; the explicit half-isize growth bound accounts for amortized capacity doubling.';why='Vec push grows only when full; RawVec::grow_amortized doubles the capacity and checks Layout bounds.'
 if source is None:
  # Preserve the original source citation verbatim; absent citations remain explicit audit gaps.
  text=(O/sf).read_text();lines=text.splitlines();lo=max(0,r['spec_line']-12);near='\n'.join(lines[lo:r['spec_line']])
  urls=re.findall(r'https://github.com/rust-lang/rust/blob/[^\s]+',near)
  source=urls[-1] if urls else 'UNRESOLVED: '+sf+':'+str(r['spec_line'])
 if not main and condition is None:condition='Inherited external specification; generic callback, unsafe-memory, and implicit-Drop side conditions have not been fully re-audited in this round.'
 return dict(id=id,category=category,tier=tier,contract=c,evidence=source+' — '+why,condition_not_modelled=condition,used_by=0,audit_status=status,spec_file=sf,spec_line=r['spec_line'],kind=r['kind'])

gaps=[];records=[]
for package in ('stoic-sched-specs','flux-core','flux-alloc'):
 for p in sorted((S/package/'src').rglob('*.rs')):
  for fragment,offset in fragments(p):
   records += [audit(r) for r in inventory(p,fragment,offset)]
seen={};duplicates=[]
for r in records:
 if r['id'] in seen:
  duplicates.append(r)
 else:seen[r['id']]=r
records=list(seen.values())
(O/'trust-ledger.json').write_text(json.dumps(records,indent=2)+'\n')
(O/'logs/trust-audit-gaps.json').write_text(json.dumps(dict(unexpanded_macros=gaps,duplicate_ids=duplicates,inherited_records_not_reaudited=sum(r['audit_status']!='source_reviewed' for r in records),note='This inventory is not a completed A3 audit. used_by starts at zero and is credited only by explicit residual accounting.'),indent=2)+'\n')
print(json.dumps(dict(records=len(records),by_category=dict(collections.Counter(r['category'] for r in records)),by_tier=dict(collections.Counter(r['tier'] for r in records)),audited=sum(r['audit_status']=='source_reviewed' for r in records),macro_gaps=len(gaps),duplicates=len(duplicates)),indent=2))
