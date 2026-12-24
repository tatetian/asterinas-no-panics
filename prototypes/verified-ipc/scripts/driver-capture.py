#!/usr/bin/env python3
"""Capture the compiler's full JSON diagnostics without altering its arguments."""
import os,sys,json,pathlib,subprocess,gzip
args=sys.argv[1:]
crate=args[args.index('--crate-name')+1] if '--crate-name' in args else None
logdir=next((a.split('=',1)[1] for a in args if a.startswith('-Flog-dir=')),None)
if crate=='aster_core' and logdir:
 p=pathlib.Path(logdir);p.mkdir(parents=True,exist_ok=True)
 (p/'invocation.json').write_text(json.dumps({'args':args,'cwd':os.getcwd()},indent=2))
 with gzip.open(p/'driver-stderr.jsonl.gz','wb') as f:
  child=subprocess.Popen(['/root/.flux/sysroot/bin/flux-driver']+args,stderr=subprocess.PIPE)
  for line in child.stderr:
   f.write(line);sys.stderr.buffer.write(line);sys.stderr.buffer.flush()
  sys.exit(child.wait())
os.execv('/root/.flux/sysroot/bin/flux-driver',['flux-driver']+args)
