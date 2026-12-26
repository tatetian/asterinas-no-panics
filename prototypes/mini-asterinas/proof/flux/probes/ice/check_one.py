from pathlib import Path
import subprocess,os,sys
root=Path(__file__).resolve().parents[2];os.chdir(root)
ns={'__file__':str(root/'probes/run.py')};exec((root/'probes/run.py').read_text().split('results={}')[0],ns)
p=Path(sys.argv[1]);(root/'probes/active.rs').write_text(p.read_text())
try:
 r=subprocess.run(['cargo','+nightly-2026-11-23','flux','check','--manifest-path','probes/Cargo.toml','--target','x86_64-unknown-none','--message-format','short','-j4'],env=ns['env'],capture_output=True,text=True)
 log=r.stdout+r.stderr;p.with_suffix('.log').write_text(log)
 print('\n'.join(x for x in log.splitlines() if 'error' in x or 'bug caught' in x))
finally:(root/'probes/active.rs').write_text((root/'probes/positive/lib.rs').read_text())
