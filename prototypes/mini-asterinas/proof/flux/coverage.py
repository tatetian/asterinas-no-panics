#!/usr/bin/env python3
"""coverage.py: lists the functions of the kernel source that the last full run did not check.
Run it in the workspace after minicheck.py. The list must equal the trusted functions."""
import collections,json,os,re
names=[f['def_path'].split('::')[-1] for f in json.load(open('log/mini_asterinas-timings.json'))['functions']]
checked=collections.Counter(names); src=collections.Counter()
for r,_,fs in os.walk('kernel/src'):
    for f in fs:
        for l in open(f'{r}/{f}'):
            m=re.match(r'\s*(?:pub(?:\([a-z]+\))? )?(?:const )?fn (\w+)',l)
            if m: src[m[1]]+=1
print(sum(n.upper()!=n for n in names),'functions and',sum(n.upper()==n for n in names),'initializers of statics checked')
print('not checked:',', '.join(sorted(k for k,v in src.items() if v>checked[k])))
