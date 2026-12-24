#!/usr/bin/env python3
"""Deterministic annotation and Rust line-edit accounting; see RESULTS.md."""
from pathlib import Path
import difflib
import json
import re
ROOT=Path(__file__).resolve().parent
LEX=re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/')
def blank(s): return ''.join('\n' if c=='\n' else ' ' for c in s)
def comments(s): return LEX.sub(lambda m: blank(m[0]) if m[0].startswith(('/',)) else m[0],s)
def masked(s): return LEX.sub(lambda m:blank(m[0]),s)
def end_balanced(mask,start,left,right):
 depth=1;i=start+1
 while depth:
  depth+=(mask[i]==left)-(mask[i]==right);i+=1
 return i

def analyze(source):
 mask=masked(source)
 attrs=[]
 for m in re.finditer(r'#!?\[',mask):
  start=m.start(); bracket=m.end()-1
  end=end_balanced(mask,bracket,'[',']')
  attrs.append((start,end,source[start:end]))
 spans=[]
 annotation=set()
 def mark(a,b):
  first=source.count('\n',0,a)
  annotation.update(range(first,source.count('\n',0,b-1)+1))
 for a,b,attr in attrs:
  if 'flux::' in attr or 'extern_spec' in attr: mark(a,b)
  if 'extern_spec' in attr:
   cursor=b
   while True:
    while cursor<len(mask) and mask[cursor].isspace(): cursor+=1
    if mask.startswith('#[',cursor): cursor=end_balanced(mask,cursor+1,'[',']')
    else: break
   stop=cursor
   while mask[stop] not in '{;': stop+=1
   stop=end_balanced(mask,stop,'{','}') if mask[stop]=='{' else stop+1
   spans.append((a,stop));mark(a,stop)
  if attr=='#[cfg(test)]':
   brace=mask.index('{',b);spans.append((a,end_balanced(mask,brace,'{','}')))
 clean=comments(source)
 lines=clean.splitlines()
 count=sum(1 for i in annotation if lines[i].strip())
 # Erase all attributes for the Rust diff; count Flux annotations separately.
 for a,b in sorted(spans+[(a,b) for a,b,_ in attrs],reverse=True):
  clean=clean[:a]+blank(clean[a:b])+clean[b:]
 code=[]
 for line in clean.splitlines():
  t=line.strip()
  if not t: continue
  if t.startswith(('extern crate flux_', 'use flux_attrs', 'mod arc_specs;', 'compile_error!("P16')): continue
  code.append(''.join(t.split()))
 return count,code

def main():
 records={}
 for path in sorted(ROOT.glob('p*.rs')):
  original=(ROOT.parent/'models'/path.name).read_text()
  current=path.read_text()
  ann,new=analyze(current);_,old=analyze(original)
  shared=analyze((ROOT/'arc_specs.rs').read_text())[0] if 'mod arc_specs;' in current else 0
  added=removed=0
  for tag,a,b,c,d in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes():
   if tag!='equal': removed+=b-a;added+=d-c
  log=(ROOT/'logs'/f'{path.stem}.good.txt').read_text()
  m=re.search(r'(\d+) trusted; (\d+) ignored',log)
  records[path.name]={'annotation_lines':ann+shared,'main_annotations':ann,'shared_annotations':shared,'rust_added':added,'rust_removed':removed,'rust_changed':added+removed,'trusted_good_bodies':int(m[1]) if m else None}
  print(path.name[:3],records[path.name])
 (ROOT/'logs/metrics.json').write_text(json.dumps(records,indent=2)+'\n')
if __name__=='__main__': main()
