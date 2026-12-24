#!/usr/bin/env python3
"""Succeed only when Flux accepts the consumer and its runtime execution panics."""
from pathlib import Path
import json
import os
import shlex
import subprocess
import sys
ROOT=Path(__file__).resolve().parent.parent
WORK=ROOT/'.work'
WORK.mkdir(exist_ok=True)
os.environ['TMPDIR']=str(WORK)
dep=WORK/'libbomb.rlib'
exe=WORK/'external_drop'
commands=[
 ['rustc','+nightly-2026-11-23','--edition','2021','--crate-type=lib','--out-dir',str(WORK),str(ROOT/'soundness/bomb.rs')],
 ['flux','--edition','2021','--crate-type=lib','-Fno-panic','-Fcheck-overflow=lazy','--extern',f'bomb={dep}','--out-dir',str(WORK),str(ROOT/'soundness/external_drop.rs')],
 ['rustc','+nightly-2026-11-23','--edition','2021','-C','overflow-checks=off','--extern',f'bomb={dep}','-o',str(exe),str(ROOT/'soundness/external_drop.rs')],
 [str(exe)],
]
records=[]
try:
 for command in commands:
  result=subprocess.run(command,capture_output=True,text=True,cwd=ROOT,timeout=60)
  records.append({'command':command,'exit':result.returncode,'output':result.stdout+result.stderr})
  if len(records)<4 and result.returncode: break
finally:
 dep.unlink(missing_ok=True)
 exe.unlink(missing_ok=True)
(ROOT/'logs/soundness.json').write_text(json.dumps(records,indent=2)+'\n')
(ROOT/'logs/soundness.txt').write_text('\n'.join('$ '+shlex.join(x['command'])+'\n'+x['output']+f'\nexit: {x["exit"]}\n' for x in records))
confirmed=len(records)==4 and [x['exit'] for x in records]==[0,0,0,101]
print('CONFIRMED: Flux accepts external Drop panic (0 trusted/ignored bodies); runtime exits 101.' if confirmed else 'Reproduction changed; inspect logs/soundness.txt')
sys.exit(0 if confirmed else 1)
