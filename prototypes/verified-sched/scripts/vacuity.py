from pathlib import Path
import subprocess,json
OUT=Path(__file__).resolve().parent.parent
p=Path('/root/no-panic-tools/aster-exp5/kernel/core/src/sched/nice.rs')
original=p.read_text()
cases={
 'vacuity-positive': '''
#[cfg(flux)]
fn p9_vacuity_positive() -> (NiceValue, super::sched_class::RealTimePriority) {
    let n = NiceValue::new(0);
    let p = super::sched_class::RealTimePriority::new(1);
    assert!(n.get() == 0);
    assert!(p.get() == 1);
    (n, p)
}
''',
 'vacuity-negative': '''
#[cfg(flux)]
fn p9_vacuity_negative(n: NiceValue, p: super::sched_class::RealTimePriority, cpu: ostd::cpu::CpuId) {
    let _ = (n, p, cpu);
    assert!(false);
}
'''}
results=[]
for label,addition in cases.items():
 (OUT/'repros'/f'{label}.rs.txt').write_text(addition)
 try:
  p.write_text(original+addition)
  subprocess.run(['python3',str(OUT/'scripts/check.py'),label,'def:p9_vacuity_'],check=True)
 finally:p.write_text(original)
 text=(OUT/'logs'/f'{label}.log').read_text()
 errors=[l for l in text.splitlines() if 'kernel/core/src/sched/nice.rs:' in l and 'error' in l]
 results.append(dict(label=label,probe_errors=errors))
(OUT/'logs/vacuity-results.json').write_text(json.dumps(results,indent=2)+'\n')
