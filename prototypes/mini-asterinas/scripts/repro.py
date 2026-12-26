#!/usr/bin/env python3
"""Boots a kernel once for each program in panics/repro and reports what stopped the machine.

usage: repro.py [--kernel ELF] [--dir DIR] [--expect-panic | --expect-ok] [NAME...]

Each program is process 1. It prints "SURVIVED" if the kernel is still running at its end.
A program may name a different boot command line in a line "// cmdline: ..." of its source.
"""
import argparse, glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = argparse.ArgumentParser()
p.add_argument('names', nargs='*'); p.add_argument('--dir', default='panics/repro')
p.add_argument('--kernel', default='target/osdk/mini-asterinas/mini-asterinas-osdk-bin.elf')
p.add_argument('--expect-panic', action='store_true'); p.add_argument('--expect-ok', action='store_true')
a = p.parse_args()
kvm = os.access('/dev/kvm', os.W_OK)
def one(source):
    name = os.path.basename(source)[:-2]; root = f'build/repro/{name}'
    subprocess.run(f'rm -rf {root} && mkdir -p {root}/root/dev {root}/root/tmp && gcc -static -O1 -w -pthread -o {root}/root/init {source}'
                   f' && cd {root}/root && find . | cpio -o -H newc --quiet > ../fs.cpio', shell=True, check=True)
    text0 = open(source).read()
    m = re.search(r'// cmdline: (.*)', text0)
    want = (re.search(r'// expect: (\S+)', text0) or [None, 'survived'])[1]
    log = f'{root}/log'
    try:
        code = subprocess.run(['qemu-system-x86_64', '-machine', 'q35,kernel-irqchip=split', '-cpu', 'Icelake-Server,+x2apic' if kvm else 'max', '-accel',
            'kvm' if kvm else 'tcg', '-m', '2G', '-smp', '1', '-nic', 'none', '-display', 'none', '-monitor', 'none', '-serial', f'file:{log}', '-no-reboot',
            '-device', 'isa-debug-exit,iobase=0xf4,iosize=0x04', '-kernel', a.kernel, '-initrd', f'{root}/fs.cpio', '-append', m.group(1) if m else 'init=/init'],
            stderr=subprocess.DEVNULL, timeout=30).returncode
    except subprocess.TimeoutExpired: code = 'hang'
    text = open(log, errors='replace').read()
    stop = re.search(r'(.*[Pp]anicked at.*|.*Uncaught panic.*|message: .*|.*Heap allocation error.*)', text)
    if 'SURVIVED' in text: verdict = 'survived'
    elif stop: verdict = 'PANIC'
    elif code == 65 or 'boot failed' in text: verdict = 'clean-fail'
    elif code == 0: verdict = 'RESET' # a triple fault: the machine restarts without a message
    else: verdict = f'no verdict (exit {code})'
    ok = (verdict == want) or (want == 'ok' and verdict in ('survived', 'clean-fail'))
    detail = '' if ok and verdict != 'PANIC' else (stop.group(1) if stop else text[-200:]).strip()[:200]
    return name, verdict, ('' if ok else f'(wanted {want}) ') + detail
sources = [s for s in sorted(glob.glob(a.dir + '/*.c')) if not a.names or os.path.basename(s)[:-2] in a.names]
with ThreadPoolExecutor(3) as pool: results = list(pool.map(one, sources))
for r in results: print(f'{r[0]:28} {r[1]:10} {r[2]}')
if a.expect_panic: sys.exit(any(r[1] not in ('PANIC', 'RESET') for r in results))
if a.expect_ok:
    bad = [r for r in results if r[1] in ('PANIC', 'RESET') or r[2].startswith('(wanted')]
    sys.exit(bool(bad))
