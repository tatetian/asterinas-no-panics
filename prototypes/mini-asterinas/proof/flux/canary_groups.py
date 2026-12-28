#!/usr/bin/env python3
"""canary_groups.py GROUP FILE [--closures] [--size N] [--lines L1,L2,...]: the contradiction test for a function in which the solver
gives no answer when all impossible calls are planted at once (canary.py names such functions).

Run canary.py first. This script takes the planted tree that canary.py left, and the calls in FILE that
canary.py listed as accepted. It keeps N of them at a time (default 4), removes all others from FILE, and
checks only GROUP (a name from minicheck.py, such as `elf` for process/elf.rs). A call that is still accepted
when it is planted in a small group is at a point that the verifier believes is unreachable. If the solver runs
into its time limit again, the group has no answer: the kernel with these calls is not accepted, but the solver
could show neither that the assumptions at these points contradict each other nor that they do not.
With --lines only the calls on these lines are tested, for example one at a time after a group ran out of time."""
import os,re,subprocess,sys
ROOT=os.path.dirname(os.path.abspath(__file__)); C='--closures' in sys.argv
group,file=sys.argv[1],sys.argv[2]; n=int(sys.argv[sys.argv.index('--size')+1]) if '--size' in sys.argv else 4
t=f'{ROOT}/mut/canary'+('-closures' if C else ''); p=f'{t}/{file}'
planted=open(p).read().split('\n')
report=open(f'{t}/out/reports.txt').read()
hit={int(m[1]) for m in re.finditer(r'^'+re.escape(file)+r':(\d+):\d+: refinement type error',report,re.M)}
open_sites=[i+1 for i,l in enumerate(planted) if 'crate::canary()' in l and i+1 not in hit and not l.startswith('fn canary')]
if '--lines' in sys.argv: open_sites=[int(x) for x in sys.argv[sys.argv.index('--lines')+1].split(',')]
print(f'{file}: {len(open_sites)} planted calls without an answer; testing them {n} at a time')
still=[]; unknown=[]
try:
    for k in range(0,len(open_sites),n):
        g=set(open_sites[k:k+n])
        L=[l if i+1 in g else l.replace(' crate::canary();','').replace('crate::canary();','') for i,l in enumerate(planted)]
        open(p,'w').write('\n'.join(L))
        r=subprocess.run([sys.executable,f'{ROOT}/minicheck.py',t,'--only',group,'--out',f'{t}/outg','--timeout',os.environ.get('LIMIT','300')],capture_output=True,text=True)
        rep=open(f'{t}/outg/reports.txt').read()
        late=re.findall(r'^(\S+?:\d+):\d+: .*timed out',rep,re.M)
        got={int(m[1]) for m in re.finditer(r'^'+re.escape(file)+r':(\d+):\d+: refinement type error',rep,re.M)}
        miss=sorted(g-got)
        if late: unknown+=miss
        else: still+=miss
        print(f'  lines {sorted(g)}: {len(g&got)} rejected, '+(f'{len(miss)} WITHOUT AN ANSWER: time limit in {late}' if late else f'{len(miss)} accepted')+('' if 'total:' in r.stdout else '; CHECK DID NOT RUN: '+r.stdout[-200:]),flush=True)
finally:
    open(p,'w').write('\n'.join(planted))
print(f'{len(open_sites)-len(still)-len(unknown)} rejected, {len(still)} accepted, {len(unknown)} without an answer')
for l in still: print(f'accepted: {file}:{l}: {planted[l-1].strip()[:150]}')
for l in unknown: print(f'no answer: {file}:{l}: {planted[l-1].strip()[:150]}')
