#!/usr/bin/env python3
"""minicheck.py <tree> [--full] [--only PATTERN...] [--out DIR] [--timeout SECONDS]

Checks the mini-asterinas crate of a tree with Flux, release settings.
Default: one run per source file group, in parallel, each with its own target directory (fast; for
working on a proof). A filtered run trusts what it leaves out, so the result that counts is --full:
one run over the whole crate, no filter.
Exit code 0 only if every run really checked the crate and reported no error.
"""
import argparse, collections, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
p = argparse.ArgumentParser()
p.add_argument('tree'); p.add_argument('--full', action='store_true'); p.add_argument('--only', nargs='*')
p.add_argument('--out', default=None); p.add_argument('--timeout', type=int, default=120)
p.add_argument('--expect', default=None, help='list of the lines that are known to be open; the run succeeds if exactly these are reported')
a = p.parse_args()
tree = os.path.abspath(a.tree); out = a.out or f'{tree}/flux-logs'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, FLUX_SYSROOT=os.environ.get('FLUX_SYSROOT','/root/.flux-patched3/sysroot'), CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',
    CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem', VDSO_LIBRARY_DIR='/root/linux_vdso', CARGO_NET_OFFLINE='true', CARGO_INCREMENTAL='0',
    RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -C debug-assertions=off -C overflow-checks=off')
GROUPS = {'vm': ['vm'], 'process': ['process/mod.rs'], 'elf': ['process/elf.rs'], 'signal': ['signal.rs'], 'sysfiles': ['syscall/files.rs'],
          'syscall': ['syscall/mod.rs', 'syscall/misc.rs'], 'fs': ['fs/mod.rs', 'fs/file.rs', 'fs/cpio.rs'], 'fs2': ['fs/proc.rs', 'fs/stream.rs', 'fs/locks.rs'],
          'rest': ['time.rs', 'futex.rs', 'sched.rs', 'wait.rs', 'lib.rs', 'error.rs', 'abi.rs', 'prelude.rs']}
def reap():
    """A query that hits the time limit can leave its solver process running. Such a process
    has lost its parent; it would slow down every later check and cause more time limits."""
    z3 = os.path.realpath(env['FLUX_SYSROOT'] + '/bin/z3')
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            if os.path.realpath(f'/proc/{pid}/exe') == z3 and open(f'/proc/{pid}/stat').read().rsplit(')', 1)[1].split()[1] == '1':
                os.kill(int(pid), 9)
        except OSError:
            pass
def run(name, patterns, jobs):
    target = f'{tree}/target-flux' + ('' if name == 'full' else f'-{name}')
    if not os.path.exists(target) and os.path.exists(f'{tree}/target-flux'):
        subprocess.run(['cp', '-r', f'{tree}/target-flux', target])
    # Filter kernel bodies, but always include the contract crates' metadata.
    # The full run deliberately has no include filter at all.
    includes = patterns + ['specs/**'] if patterns else []
    flags = f'-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout={a.timeout} '+os.environ.get('FLUX_EXTRA','') + ''.join(f' -Finclude=glob:**/{x}' for x in includes)
    log = f'{out}/{name}.log'
    e = dict(env, FLUXFLAGS=flags, CARGO_TARGET_DIR=target)
    os.utime(f'{tree}/kernel/src/lib.rs')
    with open(log, 'w') as f:
        code = subprocess.run(['cargo', '+nightly-2026-11-23', 'flux', 'check', '-p', 'mini-asterinas', f'-j{jobs}', '--target',
                               'x86_64-unknown-none', '--message-format', 'short'], cwd=f'{tree}/kernel', env=e, stdout=f, stderr=subprocess.STDOUT).returncode
    reap()
    text = open(log, errors='replace').read()
    kernel_log = text.rsplit('Checking mini-asterinas', 1)[-1] if 'Checking mini-asterinas' in text else ''
    counts = re.findall(r'Functions checked:\s+(\d+)', kernel_log)
    errs = re.findall(r'^(\S+?):(\d+):(\d+): error(?:\[E\d+\])?: (.*)$', text, re.M)
    # Some compiler failures have no source span. Keep them in the inventory too.
    errs += [('<flux>', '0', '0', msg) for msg in re.findall(r'^error: (internal (?:compiler|flux) error:.*)$', text, re.M)]
    # A failed postcondition is printed without a position. It is a report like any other.
    errs += [('<no position>', '0', str(i), msg) for i, msg in enumerate(re.findall(r'^error\[E\d+\]: (.*)$', text, re.M))]
    done = bool(counts) and (code == 0 or bool(errs))
    return name, code, done, int(counts[-1]) if counts else 0, errs, text
t = time.time()
if a.full: work = [('full', [], 6)]
else:
    work = [(n, [f'kernel/src/{g}/**' if '.' not in g else f'kernel/src/{g}' for g in gs], 2) for n, gs in GROUPS.items()]
    if a.only: work = [w for w in work if w[0] in a.only]
    if not os.path.exists(f'{tree}/target-flux'): run('full', ['kernel/src/abi.rs'], 6)
with ThreadPoolExecutor(1 if a.full else 5) as pool: results = list(pool.map(lambda w: run(*w), work))
errors = {}; bad = False
for name, code, done, count, errs, text in results:
    if not done: bad = True; print(f'!! {name}: NOT CHECKED (exit {code}), see {out}/{name}.log'); continue
    print(f'{name}: {count} functions, {len(errs)} reports')
    for e in errs: errors[e] = 1
with open(f'{out}/reports.txt', 'w') as f:
    for e in sorted(errors, key=lambda e: (e[0], int(e[1]), int(e[2]))): f.write(f'{e[0]}:{e[1]}:{e[2]}: {e[3]}\n')
print(f'{"INCOMPLETE" if bad else "total"}: {len(errors)} distinct reports, {time.time()-t:.0f} s; see {out}/reports.txt')
if a.expect and not bad:
    # Compare by file and source text, so that the list survives edits that move lines.
    def text(f, l):
        try: return open(f'{tree}/{f}').read().split('\n')[int(l) - 1].strip()
        except (OSError, IndexError): return ''
    slow = sorted({(e[0], e[1]) for e in errors if 'timed out' in e[3]})
    for f, l in slow: print(f'TIME LIMIT  {f}:{l}: the solver gave up on this function, so nothing is known about it; raise --timeout')
    got = {}
    for e in errors:
        if 'fixpoint query timed out' in e[3]: continue
        got[(e[0].replace('kernel/src/', '', 1), text(e[0], e[1]))] = got.get((e[0].replace('kernel/src/', '', 1), text(e[0], e[1])), 0) + 1
    want = {}
    for line in open(a.expect):
        if line.startswith('#') or not line.strip(): continue
        f, cls, n, src = line.rstrip('\n').split('\t', 3); want[(f, src)] = (cls, int(n))
    new = sorted(k for k in got if k not in want); closed = sorted(k for k in want if k not in got)
    classes = {}
    for k in want:
        if k in got: classes[want[k][0][0]] = classes.get(want[k][0][0], 0) + 1
    print(f'open lines as expected: {sum(classes.values())} (tool limits {classes.get("T", 0)}, proof limits {classes.get("P", 0)})')
    for f, src in new: print(f'NOT EXPECTED  {f}: {src[:110]}')
    for f, src in closed: print(f'no longer reported  {f}: {src[:110]}')
    sys.exit(2 if slow else 1 if new or closed else 0)
sys.exit(2 if bad else bool(errors))
