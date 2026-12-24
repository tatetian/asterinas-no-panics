#!/usr/bin/env python3
"""Refinement-layer probes: does Flux accept a program that panics?

For each probe: (1) check with Flux in refinement mode and in no-panic mode;
(2) compile with plain rustc (release settings: overflow checks and debug assertions off)
and run `bad()`; exit status 101 means the program panicked.
A probe is a GAP when Flux reports no error and the program panics.
"""
import json, pathlib, re, subprocess, sys
D = pathlib.Path(__file__).resolve().parent
W = D / '.work'; W.mkdir(exist_ok=True)
(D / 'logs').mkdir(exist_ok=True)
TC = '+nightly-2026-11-23'
def flux(p, mode):
    flags = ['-Fcheck-overflow=lazy', '-Fcatch-bugs', '-Ffixpoint-timeout=20'] + (['-Fno-panic'] if mode == 'no-panic' else [])
    r = subprocess.run(['flux', '--edition=2021', '--crate-type=lib', '--crate-name=probe', '--cfg', 'flux', '-Adead_code', '-Aunused',
                        *flags, '--out-dir', str(W), str(p)], capture_output=True, text=True, timeout=180)
    out = re.sub(r'\x1b\[[0-9;]*m', '', r.stdout + r.stderr)
    (D / 'logs' / f'{p.stem}.{mode}.log').write_text(out)
    errs = re.findall(r'^error(?:\[.*?\])?: (?!aborting)(.*)$', out, re.M)
    crash = any(x in out for x in ['internal flux error', 'internal compiler error', "thread 'rustc'", 'fixpoint crash'])
    return dict(exit=r.returncode, errors=len(errs), first=(errs[0][:110] if errs else ''), crash=crash)
def runtime(p):
    main = W / f'{p.stem}_main.rs'
    main.write_text(f'#![allow(dead_code, unused)]\n#[path = "{p}"]\nmod probe;\nfn main() {{ probe::bad(); }}\n')
    exe = W / p.stem
    c = subprocess.run(['rustc', TC, '--edition=2021', '-Copt-level=1', '-Coverflow-checks=off', '-Cdebug-assertions=off', '-o', str(exe), str(main)], capture_output=True, text=True)
    if c.returncode: return dict(compiled=False, note=c.stderr[-300:])
    r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
    msg = re.search(r"panicked at [^\n]*\n([^\n]*)", r.stderr)
    (D / 'logs' / f'{p.stem}.runtime.log').write_text(r.stderr)
    return dict(compiled=True, exit=r.returncode, panicked=(r.returncode == 101), message=(msg.group(1)[:90] if msg else ''))
res = {}
for p in sorted(D.glob('p*.rs')):
    res[p.stem] = dict(refine=flux(p, 'refine'), no_panic=flux(p, 'no-panic'), runtime=runtime(p))
(D / 'results.json').write_text(json.dumps(res, indent=1))
def verdict(f, rt):
    if f['crash']: return 'tool crash'
    if f['errors'] == 0 and f['exit'] == 0: return 'ACCEPTED' + (' — GAP' if rt.get('panicked') else '')
    return 'rejected'
rows = ['| Probe | Runs and panics? | Flux, refinement checking only | Flux, no-panic mode |', '|---|---|---|---|']
for k, v in res.items():
    rt = v['runtime']
    rows.append(f"| `{k}` | {'yes: ' + rt.get('message','') if rt.get('panicked') else ('no' if rt.get('compiled') else 'did not compile')} | {verdict(v['refine'], rt)} | {verdict(v['no_panic'], rt)} |")
(D / 'results.md').write_text('\n'.join(rows) + '\n')
print('\n'.join(rows))
