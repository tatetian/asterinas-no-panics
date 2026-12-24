#!/usr/bin/env python3
"""Whole-crate checks, with separately compiled negative entry points.

No -Finclude is used: it implicitly trusts unselected bodies. A negative unit
contains exactly one public bad entry point and all its original shared helpers.
A rejected helper is reported as a dependency rejection, not a direct body error.
"""
import concurrent.futures
import json
import re
import subprocess
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
FLAGS = ['--edition', '2021', '--crate-type=lib', '-Fno-panic', '-Fcheck-overflow=lazy']

def check(path, extra=(), label='good'):
    start = time.monotonic()
    command = ['flux', *FLAGS, '--out-dir', str(ROOT / '.work'), *extra, str(path)]
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
        output = result.stdout + result.stderr
        code = result.returncode
    except subprocess.TimeoutExpired as e:
        output = 'TIMEOUT after 60s\n' + str(e.stderr)
        code = 124
    output = re.sub(r'\x1b\[[0-9;]*m', '', output)
    (ROOT / 'logs' / f'{path.stem}.{label}.txt').write_text(output)
    errors = len(re.findall(r'^error(?:\[.*?\])?: (?!aborting)', output, re.M))
    if code == 0:
        kind = 'accepted'
    elif any(x in output for x in ['internal flux error', 'internal compiler error', "thread 'rustc'", 'fixpoint crash']):
        kind = 'crash'
    elif code == 124:
        kind = 'timeout'
    elif 'unsupported' in output:
        kind = 'unsupported'
    elif re.search(r'error\[E(?!0999)\d+\]', output):
        kind = 'rust-error'
    elif 'error[E0999]' in output:
        kind = 'rejected'
    else:
        kind = 'tool-error'
    sites = [int(n) for n in re.findall(r'--> ' + re.escape(str(path)) + r':(\d+):', output)]
    return {'exit': code, 'errors': errors, 'kind': kind, 'seconds': round(time.monotonic()-start, 3), 'sites': sites, 'command': command}

def bad_functions(source):
    start = source.index('mod bad {')
    stop = source.index('#[cfg(test)]', start)
    for m in re.finditer(r'    pub fn (\w+)', source[start:stop]):
        begin = start + m.start()
        brace = source.index('{', begin)
        depth = 1
        end = brace + 1
        # The model bodies have balanced braces even inside their format strings.
        while depth:
            depth += (source[end] == '{') - (source[end] == '}')
            end += 1
        yield m[1], source.count('\n', 0, begin)+1, source.count('\n', 0, end)+1

def main():
    (ROOT / '.work').mkdir(exist_ok=True)
    (ROOT / 'logs').mkdir(exist_ok=True)
    paths = sorted(ROOT.glob('p*.rs'))
    prefixes = [x for x in sys.argv[1:] if not x.startswith('--')]
    if prefixes:
        paths = [p for p in paths if any(p.name.startswith(x) for x in prefixes)]
    def run(p):
        good = check(p, ['--cfg', 'flux_good'])
        bad = {}
        combined = None
        if '--good-only' not in sys.argv:
            combined = check(p, label='all')
            for name, begin, end in bad_functions(p.read_text()):
                result = check(p, ['--cfg', 'flux_bad', '--cfg', 'flux_one_bad', '--cfg', f'flux_bad_{name}'], 'bad.' + name)
                result['direct_diagnostics'] = sum(begin <= n <= end for n in result['sites'])
                result['rejection_scope'] = 'entry-body' if result['direct_diagnostics'] else 'dependency'
                bad[name] = result
        return p, {'good':good, 'combined':combined, 'bad':bad}
    records = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for p, row in pool.map(run, paths):
            records[p.name]=row
            n=sum(r['kind']=='rejected' for r in row['bad'].values())
            elapsed=row['good']['seconds'] + sum(r['seconds'] for r in row['bad'].values())
            if row['combined']: elapsed += row['combined']['seconds']
            print(f'{p.name[:3]}  good: {row["good"]["errors"]}  bad: {n}/{len(row["bad"])}  time: {elapsed:.3f}s',flush=True)
            if '--good-only' in sys.argv and row['good']['exit']:
                print((ROOT/'logs'/f'{p.stem}.good.txt').read_text()[:7000])
    name = 'results.json' if not prefixes and '--good-only' not in sys.argv else 'latest.json'
    (ROOT/'logs'/name).write_text(json.dumps(records,indent=2)+'\n')
    # Flux verification normally produces no binary, but remove metadata if it does.
    for p in (ROOT/'.work').glob('p*'):
        if p.is_file(): p.unlink()
    return 1 if any(row['good']['exit'] or any(x['kind'] != 'rejected' for x in row['bad'].values()) for row in records.values()) else 0
if __name__ == '__main__': sys.exit(main())
