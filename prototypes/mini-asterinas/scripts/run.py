#!/usr/bin/env python3
"""Boots MiniAsterinas under QEMU and runs a test suite, split over several virtual machines.

usage: run.py <regression|ltp> [--shards N] [--filter NAME] [--accel kvm|tcg] [--timeout S]
              [--expect FILE] [-v]

Each virtual machine gets its own share of the tests and has no disk. If a machine stops early
(for example, because the kernel panicked), the test that was running is reported as "crash" and
the remaining tests of the share are run in a new machine, so that one crash hides nothing.
Logs are kept in build/logs/.
"""
import argparse, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
args = argparse.ArgumentParser()
args.add_argument('suite')
args.add_argument('--shards', type=int, default=4)
args.add_argument('--filter')
args.add_argument('--accel', default='kvm' if os.access('/dev/kvm', os.W_OK) else 'tcg')
args.add_argument('--timeout', type=int, default=300)
args.add_argument('--expect', help='file with the tests that must pass')
args.add_argument('--kernel', default='target/osdk/mini-asterinas/mini-asterinas-osdk-bin.elf')
args.add_argument('-v', action='store_true', help='print the serial output')
args = args.parse_args()
qemu = os.environ.get('QEMU', 'qemu-system-x86_64')
cpu = 'Icelake-Server,+x2apic' if args.accel == 'kvm' else 'max'
os.makedirs('build/logs', exist_ok=True)

def boot(tag, init_args):
    log = f'build/logs/{args.suite}-{tag}.log'
    command = [qemu, '-machine', 'q35,kernel-irqchip=split', '-cpu', cpu, '-accel', args.accel,
               '-m', '2G', '-smp', '1', '-nic', 'none', '-display', 'none', '-monitor', 'none',
               '-serial', f'file:{log}', '-no-reboot', '-device',
               'isa-debug-exit,iobase=0xf4,iosize=0x04', '-kernel', args.kernel,
               '-initrd', f'build/{args.suite}.cpio', '-append', f'init=/init -- {init_args}']
    try:
        code = subprocess.run(command, stderr=subprocess.DEVNULL, timeout=args.timeout).returncode
    except subprocess.TimeoutExpired:
        code = 'timeout'
    return code, open(log, errors='replace').read()

def names():
    return [l.split()[0] for l in open(f'build/{args.suite}/etc/{args.suite}.list')]

def run_shard(shard):
    results, attempt = {}, 0
    share = [args.filter] if args.filter else names()[shard::args.shards]
    code, text = boot(f'{shard}', f'{args.suite} {shard} {args.shards} {args.filter or ""}')
    texts = [text]
    while True:
        results.update(re.findall(r'^@@RESULT (\S+) (\S+)', text, re.M))
        started = re.findall(r'^@@START (\S+)', text, re.M)
        if '@@DONE' in text:
            return results, texts
        if started and started[-1] not in results:
            results[started[-1]] = 'crash'
        elif not started:
            for name in share:
                results.setdefault(name, 'no boot')
            return results, texts
        # Run what is left one test at a time.
        for name in [n for n in share if n not in results]:
            attempt += 1
            code, text = boot(f'{shard}-{attempt}', f'{args.suite} 0 1 {name}')
            texts.append(text)
            found = dict(re.findall(r'^@@RESULT (\S+) (\S+)', text, re.M))
            results[name] = found.get(name, 'crash')
        return results, texts

begin = time.time()
if args.filter:
    args.shards = 1
with ThreadPoolExecutor(args.shards) as pool:
    done = list(pool.map(run_shard, range(args.shards)))
results = {}
for shard_results, texts in done:
    results.update(shard_results)
    if args.v:
        print('\n'.join(texts))
order = {n: i for i, n in enumerate(names())}
# LTP reports "not applicable in this environment" with exit code 32.
passed = sorted((n for n, r in results.items() if r == '0'), key=order.get)
skipped = [n for n, r in results.items() if args.suite == 'ltp' and r == '32']
failed = {n: r for n, r in results.items() if n not in passed and n not in skipped}
for name in sorted(failed, key=order.get):
    print(f'FAIL {name}: {failed[name]}')
panics = [m for _, texts in done for t in texts for m in re.findall(r'.*panicked at.*|.*Uncaught panic.*|.*non-unwinding.*', t)]
for line in dict.fromkeys(panics):
    print('PANIC', line.strip()[:300])
open(f'build/{args.suite}.passed', 'w').write('\n'.join(passed) + '\n')
print(f'{args.suite}: {len(passed)} passed, {len(failed)} failed, {len(skipped)} skipped '
      f'in {time.time() - begin:.1f} s')
if args.expect:
    expected = [l.strip() for l in open(args.expect) if l.strip() and not l.startswith('#')]
    missing = [n for n in expected if n not in passed]
    print(f'expected to pass: {len(expected)}; regressions: {missing or "none"}')
    sys.exit(bool(missing or panics))
