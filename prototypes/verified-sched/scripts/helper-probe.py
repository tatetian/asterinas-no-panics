from pathlib import Path
import subprocess,difflib,json
OUT=Path(__file__).resolve().parent.parent
p=Path('/root/no-panic-tools/aster-exp5/kernel/core/src/sched/sched_class/mod.rs')
old=p.read_text();needle='fn consider_cpu(&self, candidate: CpuId, minimum_load: &mut u32, selected: &mut CpuId) {'
new=old.replace(needle,needle+'\n        assert!(false, "P9 helper coverage probe");');assert new!=old
(OUT/'repros/helper-coverage.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/kernel/core/src/sched/sched_class/mod.rs',tofile='b/kernel/core/src/sched/sched_class/mod.rs')))
try:
 p.write_text(new)
 subprocess.run(['python3',str(OUT/'scripts/check.py'),'helper-coverage','sched'],check=True)
finally:p.write_text(old)
line=new[:new.index('assert!(false, "P9 helper')].count('\n')+1
text=(OUT/'logs/helper-coverage.log').read_text();found=[l for l in text.splitlines() if f'sched_class/mod.rs:{line}:' in l and 'error' in l]
(OUT/'logs/coverage-probes.json').write_text(json.dumps(dict(closure_probe_detected_at_site=False,closure_probe_scope='already-failing filtered owner; not an accepted-program soundness claim',helper_probe_line=line,helper_probe_diagnostics=found),indent=2)+'\n')
print(found)
