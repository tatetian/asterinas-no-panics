#!/usr/bin/env python3
"""Run only after all negative controls have restored the clean tree."""
import json,re,hashlib,subprocess,difflib,collections,tarfile,datetime,importlib.util
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent;ROOT=Path('/root/no-panic-tools/aster-exp8');OLD=Path('/root/no-panic-tools/aster-exp6')
spec=importlib.util.spec_from_file_location('audit',OUT/'scripts/audit-results.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
controls=json.loads((OUT/'negative-pass2/results.json').read_text());assert len(controls)==14 and all(r['detected'] and r['source_before']==r['source_restored'] for r in controls)
for r in controls:assert hashlib.sha256((ROOT/r['file']).read_bytes()).hexdigest()==r['source_before'],r['file']
assert audit.parse('P2-FULL2')[0]['owned']==0
assert audit.parse('P2-RESTORED')[0]['owned']==0
assert json.loads((OUT/'logs/P2-NORMAL-metrics.json').read_text())['exit_code']==0
basecost=audit.patches()
tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().strip('\0').split('\0')
paths=sorted(set(tracked+[str(p.relative_to(ROOT)) for p in (ROOT/'flux-vendor').rglob('*') if p.is_file()]+['kernel/.flux/config.toml']))
def diff(a,b,rel):
 lines=list(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),fromfile='a/'+rel if a else '/dev/null',tofile='b/'+rel if b else '/dev/null'))
 body=''.join(l if l.endswith('\n') else l+'\n\\ No newline at end of file\n' for l in lines)
 return 'diff --git a/'+rel+' b/'+rel+'\n'+('new file mode 100644\n' if not a and b else '')+body
rounddiff=[];changed=[];hashes=[]
for rel in paths:
 a=OLD/rel;b=ROOT/rel
 if not b.is_file():continue
 new=b.read_bytes();old=a.read_bytes() if a.is_file() else b''
 if old!=new:
  changed.append(rel);hashes.append(f'{hashlib.sha256(new).hexdigest()}  {b}')
  try:rounddiff.append(diff(old,new,rel))
  except UnicodeDecodeError:pass
(OUT/'patches/round3.patch').write_text(''.join(rounddiff))
# Recover the second-pass tracked baseline exactly from its recorded HEAD diff.
text=(OUT/'baseline-pass2/git.diff').read_text();parts=re.split(r'^diff --git a/(.*?) b/.*?\n',text,flags=re.M);baselines={}
for i in range(1,len(parts),2):
 rel=parts[i];body=parts[i+1]
 original=subprocess.check_output(['git','show','HEAD:'+rel],cwd=ROOT).decode().splitlines(True)
 lines=body.splitlines(True);result=[];cursor=0;j=0
 while j<len(lines):
  h=re.match(r'@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@',lines[j])
  if not h:j+=1;continue
  start=int(h[1])-1;result+=original[cursor:start];cursor=start;j+=1
  while j<len(lines) and not lines[j].startswith('@@'):
   l=lines[j]
   if l.startswith(' '):result.append(original[cursor]);cursor+=1
   elif l.startswith('-'):cursor+=1
   elif l.startswith('+'):result.append(l[1:])
   j+=1
 result+=original[cursor:];baselines[rel]=''.join(result).encode()
p2diff=[]
for rel in paths:
 b=ROOT/rel
 if not b.is_file():continue
 snap=OUT/'baseline-pass2'/rel
 if snap.is_file():old=snap.read_bytes()
 elif rel in baselines:old=baselines[rel]
 elif rel in tracked:old=subprocess.check_output(['git','show','HEAD:'+rel],cwd=ROOT)
 else:old=b''
 new=b.read_bytes()
 if old!=new:
  try:p2diff.append(diff(old,new,rel))
  except UnicodeDecodeError:pass
(OUT/'patches/pass2.patch').write_text(''.join(p2diff))
# Separate the vendor import from actual modifications to the cached upstream crate.
vendor=[]
cache=Path('/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/zerocopy-derive-0.8.54')
for b in (ROOT/'flux-vendor/zerocopy-derive').rglob('*'):
 if b.is_file():
  a=cache/b.relative_to(ROOT/'flux-vendor/zerocopy-derive');old=a.read_bytes() if a.is_file() else b'';new=b.read_bytes()
  if old!=new:vendor.append(diff(old,new,str(b.relative_to(ROOT))))
(OUT/'patches/zerocopy-provider.patch').write_text(''.join(vendor))
specdiff=[];specfull=[]
for b in sorted((OUT/'specs').rglob('*')):
 if b.is_file():
  rel=b.relative_to(OUT);a=OUT/'baseline-pass2'/rel;old=a.read_bytes() if a.exists() else b'';new=b.read_bytes()
  if old!=new:specdiff.append(diff(old,new,str(rel)))
  original=OUT.with_name('verified-ipc')/rel
  original_data=original.read_bytes() if original.exists() else b''
  if original_data!=new:specfull.append(diff(original_data,new,str(rel)))
  hashes.append(f'{hashlib.sha256(new).hexdigest()}  {b}')
