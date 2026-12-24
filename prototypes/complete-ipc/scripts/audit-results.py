#!/usr/bin/env python3
import json,re,gzip,collections,difflib,hashlib,subprocess,os
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
START=Path('/root/no-panic-tools/aster-exp6')
OLD=OUT.with_name('verified-ipc')
def target(f):
 return '/ipc/' in f or bool(re.search(r'/syscall/sem(get|op|ctl)\.rs$',f))
def own(s):
 return s.startswith(('ipc::','<ipc::')) or any(s.startswith('syscall::'+n+'::') for n in ('semget','semop','semctl'))
def parse(label):
 primary=[];extra=[];caught=[];errors=0
 with gzip.open(OUT/'logs'/label/'driver-stderr.jsonl.gz','rt') as f:
  for line in f:
   if 'bug caught' in line:caught.append(line.rstrip())
   try:d=json.loads(line)
   except ValueError:continue
   if d.get('level')!='error':continue
   errors+=1
   sp=next((s for s in d.get('spans',[]) if s['is_primary']),None)
   if not sp:continue
   owner=''
   for c in d.get('children',[]):
    m=re.search(r"--only-check='def:(.*?)'",c['message'])
    if m:owner=m[1]
   e=dict(file=sp['file_name'],line=sp['line_start'],column=sp['column_start'],message=d['message'],owner=owner,notes=[c['message'] for c in d.get('children',[])])
   expanded=sp;e['expansion_target']=None
   while expanded.get('expansion'):
    expanded=expanded['expansion']['span']
    if target(expanded['file_name']):e['expansion_target']={'file':expanded['file_name'],'line':expanded['line_start']}
   if target(e['file']):primary.append(e)
   elif own(owner) or e['expansion_target']:extra.append(e)
 result=primary+extra
 (OUT/'logs'/f'{label}-primary.json').write_text(json.dumps(primary,indent=2)+'\n')
 (OUT/'logs'/f'{label}-owned.json').write_text(json.dumps(result,indent=2)+'\n')
 (OUT/'logs'/f'{label}-caught.txt').write_text('\n'.join(caught)+'\n')
 timings=json.loads((OUT/'logs'/label/'aster_core-timings.json').read_text())
 checked=[x for x in timings['functions'] if own(x['def_path'])]
 (OUT/'logs'/f'{label}-checked-bodies.json').write_text(json.dumps(checked,indent=2)+'\n')
 counts=dict(primary=len(primary),owned=len(result),extra=len(extra),compiler_error_records=errors,checked_target_bodies=len(checked),caught_failures=len(caught),caught_target_failures=[x for x in caught if 'ipc::' in x or 'syscall::sem' in x],by_primary_file=dict(collections.Counter(x['file'] for x in primary)),by_message=dict(collections.Counter(x['message'] for x in result)))
 (OUT/'logs'/f'{label}-counts.json').write_text(json.dumps(counts,indent=2)+'\n')
 (OUT/'logs'/f'{label}-residuals.md').write_text('# Module-owned residuals\n\n| Primary location | Owner or expansion | Diagnostic |\n|---|---|---|\n'+''.join(f"| `{x['file']}:{x['line']}` | `{x['owner'] or x['expansion_target']}` | {x['message'].replace('|','/')} |\n" for x in result))
 return counts,result

def patches():
 paths=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
 paths=[p for p in paths if p]+['kernel/.flux/config.toml']
 hashes=[];changed=[];diffs=[];ann=collections.Counter();runtime=collections.Counter()
 for rel in paths:
  a=START/rel;b=ROOT/rel
  if not b.is_file():continue
  old=a.read_bytes() if a.exists() else b'';new=b.read_bytes()
  if old==new:continue
  changed.append(rel);hashes.append(f'{hashlib.sha256(new).hexdigest()}  {b}')
  try:lines=list(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='a/'+rel,tofile='b/'+rel))
  except UnicodeDecodeError:continue
  diffs.append('diff --git a/'+rel+' b/'+rel+'\n'+''.join(lines))
  if not rel.endswith('.rs'):continue
  for line in lines:
   if line.startswith(('---','+++')) or line[:1] not in '+-':continue
   s=line[1:].strip()
   if not s or s.startswith('//'):continue
   if 'cfg_attr(flux, flux::' in s:
    if line[0]=='+':ann[re.search(r'flux::(\w+)',s)[1]]+=1
   else:
    group='fix_proposal' if rel.endswith('ipc_ids.rs') else 'behavior_preserving'
    runtime[group+('_added' if line[0]=='+' else '_removed')]+=1
 (OUT/'patches/round3.patch').write_text(''.join(diffs))
 (OUT/'patches/starting-state-vs-head.patch').write_bytes(subprocess.check_output(['git','diff','--binary','HEAD'],cwd=START))
 (OUT/'patches/final-state-vs-head.patch').write_bytes(subprocess.check_output(['git','diff','--binary','HEAD'],cwd=ROOT))
 specdiff=[]
 for b in sorted((OUT/'specs').rglob('*')):
  if not b.is_file():continue
  rel=b.relative_to(OUT/'specs');a=OLD/'specs'/rel
  new=b.read_bytes();old=a.read_bytes() if a.exists() else b''
  if old!=new:
   hashes.append(f'{hashlib.sha256(new).hexdigest()}  {b}')
   specdiff.append(''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),fromfile='a/specs/'+str(rel),tofile='b/specs/'+str(rel))))
 (OUT/'patches/specs.patch').write_text(''.join(specdiff))
 (OUT/'changed-source.sha256').write_text('\n'.join(hashes)+'\n')
 metrics=[json.loads(p.read_text()) for p in (OUT/'logs').glob('*-metrics.json')]
 costs=dict(annotation_lines_by_kind=dict(ann),nonblank_executable_diff_lines=dict(runtime),changed_tree_files=changed,flux_runs=sum(m['mode']!='normal' for m in metrics),flux_wall_seconds=sum(m['wall_seconds'] for m in metrics if m['mode']!='normal'),normal_runs=sum(m['mode']=='normal' for m in metrics),target_bytes=int(subprocess.check_output(['du','-sb','/root/no-panic-tools/target-flux8']).split()[0]))
 (OUT/'logs/cost.json').write_text(json.dumps(costs,indent=2)+'\n')
 return costs
if __name__=='__main__':
 import sys
 label=sys.argv[1] if len(sys.argv)>1 else 'FINAL'
 counts,_=parse(label);print(json.dumps(counts,indent=2));print(json.dumps(patches(),indent=2))
