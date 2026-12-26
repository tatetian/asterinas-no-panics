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
p.add_argument('--out', default=None); p.add_argument('--timeout', type=int, default=20)
a = p.parse_args()
tree = os.path.abspath(a.tree); out = a.out or f'{tree}/flux-logs'; os.makedirs(out, exist_ok=True)
env = dict(os.environ, FLUX_SYSROOT=os.environ.get('FLUX_SYSROOT','/root/.flux-patched/sysroot'), CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',
    CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem', VDSO_LIBRARY_DIR='/root/linux_vdso', CARGO_NET_OFFLINE='true', CARGO_INCREMENTAL='0',
    RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -C debug-assertions=off -C overflow-checks=off')
GROUPS = {'vm': ['vm'], 'process': ['process/mod.rs'], 'elf': ['process/elf.rs'], 'signal': ['signal.rs'], 'sysfiles': ['syscall/files.rs'],
          'syscall': ['syscall/mod.rs', 'syscall/misc.rs'], 'fs': ['fs/mod.rs', 'fs/file.rs', 'fs/cpio.rs'], 'fs2': ['fs/proc.rs', 'fs/stream.rs', 'fs/locks.rs'],
          'rest': ['time.rs', 'futex.rs', 'sched.rs', 'wait.rs', 'lib.rs', 'error.rs', 'abi.rs', 'prelude.rs']}
def run(name, patterns, jobs):
    target = f'{tree}/target-flux' + ('' if name == 'full' else f'-{name}')
    if not os.path.exists(target) and os.path.exists(f'{tree}/target-flux'):
        subprocess.run(['cp', '-r', f'{tree}/target-flux', target])
    # Filter kernel bodies, but always include the contract crates' metadata.
    # The full run deliberately has no include filter at all.
    includes = patterns + ['specs/**'] if patterns else []
    flags = f'-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout={a.timeout}' + ''.join(f' -Finclude=glob:**/{x}' for x in includes)
    log = f'{out}/{name}.log'
    e = dict(env, FLUXFLAGS=flags, CARGO_TARGET_DIR=target)
    os.utime(f'{tree}/kernel/src/lib.rs')
    with open(log, 'w') as f:
        code = subprocess.run(['cargo', '+nightly-2026-11-23', 'flux', 'check', '-p', 'mini-asterinas', f'-j{jobs}', '--target',
                               'x86_64-unknown-none', '--message-format', 'short'], cwd=f'{tree}/kernel', env=e, stdout=f, stderr=subprocess.STDOUT).returncode
    text = open(log, errors='replace').read()
    kernel_log = text.rsplit('Checking mini-asterinas', 1)[-1] if 'Checking mini-asterinas' in text else ''
    counts = re.findall(r'Functions checked:\s+(\d+)', kernel_log)
    errs = re.findall(r'^(\S+?):(\d+):(\d+): error(?:\[E\d+\])?: (.*)$', text, re.M)
    # Some compiler failures have no source span. Keep them in the inventory too.
    errs += [('<flux>', '0', '0', msg) for msg in re.findall(r'^error: (internal (?:compiler|flux) error:.*)$', text, re.M)]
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
sys.exit(2 if bad else bool(errors))
