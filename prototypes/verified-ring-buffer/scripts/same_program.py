#!/usr/bin/env python3
"""Compares two MIR dumps of the same crate, one from the Flux driver (`--cfg flux`) and
one from the plain compiler, after removing differences in how paths are printed.

Usage: same_program.py <with-flux.mir> <plain.mir>

The Flux driver prints full paths (`core::option::Option`), the plain compiler trimmed
ones (`Option`), and the two compilations number constant allocations differently.
Module prefixes are removed and allocations renumbered before comparing, function by
function. Exit status 0 means every function body is the same.
"""
import hashlib, re, sys

def norm(text):
    # drop leading module segments: `alloc::sync::Arc` -> `Arc`, `core::mem::size_of::<T>`
    # -> `size_of::<T>`; the last segment before generic arguments is the item's name
    return re.sub(r"(?<![\w>:])(?:[a-z_][a-z0-9_]*::)+(?=[A-Za-z_\[(]|<impl)", "", text)

def bodies(path):
    text = norm(open(path).read())
    out = {}
    for chunk in re.split(r"\n(?=(?:fn|const|static|promoted) )", "\n" + text):
        chunk = chunk.strip("\n")
        if chunk:
            # constant allocations are numbered per compilation: renumber by first use
            ids = {}
            chunk = re.sub(r"\balloc(\d+)\b",
                           lambda m: "alloc#%d" % ids.setdefault(m.group(1), len(ids)), chunk)
            out[chunk.split("\n")[0]] = hashlib.sha256(chunk.encode()).hexdigest()
    return out

a, b = bodies(sys.argv[1]), bodies(sys.argv[2])
only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
diff = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
print(f"bodies: {len(a)} with the verifier's cfg, {len(b)} without")
print(f"only with: {len(only_a)}; only without: {len(only_b)}; different: {len(diff)}")
for k in only_a + only_b + diff:
    print("  ", k[:160])
sys.exit(1 if only_a or only_b or diff else 0)
