from pathlib import Path
import json,re,gzip,collections,hashlib,subprocess,shutil
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');B=Path('/root/no-panic-tools/aster-exp5');PREV=Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-sched')
rows=[];all_errors=[]
for line in gzip.open(O/'logs/final-full-raw.jsonl.gz','rt'):
 try:d=json.loads(line)
 except ValueError:continue
 if d.get('level')!='error':continue
 all_errors.append(d)
 notes='\n'.join(x.get('message','') for x in d.get('children',[]));m=re.search(r"--only-check='def:(.*?)'",notes);owner=m[1] if m else None
 spans=[s for s in d.get('spans',[]) if s.get('is_primary')];primary=any('kernel/core/src/sched/' in s.get('file_name','') for s in spans);owned=bool(owner and owner.startswith(('sched::','<sched::')))
 if not(primary or owned):continue
 expanded=[]
 for sp in spans:
  while sp:
   if 'kernel/core/src/sched/' in sp.get('file_name',''):expanded.append(dict(file=sp['file_name'],line=sp['line_start'],column=sp['column_start']))
   sp=(sp.get('expansion') or {}).get('span')
 rows.append(dict(owner=owner,primary_in_module=primary,owned_by_module=owned,message=d['message'],primary_spans=[{k:s.get(k) for k in ('file_name','line_start','column_start','label')} for s in spans],module_sites=expanded,notes=notes))
(O/'logs/residual-diagnostics.json').write_text(json.dumps(rows,indent=2)+'\n')
md=['# Final residual scheduler diagnostics','','Raw primary locations and definition ownership are counted separately.','', '| Owner | Module call site | Raw primary | Obligation |','|---|---|---|---|']
for r in rows:
 site=r['module_sites'][0] if r['module_sites'] else {};loc=f"{site.get('file','?')}:{site.get('line','?')}";p=r['primary_spans'][0]
 reason='Queue length must leave room for amortized growth (both usize length and byte-capacity conditions).' if r['message']=='refinement type error' else 'The asserted scheduler lifecycle/singleton condition remains unproved.'
 md.append(f"| `{r['owner']}` | {loc} | {p['file_name']}:{p['line_start']} | {reason} |")
(O/'logs/residual-diagnostics.md').write_text('\n'.join(md)+'\n')
ledger=json.loads((O/'trust-ledger.json').read_text());byid={x['id']:x for x in ledger}
def ids(*needles):return [r['id'] for r in ledger if r['audit_status']=='source_reviewed' and all(n in r['id'] for n in needles)]
def pick(*needles):
 a=ids(*needles);return a[:1]
