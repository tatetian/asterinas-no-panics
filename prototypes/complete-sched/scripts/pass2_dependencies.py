from pathlib import Path
import json,re,collections
O=Path(__file__).resolve().parent.parent

def callee(expr):
 depth=0
 for i,c in enumerate(expr):
  if c=='<':depth+=1
  elif c=='>' and (i==0 or expr[i-1]!='-'):depth-=1
  elif c=='(' and depth==0:return expr[:i]
 return expr

def strip(s):
 # Normalize concrete generic instantiations to their declaration families.
 s=s.replace('Atomic::<u64>','AtomicU64').replace('Atomic::<u8>','AtomicU8').replace('Atomic::<i8>','AtomicI8').replace('Atomic<u64>','AtomicU64').replace('Atomic<u8>','AtomicU8').replace('Atomic<i8>','AtomicI8')
 s=s.replace('core::num::<impl usize>','usize').replace('ostd::cpu::id::current::<impl ostd::cpu::CpuId>','ostd::cpu::CpuId').replace('core::bool::<impl bool>','bool')
 s=re.sub(r'core::slice::<impl \[.*\]>', '[T]', s)
 if s.startswith('<'):
  depth=0;sep=None;end=None
  for i,c in enumerate(s):
   if c=='<':depth+=1
   elif c=='>' and s[i-1]!='-':
    depth-=1
    if depth==0:end=i;break
   if depth==1 and s[i:i+4]==' as ':sep=i
  if sep and end:return '<'+strip(s[1:sep])+' as '+strip(s[sep+4:end])+'>'+strip(s[end+1:])
 out='';depth=0
 for i,c in enumerate(s):
  if c=='<':
   if depth==0 and out.endswith('::'):out=out[:-2]
   depth+=1
  elif c=='>' and s[i-1]!='-':depth-=1
  elif depth==0:out+=c
 return out

def reachable_lines(text):
 # Prune literal cfg!(debug_assertions)==false branches in the exact unoptimized
 # analysis MIR. Leave all data-dependent branches conservative.
 blocks={};positions={}
 lines=text.splitlines();current=None
 for lineno,line in enumerate(lines,1):
  m=re.match(r'    (bb\d+)(?: \(cleanup\))?: \{',line)
  if m:current=m[1];blocks[current]=[];positions[current]=[]
  elif current:
   blocks[current].append(line);positions[current].append(lineno)
   if line=='    }':current=None
 edges={}
 for name,body in blocks.items():
  constants={};targets=[]
  for line in body:
   m=re.search(r'(_\d+) = const (false|true);',line)
   if m:constants[m[1]]=int(m[2]=='true')
   m=re.search(r'switchInt\((?:move |copy )?(_\d+)\) -> \[(.*)\];',line)
   if m and m[1] in constants:
    pairs=dict(re.findall(r'(\w+): (bb\d+)',m[2]));targets.append(pairs.get(str(constants[m[1]]),pairs['otherwise']))
   else:targets+=re.findall(r'\bbb\d+\b',line)
  edges[name]=targets
 seen=set();todo=['bb0']
 while todo:
  b=todo.pop()
  if b in seen:continue
  seen.add(b);todo.extend(edges.get(b,[]))
 return {n for b in seen for n in positions.get(b,[])}

