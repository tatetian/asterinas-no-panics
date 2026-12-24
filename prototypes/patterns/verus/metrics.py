#!/usr/bin/env python3
"""Physical spec lines and formatted executable line delta; see RESULTS.md."""
from pathlib import Path
import re, subprocess, difflib, json
ROOT=Path(__file__).resolve().parent

def end_group(s, start, left, right):
    depth=0
    for i in range(start,len(s)):
        if s[i]==left: depth+=1
        elif s[i]==right:
            depth-=1
            if depth==0:return i+1
    raise ValueError('unbalanced annotation')

def strip(s):
    s=s.split('#[cfg(test)]')[0]
    spec_lines=set();spans=[]
    def mark(a,b,proof):
        spans.append((a,b))
        if proof:
            first=s[:a].count('\n')
            for k,line in enumerate(s[a:b].splitlines()):
                if line.strip() and not line.lstrip().startswith(('//', '#[cfg(verus_keep_ghost)]')):spec_lines.add(first+k)
    for m in re.finditer(r'#\[cfg\(verus_keep_ghost\)\]\s*',s):
        a=m.start();b=m.end()
        if s.startswith('use ',b):mark(a,s.index(';',b)+1,False)
        elif s.startswith('verus!',b) or s.startswith('proof!',b):
            c=s.index('{',b);mark(a,end_group(s,c,'{','}'),True)
    for m in re.finditer(r'#!?\[',s):
        a=m.start();b=end_group(s,s.index('[',a),'[',']')
        content=s[a:b]
        if content.startswith('#[derive'):continue
        mark(a,b,'verus_spec' in content or 'verus_verify' in content)
    keep=[True]*len(s)
    for a,b in spans:keep[a:b]=[False]*(b-a)
    s=''.join(c for c,k in zip(s,keep) if k)
    # Normalize both baseline and edited Rust with the same formatter; comment
    # and formatting-only changes are not executable changes.
    s=re.sub(r'(?m)^\s*//.*$','',s)
    temp=ROOT/'logs'/'metrics-input.rs';temp.write_text(s)
    f=subprocess.run(['rustfmt','+nightly-2026-11-16','--edition','2024','--emit','stdout',str(temp)],capture_output=True,text=True)
    temp.unlink()
    if f.returncode:raise RuntimeError(f.stderr)
    lines=[x.strip() for x in f.stdout.splitlines() if x.strip() and not x.strip().startswith('//')]
    return lines,len(spec_lines)
rows=[]
for p in sorted(ROOT.glob('p[0-9][0-9]_*.rs')):
    before,_=strip((ROOT.parent/'models'/p.name).read_text())
    after,n=strip(p.read_text())
    adds=deletes=0
    for tag,i,j,k,l in difflib.SequenceMatcher(a=before,b=after,autojunk=False).get_opcodes():
        if tag in ('replace','insert'):adds+=l-k
        if tag in ('replace','delete'):deletes+=j-i
    rows.append(dict(file=p.name,spec_lines=n,rust_added=adds,rust_removed=deletes,rust_changed=adds+deletes))
(ROOT/'logs'/'metrics.json').write_text(json.dumps(rows,indent=2)+'\n')
for r in rows:print(r)
