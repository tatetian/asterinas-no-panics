#!/usr/bin/env python3
"""Run mutations one at a time; always restore scratch source. Requires prepare-scratch/propose-ring."""
from pathlib import Path
import os, subprocess, json
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp2-negative')
env=os.environ.copy();env['EXPERIMENT_ROOT']=str(ROOT)
selected=os.environ.get('NEGATIVE_TARGETS','ABCD')
prior=OUT/'logs/negative-results.json'
results=[] if selected == 'ABCD' or not prior.exists() else [r for r in json.loads(prior.read_text()) if r['label'][0] not in selected]
def check(pkg,label,extra=()):
    r=subprocess.run(['python3',str(OUT/'scripts/check.py'),pkg,label,*extra],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=(OUT/'logs'/f'{label}.log').read_text()
    errs=[s for s in log.splitlines() if 'error[E0999]' in s]
    status={'label':label,'exit':int(log.split('EXIT: ')[-1].split()[0]),'diagnostics':errs,'crash':'internal compiler error' in log}
    print(f'{label}: exit={status["exit"]}, E0999 lines={len(errs)}, crash={status["crash"]}',flush=True)
    if status['exit'] == 255: raise RuntimeError('Cargo metadata failed: '+label)
    return status

def group(pkg,rel,mutations,selector=None,runtimes=None):
    tag={'cpio-decoder':'A','aster-core':'B','ring-buffer':'C','jhash':'D'}[pkg]
    if tag not in selected: return
    if tag == 'B':
        ring='kernel/libs/ring-buffer/src/lib.rs'
        (ROOT/ring).write_text((Path('/root/no-panic-tools/aster-exp2')/ring).read_text())
    if tag == 'C':
        subprocess.run(['python3',str(OUT/'scripts/propose-ring.py')],check=True,stdout=subprocess.DEVNULL)
    p=ROOT/rel;original=p.read_text()
    extra=[] if selector is None else ['--only-check',selector(original)]
    tag={'cpio-decoder':'A','aster-core':'B','ring-buffer':'C','jhash':'D'}[pkg]
    base=check(pkg,f'{tag}-negative-baseline-'+mutations[0][0].split('-')[-1],extra);results.append(base)
    try:
        for name,old,new in mutations:
            assert old in original, (name,old)
            p.write_text(original.replace(old,new,1))
            status=check(pkg,name,extra)
            status['baseline_exit']=base['exit']
            status['new_diagnostics']=sorted(set(status['diagnostics'])-set(base['diagnostics']))
            if runtimes:
                harness=OUT/'logs'/f'{name}-runtime.rs'
                harness.write_text(f'#[path = "{p}"] mod j;\nfn main() {{ assert!(std::panic::catch_unwind(|| {{ {runtimes[name]}; }}).is_err()); }}\n')
                compile=subprocess.run(['rustc','+nightly-2026-11-16','--edition=2024','-C','overflow-checks=off',str(harness),'-o','/tmp/flux2-mutant-runtime'],text=True,capture_output=True)
                run=subprocess.run(['/tmp/flux2-mutant-runtime'],text=True,capture_output=True) if compile.returncode==0 else compile
                (OUT/'logs'/f'{name}-runtime.log').write_text(compile.stderr+'\n'+run.stdout+run.stderr+f'\nEXIT: {run.returncode}\n')
                status['runtime_witness_exit']=run.returncode
            results.append(status)
            p.write_text(original)
            (OUT/'logs/negative-results.json').write_text(json.dumps(results,indent=2))
    finally:p.write_text(original)

def span(rel,needle):
    return lambda s: f'span:{rel}:{s[:s.index(needle)].count(chr(10))+1}:5'
A='kernel/libs/cpio-decoder/src/lib.rs'
group('cpio-decoder',A,[
 ('A-negative-1','core::str::from_utf8(bytes)','core::str::from_utf8(&bytes[..9])'),
 ('A-negative-2','u32::from_str_radix(string, 16)','u32::from_str_radix(string, 1)'),
 ('A-negative-3','core::str::from_utf8(bytes).map_err(|_| Error::Utf8Error)?','core::str::from_utf8(bytes).unwrap()'),
],lambda _: 'def:read_hex_bytes_to_u32')
B='kernel/core/src/process/signal/'
group('aster-core',B+'sig_num.rs',[
 ('B-negative-1','if sig_num < MIN_STD_SIG_NUM || sig_num > MAX_RT_SIG_NUM {','if sig_num < MIN_STD_SIG_NUM || sig_num > MAX_RT_SIG_NUM + 1 {'),
],span(B+'sig_num.rs','    fn try_from('))
group('aster-core',B+'sig_disposition.rs',[
 ('B-negative-2','(num.as_u8() - MIN_STD_SIG_NUM) as usize','num.as_u8() as usize'),
],span(B+'sig_disposition.rs','    fn num_to_idx('))
group('aster-core',B+'sig_num.rs',[
 ('B-negative-3','self.0.store(0, Ordering::Relaxed)','self.0.store(65, Ordering::Relaxed)'),
],span(B+'sig_num.rs','    pub(crate) fn clear('))
C='kernel/libs/ring-buffer/src/lib.rs'
group('ring-buffer',C,[
 ('C-negative-1','        if !valid_capacity || Self::T_SIZE == 0 {\n            return Err(ostd::Error::InvalidArgs);\n        }\n',''),
 ('C-negative-2','match capacity.checked_mul(Self::T_SIZE) {\n            Some(bytes) => bytes,\n            None => return Err(ostd::Error::Overflow),\n        }','capacity.checked_mul(Self::T_SIZE).unwrap()'),
 ('C-negative-3','        if nframes == 0 || nframes > (isize::MAX as usize) / PAGE_SIZE {\n            return Err(ostd::Error::InvalidArgs);\n        }\n',''),
],span(C,'    pub fn new(capacity: usize)'))
D='kernel/libs/jhash/src/lib.rs'
group('jhash',D,[
 ('D-negative-1','if length == 12 {','if length <= 12 {'),
 ('D-negative-2','index += 12;','index += 13;'),
 ('D-negative-3','if length >= 1 {\n        a = a.wrapping_add(array[index]);','if length >= 0 {\n        a = a.wrapping_add(array[index]);'),
],runtimes={
 'D-negative-1':'j::jhash_slice(&[], 0)',
 'D-negative-2':'j::jhash_slice(&[0; 25], 0)',
 'D-negative-3':'j::jhash_u32_array(&[], 0)',
})
(OUT/'logs/negative-results.json').write_text(json.dumps(results,indent=2))
