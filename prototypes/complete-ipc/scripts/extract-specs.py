#!/usr/bin/env python3
"""Index active extern declarations, expanding the three local macro families.
This is an inventory tool, not a Rust parser or a source-proof tool.
"""
from pathlib import Path
import re,json
OUT=Path(__file__).resolve().parent.parent

def mask(s):
 return re.sub(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"',lambda m:re.sub(r'[^\n]',' ',m[0]),s)
def end_group(s,start,left,right):
 n=0
 for i in range(start,len(s)):
  if s[i]==left:n+=1
  elif s[i]==right:
   n-=1
   if n==0:return i+1
 raise ValueError((s[start:start+40],left))
def extract(s,path,origin=None):
 masked=mask(s);chars=list(masked);attrs=[]
 for m in re.finditer(r'#!?\[',masked):
  if chars[m.start()]==' ':continue
  end=end_group(masked,m.end()-1,'[',']');attrs.append((m.start(),end,s[m.start():end]))
  chars[m.start():end]=['\n' if x=='\n' else ' ' for x in masked[m.start():end]]
 clean=''.join(chars);items=[];out=[]
 for m in re.finditer(r'\b(impl|trait|struct|enum|fn)(?=[\s<])\s*',clean):
  kind=m[1];start=m.start()
  if kind=='fn':
   ls=s.rfind('\n',0,start)+1
   if re.fullmatch(r'\s*(?:(?:pub|const|unsafe|async)\s+)*',clean[ls:start]):start=ls+len(clean[ls:start])-len(clean[ls:start].lstrip())
  # functions in regular bodies are not declarations in this inventory
  if any(x['kind']=='fn' and x['body_start']<start<x['end'] for x in items):continue
  stop=m.end();depth=0
  while stop<len(clean):
   c=clean[stop]
   if c in '([':depth+=1
   if c in ')]':depth-=1
   if c in ';{' and depth==0:break
   stop+=1
  if stop==len(clean):continue
  end=end_group(clean,stop,'{','}') if clean[stop]=='{' else stop+1
  header=s[start:stop].strip();par=next((x for x in reversed(items) if x['body_start']<start<x['end'] and x['kind'] in ['impl','trait']),None)
  prev=max([x['end'] for x in items if x['end']<=start]+([par['body_start']+1] if par else [0]))
  aa=[t for a,b,t in attrs if prev<=a and b<=start and not clean[b:start].strip()]
  # all contiguous attributes before the declaration, with comments/whitespace ignored
  ast=[(a,b,t) for a,b,t in attrs if prev<=a and b<=start]
  aa=[];cur=start
  for a,b,t in reversed(ast):
   if clean[b:cur].strip():break
   aa.insert(0,t);cur=a
  if kind in ['impl','trait']:
   aa += [t for a,b,t in attrs if stop<a<b<end and t.startswith('#!') and not clean[stop+1:a].strip()]
  item=dict(kind=kind,body_start=stop,end=end,header=header,attrs=aa)
  items.append(item)
  if kind=='fn':
   if not aa:continue
   name=re.search(r'\bfn\s+(\w+)',header)[1];context=par['header'] if par else ''
  else:
   if not aa or not any(re.search(r'extern_spec|refined_by|invariant|reflect|assoc|trusted',t) for t in aa):continue
   if kind=='impl':
    if not any('assoc' in t for t in aa):continue
    name=header;context='' 
   else:name=re.match(kind+r'\s+(\w+)',header)[1];context=''
  contract='\n'.join(t for t in aa if not t.startswith('#[extern_spec'))+'\n'+(s[start:end] if kind in ['struct','enum'] else header+(';' if kind=='fn' else ' {}'))
  out.append(dict(name=name,context=context,kind=kind,contract=contract.strip(),spec_file=str(path),spec_line=s[:cur].count('\n')+1,origin=origin))
 return out

def source_variants(p):
 s=p.read_text();rel=p.relative_to(OUT)
 if str(rel).endswith('flux-core/src/num/mod.rs'):
  for mac,types in [('int_spec',['i8','i16','i32','i64','i128','isize']),('uint_spec',['u8','u16','u32','u64','u128','usize'])]:
   start=s.index('impl $T',s.index('macro_rules! '+mac));b=s.index('{',start);end=end_group(mask(s),b,'{','}')
   for t in types:yield '#[extern_spec]\n'+s[start:end].replace('$T',t),str(rel),mac+'!('+t+')'
 elif str(rel).endswith('flux-core/src/convert/num.rs'):
  base=s[:s.index('#[cfg(target_pointer_width')]+s[s.index('#[cfg(target_pointer_width = "64")]'):]
  templates={}
  for mac in ['try_from_unbounded','try_from_lower_bounded','try_from_upper_bounded','try_from_both_bounded']:
   st=s.index('#[extern_spec',s.index('macro_rules! '+mac));b=s.index('{',s.index('impl TryFrom',st));en=end_group(mask(s),b,'{','}');templates[mac]=s[st:en]
  for m in re.finditer(r'(try_from_\w+)!\((\w+) => ([\w, ]+)\)',base):
   mac,src,dsts=m.groups()
   for dst in dsts.replace(' ','').split(','):yield templates[mac].replace('$Src',src).replace('$Dst',dst),str(rel),m[0]+' => '+dst
  for m in re.finditer(r'rev!\((try_from_\w+), (\w+) => ([\w, ]+)\)',base):
   mac,dst,srcs=m.groups()
   for src in srcs.replace(' ','').split(','):yield templates[mac].replace('$Src',src).replace('$Dst',dst),str(rel),m[0]+' => '+src
 elif str(rel).endswith('stoic-core-specs/src/lib.rs'):
  st=s.index('    macro_rules! atomic_specs');b=s.index('{',st);en=end_group(mask(s),b,'{','}')
  template=s[s.index('#[extern_spec]',st):s.index('\n        };',st)]
  yield s[:st]+s[en:],str(rel),None
  for atom,t in re.findall(r'atomic_specs!\((\w+), (\w+)\)',s):yield template.replace('$atom',atom).replace('$int',t),str(rel),'atomic_specs!('+atom+','+t+')'
 else:yield s,str(rel),None

def main():
 records=[]
 for p in sorted((OUT/'specs').rglob('*.rs')):
  rel=str(p.relative_to(OUT/'specs'))
  if any(x in rel for x in ['flux-core/src/ptr/','flux-core/src/alloc/','flux-core/src/task/','flux-core/src/iter/adapters/']):continue
  if p.name=='lib.rs' and '/flux-core/' in str(p):continue
  for s,path,origin in source_variants(p):records+=extract(s,path,origin)
 (OUT/'active-spec-items.json').write_text(json.dumps(records,indent=2)+'\n')
 print(len(records),'active declaration/model items')
if __name__=='__main__':main()