def build():
 calls=collections.defaultdict(list)
 for p in (O/'logs/mir-final').glob('aster_core.sched-*.analysis.after.mir'):
  text=p.read_text()
  if not re.search(r'^fn ',text,re.M):continue
  reachable=reachable_lines(text)
  for lineno,line in enumerate(text.splitlines(),1):
   if lineno not in reachable:continue
   if ' -> [' in line and ' = ' in line:
    c=callee(line.strip().split(' = ',1)[1].split(' -> [')[0]);calls[c].append(dict(file=p.name,line=lineno))
 L=json.loads((O/'trust-ledger.json').read_text());bykey=collections.defaultdict(list)
 for r in L:
  if r.get('kind')=='fn':bykey[strip(r['id'])].append(r)
 matches=[];unmatched=[];selected={};byid={r['id']:r for r in L}
 for c,sites in calls.items():
  k=strip(c); candidates=bykey.get(k,[])
  if c.startswith(('sched::','<sched::','<Self as sched::','<dyn sched::')):
   unmatched.append(dict(callee=c,key=k,candidates=[],sites=sites,reason='local scheduler body or dynamic scheduler trait call; no extern callee record'))
   continue
  if k.startswith('<core::slice::Iter as core::iter::IntoIterator>'):
   candidates=bykey.get('<I as core::iter::IntoIterator>::into_iter',[])

  if not candidates and k.startswith('<') and ' as ' in k:
   trait=k.split(' as ',1)[1].split('>',1)[0];method=k.rsplit('::',1)[1]
   candidates=bykey.get(trait+'::'+method,[])
   if not candidates and trait=='core::iter::IntoIterator':candidates=bykey.get('<I as core::iter::IntoIterator>::into_iter',[])

  # From primitive conversions need exact input and output types, not erased trait generics.
  if len(candidates)>1 and 'core::convert::From' in c:
   args=re.search(r'From<([^<>]+)>',c)
   if args:candidates=[r for r in candidates if 'From<'+args[1]+'>' in r['id']]
  if len(candidates)==1:
   r=candidates[0];row=selected.setdefault(r['id'],dict(r,source_reviewed=r.get('source_reviewed',r.get('audit_status')=='source_reviewed'),dependency_kind='direct_callee',callee_instances=[],call_sites=0))
   row['callee_instances'].append(c);row['call_sites']+=len(sites);matches.append(dict(callee=c,id=r['id'],sites=sites))
  else:unmatched.append(dict(callee=c,key=k,candidates=[r['id'] for r in candidates],sites=sites))
 # Supporting declarations are explicit dependencies of the selected signatures/MIR types,
 # not extra function callees. Keep their role separate in the derived ledger.
 supporting=['core::sync::atomic::Ordering','core::sync::atomic::Atomic',
 'bitvec::slice::BitSlice','bitvec::slice::IterOnes','alloc::collections::BinaryHeap',
 'alloc::collections::VecDeque','ostd::cpu::CpuId','aster_util::ranged_integer::RangedI8',
 'aster_util::ranged_integer::RangedU8','core::option::Option','core::result::Result',
 'core::ops::ControlFlow','core::slice::Iter','core::iter::Map','alloc::vec::Vec',
 'core::ops::Deref','core::cmp::PartialEq','core::cmp::Ord','core::iter::Iterator']
 for id in supporting:
  r=byid[id];selected[id]=dict(r,source_reviewed=r.get('source_reviewed',False),dependency_kind='supporting_type_or_trait',call_sites=None,dependency_evidence='Referenced by scheduler MIR types or selected signatures/associated predicates; not a separate callee.')
 for r in L:
  if r['category']=='CFG' or r.get('audit_status','').startswith('excluded'):
   selected[r['id']]=dict(r,source_reviewed=r.get('source_reviewed',False),dependency_kind='exclusion' if r.get('audit_status','').startswith('excluded') else 'configuration',call_sites=None)
 (O/'logs/scheduler-callee-mapping.json').write_text(json.dumps(dict(matches=matches,unmatched=unmatched),indent=2)+'\n')
 (O/'ledger-scheduler.json').write_text(json.dumps(list(selected.values()),indent=2)+'\n')
 print('matched records',len(selected),'calls',sum(r.get('call_sites') or 0 for r in selected.values()),'unmatched callee instances',len(unmatched))
 for r in selected.values():
  if not r['source_reviewed']:print('AUDIT',r['call_sites'],r['id'])
 for u in unmatched:
  if not any(u['callee'].startswith(x) for x in ['sched::','<sched::','<Self as sched::','<dyn sched::']):print('UNMATCHED',u['callee'],u['candidates'])
if __name__=='__main__':build()