base=json.loads((O/'logs/baseline-residuals.json').read_text());account=[]
for i,e in enumerate(base):
 f=e['file'];line=e['line'];m=e['message'];cal=e.get('callee') or '';support=[];status='no_final_diagnostic_for_starting_obligation'
 open_site=(f.endswith('fair.rs') and line==296) or (f.endswith('real_time.rs') and line==117) or (f.endswith('idle.rs') and line==39) or (f.endswith('stop.rs') and line==40) or (f.endswith('sched_class/mod.rs') and line in (229,295) and 'panicking::' in m)
 if open_site:tech='Open: lifecycle or capacity obligation';status='remaining_or_replaced'
 elif (f.endswith('nice.rs') and line==17) or (f.endswith('policy.rs') and line==90):
  tech='Narrow atomic API and prove stable admissible values';support=pick('core::sync::atomic::Atomic')
 elif 'fmt::' in m:
  tech='FMT family and explicit equivalent Debug implementations'
  if 'entries' in m:support=pick('DebugList','::entries')
  elif 'write_fmt' in m:support=pick('Formatter','::write_fmt')
  elif 'write_str' in m:support=pick('Formatter','::write_str')
  elif 'debug_struct_field1_finish' in m and (f.endswith('nice.rs') or f.endswith('policy.rs')):support=pick('DebugTuple','::field')+pick('DebugTuple','::finish')
  else:support=pick('DebugStruct','::field')+pick('DebugStruct','::finish')
 elif 'sync::spin' in m or 'sync::rwlock' in m:
  tech='Declared lock/guardian context';support=pick('SpinLock<T, G>::lock') if 'sync::spin' in m else pick('RwLock<T, G>::'+('write' if '::write' in m else 'read'))
 elif f.endswith('time.rs') and not f.endswith('real_time.rs'):
  tech='Clock context plus bounded GCD fix';support=pick('tsc_freq')
  if 'once::' in m:support+=pick('Once<T, R>::call_once')
 elif f.endswith('loadavg.rs') and 'fixed_point' in m:
  tech='Bounded scalar load-average arithmetic';support=pick('FixedU32','::raw')+pick('FixedU32','::from_raw')
  if 'saturating_from_num' in m:support=pick('FixedU32','::saturating_from_num')
 elif f.endswith('fair.rs') and 'division by zero' in m:
  tech='Widen fair time-slice arithmetic (fix proposal)';support=pick('From<u64>','u128')
 elif f.endswith('fair.rs') and line==330:
  tech='Proved nonzero atomic weight domain';support=pick('core::sync::atomic::Atomic')
 elif ('precondition' in m and ((f.endswith('fair.rs') and line in (283,310)) or (f.endswith('real_time.rs') and line in (104,190)))):
  tech='Carry checked Task/Thread pairs in queues'
 elif f.endswith('real_time.rs') and line==192:
  tech='Proved atomic priority range';support=pick('AtomicU8','From<u8>')
 elif 'bitvec' in m or f.endswith('real_time.rs') and line in (127,128):
  tech='Length-indexed bitvec contracts and bitmap recovery fix'
  method=cal.split('::')[-1]
  support=pick('bitvec', '::'+method) if 'bitvec' in m else pick('bitvec','::next')+pick('VecDeque','::pop_front')
 elif f.endswith('scheduler_stats.rs'):
  tech='Declared singleton/registration context'
  if 'call_once' in m:support=pick('Once<T, R>::call_once')
  elif 'register_callback' in m:support=pick('register_callback_on_cpu')
  else:support=pick('Once<T, R>::get')
 elif f.endswith('sched_class/mod.rs') and line==200:
  tech='Expose lock guard; invoke callback in its effect scope'
 elif f.endswith('sched_class/mod.rs') and (line in (285,295,297,299,302,309,314,327,342,344) or 'as_usize' in m or 'out-of-bounds' in m):
  tech='CPU-count refinements and explicit bounded traversal';support=pick('num_cpus')+pick('ostd::cpu::CpuId')
  if '::load' in m:support+=pick('AtomicIdSet','::load')
 elif 'is_some_and' in m or 'is_none_or' in m or '::fold' in m or 'PartialOrd::lt' in m or 'PartialEq::ne' in m or ('cmp::impls' in m and f.endswith('policy.rs')):
  tech='Equivalent explicit comparison/loop/refined combinator'
 else:
  tech='Source-cited library/OSTD contract'
  method=cal.split('::')[-1]
  narrow=[]
  if 'ranged_integer' in cal:narrow=ids('Ranged','::'+method)
  elif 'discriminant_value' in cal:narrow=ids('discriminant_value')
  elif 'binary_heap' in cal:narrow=ids('BinaryHeap','::'+method)
  elif 'vec_deque' in cal:narrow=ids('VecDeque','::'+method)
  elif 'boxed' in cal:narrow=ids('Box','::'+method)
  elif 'arc' in cal:narrow=ids('Arc','::'+method)
  elif 'option' in cal:narrow=ids('Option','::'+method)
  elif 'array::from_fn' in cal:narrow=ids('core::array::from_fn')
  else:narrow=ids('::'+method) if method else []
  support=narrow[:1]
 record=dict(start_id=f'S{i+1:03}',**e,status=status,technique=tech,supporting_ledger_ids=support)
 account.append(record)
 for id in set(support):byid[id]['used_by']+=1
(O/'logs/starting-diagnostic-accounting.json').write_text(json.dumps(account,indent=2)+'\n')
md=['# Starting diagnostic accounting','','The 152 entries are the previous report’s rendered diagnostics. Counts below are diagnostic accounting, not 146 independent function proofs. Six old entries remain/reappear as eight final errors at six sites. `used_by` counts supporting starting-obligation instances; supports overlap and are not isolated ablation measurements. Zero means no credited closure among the starting 152.','', '| ID | Starting location | Status | Technique | Ledger support |','|---|---|---|---|']
for e in account:md.append(f"| {e['start_id']} | {e['file']}:{e['line']} | {e['status']} | {e['technique']} | {'; '.join(e['supporting_ledger_ids'])} |")
(O/'logs/starting-diagnostic-accounting.md').write_text('\n'.join(md)+'\n')
# Explicitly retain the two crash exclusions, distinct from checked bodies and INV assumptions.
ex=[]
source=(R/'kernel/core/src/sched/sched_class/mod.rs').read_text()
for name in ('mut_local_rq_with','local_rq_with'):
 sig=next(l.strip() for l in source.splitlines() if l.lstrip().startswith('fn '+name+'('));line=next(i+1 for i,l in enumerate(source.splitlines()) if l.strip()==sig)
 id='<sched::sched_class::ClassScheduler as ostd::task::scheduler::Scheduler>::'+name
 rec=dict(id=id,category='GEN',tier=2,contract='#[cfg_attr(flux, flux::trusted)]\n#[cfg_attr(flux, flux::ignore)]\n'+sig,evidence=f'kernel/core/src/sched/sched_class/mod.rs:{line} — Excluded body invokes a dynamically dispatched callback; prior retries crash in Flux before checking it.',condition_not_modelled='Callback is nonpanicking; current CPU and lock context are valid. The body is excluded, not verified. Prior reproduced crash: crates/flux-infer/src/infer.rs:1107:17, assertion left == right failed comparing dyn FnMut/LocalRunQueue trait predicates.',used_by=0,audit_status='excluded_prior_reproduced_crash',spec_file='kernel/core/src/sched/sched_class/mod.rs',spec_line=line,kind='fn')
 ledger.append(rec);ex.append(rec)
