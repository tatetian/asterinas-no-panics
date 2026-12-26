#!/usr/bin/env python3
"""mutants.py [NAME...]: puts known bugs back into the kernel and checks that the verifier objects.

Each mutant is an edit to one copy of the verified tree. A mutant is REJECTED if the unfiltered
check reports an error in the edited file. `accepts` marks the bug that Flux cannot see."""
import os,re,shutil,subprocess,sys,queue
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.abspath(__file__)); POOL=f'{ROOT}/mut'
M={
'clone-tls (bug 1)':('process/mod.rs','if tls >= crate::vm::TOP {','if false {'),
'arch-prctl':('syscall/mod.rs','if address >= crate::vm::TOP {','if false {'),
'sigreturn-fpu (bug 2)':('signal.rs','        sanitize_fpu(&mut fpu);\n',''),
'exec-size (bug 3)':('process/elf.rs','    if size > MAX_EXECUTABLE {','    drop(vec![0u8; size]);\n    if size > MAX_EXECUTABLE {'),
'proc-self-at-boot (bug 4)':('fs/proc.rs','process::current().ok_or(Error(Errno::ENOENT))?','process::current().unwrap()'),
'return-address (bug 6)':('process/mod.rs','if user.context().rip() >= crate::vm::TOP {','if false {'),
'top-page':('vm/mod.rs','pub const TOP: usize = 0x7fff_ffff_f000;\nconst _: () = assert!(TOP == ostd::mm::MAX_USERSPACE_VADDR);','pub const TOP: usize = 0x8000_0000_0000;'),
'futex-alignment':('vm/mod.rs','''        if addr % 4 != 0 {
            return_errno!(EINVAL);
        }
        let mut memory = self.inner.lock();
        let page = self.resolve(&mut memory, addr, if''','''        let mut memory = self.inner.lock();
        let page = self.resolve(&mut memory, addr, if'''),
'page-alignment':('vm/mod.rs','if base % PAGE != 0 || base >= TOP {','if base >= TOP {'),
'signal-index':('process/mod.rs','''    let ignored = match thread.process.actions.lock().get(signal - 1) {
        Some(action) => action[0] == 1,
        None => false,
    };''','    let ignored = thread.process.actions.lock()[signal - 1][0] == 1;'),
'sigaction-bound':('syscall/mod.rs','if sig == 0 || sig > 64 {','if sig > 64 {'),
'callback-is_some_and':('syscall/files.rs','new.rsplit(\'/\').next().is_some_and(|name| name.len() > 255)','new.rsplit(\'/\').next().is_some_and(|name| name.as_bytes()[255] > 0)'),
'callback-is_none_or':('syscall/mod.rs','.is_none_or(|end| end > crate::vm::TOP)','.is_none_or(|end| [0usize; 4][end] > crate::vm::TOP)'),
'clock-division':('time.rs','ostd::arch::tsc_freq().max(1) as u128','ostd::arch::tsc_freq() as u128'),
}
def main():
    names=sys.argv[1:] or list(M); q=queue.Queue()
    for i in range(3):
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
            r=subprocess.run([sys.executable,f'{ROOT}/minicheck.py',t,'--full','--out',f'{t}/out','--timeout','15'],capture_output=True,text=True)
            rep=open(f'{t}/out/reports.txt').read() if os.path.exists(f'{t}/out/reports.txt') else ''
            open(p,'w').write(s)
            if 'NOT CHECKED' in r.stdout or 'INCOMPLETE' in r.stdout: return name,'NOT CHECKED',r.stdout
            hits=[l for l in rep.splitlines() if l.startswith('kernel/src/'+f)]
            return name,'REJECTED' if hits else ('rejected elsewhere' if rep else 'ACCEPTED'),'\n'.join(hits or rep.splitlines()[:3])
        finally: q.put(t)
    bad=0
    with ThreadPoolExecutor(3) as pool:
        for name,v,why in pool.map(one,names): print(f'{name:28} {v}\n    {why[:300]}',flush=True); bad|=v!='REJECTED'
    sys.exit(bad)
main()
