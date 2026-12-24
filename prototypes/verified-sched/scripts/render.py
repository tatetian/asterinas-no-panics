#!/usr/bin/env python3
"""Render the final report from completed run logs; refuses incomplete evidence."""
from pathlib import Path
from collections import Counter
import gzip,hashlib,json,re,shutil,subprocess
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp5')
read=lambda p: gzip.open(p,'rt').read() if p.suffix=='.gz' else p.read_text()
summary=json.loads((OUT/'logs/final-summary.json').read_text())
hashes=json.loads((OUT/'logs/final-source-sha256.json').read_text())
assert all(hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==h for f,h in hashes.items())
spec_hashes=json.loads((OUT/'logs/final-spec-sha256.json').read_text())
assert all(hashlib.sha256((OUT/f).read_bytes()).hexdigest()==h for f,h in spec_hashes.items())
normal=read(OUT/'logs/ordinary2.log');normal_exit=int(re.search(r'EXIT: (\d+)',normal)[1]);assert normal_exit==0
filtered_path=OUT/'logs/21-helper.log'
if not filtered_path.exists(): filtered_path=filtered_path.with_suffix('.log.gz')
filtered=read(filtered_path)
filtered_count=len(re.findall(r'^kernel/core/src/sched/.*?: error',filtered,re.M))
assert filtered_count==summary['scheduler_diagnostics']
invocations=[]
for folder in ('logs','seeded-bugs'):
 for p in sorted((OUT/folder).iterdir()):
  if not p.name.endswith(('.log','.log.gz')):continue
  s=read(p);m=re.search(r'ELAPSED_SECONDS: ([\d.]+)',s)
  if m: invocations.append(dict(label=str(p.relative_to(OUT)),seconds=float(m[1]),exit=int(re.search(r'EXIT: (\d+)',s)[1])))
(OUT/'logs/invocations.json').write_text(json.dumps(invocations,indent=2)+'\n')
for folder in ('logs','seeded-bugs'):
 for p in (OUT/folder).glob('*.log'):
  if p.stat().st_size>50_000:
   with gzip.open(str(p)+'.gz','wb') as f:f.write(p.read_bytes())
   p.unlink()
# Preserve readable catalogue entries for the four free functions.
p=OUT/'logs/extern-contracts.json';contracts=json.loads(p.read_text())
for c in contracts:
 if c['method'] in ('read_tsc','tsc_freq','num_cpus','swap'):c['impl']='free function'
p.write_text(json.dumps(contracts,indent=2)+'\n')
lines=['# New active extern function contracts','','All are trusted source-audited assumptions. Macro expansions are counted separately. Upstream imported specifications are additional assumptions.','','| Crate | Implementation / function | Spec location | Source citation |','|---|---|---|---|']
for c in contracts:lines.append(f"| {c['crate']} | `{c['impl']} {c['method']}` | {c['file']}:{c['line']} | {c['citation']} |")
(OUT/'specs/CONTRACTS.md').write_text('\n'.join(lines)+'\n')
base=json.loads((OUT.parent/'flux-census/results/census.json').read_text())['runs'][0]['errors']
counts=Counter(e['file'] for e in base if '/sched/' in e.get('file',''))
table=['| File | Baseline file-location diagnostics | Final |','|---|---:|---:|']
for p in sorted((ROOT/'kernel/core/src/sched').rglob('*.rs')):
 f=str(p.relative_to(ROOT));table.append(f"| {f.split('/sched/')[1]} | {counts[f]} | {summary['by_file'].get(f,0)} |")
cost=json.loads((OUT/'logs/annotation-cost.json').read_text());runs=json.loads((OUT/'logs/full-runs.json').read_text())
size=lambda p: subprocess.check_output(['du','-sh',str(p)],text=True).split()[0]
target_size=size('/root/no-panic-tools/target-flux5');out_size=size(OUT);free=f'{shutil.disk_usage("/").free/1024**3:.2f} GiB'
l=summary['ledger_status'];classes=summary['mapped_absence_classes']
ledger=(f"The mapping yields {l.get('no_final_diagnostic_at_mapped_site',0)} instances with no final diagnostic at the mapped site "
        f"(proposed classes: {classes}), {l.get('remaining_or_replaced',0)} remaining/replaced instances, and "
        f"{l.get('relocated_precondition',0)} relocated precondition instances. The moved CPU-candidate obligations are explicitly mapped to the new helper and retained as unresolved.")
values=dict(RESIDUAL=summary['scheduler_diagnostics'],CHECKED=summary['timed_scheduler_bodies'],NORMAL='passed',CRATE_ERRORS=summary['compiler_errors'][-1],FULL_EXIT=summary['exit'],FULL_TIME=f"{summary['elapsed_seconds']:.3f}",FILTERED_ERRORS=filtered_count,FILTERED_TIME=re.search(r'ELAPSED_SECONDS: ([\d.]+)',filtered)[1],NORMAL_TIME=re.search(r'ELAPSED_SECONDS: ([\d.]+)',normal)[1],FULL_RUNS=len(runs),FINAL_RAM=runs[-1]['available_bytes'],TARGET_SIZE=target_size,OUTPUT_SIZE=out_size,DISK_FREE=free,INVOCATIONS=len(invocations),TOTAL_TIME=f"{sum(i['seconds'] for i in invocations):.3f}",FILE_TABLE='\n'.join(table),LEDGER_SUMMARY=ledger,RUNTIME_LINES=f"+{cost['runtime_added']} / -{cost['runtime_removed']}",PHYSICAL_LINES=f"+{sum(f['added'] for f in cost['files'])} / -{sum(f['removed'] for f in cost['files'])}")
s=(OUT/'REPORT.template.md').read_text()
for k,v in values.items():s=s.replace('@'+k+'@',str(v))
assert not re.search(r'@[A-Z_]+@',s)
for p in (OUT/'logs').glob('*.log.gz'):
 s=s.replace('`logs/'+p.name[:-3]+'`','`logs/'+p.name+'`')
(OUT/'REPORT.md').write_text(s)
p=OUT/'repros/README.md';s=p.read_text()
for f in (OUT/'logs').glob('*.log.gz'):s=s.replace('`logs/'+f.name[:-3]+'`','`logs/'+f.name+'`')
p.write_text(s)
seeds=json.loads((OUT/'seeded-bugs/results.json').read_text());assert len(seeds)==7 and all(e['detected'] for e in seeds)
validation=dict(source_hashes_match=True,ordinary_exit=normal_exit,seeded_detected=len(seeds),scheduler_diagnostics=summary['scheduler_diagnostics'],target_size=target_size,artifact_size=size(OUT),disk_free=free)
(OUT/'logs/final-validation.json').write_text(json.dumps(validation,indent=2)+'\n')
print(json.dumps(validation,indent=2))
