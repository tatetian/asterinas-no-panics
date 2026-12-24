from pathlib import Path
import re, subprocess, time, json
root=Path(__file__).resolve().parent
v='/root/no-panic-tools/verus/verus-x86-linux/verus'
results=[]
for name in sorted(set(re.findall(r'probe_\w+', (root/'semantics.rs').read_text()))):
 flags=[[],['-C','overflow-checks=off']] if name in ['probe_add','probe_wrapped_guard'] else [[],['--no-cheating']] if name == 'probe_drop' else [[]]
 for flag in flags:
  tag=name+('_no_cheating' if flag == ['--no-cheating'] else '_release' if flag else '')
  t=time.monotonic();r=subprocess.run([v,'--crate-type=lib','--edition=2024','--cfg',name,str(root/'semantics.rs'),*flag],capture_output=True,text=True)
  out=r.stdout+r.stderr;(root.parent/'logs'/f'{tag}.log').write_text(out)
  result=dict(name=tag,code=r.returncode,time=round(time.monotonic()-t,3),summary=out.splitlines()[0] if out else '')
  results.append(result);print(result,flush=True)
  accepted = {'probe_ignored','probe_trusted','probe_drop','probe_wrapping','probe_arc','probe_atomic'}
  if (r.returncode == 0) != (name in accepted):
   raise RuntimeError('Unexpected semantics result: '+tag+'\n'+out)
(root.parent/'logs'/'semantics.json').write_text(json.dumps(results,indent=2)+'\n')

# Confirm the accepted examples actually unwind under plain Rust in release mode.
for name in ['probe_drop', 'probe_ignored', 'probe_trusted', 'probe_wrapped_guard']:
 binary=root.parent/'logs'/('semantics-runtime-bin')
 command=['rustc','+1.100.1','--edition=2024','--test','-C','opt-level=3','-C','overflow-checks=off','--cfg',name,str(root/'semantics.rs'),'-o',str(binary)]
 c=subprocess.run(command,capture_output=True,text=True)
 if c.returncode: raise RuntimeError(c.stderr)
 r=subprocess.run([str(binary)],capture_output=True,text=True)
 (root.parent/'logs'/(name+'.runtime.log')).write_text(r.stdout+r.stderr)
 binary.unlink()
 if r.returncode: raise RuntimeError(r.stdout+r.stderr)
