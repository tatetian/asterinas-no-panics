#!/usr/bin/env python3
"""verdict2.py file.rs log: for every `bad_*` function, says whether the check reports it.

REPORTED: an error inside the function. IN HELPER: no error inside, but an error inside an item
that the function uses, directly or through other items of the file (an impl, a helper function, a
constant). ACCEPTED: neither. The reach is by name, so IN HELPER can be too generous; read the log
for those. Items named ctl_*, bad_* and ok_* are not followed."""
import re,sys
src=open(sys.argv[1]).read().split('\n'); log=open(sys.argv[2]).read()
errs={}
for m in re.finditer(r'lib\.rs:(\d+):\d+: (error[^\n]*)',log): errs.setdefault(int(m[1]),[]).append(m[2])
# top-level items: a line that starts at column 0 with an item keyword, up to the matching close
items=[]; i=0; n=len(src)
while i<n:
    l=src[i]
    if re.match(r'(pub(\([a-z]+\))? )?(unsafe )?(const |static |fn |impl|trait |struct |enum |type )',l) or re.match(r'#\[',l):
        start=i
        while i<n and re.match(r'\s*#\[',src[i]) : i+=1
        if i>=n: break
        depth=0; j=i; seen=False
        while j<n:
            t=re.sub(r'//.*','',src[j]); t=re.sub(r'"(\\.|[^"\\])*"','""',t); t=re.sub(r"'(\\.|[^'\\])'","' '",t)
            depth+=t.count('{')-t.count('}'); seen=seen or '{' in t
            if (seen and depth<=0) or (not seen and t.rstrip().endswith(';')): break
            j+=1
        head=' '.join(src[i:min(j+1,i+3)])
        names=set(re.findall(r'\b(?:fn|const|static|struct|enum|trait|type)\s+([A-Za-z_]\w*)',' '.join(src[i:j+1])))
        m=re.match(r'(?:pub )?(?:unsafe )?impl\b(.*?)\{',head)
        if m: names|=set(re.findall(r'\b[A-Z]\w*',m[1]))
        items.append((start+1,j+1,names,' '.join(src[i:j+1]))); i=j+1
    else: i+=1
def uses(body): return set(re.findall(r'\b[A-Za-z_]\w*',body))
skip=re.compile(r'^(ctl_|bad_|ok_)')
for a,b,names,body in items:
    bad=[x for x in names if x.startswith('bad_')]
    m=re.search(r'\bfn (bad_\w+)',body)
    if not m: continue
    name=m[1]
    if any(a<=l<=b for l in errs): print(f'  REPORTED   {name}'); continue
    seen=set(); todo=[body]; hit=None
    while todo and not hit:
        u=uses(todo.pop())
        for k,(a2,b2,n2,body2) in enumerate(items):
            if k in seen or not (n2&u) or any(skip.match(x) for x in n2 if x in u and re.search(r'\bfn '+x+r'\b',body2)): continue
            seen.add(k)
            e=[l for l in errs if a2<=l<=b2]
            if e: hit=(e[0],errs[e[0]][0][:70]); break
            todo.append(body2)
    print(f'  IN HELPER  {name}: line {hit[0]}: {hit[1]}' if hit else f'  ACCEPTED   {name}   <--')
