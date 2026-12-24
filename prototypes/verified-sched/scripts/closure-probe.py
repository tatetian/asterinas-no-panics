from pathlib import Path
import subprocess,json,difflib,gzip
OUT=Path(__file__).resolve().parent.parent
p=Path('/root/no-panic-tools/aster-exp5/kernel/core/src/sched/sched_class/mod.rs')
old=p.read_text();new=old.replace('let mut test_candidate = |candidate: CpuId| {','let mut test_candidate = |candidate: CpuId| {\n            assert!(false, "P9 closure coverage probe");')
assert new!=old
(OUT/'repros/closure-coverage.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/kernel/core/src/sched/sched_class/mod.rs',tofile='b/kernel/core/src/sched/sched_class/mod.rs')))
try:
 p.write_text(new)
 subprocess.run(['python3',str(OUT/'scripts/check.py'),'closure-coverage','sched'],check=True)
finally:p.write_text(old)
lines=(OUT/'logs/closure-coverage.log').read_text().splitlines()
print('\n'.join(l for l in lines if 'sched_class/mod.rs:' in l and 'error' in l))
