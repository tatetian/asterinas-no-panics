#!/usr/bin/env python3
"""Two additional solver seeds; this is a small smoke test, not a scalability study."""
from pathlib import Path
import subprocess,time,json
root=Path(__file__).resolve().parent
rows=[]
for p in sorted(root.glob('p*.rs')):
 if p.name[1:3] in {'05','06','07','08','09','10','11','19','20'}:continue
 for seed in [7,42]:
  command=['/root/no-panic-tools/verus/verus-x86-linux/verus','--crate-type=lib','--edition=2024','--smt-option',f'smt.random_seed={seed}',str(p)]
  t=time.monotonic();r=subprocess.run(command,capture_output=True,text=True,timeout=90)
  rows.append(dict(file=p.name,seed=seed,exit=r.returncode,seconds=round(time.monotonic()-t,3)))
  (root/'logs'/f'{p.stem}.seed{seed}.log').write_text(r.stdout+r.stderr)
(root/'logs'/'stability.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
if any(r['exit'] for r in rows):raise SystemExit(1)
