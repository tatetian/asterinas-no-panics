from pathlib import Path
import json,gzip,re,collections,hashlib,subprocess,time,sys,difflib
from pass2_probes import diagnostics
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');B=Path('/root/no-panic-tools/aster-exp5')
label='p2-final-full'
rows=diagnostics(label);assert not rows,rows
full=gzip.open(O/'logs'/f'{label}.log.gz','rt').read()
assert 'MODE: full\nMANIFEST_INCLUDE: NONE' in full
(O/'logs/residual-diagnostics.json').write_text('[]\n')
(O/'logs/residual-diagnostics.md').write_text('# Final residual scheduler diagnostics\n\nZero primary-span diagnostics; zero scheduler-owned diagnostics in p2-final-full (unfiltered). Whole-crate failure remains outside the scheduler.\n')
old=json.loads((O/'logs/pass1/open-obligations.json').read_text())
for r in old:
 r['status']='closed_under_project_assumption';r['resolution']='A3/P2 amortised growth' if 'capacity' in r['id'] else 'CFG/P1 debug assertion absent from release image'
(O/'logs/pass2-resolutions.json').write_text(json.dumps(old,indent=2)+'\n');(O/'open-obligations.json').write_text('[]\n')
L=json.loads((O/'trust-ledger.json').read_text())
# Preserve contract text exactly, including the narrow exclusion signatures.
mod=(R/'kernel/core/src/sched/sched_class/mod.rs').read_text()
for r in L:
 if r.get('audit_status','').startswith('excluded'):
  name=r['id'].split('::')[-1];pattern=r'    #\[cfg_attr\(flux, flux::trusted\)\]\n    #\[cfg_attr\(flux, flux::ignore\)\]\n    fn '+name+r'\([^\n]+\n[^\n]+\n    }'
  m=re.search(pattern,mod);assert m,name;r['contract']='\n'.join(l[4:] for l in m[0].splitlines());r['spec_line']=mod[:m.start()].count('\n')+3
 if r['category']=='CFG':r['evidence']+=' Captured rustc arguments also contain -C overflow-checks=on; Flux manifest retains check-overflow = "lazy".'
(O/'trust-ledger.json').write_text(json.dumps(L,indent=2)+'\n')
(O/'logs/scheduler-exclusions.json').write_text(json.dumps([r for r in L if r.get('audit_status','').startswith('excluded')],indent=2)+'\n')
subprocess.run([sys.executable,str(O/'scripts/pass2_dependencies.py')],stdout=subprocess.DEVNULL,check=True)
D=json.loads((O/'ledger-scheduler.json').read_text())
account=json.loads((O/'logs/pass1/starting-diagnostic-accounting.json').read_text())
for r in account:
 if r['status']=='remaining_or_replaced':
  r['status']='no_final_diagnostic_under_project_assumptions'
  if r['start_id'] in ['S011','S147']:
   r['technique']='A3/P2 amortised-growth assumption';r['supporting_ledger_ids']=['alloc::collections::BinaryHeap<T, A>::push' if r['start_id']=='S011' else 'alloc::collections::VecDeque<T, A>::push_back']
  else:r['technique']='CFG/P1 release assertions';r['supporting_ledger_ids']=['configuration::release_debug_assertions_off']
(O/'logs/starting-diagnostic-accounting.json').write_text(json.dumps(account,indent=2)+'\n')
md=['# Starting diagnostic accounting','','Each row maps a starting diagnostic to its closure technique; this is not an independent contract ablation measurement.','','| ID | Source | Technique | Ledger support |','|---|---|---|---|']
for r in account:md.append(f"| {r['start_id']} | {r['file']}:{r['line']} | {r['technique']} | {'; '.join(r['supporting_ledger_ids'])} |")
(O/'logs/starting-diagnostic-accounting.md').write_text('\n'.join(md)+'\n')
runs=[]
for p in sorted((O/'logs').glob('*.log*')):
 if 'prior-' in p.name or '-raw.' in p.name:continue
 try:s=gzip.open(p,'rt').read() if p.suffix=='.gz' else p.read_text()
 except:continue
 if not s.startswith('MODE: '):continue
 e=re.search(r'EXIT: (\d+)',s);t=re.search(r'ELAPSED_SECONDS: ([\d.]+)',s)
 if e and t:runs.append(dict(log=p.name,mode=s.splitlines()[0][6:],command=next(l[9:] for l in s.splitlines() if l.startswith('COMMAND: ')),exit=int(e[1]),seconds=float(t[1])))
(O/'logs/runs.json').write_text(json.dumps(runs,indent=2)+'\n')
anns={}
for title,root in [('starting',B),('final',R)]:
 c=collections.Counter()
 for p in (root/'kernel/core/src/sched').rglob('*.rs'):
  for line in p.read_text().splitlines():
   for m in re.finditer(r'flux::(\w+)',line):c[m[1]]+=1
 anns[title]=dict(c)
