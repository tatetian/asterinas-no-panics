#!/usr/bin/env python3
"""Cross-check scope, ledgers, snapshot provenance, wiring and resource limits."""
import filecmp,gzip,hashlib,json,pathlib,shutil,subprocess,sys,tarfile
O=pathlib.Path(__file__).resolve().parents[1];R=O/'results';sys.path.insert(0,str(O));import trust_ledger
seed=pathlib.Path('/root/no-panic-tools/aster-seed');clone=pathlib.Path('/root/no-panic-tools/aster-exp4')
def load(p):
 return json.load(gzip.open(p,'rt')) if p.suffix=='.gz' else json.loads(p.read_text())
stages=[]
for st in ['S1','S2','S3','S4','S5']:
 d=load(R/(st+'.json.gz'));assert d['completed'] and d['full'];assert d['counts']['bodies_processed']==21231;assert sum(d['histogram'].values())==d['error_count'];assert sum(b['errors'] for b in d['bodies'])==d['error_count'];stages.append(dict(stage=st,covered=len(d['bodies']),body_checks=d['counts']['bodies_checked']))
final=d;rows=[json.loads(l) for l in gzip.open(R/'ledger.jsonl.gz','rt')];assert len({r['id'] for r in rows})==len(rows)
body=[r for r in rows if r['record']=='body'];opened=[r for r in rows if r['record']!='body'];assert len(body)==21231;assert sum(r['status']=='clean' for r in body)==d['counts']['zero_error_bodies'];assert sum(r['diagnostic_count'] for r in opened)==d['error_count'];assert set((R/'baseline.txt').read_text().splitlines())=={r['id'] for r in opened}
with tarfile.open(R/'S5/specs.tar.gz') as t:
 code=[m for m in t.getmembers() if m.isfile() and (m.name.endswith('.rs') or m.name.endswith('/Cargo.toml'))]
 for m in code:assert t.extractfile(m).read()==(O/m.name).read_bytes(),m.name
exclude={'.git','target'}
def files(root):return {p.relative_to(root) for p in root.rglob('*') if p.is_file() and not any(x in exclude for x in p.relative_to(root).parts)}
a,b=files(seed),files(clone);extra=sorted(str(p) for p in b-a);missing=sorted(str(p) for p in a-b);changed=sorted(str(p) for p in a&b if not filecmp.cmp(seed/p,clone/p,shallow=False));assert not extra and not missing,(extra,missing);assert changed==['Cargo.lock','kernel/core/Cargo.toml','kernel/core/src/lib.rs'],changed
ex=load(R/'inputs/exclusions.json');assert trust_ledger.kernel(seed,ex)==trust_ledger.kernel(clone,ex)
patch=subprocess.run(['git','apply','--check',str(O/'patches/aster-core-wiring.patch')],cwd=seed,capture_output=True,text=True);assert patch.returncode==0,patch.stderr
assert load(R/'normal/time.json')['exit_code']==0
assert load(R/'trust-stats.json')['missing_citations']==0
result_bytes=sum(p.stat().st_size for p in R.rglob('*') if p.is_file());target_bytes=int(subprocess.check_output(['du','-sb','/root/no-panic-tools/target-flux4']).split()[0]);free=shutil.disk_usage('/').free;assert result_bytes<30_000_000;assert target_bytes<4_000_000_000;assert free>=8*1024**3
out=dict(stages=stages,unique_ledger_records=len(rows),open_records=len(opened),body_records=len(body),snapshot_code_files_verified=len(code),changed_clone_files=changed,new_trust_attributes=0,kernel_runtime_refactored_lines=0,patch_applies_to_seed=True,ordinary_build_exit=0,results_bytes=result_bytes,target_bytes=target_bytes,free_disk_bytes=free,ledger_sha256=hashlib.sha256((R/'ledger.jsonl.gz').read_bytes()).hexdigest())
(R/'validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
