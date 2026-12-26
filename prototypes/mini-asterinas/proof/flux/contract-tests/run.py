#!/usr/bin/env python3
"""Run host-only comparisons; no OSTD execution and no network access."""
from pathlib import Path
import json,subprocess,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='mini-contract-tests-') as d:
 binary=str(Path(d)/'tests')
 subprocess.run(['rustc','+nightly-2026-11-23','--edition=2024',str(root/'contract-tests/main.rs'),'-o',binary],check=True)
 p=subprocess.run([binary],capture_output=True,text=True)
 result=dict(ok=p.returncode==0,exit=p.returncode,output=p.stdout,stderr=p.stderr)
 (root/'contract-tests/results.json').write_text(json.dumps(result,indent=2)+'\n')
 print(p.stdout,end='');print(p.stderr,end='');raise SystemExit(p.returncode)
