#!/usr/bin/env python3
import json,re
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ledger=json.loads((OUT/'trust-ledger.json').read_text())
ledger=[x for x in ledger if x.get('audit_status')!='inherited-unreviewed']
byid={x['id']:x for x in ledger}
def put(id,category,tier,contract,evidence,condition=None):
 r=dict(id=id,category=category,tier=tier,contract=contract,evidence=evidence,condition_not_modelled=condition,used_by=0,audit_status='source-reviewed')
 byid[id]=r

def method(file,name,occurrence=0):
 s=(OUT/'specs'/file).read_text();m=list(re.finditer(r'(?m)^\s*(?:const )?fn '+re.escape(name)+r'\b',s))[occurrence]
 start=s.rfind('\n',0,m.start())+1
 # Function attributes immediately preceding the signature, excluding explanatory comments.
 prefix=s[:m.start()].splitlines();attrs=[]
 for line in reversed(prefix):
  if line.strip().startswith('#['):attrs.insert(0,line.strip())
  elif not line.strip():continue
  else:break
 end=s.index(';',m.end())+1
 return '\n'.join(attrs+[s[m.start():end].strip()])
lf='flux-alloc/src/list.rs'
# Refresh attributes added during refinement-preservation experiments.
for name in ['new','append','is_empty','front','cursor_front_mut','iter','iter_mut','clear','push_back']:
 id='alloc::collections::LinkedList::'+name
 if id in byid:byid[id]['contract']=method(lf,name)
for name in ['current','move_next','remove_current_as_list']:
 byid['alloc::collections::linked_list::CursorMut::'+name]['contract']=method(lf,name)
for i,name in enumerate(['Iter','IterMut','IntoIter']):
 byid['alloc::collections::linked_list::'+name+'::next']['contract']=method(lf,'next',i)
 put('alloc::collections::linked_list::'+name,'LIB',3,{'Iter':"#[extern_spec(alloc::collections::linked_list)]\nstruct Iter<'a, T: 'a>;",'IterMut':"#[extern_spec(alloc::collections::linked_list)]\nstruct IterMut<'a, T: 'a>;",'IntoIter':"#[extern_spec(alloc::collections::linked_list)]\nstruct IntoIter<T, A: Allocator = Global>;"}[name],f'library/alloc/src/collections/linked_list.rs:{ {"Iter":74,"IterMut":111,"IntoIter":142}[name]}; the iterator stores or owns nodes of its element type; no additional index invariant is assumed.')
byid['ostd::sync::Mutex::lock']['contract']=method('stoic-ostd-specs/src/lib.rs','lock')
put('alloc::vec::Vec::with_capacity','LIB',2,method('flux-alloc/src/vec/mod.rs','with_capacity'),'library/alloc/src/vec/mod.rs:534; with_capacity_in constructs a zero-length vector and allocates capacity elements; the size precondition rules out capacity overflow.','Allocation succeeds (abundant memory); allocation failure is outside this experiment.')
put('alloc::vec::Vec::push','GEN',3,method('flux-alloc/src/vec/mod.rs','push'),'library/alloc/src/vec/mod.rs:965 and library/alloc/src/raw_vec/mod.rs:524; if full, grow_amortized allocates at most max(2*n,n+1,min_non_zero_cap) elements before incrementing length.','A allocation/growth does not panic and allocation succeeds; module uses Global. The size and length overflow preconditions are checked, not assumed.')
put('alloc::vec::Vec::into_boxed_slice','GEN',3,method('flux-alloc/src/vec/mod.rs','into_boxed_slice'),'library/alloc/src/vec/mod.rs:1651; shrinks storage then uses the original len for the boxed slice.','A shrink/deallocation does not panic; module uses Global. No element Drop is invoked.')
put('core::iter::IntoIterator::into_iter<I: Iterator>','LIB',3,method('flux-core/src/iter/traits/collect.rs','into_iter',1),'library/core/src/iter/traits/collect.rs:322; the blanket implementation returns self without calling Iterator methods, so all nested element refinements are retained.')
put('alloc::sync::Arc::clone','GEN',2,method('flux-alloc/src/ipc.rs','clone'),'library/alloc/src/rcs/arc.rs:2514; increments the reference count and clones A; it does not clone T.','A::clone does not panic; module uses Global. Reference-count overflow aborts immediately; this no-panic contract is not an availability guarantee.')
fmtfile='stoic-core-specs/src/lib.rs'
for name,line,body in [('debug_struct',2557,'delegates to builders::debug_struct_new, which immediately writes the name'),('write_str',2166,'delegates to the writer'),('write_fmt',2237,'delegates to the writer and argument formatting')]:
 put('core::fmt::Formatter::'+name,'FMT',2,method(fmtfile,name),f'library/core/src/fmt/mod.rs:{line}; {body}.','All invoked user formatters and the sink neither panic nor invent errors.')
for name,line in [('field',156),('finish',295)]:
 put('core::fmt::DebugStruct::'+name,'FMT',2,method(fmtfile,name),f'library/core/src/fmt/builders.rs:{line}; formatting calls and writer results are propagated through the builder.','All invoked user formatters and the sink neither panic nor invent errors.')
put('ostd::log::__write_log_record','FMT',2,method('stoic-ostd-specs/src/lib.rs','__write_log_record'),'ostd/src/log/logger.rs:35; dispatches to the injected Log::log backend or the early console sink.','The injected logger or early-console sink and all argument formatters neither panic nor invent errors, including their context-sensitive callbacks.')
for r in byid.values():r.setdefault('audit_status','source-reviewed')
(OUT/'trust-ledger.json').write_text(json.dumps(list(byid.values()),indent=2)+'\n')
print('Reviewed records:',len(byid))
