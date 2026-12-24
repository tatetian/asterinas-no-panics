from pathlib import Path
import subprocess,json,hashlib,difflib,re
OUT=Path(__file__).resolve().parent.parent
SEED=Path('/root/no-panic-tools/aster-seed'); ROOT=Path('/root/no-panic-tools/aster-exp5')
rels=['kernel/core/src/'+str(p.relative_to(ROOT/'kernel/core/src')) for p in (ROOT/'kernel/core/src/sched').rglob('*.rs')]
wiring=['kernel/core/Cargo.toml','kernel/core/src/lib.rs','Cargo.lock']
manifest=(ROOT/'kernel/core/Cargo.toml').read_text(); assert '\ninclude =' not in manifest
assert 'p9_vacuity_' not in (ROOT/'kernel/core/src/sched/nice.rs').read_text()
metrics={'files':[], 'attributes':{},'runtime_added':0,'runtime_removed':0}
for name,paths in [('sched.patch',sorted(rels)),('wiring.patch',wiring)]:
 patches=[]
 for rel in paths:
  a=(SEED/rel).read_text();b=(ROOT/rel).read_text()
  if a==b:continue
  r=subprocess.run(['git','diff','--no-index','--',str(SEED/rel),str(ROOT/rel)],stdout=subprocess.PIPE,text=True)
  assert r.returncode==1
  patch=r.stdout.replace('a'+str(SEED)+'/', 'a/').replace('b'+str(ROOT)+'/', 'b/')
  patches.append(patch)
  if name=='sched.patch':
   added=[];removed=[]
   for tag,i,j,k,l in difflib.SequenceMatcher(None,a.splitlines(),b.splitlines()).get_opcodes():
    if tag!='equal':removed+=a.splitlines()[i:j];added+=b.splitlines()[k:l]
   # Physical nonblank runtime/code lines, excluding proof attributes, and comments.
   code=lambda line: line.strip() and not line.strip().startswith(('#[','//'))
   ra=sum(bool(code(l)) for l in added);rr=sum(bool(code(l)) for l in removed)
   metrics['runtime_added']+=ra;metrics['runtime_removed']+=rr
   metrics['files'].append(dict(file=rel,added=len(added),removed=len(removed),runtime_added=ra,runtime_removed=rr))
   for line in added:
    if 'cfg_attr(flux, flux::' in line:
     kind=line.split('flux::')[1].split('(')[0].split(')')[0]
     metrics['attributes'][kind]=metrics['attributes'].get(kind,0)+1
 (OUT/'patches'/name).write_text(''.join(patches))
(OUT/'logs/annotation-cost.json').write_text(json.dumps(metrics,indent=2)+'\n')
# Freeze the candidate hashes so mutations and probes can be excluded from final-run evidence.
checks={rel:hashlib.sha256((ROOT/rel).read_bytes()).hexdigest() for rel in rels+wiring}
(OUT/'logs/final-source-sha256.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(metrics,indent=2))
