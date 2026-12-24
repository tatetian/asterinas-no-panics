#!/usr/bin/env python3
import json,re,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
initial=json.loads((OUT/'baseline/final-target-diagnostics.json').read_text())
final=json.loads((OUT/'logs/FINAL-owned.json').read_text())
ledger=json.loads((OUT/'trust-ledger.json').read_text());ids={r['id']:r for r in ledger}
for r in ledger:r['used_by']=0

def key(e):
 m=re.sub(r'\[[0-9a-f]+\]','',e['message']);m=m.split(' may panic:')[0]
 return (e['owner'],m)
left=collections.Counter(key(e) for e in final)
direct=[
 ('ostd::sync::spin::{impl#0}::new','ostd::sync::SpinLock::new'),
 ('ostd::sync::mutex::{impl#1}::lock','ostd::sync::Mutex::lock'),
 ('ostd::sync::rwmutex::{impl#1}::read','ostd::sync::RwMutex::read'),
 ('ostd::sync::rwmutex::{impl#1}::write','ostd::sync::RwMutex::write'),
 ('alloc::rcs::arc::{impl#32}::clone','alloc::sync::Arc::clone'),
 ('core::fmt::{impl#13}::debug_struct','core::fmt::Formatter::debug_struct'),
 ('core::fmt::builders::{impl#4}::field','core::fmt::DebugStruct::field'),
 ('core::fmt::builders::{impl#4}::finish','core::fmt::DebugStruct::finish'),
 ('core::fmt::{impl#13}::write_str','core::fmt::Formatter::write_str'),
 ('core::fmt::{impl#13}::write_fmt','core::fmt::Formatter::write_fmt'),
 ('ostd::log::logger::__write_log_record','ostd::log::__write_log_record'),
 ('alloc::collections::linked_list::{impl#8}::push_back','alloc::collections::LinkedList::push_back'),
 ('alloc::collections::linked_list::{impl#7}::append','alloc::collections::LinkedList::append'),
 ('alloc::collections::linked_list::{impl#31}::next','alloc::collections::linked_list::IntoIter::next'),
 ('alloc::collections::linked_list::{impl#16}::next','alloc::collections::linked_list::IterMut::next'),
 ('alloc::vec::{impl#45}::push','alloc::vec::Vec::push'),
 ('alloc::vec::{impl#0}::with_capacity','alloc::vec::Vec::with_capacity'),
 ('alloc::vec::{impl#1}::into_boxed_slice','alloc::vec::Vec::into_boxed_slice'),
]
classified=[]
for i,e in enumerate(initial):
 row={'baseline_index':i,**e};k=key(e);links=[]
 if left[k]:
  left[k]-=1;row.update(status='open',technique='unresolved')
 else:
  m=k[1];tech=None
  for prefix,id in direct:
   if m=='call to '+prefix:
    links=[id];tech='declared '+ids[id]['category']+' contract';break
  if tech is None and ('iter::adapters::filter' in m or 'result::{impl#34}::eq' in m):tech='explicit loop and pattern matching'
  if tech is None and 'iter::range::{impl#6}::next' in m:tech='length-controlled loop'
  if tech is None and ('refinement type error' in m or 'out-of-bounds' in m):
   if any(n in e['owner'] for n in ['PendingOp::blocker','do_smart_wakeup_zero','perform_atomic_semop']):
    tech='proved queue index/set-length relation';links=['core::iter::IntoIterator::into_iter<I: Iterator>']
   elif any(n in e['owner'] for n in ['update_pending_alter','wake_const_ops']):
    tech='indexed cursor/library result contract';links=['alloc::collections::linked_list::CursorMut::current','alloc::collections::linked_list::CursorMut::remove_current_as_list']
    if e.get('line')==393:links+=['alloc::collections::LinkedList::front']
  row.update(status='closed' if tech else 'not observed; attribution unresolved',technique=tech or 'unclassified absence')
  for id in links:ids[id]['used_by']+=1
 row['ledger_ids']=links;classified.append(row)
(OUT/'diagnostic-disposition.json').write_text(json.dumps(classified,indent=2)+'\n')
(OUT/'trust-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
counts=collections.Counter(e['technique'] for e in classified)
(OUT/'logs/technique-counts.json').write_text(json.dumps(counts,indent=2)+'\n')
(OUT/'diagnostic-disposition.md').write_text('# Starting diagnostic disposition\n\nMatching uses definition owner and canonical diagnostic/callee; repeated records remain separate. This is not subtraction of compiler headline counts.\n\n| Index | Original primary location | Owner | Status | Technique | Ledger IDs |\n|---|---|---|---|---|---|\n'+''.join(f"| {e['baseline_index']} | `{e['file']}:{e['line']}` | `{e['owner']}` | {e['status']} | {e['technique']} | {', '.join(e['ledger_ids'])} |\n" for e in classified))
print(dict(counts))