(O/'trust-ledger.json').write_text(json.dumps(ledger,indent=2)+'\n');(O/'logs/scheduler-exclusions.json').write_text(json.dumps(ex,indent=2)+'\n')
for name in ('11-unexclude.log.gz','12-workaround.log.gz'):
 shutil.copyfile(PREV/'logs'/name,O/'logs'/('prior-'+name))
# Inventory counts and timing include failed configuration/spec attempts and supplemental checks.
runs=[]
for p in sorted((O/'logs').glob('*.log*')):
 if 'prior-' in p.name or '-raw.' in p.name:continue
 try:text=gzip.open(p,'rt').read() if p.suffix=='.gz' else p.read_text()
 except:continue
 if not text.startswith('MODE: '):continue
 e=re.search(r'EXIT: (\d+)',text);t=re.search(r'ELAPSED_SECONDS: ([\d.]+)',text)
 if not e or not t:continue
 runs.append(dict(log=p.name,mode=text.splitlines()[0][6:],command=next(l[9:] for l in text.splitlines() if l.startswith('COMMAND: ')),exit=int(e[1]),seconds=float(t[1])))
(O/'logs/runs.json').write_text(json.dumps(runs,indent=2)+'\n')
timings=json.loads((O/'logs/final-full-timings.json').read_text());checked=[f for f in timings['functions'] if f['def_path'].startswith(('sched::','<sched::'))]
(O/'logs/checked-sched-bodies.json').write_text(json.dumps(checked,indent=2)+'\n')
anns={}
for title,root in [('starting',B),('final',R)]:
 counter=collections.Counter()
 for p in (root/'kernel/core/src/sched').rglob('*.rs'):
  for l in p.read_text().splitlines():
   for m in re.finditer(r'flux::(\w+)',l):counter[m[1]]+=1
 anns[title]=dict(counter)
(O/'logs/annotation-totals.json').write_text(json.dumps(anns,indent=2)+'\n')
expected=json.loads((O/'logs/final-source-sha256.json').read_text());mismatches=[p for p,h in expected.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
assert not mismatches,mismatches
start=json.loads((O/'logs/start-source-sha256.json').read_text());baseline_mismatches=[p for p,h in start.items() if not (B/p).is_file() or hashlib.sha256((B/p).read_bytes()).hexdigest()!=h]
assert not baseline_mismatches,baseline_mismatches
(O/'logs/source-integrity.json').write_text(json.dumps(dict(final_source_hashes_verified=len(expected),final_hash_mismatches=mismatches,starting_clone_files_verified=len(start),starting_clone_mismatches=baseline_mismatches),indent=2))
full=gzip.open(O/'logs/final-full.log.gz','rt').read()
summary=dict(primary_span_count=sum(r['primary_in_module'] for r in rows),module_owner_count=sum(r['owned_by_module'] for r in rows),distinct_failing_owners=len({r['owner'] for r in rows}),compiler_reported_errors=int(re.findall(r'due to (\d+) previous errors',full)[-1]),full_exit=101,full_seconds=float(re.search(r'ELAPSED_SECONDS: ([\d.]+)',full)[1]),module_timed_bodies=len(checked),ledger_records=len(ledger),ledger_by_category=dict(collections.Counter(r['category'] for r in ledger)),ledger_by_tier=dict(collections.Counter(r['tier'] for r in ledger)),inherited_ledger_records_not_reaudited=sum(r['audit_status']=='inherited_not_reaudited' for r in ledger),starting_instances=len(account),starting_status=dict(collections.Counter(r['status'] for r in account)),techniques=dict(collections.Counter(r['technique'] for r in account)),flux_runs=sum(r['mode']!='normal' for r in runs),normal_runs=sum(r['mode']=='normal' for r in runs),flux_seconds=sum(r['seconds'] for r in runs if r['mode']!='normal'),normal_seconds=sum(r['seconds'] for r in runs if r['mode']=='normal'),full_runs=sum(r['mode']=='full' for r in runs),target_bytes=int(subprocess.check_output(['du','-sb','/root/no-panic-tools/target-flux7']).split()[0]),target_du=subprocess.check_output(['du','-sh','/root/no-panic-tools/target-flux7'],text=True).split()[0])
(O/'logs/final-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
