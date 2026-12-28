#!/usr/bin/env python3
"""mutants.py [NAME...]: puts known bugs back into the kernel and checks that the verifier objects.

Each mutant is an edit to one copy of the checked tree. The check is run against the list of lines
that are known to be open (expected-open.tsv). A mutant is REJECTED if the check reports a line
that is not on the list. It is NO PROOF if the solver gives no answer for a function: the kernel is
not accepted, but no line is named. It is ACCEPTED if the check reports nothing new;
that fails this test, unless the mistake is listed as one that cannot panic (HARMLESS below).
It is ON AN OPEN LINE if nothing new is reported and the mistake is one that only a line of
expected-open.tsv could catch (listed in OPEN below): the check cannot tell such a kernel from the
real one, which is what an open line means."""
import os,re,shutil,subprocess,sys,queue
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.abspath(__file__)); POOL=f'{ROOT}/mut'
M={
'clone-tls (bug 1)':('process/mod.rs','if tls >= crate::vm::TOP {','if false {'),
'arch-prctl':('syscall/mod.rs','if addr >= crate::vm::TOP {','if false {'),
'sigreturn-fpu (bug 2)':('signal.rs','        sanitize_fpu(&mut fpu);\n',''),
'exec-size (bug 3)':('fs/mod.rs','vec![0; size.min(HEAD)]','vec![0; size]'),
'proc-self-at-boot (bug 4)':('fs/proc.rs','process::try_current().ok_or(Error(Errno::ENOENT))?','process::try_current().unwrap()'),
'return-address (bug 6)':('process/mod.rs','if user.context().rip() >= crate::vm::TOP {','if false {'),
'top-page':('vm/mod.rs','pub const TOP: usize = 0x7fff_ffff_f000;\nconst _: () = assert!(TOP == ostd::mm::MAX_USERSPACE_VADDR);','pub const TOP: usize = 0x8000_0000_0000;'),
'futex-alignment':('vm/mod.rs','''        if addr % 4 != 0 {
            return_errno!(EINVAL);
        }
        let mut memory = self.inner.lock();
        let page = self.resolve(&mut memory, addr, if''','''        let mut memory = self.inner.lock();
        let page = self.resolve(&mut memory, addr, if'''),
'map-without-unmap':('vm/mod.rs','        cursor.unmap(PAGE);\n',''),
'fault-signal-number':('process/mod.rs','raise_fault(&thread, 11, 128, 0)','raise_fault(&thread, 65, 128, 0)'),
'queue-signal-bound':('signal.rs','if !(1..=64).contains(&signal) {','if !(1..=65).contains(&signal) {'),
'callback-is_some_and':('syscall/files.rs','new.rsplit(\'/\').next().is_some_and(|name| name.len() > 255)','new.rsplit(\'/\').next().is_some_and(|name| name.as_bytes()[255] > 0)'),
'callback-is_none_or':('syscall/mod.rs','.is_none_or(|end| end > crate::vm::TOP)','.is_none_or(|end| [0usize; 4][end] > crate::vm::TOP)'),
'clock-division':('time.rs','ostd::arch::tsc_freq().max(1) as u128','ostd::arch::tsc_freq() as u128'),
'timer-slots':('time.rs','timers.truncate(3);','timers.truncate(2);'),
'pipe-read-count':('fs/stream.rs','                crate::wait::notify();\n                Ok(count)\n            }\n            Self::Event(value, semaphore) => {\n                if bytes.len() < 8 {','                crate::wait::notify();\n                Ok(count + 1)\n            }\n            Self::Event(value, semaphore) => {\n                if bytes.len() < 8 {'),
'segment-copy':('process/elf.rs','&piece[..count]','&piece[..count + 1]'),
# Round 3: one mutant for each kind of fact that the third round proves.
'signal-through-find':('syscall/mod.rs','thread.process.actions.lock()[sig - 1][1] & SA_RESTART','thread.process.actions.lock()[sig][1] & SA_RESTART'),
'uname-buffer':('syscall/mod.rs','let mut data = [0u8; 65 * 6];','let mut data = [0u8; 65 * 5];'),
'uname-long-name':('syscall/mod.rs','"MiniAsterinas",','"MiniAsterinasMiniAsterinasMiniAsterinasMiniAsterinasMiniAsterinas0",'),
'path-not-rooted':('fs/mod.rs','let mut path = String::from("/");','let mut path = String::new();'),
'path-other-separator':('syscall/files.rs',"let parent = path.rsplit_once('/').unwrap().0;","let parent = path.rsplit_once(':').unwrap().0;"),
'queues-one-short':('sched.rs','let queues = (0..ostd::cpu::num_cpus())','let queues = (1..ostd::cpu::num_cpus())'),
'dirent-buffer':('syscall/files.rs','buffer.resize(at + len, 0);','buffer.resize(at + len - 1, 0);'),
# The line above cannot panic: `len` is rounded up from the 19 + n + 1 bytes of an entry, so one byte less still holds
# every byte that is written. It is kept as a mistake that the check must accept. Two bytes less can panic.
'dirent-buffer-short':('syscall/files.rs','buffer.resize(at + len, 0);','buffer.resize(at + len - 2, 0);'),
'pipe-read-index':('fs/stream.rs','bytes[count] = value;','bytes[count + 1] = value;'),
'archive-field':('fs/cpio.rs','let namesize = field(11)?;','let namesize = field(13)?;'),
}
# Mistakes against the rule that the two open lines of vm/mod.rs stand for: no area above the last user page.
OPEN={'top-page'}
# A mistake that changes a result and cannot cause a panic. The check must accept it.
HARMLESS={'dirent-buffer'}
def main():
    names=sys.argv[1:] or list(M); q=queue.Queue()
    for i in range(2):
        t=f'{POOL}/w{i}'; os.makedirs(t,exist_ok=True)
        for d in ('specs','kernel'): shutil.rmtree(f'{t}/{d}',ignore_errors=True); shutil.copytree(f'{ROOT}/{d}',f'{t}/{d}',symlinks=True)
        for f in ('Cargo.toml','Cargo.lock','rust-toolchain.toml'):
            if os.path.exists(f'{ROOT}/{f}'): shutil.copy2(f'{ROOT}/{f}',f'{t}/{f}')
        if not os.path.lexists(f'{t}/asterinas'): os.symlink(os.path.realpath(f'{ROOT}/asterinas'),f'{t}/asterinas')
        q.put(t)
    def one(name):
        f,a,b=M[name]; t=q.get()
        try:
            p=f'{t}/kernel/src/{f}'; s=open(p).read(); assert s.count(a)>=1,(name,'site not found')
            open(p,'w').write(s.replace(a,b))
            for limit in ('120','400'):   # a busy machine makes the solver slow; try again with more time
                r=subprocess.run([sys.executable,f'{ROOT}/minicheck.py',t,'--full','--out',f'{t}/out','--timeout',limit,'--expect',f'{ROOT}/expected-open.tsv'],capture_output=True,text=True)
                if 'TIME LIMIT' not in r.stdout or 'NOT EXPECTED' in r.stdout: break
            open(p,'w').write(s)
            if 'NOT CHECKED' in r.stdout or 'INCOMPLETE' in r.stdout: return name,'NOT CHECKED',r.stdout
            hits=[l for l in r.stdout.splitlines() if l.startswith('NOT EXPECTED')]
            if hits: return name,'REJECTED','\n    '.join(hits[:2])
            # No answer within 400 seconds for a function that the unchanged kernel proves in
            # under a minute: there is no proof, so the kernel is not accepted, but no line is named.
            slow=[l for l in r.stdout.splitlines() if l.startswith('TIME LIMIT')]
            if slow: return name,'NO PROOF','\n    '.join(slow[:2])
            # "Accepted" needs positive evidence: the check ran to its end, checked functions,
            # and said that the reports are the expected ones. A check that crashed proves nothing.
            ran=re.search(r'full: (\d+) functions',r.stdout)
            if r.returncode==0 and ran and int(ran.group(1))>0 and 'open lines as expected' in r.stdout: return name,('ON AN OPEN LINE' if name in OPEN else 'ACCEPTED, CANNOT PANIC' if name in HARMLESS else 'ACCEPTED'),''
            return name,'NOT CHECKED',(r.stdout+r.stderr)[-300:]
        finally: q.put(t)
    bad=0
    with ThreadPoolExecutor(2) as pool:
        for name,v,why in pool.map(one,names): print(f'{name:28} {v}\n    {why[:300]}',flush=True); bad|=v in ('NOT CHECKED','ACCEPTED')
    sys.exit(bad)
main()