(O/'logs/annotation-totals.json').write_text(json.dumps(anns,indent=2)+'\n')
timings=json.loads((O/'logs'/f'{label}-timings.json').read_text());checked=[f for f in timings['functions'] if f['def_path'].startswith(('sched::','<sched::'))]
(O/'logs/checked-sched-bodies.json').write_text(json.dumps(checked,indent=2)+'\n')
a7=json.loads((O/'supplemental/a7-results.json').read_text());assert len(a7)==15 and all(r['rejected'] for r in a7)
assert not diagnostics('p2-restored-clean')
subprocess.run([sys.executable,str(O/'scripts/export.py')],stdout=subprocess.DEVNULL,check=True)
cost=json.loads((O/'logs/change-cost.json').read_text())
paths=[R/f for f in cost['changed_clone_files']]+[p for p in (O/'specs').rglob('*') if p.is_file() and (p.suffix in ('.rs','.toml','.lock') or p.name=='Cargo.lock')]
hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
(O/'logs/final-source-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n');(O/'logs/final-source-sha256.txt').write_text(''.join(f'{h}  {p}\n' for p,h in hashes.items()))
frozen=json.loads((O/'logs/p2-final-full-source-sha256.json').read_text());assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in frozen.items())
patch_validation=[]
for name,cwd in [('kernel-and-wiring.patch',B),('specs.patch',Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-sched'))]:
 p=subprocess.run(['git','apply','--check',str(O/'patches'/name)],cwd=cwd,capture_output=True,text=True);patch_validation.append(dict(patch=name,exit=p.returncode,output=p.stdout+p.stderr));assert p.returncode==0,patch_validation
(O/'logs/patch-validation.json').write_text(json.dumps(patch_validation,indent=2)+'\n')
# Additional patch against the exact second-pass snapshot.
parts=[]
for old in (O/'supplemental/pass2-start').rglob('*'):
 if not old.is_file() or old.suffix not in ('.rs','.toml','.lock'):continue
 rel=old.relative_to(O/'supplemental/pass2-start');new=O/rel if rel.parts[0]=='specs' else R/rel
 if new.exists() and new.read_bytes()!=old.read_bytes():parts.append(''.join(difflib.unified_diff(old.read_text().splitlines(True),new.read_text().splitlines(True),fromfile='a/'+str(rel),tofile='b/'+str(rel))))
(O/'patches/pass2.patch').write_text(''.join(parts))
start=json.loads((O/'logs/start-source-sha256.json').read_text());assert all(hashlib.sha256((B/p).read_bytes()).hexdigest()==h for p,h in start.items())
(O/'logs/source-integrity.json').write_text(json.dumps(dict(final_hash_mismatches=[],final_source_hashes_verified=len(hashes),final_full_snapshot_unchanged=True,starting_clone_files_verified=len(start)),indent=2)+'\n')
def categories(items):
 c=collections.Counter()
 for r in items:c['exclusions' if r.get('audit_status','').startswith('excluded') else r['category']]+=1
 return dict(c)
summary=dict(primary_span_count=0,module_owner_count=0,compiler_reported_errors=int(re.findall(r'due to (\d+) previous errors',full)[-1]),full_exit=int(re.search(r'EXIT: (\d+)',full)[1]),full_seconds=float(re.search(r'ELAPSED_SECONDS: ([\d.]+)',full)[1]),module_timed_bodies=len(checked),ledger_records=len(L),ledger_by_category=categories(L),ledger_by_tier=dict(collections.Counter(r['tier'] for r in L)),scheduler_ledger_records=len(D),scheduler_ledger_by_category=categories(D),scheduler_ledger_by_tier=dict(collections.Counter(r['tier'] for r in D)),scheduler_ledger_by_dependency_kind=dict(collections.Counter(r['dependency_kind'] for r in D)),scheduler_unreviewed=sum(not r['source_reviewed'] for r in D),inventory_unreviewed=sum(not r['source_reviewed'] for r in L),newly_audited_inherited=sum(r.get('review_pass')==2 and not r.get('audit_status','').startswith('excluded') for r in L),techniques=dict(collections.Counter(r['technique'] for r in account)),flux_runs=sum(r['mode']!='normal' for r in runs),normal_runs=sum(r['mode']=='normal' for r in runs),flux_seconds=sum(r['seconds'] for r in runs if r['mode']!='normal'),normal_seconds=sum(r['seconds'] for r in runs if r['mode']=='normal'),full_runs=sum(r['mode']=='full' for r in runs),target_bytes=int(subprocess.check_output(['du','-sb','/root/no-panic-tools/target-flux7']).split()[0]),target_du=subprocess.check_output(['du','-sh','/root/no-panic-tools/target-flux7'],text=True).split()[0],pass2_elapsed_seconds=time.time()-json.loads((O/'logs/pass2-start.json').read_text())['epoch'])
(O/'logs/final-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
