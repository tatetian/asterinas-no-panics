#!/usr/bin/env python3
"""Run the models' retained test cases with release arithmetic, without verification."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import re
import subprocess
import sys
ROOT = Path(__file__).resolve().parent
os.environ['TMPDIR'] = str(ROOT/'.work')

def run(path):
    exe = ROOT/'.work'/f'{path.stem}_tests'
    command = ['rustc', '+nightly-2026-11-23', '--edition', '2021', '--test', '-C', 'overflow-checks=off', '-Zcrate-attr=feature(register_tool)', '-Zcrate-attr=register_tool(flux)', '-Zcrate-attr=register_tool(flux_tool)', '-Zcrate-attr=feature(custom_inner_attributes)', '-L', '/root/.flux/sysroot/lib', '-o', str(exe), str(path)]
    built = subprocess.run(command, capture_output=True, text=True, cwd=ROOT, timeout=60)
    output = built.stdout+built.stderr
    code = built.returncode
    tests = 0
    if not code:
        result = subprocess.run([str(exe)], capture_output=True, text=True, cwd=ROOT, timeout=20)
        code = result.returncode
        output += result.stdout+result.stderr
        m = re.search(r'test result: ok\. (\d+) passed', output)
        if m: tests=int(m[1])
    exe.unlink(missing_ok=True)
    (ROOT/'logs'/f'{path.stem}.runtime.txt').write_text(output)
    return path.name, {'exit':code, 'tests':tests, 'command':command}

def main():
    (ROOT/'.work').mkdir(exist_ok=True)
    records={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, result in pool.map(run, sorted(ROOT.glob('p*.rs'))):
            records[name]=result
            print(f'{name[:3]} runtime: {result["tests"]} passed; exit {result["exit"]}')
            if result['exit']: print((ROOT/'logs'/f'{Path(name).stem}.runtime.txt').read_text()[:2500])
    (ROOT/'logs/runtime.json').write_text(json.dumps(records,indent=2)+'\n')
    return int(any(x['exit'] for x in records.values()))
if __name__=='__main__': sys.exit(main())
