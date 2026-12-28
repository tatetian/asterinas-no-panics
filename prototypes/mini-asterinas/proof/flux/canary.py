#!/usr/bin/env python3
"""canary.py: looks for contradictory contracts, under which every obligation holds.

After every single-line `let` of the kernel it calls a function that requires `false`. If the
assumptions at that point are consistent, the verifier must reject the call. A call it accepts is
at a point it believes is unreachable.

With --closures the calls go to the start of every closure body instead. Flux accepts the body of a closure
that never meets an `Fn*` bound (called directly, stored, or turned into a function pointer) whatever it does;
an accepted call shows such a body."""
import os,re,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.abspath(__file__)); t=f'{ROOT}/mut/canary'+('-closures' if '--closures' in sys.argv else ''); os.makedirs(t,exist_ok=True)
for d in ('specs','kernel'): shutil.rmtree(f'{t}/{d}',ignore_errors=True); shutil.copytree(f'{ROOT}/{d}',f'{t}/{d}')
for f in ('Cargo.toml','Cargo.lock','rust-toolchain.toml'): shutil.copy2(f'{ROOT}/{f}',f'{t}/{f}')
if not os.path.lexists(f'{t}/asterinas'): os.symlink(os.path.realpath(f'{ROOT}/asterinas'),f'{t}/asterinas')
def closures(s):
    """Plants a call at the start of every closure body. Works on source text, skipping strings and comments."""
    skip=[False]*len(s)
    for m in re.finditer(r'//[^\n]*|b?"(?:\\.|[^"\\])*"|b?\'(?:\\.|[^\'\\])\'',s): skip[m.start():m.end()]=[True]*(m.end()-m.start())
    ins=[]
    for m in re.finditer(r'(?:[(,={]|=>|\bmove|\breturn)\s*(\|[^|\n]*\|)(\s*->\s*[^{;]+(?=\{))?\s*',s):
        if skip[m.start(1)] or '$' in m[1]: continue
        i=m.end()
        if s[i]=='{': ins.append((i+1,' crate::canary();')); continue
        d=0; j=i
        while j<len(s):
            if not skip[j]:
                if s[j] in '([{': d+=1
                elif s[j] in ')]}':
                    if d==0: break
                    d-=1
                elif s[j] in ',;' and d==0: break
            j+=1
        ins+=[(i,'{ crate::canary(); '),(j,' }')]
    for i,t in sorted(ins,reverse=True): s=s[:i]+t+s[i:]
    return s
CLOSURES='--closures' in sys.argv; sites=set()
for d,_,fs in os.walk(f'{t}/kernel/src'):
    for f in fs:
        p=f'{d}/{f}'; L=open(p).read().split('\n'); r=os.path.relpath(p,t)
        if CLOSURES:
            L=closures('\n'.join(L)).split('\n')
            sites|={(r,i+1,m.start()+1) for i,l in enumerate(L) for m in re.finditer(r'crate::canary\(\)',l)}
        for i,l in enumerate(L):
            if not CLOSURES and re.match(r'\s{4,}let .*;$',l) and not re.search(r'\breturn_errno|\bMAYBE',l): L[i]=l+' crate::canary();'; sites.add((r,i+1,L[i].rindex('crate::canary()')+1))
        if f=='lib.rs' and d.endswith('/src'): L+=['#[cfg_attr(flux, flux::trusted)]','#[cfg_attr(flux, flux::no_panic)]','#[cfg_attr(flux, flux::sig(fn() requires false))]','fn canary() {}']
        open(p,'w').write('\n'.join(L))
r=subprocess.run([sys.executable,f'{ROOT}/minicheck.py',t,'--full','--out',f'{t}/out','--timeout',os.environ.get('LIMIT','100')],capture_output=True,text=True); print(r.stdout[-300:])
hit={(m[1],int(m[2]),int(m[3])) for m in re.finditer(r'^(\S+?):(\d+):(\d+): refinement type error',open(f'{t}/out/reports.txt').read(),re.M)}
late=re.findall(r'^(\S+?):(\d+):\d+: .*timed out',open(f'{t}/out/reports.txt').read(),re.M)
if late: print('solver time limit reached in these functions, so their canaries mean nothing; raise LIMIT:',*[':'.join(x) for x in late])
miss=sorted(sites-hit); print(f'{len(sites)} canaries, {len(sites&hit)} rejected, {len(miss)} accepted')
for f,l,_ in miss: print(f'{f}:{l}: '+open(f'{t}/{f}').read().split('\n')[l-1].strip()[:150])
