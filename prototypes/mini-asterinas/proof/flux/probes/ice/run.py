"""Compiler limitation reproducers; an ICE is expected here, never a proof."""
from pathlib import Path
import subprocess,os,json
root=Path(__file__).resolve().parents[2];os.chdir(root)
ns={'__file__':str(root/'probes/run.py')};exec((root/'probes/run.py').read_text().split('results={}')[0],ns)
results={}
try:
 for file,marker in [('projection.rs','projections.rs:402'),('retain_capture.rs','infer.rs:961'),('script_loop.rs','infer.rs:506'),('dyn_callback.rs','infer.rs:1107')]:
  (root/'probes/active.rs').write_text((root/'probes/ice'/file).read_text())
  p=subprocess.run(['cargo','+nightly-2026-11-23','flux','check','--manifest-path','probes/Cargo.toml','--target','x86_64-unknown-none','--message-format','short','-j4'],env=ns['env'],capture_output=True,text=True)
  log=p.stdout+p.stderr
  (root/'probes/ice'/file).with_suffix('.log').write_text(log)
  results[file]={'exit':p.returncode,'reproduced':p.returncode!=0 and marker in log,'marker':marker}
finally:
 (root/'probes/active.rs').write_text((root/'probes/positive/lib.rs').read_text())
(root/'probes/ice/results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2));raise SystemExit(not all(r['reproduced'] for r in results.values()))