(OUT/'patches/specs-pass2.patch').write_text(''.join(specdiff))
(OUT/'patches/specs.patch').write_text(''.join(specfull))
(OUT/'changed-source.sha256').write_text('\n'.join(sorted(hashes))+'\n')
allinputs=[ROOT/r for r in paths if (ROOT/r).is_file()]+[p for p in (OUT/'specs').rglob('*') if p.is_file()]
(OUT/'final-inputs.sha256').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}\n' for p in sorted(allinputs)))
# Count source annotations as physical lines, including multiline qualifiers.
def split_annotations(s):
 ranges=[];kinds=collections.Counter();code=s
 for m in re.finditer(r'#!?\[cfg_attr\(flux,\s*flux::(\w+)',s):
  st=m.start();n=0;end=None
  for j in range(s.index('[',st),len(s)):
   if s[j]=='[':n+=1
   elif s[j]==']':
    n-=1
    if n==0:end=j+1;break
  assert end
  kinds[m[1]]+=s[st:end].count('\n')+1;ranges.append((st,end))
 for st,end in reversed(ranges):code=code[:st]+''.join('\n' if c=='\n' else ' ' for c in code[st:end])+code[end:]
 return kinds,[(line.strip(),i+1) for i,line in enumerate(code.splitlines()) if line.strip() and not line.strip().startswith('//')]
scoped=[r for r in tracked if '/src/ipc/' in r or re.search(r'/src/syscall/sem(get|op|ctl)\.rs$',r)]
ann=collections.Counter();oldann=collections.Counter();p2ann=collections.Counter();runtime=collections.Counter();line_manifest=[]
for rel in scoped:
 s=(ROOT/rel).read_text();old=(OLD/rel).read_text();p2=(OUT/'baseline-pass2'/rel).read_text()
 a,newlines=split_annotations(s);ann+=a;oa,oldlines=split_annotations(old);oldann+=oa;pa,_=split_annotations(p2);p2ann+=pa
 seq=difflib.SequenceMatcher(a=[x[0] for x in oldlines],b=[x[0] for x in newlines],autojunk=False)
 insert_line=s[:s.index('pub(super) fn insert_at')].count('\n')+1 if rel.endswith('ipc_ids.rs') else 10**9
 for op,a0,a1,b0,b1 in seq.get_opcodes():
  if op=='equal':continue
  for side,ls in [('removed',oldlines[a0:a1]),('added',newlines[b0:b1])]:
   for line,ln in ls:
    fix=rel.endswith('ipc_ids.rs') and side=='added' and (line in ['max_id: IpcId,','max_id,'] or insert_line<=ln<=insert_line+10 and (line.startswith('if id.get()') or 'capacity' in line or line=='}'))
    kind='fix_proposal' if fix else 'behavior_preserving';runtime[kind+'_'+side]+=1;line_manifest.append(dict(file=rel,line=ln,side=side,category=kind,text=line))
(OUT/'logs/executable-line-manifest.json').write_text(json.dumps(line_manifest,indent=2)+'\n')
metrics=[json.loads(p.read_text()) for p in (OUT/'logs').glob('*-metrics.json')]
start=datetime.datetime.fromisoformat(json.loads((OUT/'baseline-pass2/start.json').read_text())['utc']);end=datetime.datetime.now(datetime.timezone.utc)
cost=dict(scoped_annotation_lines_final=dict(ann),scoped_annotation_lines_round3_added={k:ann[k]-oldann[k] for k in ann},scoped_annotation_lines_pass2_added={k:ann[k]-p2ann[k] for k in ann},scoped_executable_diff_lines=dict(runtime),changed_clone_files=changed,flux_runs=sum(m['mode']!='normal' for m in metrics),flux_wall_seconds=sum(m['wall_seconds'] for m in metrics if m['mode']!='normal'),full_runs=sum(m['mode']=='full' for m in metrics),normal_runs=sum(m['mode']=='normal' for m in metrics),normal_wall_seconds=sum(m['wall_seconds'] for m in metrics if m['mode']=='normal'),pass2_elapsed_seconds=(end-start).total_seconds(),pass2_start=start.isoformat(),completed_utc=end.isoformat(),target_bytes=int(subprocess.check_output(['du','-sb','/root/no-panic-tools/target-flux8']).split()[0]))
# Count actual Rust source changes to macro providers separately from copied vendor lines.
providers=['kernel/libs/atomic-integer-wrapper/src/lib.rs','flux-vendor/bitflags/src/public.rs','flux-vendor/bitflags/src/internal.rs','flux-vendor/bitflags/src/lib.rs','flux-vendor/bitflags/src/parser.rs','flux-vendor/zerocopy-derive/src/lib.rs']
provider_cost={}
for rel in providers:
 b=ROOT/rel;a=cache/'src/lib.rs' if 'zerocopy-derive' in rel else OLD/rel
 old=a.read_text() if a.is_file() else '';new=b.read_text();oa,ol=split_annotations(old);na,nl=split_annotations(new)
 c=collections.Counter()
 for op,i,j,k,l in difflib.SequenceMatcher(a=[x[0] for x in ol],b=[x[0] for x in nl],autojunk=False).get_opcodes():
  if op!='equal':c['removed']+=j-i;c['added']+=l-k
 provider_cost[rel]=dict(c)
cost['macro_provider_nonblank_code_diff_lines']=provider_cost
(OUT/'logs/cost-final.json').write_text(json.dumps(cost,indent=2)+'\n')
with tarfile.open(OUT/'patches/vendor-final.tar.gz','w:gz') as t:t.add(ROOT/'flux-vendor',arcname='flux-vendor')
print(json.dumps(cost,indent=2))
