#!/usr/bin/env python3
"""Compare two ELF images section by section (allocated sections only)."""
import hashlib, struct, sys

def sections(path):
    b = open(path, "rb").read()
    assert b[:4] == b"\x7fELF" and b[4] == 2
    shoff, = struct.unpack_from("<Q", b, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", b, 0x3A)
    hdrs = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shentsize) for i in range(shnum)]
    stroff = hdrs[shstrndx][4]
    out = {}
    for name, typ, flags, addr, off, size, *_ in hdrs:
        n = b[stroff + name: b.index(b"\0", stroff + name)].decode()
        if typ == 8 or not n:            # NOBITS
            continue
        out[n] = (flags, b[off:off + size])
    return out

a, b = sections(sys.argv[1]), sections(sys.argv[2])
print(f"| Section | Size A | Size B | Identical | Differing bytes |\n|---|---:|---:|---|---:|")
for n in a:
    if n not in b:
        print(f"| `{n}` | {len(a[n][1])} | — | no | |"); continue
    da, db = a[n][1], b[n][1]
    alloc = bool(a[n][0] & 2)
    if not alloc and not n.startswith(".debug") and n not in (".symtab", ".strtab"):
        continue
    same = da == db
    diff = "" if same else (sum(x != y for x, y in zip(da, db)) if len(da) == len(db) else "size differs")
    print(f"| `{n}` | {len(da):,} | {len(db):,} | {'yes' if same else '**no**'} | {diff} |")
print("whole file identical:", open(sys.argv[1], 'rb').read() == open(sys.argv[2], 'rb').read())
