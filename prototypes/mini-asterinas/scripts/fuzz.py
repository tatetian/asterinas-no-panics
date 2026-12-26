#!/usr/bin/env python3
"""Runs the random system-call tester (tests/fuzz.c) on several virtual machines.

usage: fuzz.py [--kernel ELF] [--seeds N] [--first N] [--calls N] [--machines N] [--trace] [--out FILE]

Every machine works through its own range of seeds. When the kernel panics, the seed and the panic
are recorded and a new machine continues with the next seed. Prints the distinct panics.
"""
import argparse, collections, json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = argparse.ArgumentParser()
p.add_argument('--kernel', default='target/osdk/mini-asterinas/mini-asterinas-osdk-bin.elf')
p.add_argument('--seeds', type=int, default=2000)
p.add_argument('--first', type=int, default=1)
p.add_argument('--calls', type=int, default=300)
p.add_argument('--machines', type=int, default=4)
p.add_argument('--trace', action='store_true')
p.add_argument('--out')
a = p.parse_args()
os.makedirs('build/fuzz-root', exist_ok=True); os.makedirs('build/logs', exist_ok=True)
subprocess.run('gcc -static -O1 -w -o build/fuzz-root/init tests/fuzz.c && mkdir -p build/fuzz-root/dev build/fuzz-root/tmp'
               ' && cd build/fuzz-root && find . | cpio -o -H newc --quiet > ../fuzz.cpio', shell=True, check=True)
kvm = os.access('/dev/kvm', os.W_OK)

def machine(k):
    first = a.first + k * a.seeds // a.machines
    end = a.first + (k + 1) * a.seeds // a.machines
    found, odd = [], []
    while first < end:
        log = f'build/logs/fuzz-{k}.log'
        extra = ' trace' if a.trace else ''
        cmd = ['qemu-system-x86_64', '-machine', 'q35,kernel-irqchip=split', '-cpu', 'Icelake-Server,+x2apic' if kvm else 'max',
               '-accel', 'kvm' if kvm else 'tcg', '-m', '2G', '-smp', '1', '-nic', 'none', '-display', 'none',
               '-monitor', 'none', '-serial', f'file:{log}', '-no-reboot', '-device', 'isa-debug-exit,iobase=0xf4,iosize=0x04',
               '-kernel', a.kernel, '-initrd', 'build/fuzz.cpio', '-append', f'init=/init -- {first} {end - first} {a.calls}{extra}']
        try:
            subprocess.run(cmd, stderr=subprocess.DEVNULL, timeout=60 + (end - first) // 2)
            hung = False
        except subprocess.TimeoutExpired:
            hung = True
        text = open(log, errors='replace').read()
        seeds = [int(s) for s in re.findall(r'^@@SEED (\d+)', text, re.M)]
        if '@@DONE' in text:
            break
        seed = seeds[-1] if seeds else first
        panic = re.search(r'.*[Pp]anicked at.*\n?.*|.*Uncaught panic.*\n?.*|Non-resettable panic[^\n]*\n[^\n]*|.*Heap allocation error.*', text)
        if panic:
            found.append((seed, panic.group(0).strip()))
        else:
            odd.append((seed, 'hang' if hung else 'stopped: ' + text[-200:]))
        first = seed + 1
    return found, odd, open(f'build/logs/fuzz-{k}.log', errors='replace').read().count('@@STUCK')

t = time.time()
with ThreadPoolExecutor(a.machines) as pool:
    results = list(pool.map(machine, range(a.machines)))
panics = collections.defaultdict(list)
for found, _, _ in results:
    for seed, message in found:
        panics[message].append(seed)
for message, seeds in sorted(panics.items(), key=lambda x: -len(x[1])):
    print(f'{len(seeds):4} x  {message[:260]!r}  first seed {min(seeds)}')
for _, odd, _ in results:
    for item in odd:
        print('ODD', item)
print(f'{a.seeds} seeds of {a.calls} calls: {sum(map(len, panics.values()))} crashes, {len(panics)} distinct, {time.time()-t:.0f} s')
if a.out:
    json.dump({'seeds': a.seeds, 'first': a.first, 'calls': a.calls, 'panics': panics,
               'odd': [o for _, odd, _ in results for o in odd]}, open(a.out, 'w'), indent=1)
