#!/usr/bin/env python3
"""canary.py: looks for contradictory contracts, under which every obligation holds.

After every single-line `let` of the kernel it calls a function that requires `false`. If the
assumptions at that point are consistent, the verifier must reject the call. A call it accepts is
at a point it believes is unreachable."""
import os,re,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.abspath(__file__)); t=f'{ROOT}/mut/canary'; os.makedirs(t,exist_ok=True)
for d in ('specs','kernel'): shutil.rmtree(f'{t}/{d}',ignore_errors=True); shutil.copytree(f'{ROOT}/{d}',f'{t}/{d}')
for f in ('Cargo.toml','Cargo.lock','rust-toolchain.toml'): shutil.copy2(f'{ROOT}/{f}',f'{t}/{f}')
if not os.path.lexists(f'{t}/asterinas'): os.symlink(os.path.realpath(f'{ROOT}/asterinas'),f'{t}/asterinas')
sites=set()
for d,_,fs in os.walk(f'{t}/kernel/src'):
    for f in fs:
        p=f'{d}/{f}'; L=open(p).read().split('\n'); r=os.path.relpath(p,t)
        for i,l in enumerate(L):
            if re.match(r'\s{4,}let .*;$',l) and not re.search(r'\breturn_errno|\bMAYBE',l): L[i]=l+' crate::canary();'; sites.add((r,i+1))
        if f=='lib.rs' and d.endswith('/src'): L+=['#[cfg_attr(flux, flux::trusted)]','#[cfg_attr(flux, flux::no_panic)]','#[cfg_attr(flux, flux::sig(fn() requires false))]','fn canary() {}']
        open(p,'w').write('\n'.join(L))
r=subprocess.run([sys.executable,f'{ROOT}/minicheck.py',t,'--full','--out',f'{t}/out','--timeout','30'],capture_output=True,text=True); print(r.stdout[-300:])
hit={(m[1],int(m[2])) for m in re.finditer(r'^(\S+?):(\d+):\d+: refinement type error',open(f'{t}/out/reports.txt').read(),re.M)}
miss=sorted(sites-hit); print(f'{len(sites)} canaries, {len(sites&hit)} rejected, {len(miss)} accepted')
for f,l in miss: print(f'{f}:{l}: '+open(f'{t}/{f}').read().split('\n')[l-1].strip()[:150])
