from pathlib import Path
import subprocess,json,difflib,re
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched/sched_class');D=O/'supplemental'
# Make amortized growth bounds conservative enough for allocation doubling.
for p in [O/'specs/flux-alloc/src/vec/mod.rs', O/'specs/stoic-sched-specs/src/collections.rs',O/'specs/stoic-sched-specs/src/deque.rs']:
 s=p.read_text().replace('(n + 1) * T::size_of() <= 9223372036854775807','(n + 1) * T::size_of() <= 4611686018427387903');p.write_text(s)
p=R/'idle.rs';old=p.read_text();new=old.replace('pub(super) struct IdleClassRq {','#[cfg_attr(flux, flux::refined_by(occupied: bool))]\npub(super) struct IdleClassRq {').replace('    entity: Option<super::SchedEntity>,','    #[cfg_attr(flux, flux::field(Option<super::SchedEntity>[occupied]))]\n    entity: Option<super::SchedEntity>,').replace('    fn enqueue(&mut self,', '    #[cfg_attr(flux, flux::sig(fn(this: &mut IdleClassRq[false], super::SchedEntity, Option<EnqueueFlags>) ensures this: IdleClassRq[true]))]\n    fn enqueue(&mut self,')
(D/'singleton-precondition.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/idle.rs',tofile='b/idle.rs')))
try:
 p.write_text(new);subprocess.run(['python3',str(O/'scripts/check.py'),'28-singleton-precondition'],check=True)
finally:p.write_text(old)
p=R/'real_time.rs';old=p.read_text();needle='.map(|entity| entity.1.sched_attr())';assert old.count(needle)==1
new=old.replace(needle,'.map(|entity| { assert!(false); entity.1.sched_attr() })')
line=new[:new.index('assert!(false)')].count('\n')+1
(D/'fmt-closure.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/real_time.rs',tofile='b/real_time.rs')))
try:
 p.write_text(new);subprocess.run(['python3',str(O/'scripts/check.py'),'probe-fmt-closure'],check=True)
 log=(O/'logs/probe-fmt-closure.log').read_text();ds=[l for l in log.splitlines() if f'kernel/core/src/sched/sched_class/real_time.rs:{line}:' in l and 'error[E0999]' in l]
 (D/'fmt-closure-result.json').write_text(json.dumps(dict(rejected=bool(ds),diagnostics=ds,qualifies_for_A7=False),indent=2))
finally:p.write_text(old)
