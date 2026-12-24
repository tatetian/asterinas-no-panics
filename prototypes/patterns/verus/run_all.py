#!/usr/bin/env python3
"""Reproduce proofs, isolate each negative, and run release-mode Rust witnesses.
Expected unsupported cases are reported, not counted as proved panic rejection.
Exit 1 for an unexpected verification result, accepted negative, or runtime failure.
All generated files stay under this directory; test executables are deleted.
"""
from pathlib import Path
import json, os, re, subprocess, time, sys
ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'logs'
LOG.mkdir(exist_ok=True)
VERUS = os.environ.get('VERUS', '/root/no-panic-tools/verus/verus-x86-linux/verus')
BASE = [VERUS, '--crate-type=lib', '--edition=2024']
UNSUPPORTED = {'05','06','07','08','09','10','11','19','20'}
TRUSTED = {'04','17','18'}

def run(command, log):
    t = time.monotonic()
    try:
        p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=90)
        code, output = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        code, output = 124, 'TIMEOUT\n'
    elapsed = round(time.monotonic() - t, 3)
    (LOG / (log + '.log')).write_text('$ ' + ' '.join(map(str, command)) + '\n' + output)
    m = re.search(r'verification results:: (\d+) verified, (\d+) errors', output)
    if code == 0:
        status = 'VERIFIED' if m and int(m[1]) > 0 else 'EMPTY' if m else 'OK'
    elif m and int(m[2]) > 0:
        status = 'REJECTED'
    elif 'borrow' in output and ('E0502' in output or 'E0382' in output):
        status = 'BORROW_REJECTED'
    elif 'not supported' in output or 'not declared to Verus' in output or 'static` item' in output or 'cannot use the default implementation' in output:
        status = 'UNSUPPORTED'
    else:
        status = 'FRONTEND_ERROR'
    return dict(status=status, seconds=elapsed, exit=code, log=log+'.log', verified=int(m[1]) if m else 0)

results=[]; problems=[]
for p in sorted(ROOT.glob('p[0-9][0-9]_*.rs')):
    number=p.name[1:3]
    good=run(BASE+[str(p)],p.stem+'.good')
    expected = 'UNSUPPORTED' if number in UNSUPPORTED else 'VERIFIED'
    if good['status'] != expected: problems.append(p.name+': good '+good['status'])
    audit=None
    if number not in UNSUPPORTED|TRUSTED:
        audit=run(BASE+['--no-cheating',str(p)],p.stem+'.no-cheating')
        if audit['status']!='VERIFIED':problems.append(p.name+': no-cheating '+audit['status'])
    bad=[]
    names=re.findall(r'#\[cfg\(any\(test, bad_all, bad_(\w+)\)\)\]',p.read_text())
    names = [name for name in dict.fromkeys(names) if name != 'case']
    for name in names:
        r=run(BASE+['--cfg','bad_case','--cfg','bad_only','--cfg','bad_'+name,str(p)],p.stem+'.bad.'+name)
        r['function']=name;bad.append(r)
        if r['exit']==0:problems.append(p.name+' ACCEPTED BAD '+name)
        if number not in UNSUPPORTED and r['status']!='REJECTED':problems.append(p.name+' bad '+name+' '+r['status'])
    # Compile the ACTUAL annotated file, with annotations conditionally absent;
    # no vstd dependencies, erasure stubs, or separate alternate exec body.
    binary=LOG/(p.stem+'.test-bin')
    compile_r=run(['rustc','+1.100.1','--edition=2024','--test','-C','opt-level=3','-C','overflow-checks=off',str(p),'-o',str(binary)],p.stem+'.rustc')
    tests=run([str(binary)],p.stem+'.runtime') if compile_r['exit']==0 else None
    if binary.exists():binary.unlink()
    if tests is None or tests['exit']!=0:problems.append(p.name+': Rust/runtime failure')
    row=dict(file=p.name,good=good,bad=bad,no_cheating=audit,rustc=compile_r,runtime=tests)
    results.append(row)
    counts={s:sum(x['status']==s for x in bad) for s in sorted({x['status'] for x in bad})}
    print(f'{p.name}: good={good["status"]} ({good["seconds"]:.3f}s); bad={counts}; rustc/release-tests={"PASS" if tests and tests["exit"]==0 else "FAIL"}',flush=True)
(ROOT/'logs'/'results.json').write_text(json.dumps(results,indent=2)+'\n')
# Supplementary encodings have separate negatives, never substituted for originals.
enc=[]
for p in sorted((ROOT/'encodings').glob('*.rs')):
    good=run(BASE+[str(p)],p.stem+'.encoding.good')
    if good['status']!='VERIFIED':problems.append(p.name+' encoding '+good['status'])
    bad=[]
    for case in re.findall(r'#\[cfg\((bad_\w+)\)\]',p.read_text()):
        result=run(BASE+['--cfg',case,str(p)],p.stem+'.encoding.'+case)
        result['case']=case;bad.append(result)
        if result['exit']==0:problems.append(p.name+' encoding accepted '+case)
    enc.append(dict(file=p.name,good=good,bad=bad))
    print(f'encodings/{p.name}: good={good["status"]} ({good["seconds"]:.3f}s); bad={[b["status"] for b in bad]}',flush=True)
(LOG/'encodings.json').write_text(json.dumps(enc,indent=2)+'\n')
probe=run(['python3',str(ROOT/'probes/run.py')],'semantics-run')
if probe['exit']!=0: problems.append('semantics runner failed')
(LOG/'problems.json').write_text(json.dumps(problems,indent=2)+'\n')
if problems:
    print('\nUnexpected results:\n'+'\n'.join(problems),file=sys.stderr)
    sys.exit(1)
