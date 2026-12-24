#!/usr/bin/env python3
import pathlib,subprocess,json,os,re
O=pathlib.Path(__file__).resolve().parents[1]
inv=json.loads((O/'results/core-invocation.json').read_text())
args=inv['args']; cleaned=[]; skip=False
for a in args:
 if skip: skip=False;continue
 if a.startswith('-F'): continue
 if a in ('--error-format','--json','--emit','--out-dir'): skip=True;continue
 if any(a.startswith(x+'=') for x in ('--error-format','--json','--emit','--out-dir')): continue
 cleaned.append(a)
# Retain all cfgs, dependency paths and build flags from the real invocation.
cleaned+=['-Zunpretty=hir-tree','-Zcrate-attr=feature(register_tool,custom_inner_attributes)','-Zcrate-attr=register_tool(flux)','--cfg=flux']
env=os.environ.copy();env.update(inv['env'])
env['CARGO_MANIFEST_DIR']='/root/no-panic-tools/aster-exp/kernel/core'
env['CARGO_MANIFEST_PATH']=env['CARGO_MANIFEST_DIR']+'/Cargo.toml'
env['VDSO_LIBRARY_DIR']='/root/linux_vdso'
rows=[]
closures=[]
def parse(block):
 m=re.match(r'DefId\(0:(\d+) ~ aster_core\[[^]]+\](.*?)\) =>',block)
 if not m:return
 for cm in re.finditer(r'Closure \{\n\s+def_id: DefId\(0:(\d+) ~ aster_core\[[^]]+\]::(.*?)\)',block):
  closures.append(dict(def_id=int(cm[1]),path=cm[2],owner=m[2].removeprefix('::')))
 kind=re.search(r'^                kind: (Fn|Static)[({ ]',block,re.M)
 if not kind:return
 spans=re.findall(r'^                span: (.*?\.rs):(\d+):(\d+): (\d+):(\d+) \(#(\d+)\)',block,re.M)
 if not spans:return
 file,sl,sc,el,ec,exp=spans[0]
 rows.append(dict(kind='function' if kind[1]=='Fn' else 'static',def_id=int(m[1]),path=m[2].removeprefix('::'),file=file,start_line=int(sl),start_col=int(sc),end_line=int(el),end_col=int(ec),expansion=int(exp),body=('    bodies: {}' not in block and re.search(r'^                    Required\(',block,re.M) is None and 'has_body: false' not in block)))
with (O/'results/hir.stderr').open('w') as err:
 child=subprocess.Popen(['/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/bin/rustc']+cleaned,cwd=inv['cwd'],env=env,stdout=subprocess.PIPE,stderr=err,text=True)
 block=[]
 for line in child.stdout:
  if line.startswith('DefId('):
   if block:parse(''.join(block))
   block=[]
  block.append(line)
 if block:parse(''.join(block))
 status=child.wait()
 print('HIR exit',status)
 if status:raise SystemExit(status)
(O/'results/inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
(O/'results/closures.json').write_text(json.dumps(closures,indent=2)+'\n')
print(len(rows),'function/static items;',len(closures),'closure/coroutine definitions')
