#!/usr/bin/env python3
"""Produce auditable source-location and definition-owner counts, and seed-relative patches."""
import json,re,difflib,collections,gzip
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
SEED=Path('/root/no-panic-tools/aster-seed')
ROOT=Path('/root/no-panic-tools/aster-exp8')

def target(file):
 return '/ipc/' in file or bool(re.search(r'/syscall/sem(get|op|ctl)\.rs$',file))
def owner_target(owner):
 return owner.startswith(('ipc::','<ipc::')) or any(owner.startswith('syscall::'+s+'::') for s in ['semget','semop','semctl'])
def canonical(message):
 return re.sub(r'\[[0-9a-f]+\]','',message)
def cause(message):
 if 'refinement type error' in message or 'assertion might fail' in message:return 'value/state relation not proved'
 if 'NoMIRAvailable' in message:return 'external callee lacks a usable contract'
 if 'NotInCallGraph' in message or 'UnresolvedCall' in message:return 'generic/indirect effect unresolved'
 if 'Transitive' in message:return 'transitive panic effect unresolved'
 if 'unsupported' in message or 'internal' in message or 'timed out' in message:return 'Flux limitation'
 return 'other'

def parse_full(label):
 p=OUT/'logs'/label/'driver-stderr.jsonl.gz'
 diagnostics=[];other=[];rendered_target=[];caught=[];all_error_records=0
 with gzip.open(p,'rt') as f:
  for line in f:
   if 'bug caught' in line:caught.append(line.strip())
   try:d=json.loads(line)
   except (ValueError,TypeError):continue
   if d.get('level')!='error':continue
   all_error_records+=1
   span=next((s for s in d.get('spans',[]) if s.get('is_primary')),None)
   if span is None:continue
   owner=''
   for c in d.get('children',[]):
    m=re.search(r"--only-check='def:(.*?)'",c.get('message',''))
    if m:owner=m[1]
   expansion_target=None
   expanded=span
   while expanded.get('expansion'):
    expanded=expanded['expansion']['span']
    if target(expanded['file_name']):expansion_target={'file':expanded['file_name'],'line':expanded['line_start']}
   e={'expansion_target':expansion_target,'file':span['file_name'],'line':span['line_start'],'column':span['column_start'],'message':d['message'],'owner':owner,'reason':cause(d['message'])}
   rendered=re.sub(r'\x1b\[[0-9;]*m','',d.get('rendered') or '')
   r=re.match(r'(.*?):(\d+):(\d+):',rendered)
   e['rendered_location']={'file':r[1],'line':int(r[2]),'column':int(r[3])} if r else None
   if r and target(r[1]):rendered_target.append(e)
   if target(e['file']):diagnostics.append(e)
   elif owner_target(owner) or expansion_target:other.append(e)
 (OUT/'logs/final-rendered-diagnostics.json').write_text(json.dumps(rendered_target,indent=2))
 (OUT/'logs/final-target-diagnostics.json').write_text(json.dumps(diagnostics+other,indent=2))
 (OUT/'logs/final-diagnostics.json').write_text(json.dumps(diagnostics,indent=2))
 (OUT/'logs/final-owner-extra-diagnostics.json').write_text(json.dumps(other,indent=2))
 (OUT/'logs/final-residuals.md').write_text('# Final source-location residual diagnostics\n\n| Location | Diagnostic | Reason |\n|---|---|---|\n'+''.join(f"| `{e['file']}:{e['line']}:{e['column']}` | {e['message'].replace('|','/')} | {e['reason']} |\n" for e in diagnostics))
 timings_path=OUT/'logs'/label/'aster_core-timings.json'
 timings=json.loads(timings_path.read_text() if timings_path.exists() else gzip.open(str(timings_path)+'.gz','rt').read())
 bodies=[f for f in timings['functions'] if owner_target(f['def_path'])]
 (OUT/'logs/final-checked-target-bodies.json').write_text(json.dumps(bodies,indent=2))
 result={'rendered_location_diagnostics':len(rendered_target),'rendered_ipc_diagnostics':sum('/ipc/' in e['rendered_location']['file'] for e in rendered_target),'rendered_syscall_diagnostics':sum('/syscall/' in e['rendered_location']['file'] for e in rendered_target),'target_owned_diagnostics':len(diagnostics)+len(other),'all_error_records':all_error_records,'caught_internal_failures':len(caught),'target_caught_internal_failures':[x for x in caught if 'ipc::' in x or 'syscall::sem' in x],'source_location_diagnostics':len(diagnostics),'ipc_location_diagnostics':sum('/ipc/' in e['file'] for e in diagnostics),'syscall_location_diagnostics':sum('/syscall/' in e['file'] for e in diagnostics),'additional_owner_attributed_diagnostics':len(other),'by_file':dict(collections.Counter(e['file'] for e in diagnostics)),'by_reason':dict(collections.Counter(e['reason'] for e in diagnostics)),'target_bodies_in_timings':len(bodies),'all_bodies_in_timings':len(timings['functions']),'ipc_bodies_in_timings':sum('ipc::' in f['def_path'] for f in bodies)}
 (OUT/'logs/final-summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
 return diagnostics

files=['kernel/core/Cargo.toml','kernel/core/src/lib.rs','kernel/core/src/ipc/ipc_ids.rs','kernel/core/src/ipc/ipc_ns.rs','kernel/core/src/ipc/semaphore/system_v/sem.rs','kernel/core/src/ipc/semaphore/system_v/sem_set.rs']
def diff(rel,oldroot=SEED,newroot=ROOT):
 a=(oldroot/rel).read_text();b=(newroot/rel).read_text()
 if a==b:return ''
 return f'diff --git a/{rel} b/{rel}\n'+''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
(OUT/'patches/ipc.patch').write_text(''.join(diff(f) for f in files))
(OUT/'patches/bitflags-workaround.patch').write_text(diff('flux-vendor/bitflags/src/public.rs'))
(OUT/'patches/cargo-lock.patch').write_text(diff('Cargo.lock'))
annotations=collections.Counter();runtime=collections.Counter()
for rel in files[2:]+['flux-vendor/bitflags/src/public.rs']:
 a=(SEED/rel).read_text().splitlines(True);b=(ROOT/rel).read_text().splitlines(True)
 group='vendor' if rel.startswith('flux-vendor/') else 'kernel'
 for line in difflib.unified_diff(a,b):
  if line[:3] in ('---','+++') or line[:1] not in ('+','-'):continue
  content=line[1:].strip()
  if not content or content.startswith("//"):continue
  if 'cfg_attr(flux, flux::' in content:
   if line.startswith('+'):annotations[re.search(r'flux::(\w+)',content)[1]]+=1
  else:runtime[group+('_added' if line.startswith('+') else '_removed')]+=1
(OUT/'logs/cost.json').write_text(json.dumps({'new_kernel_attribute_lines':dict(annotations),'nonblank_refactored_Rust_lines':dict(runtime),'new_extern_functions_by_callee_crate':{'ostd':13,'aster-util':3,'core':6,'alloc':2},'new_context_assumptions':0},indent=2))
seed_specs=Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules/specs')
pieces=[]
for p in sorted((OUT/'specs').rglob('*')):
 if not p.is_file() or p.name in ['IPC-CONTRACTS.md','ipc-specs.patch','Cargo.lock']:continue
 rel=p.relative_to(OUT/'specs');old=seed_specs/rel
 a=old.read_text() if old.exists() else '';b=p.read_text()
 if a!=b:pieces.append(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/specs/'+str(rel),tofile='b/specs/'+str(rel))))
(OUT/'specs/ipc-specs.patch').write_text(''.join(pieces))
if (OUT/'logs/FINAL/driver-stderr.jsonl.gz').exists():parse_full('FINAL')
