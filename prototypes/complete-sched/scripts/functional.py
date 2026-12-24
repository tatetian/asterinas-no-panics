from pathlib import Path
import subprocess,json,itertools
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');B=Path('/root/no-panic-tools/aster-exp5');D=O/'supplemental'
old=(B/'kernel/core/src/sched/sched_class/time.rs').read_text();a=old.index('        assert_ne!(freq, 0);');b=old.index('\n    })',a);oldfn='fn old_factors(freq: u64) -> (u64,u64) {\n'+old[a:b]+'\n}\n'
new=(R/'kernel/core/src/sched/sched_class/time.rs').read_text();a=new.index('fn compute_tsc_factors(');b=new.index('\n}\n',a)+3;newfn=new[a:b];state=new[new.index('struct GcdState {'):]
host='use std::mem;\n'+oldfn+newfn+state+'''
fn main() {
    for f in (1..10000).chain([1_000_000_001, 2_500_000_000, u64::MAX]) {
        let (a,b) = compute_tsc_factors(f);
        assert!(a > 0 && b > 0);
        assert_eq!(u128::from(a)*u128::from(f), u128::from(b)*1_000_000_000);
    }
    assert_eq!(old_factors(1_000_000_001), (1,1));
    assert_eq!(compute_tsc_factors(1_000_000_001), (1_000_000_000,1_000_000_001));
    assert_eq!(old_factors(1), (1,0));
    assert_eq!(compute_tsc_factors(1), (1_000_000_000,1));
    let total=u64::MAX; let current=1_u64; let period=750_000_u64;
    assert_eq!(total.wrapping_add(current),0);
    assert_eq!(u128::from(period)*u128::from(current)/(u128::from(total)+u128::from(current)),0);
    println!("10002 positive-frequency ratio checks passed; two old GCD counterexamples reproduced; widened divisor boundary checked");
}
'''
(D/'clock-host.rs').write_text(host)
cmd=['rustc','+nightly-2026-11-23','--edition=2024',str(D/'clock-host.rs'),'-o',str(D/'clock-host')]
a=subprocess.run(cmd,capture_output=True,text=True);b=subprocess.run([str(D/'clock-host')],capture_output=True,text=True) if a.returncode==0 else None
(D/'clock-host.log').write_text(repr(cmd)+'\n'+a.stdout+a.stderr+(b.stdout+b.stderr if b else ''))
assert a.returncode==0 and b.returncode==0
# Full nice-domain check against the previous formula.
s=(R/'kernel/core/src/sched/sched_class/fair.rs').read_text();a=s.index('let nice_to_weight:');a=s.index('= [',a)+3;b=s.index('];',a);import re
values=list(map(int,re.findall(r'\d+',s[a:b])))
expected=[1024*5**(-v)//4**(-v) if v<0 else 1024*4**v//5**v for v in range(-20,20)]
assert values==expected and len(values)==40
cases=0
for n in range(1,9):
 for mask in range(1<<n):
  affinity=[i for i in range(n) if mask>>i&1]
  for last in [None,*range(n)]:
   old_order=affinity if last is None else [i for i in affinity if i>last]+[i for i in affinity if i<=last]
   start=0 if last is None else last+1
   new_order=[i for i in itertools.chain(range(start,n),range(start)) if i in affinity]
   assert old_order==new_order;cases+=1
result=dict(clock_host_exit=b.returncode if hasattr(b,'returncode') else 0,clock_cases=10002,nice_cases=40,cpu_order_cases=cases,note='Clock harness uses extracted old and new function bodies; nice check reads the new literals. CPU traversal check is a finite mathematical model, not an OS execution test. No A7 claim.')
(O/'supplemental/functional-results.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
