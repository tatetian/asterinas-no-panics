#!/usr/bin/env python3
"""Copies the LTP tests named in a list, with the shared libraries they need, into an initramfs.

usage: select_ltp.py <LTP installation> <list of test names> <initramfs directory>
"""
import os, re, shutil, subprocess, sys

ltp, listing, root = sys.argv[1:]
wanted = [l.split()[0] for l in open(listing) if l.strip() and not l.startswith('#')]
commands = {}
for line in open(f'{ltp}/runtest/syscalls'):
    parts = line.split()
    if parts and not line.startswith('#'):
        commands[parts[0]] = parts[1:]
libraries, lines, copied = set(), [], set()

def copy(program):
    source = f'{ltp}/testcases/bin/{program}'
    if program in copied or not os.path.exists(source):
        return os.path.exists(source)
    copied.add(program)
    shutil.copy(source, f'{root}/ltp/testcases/bin/')
    out = subprocess.run(['ldd', source], capture_output=True, text=True).stdout
    libraries.update(re.findall(r'(/nix/store/\S+)(?= \()', out))
    libraries.update(re.findall(r'(/nix/store/\S+) =>', out))
    return True

for name in wanted:
    command = commands.get(name)
    if not command or not copy(command[0]):
        print('not runnable:', name, command)
        continue
    # Some tests run a helper named <test>_child, <test>_helper and so on.
    for other in os.listdir(f'{ltp}/testcases/bin'):
        if other.startswith((command[0] + '_', re.sub(r'\d+$', '', command[0]) + '_child',
                             re.sub(r'\d+$', '', command[0]) + '_helper')):
            copy(other)
    lines.append(f'{name} 20 /tmp /ltp/testcases/bin/{" ".join(command)}')
for library in sorted(libraries):
    target = root + library
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copy(library, target)
open(f'{root}/etc/ltp.list', 'w').write('\n'.join(lines) + '\n')
print(f'{len(lines)} LTP tests, {len(copied)} programs, {len(libraries)} libraries')
