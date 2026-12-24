#!/usr/bin/env python3
"""Mechanical mutants of the ring-buffer crate, each checked by Flux.

Usage: mutants.py <tree> <flux-runner> <out-dir>

<tree> is a throw-away copy of the experiment tree; its `kernel/libs/ring-buffer/src/lib.rs`
is overwritten for each mutant and restored at the end. <flux-runner> is a script that
takes a log path, runs Flux on the crate, and prints the number of Flux diagnostics.

Mutation operators (one mutant per match):
  code   relational operators, `+`/`-`, off-by-one on `- 1`, dropped `.min(..)`/`.max(..)`,
         changed mask, slice bounds moved by one, swapped atomic orderings
  annot  each `cfg_attr(flux, ..)` attribute dropped; inside an attribute, relational
         operators changed and parts of the conditions removed

A mutant is KILLED if Flux reports a diagnostic, INVALID if it does not compile, and
SURVIVED otherwise. Survivors are not failures by themselves: a mutant that cannot panic
ought to survive. They are listed for a person to judge.
"""
import json, pathlib, re, subprocess, sys

tree, runner, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
src = tree / "kernel/libs/ring-buffer/src/lib.rs"
orig = src.read_text()
lines = orig.split("\n")
out.mkdir(parents=True, exist_ok=True)

def is_code(l):
    t = l.strip()
    return t and not t.startswith("//") and not t.startswith("#") and not t.startswith("*")

CODE_OPS = [
    (r" < ", " <= "), (r" <= ", " < "), (r" > ", " >= "), (r" >= ", " > "),
    (r" == 0", " != 0"),
    (r" \+ ", " - "), (r" - ", " + "),
    (r"\(self\.capacity - 1\)", "self.capacity"), (r" - 1\)", " - 0)"),
    (r"\.min\(self\.capacity\)", ""), (r"\.min\(available\)", ""), (r"\.min\(free_len\)", ""),
    (r"\.min\(len\)", ""), (r"\.max\(1\)", ""),
    (r"counter\.0 & ", "counter.0 | "), (r"rb\.offset_of\((tail|head)\)", "rb.capacity"),
    (r"rb\.offset_of\((tail|head)\)", "0"),
    (r"\[\.\.rb\.capacity - offset\]", "[..rb.capacity - offset + 1]"),
    (r"\[rb\.capacity - offset\.\.\]", "[rb.capacity - offset - 1..]"),
    (r"write_slice\(0, ", "write_slice(1, "), (r"read_slice\(0, ", "read_slice(1, "),
    (r"offset \* size_of::<T>\(\)", "offset * size_of::<T>() + 1"),
    (r"\.div_ceil\(PAGE_SIZE\)", " / PAGE_SIZE"),
    (r"Ordering::Release", "Ordering::Acquire"), (r"Ordering::Acquire", "Ordering::Release"),
    (r"^\s*assert!\(nbytes <= Self::MAX_NBYTES.*$", ""),
]
ANNOT_OPS = [
    (r"cap > 0", "cap >= 0"),
    (r"cap \* T::size_of\(\) <= n", "(cap - 1) * T::size_of() <= n"),
    (r"usize\{v: v <= cap\}", "usize"),
    (r"rb_specs::core_specs::is_pow2\(capacity\) && ", ""),
    (r" && capacity \* item_size <= 0x7FFF_FFFF_FFFF_F000", ""),
    (r"<= 0x7FFF_FFFF_FFFF_F000$", "<= 0x7FFF_FFFF_FFFF_FFFF"),
    (r"\{valid_capacity\(capacity, T::size_of\(\)\)\}", ""),
    (r"valid_capacity\(capacity, T::size_of\(\)\)", "valid_capacity(capacity, 1)"),
]

# Lines that belong to a verifier attribute: from the line that opens `cfg_attr(flux, ..`
# to the line that closes it. Mutating them changes what is claimed, not what runs.
in_attr = [False] * len(lines)
attrs = []
i = 0
while i < len(lines):
    if "cfg_attr(flux" in lines[i]:
        j = i
        while not lines[j].rstrip().endswith(")]"):
            j += 1
        for k in range(i, j + 1):
            in_attr[k] = True
        attrs.append((i, j))
        i = j
    i += 1

REL_OPS = CODE_OPS[:4]
mutants = []
for i, l in enumerate(lines):
    if in_attr[i]:
        for pat, rep in ANNOT_OPS + REL_OPS:
            for m in re.finditer(pat, l):
                mutants.append(("annot", i, l[:m.start()] + rep + l[m.end():], f"{pat} -> {rep!r}"))
    elif is_code(l):
        for pat, rep in CODE_OPS:
            for m in re.finditer(pat, l):
                mutants.append(("code", i, l[:m.start()] + rep + l[m.end():], f"{pat} -> {rep!r}"))
for a, b in attrs:
    if not lines[a].strip().startswith("#!"):
        mutants.append(("annot", (a, b), None, "attribute dropped"))
mutants.sort(key=lambda m: m[1] if isinstance(m[1], int) else m[1][0])

results = []
try:
    for n, (kind, where, new, desc) in enumerate(mutants):
        ls = list(lines)
        if new is None:
            a, b = where
            shown = " ".join(x.strip() for x in ls[a:b + 1])
            del ls[a:b + 1]
            line = a + 1
        else:
            shown = lines[where].strip()
            ls[where] = new
            line = where + 1
        src.write_text("\n".join(ls))
        log = out / f"m{n:03d}.log"
        subprocess.run([runner, str(log)], capture_output=True, text=True)
        text = log.read_text(errors="replace")
        flux = [x for x in text.split("\n") if "error[E0999]" in x or "internal compiler error" in x]
        other = [x for x in text.split("\n") if re.search(r"error(\[E\d+\])?:", x) and x not in flux
                 and "could not compile" not in x]
        if flux:
            status = "KILLED"
        elif other or "exit 0" not in text:
            status = "INVALID"
        else:
            status = "SURVIVED"
        results.append({"id": n, "kind": kind, "line": line, "original": shown,
                        "mutation": desc, "new_line": new, "status": status,
                        "flux_lines": sorted({re.sub(r".*lib\.rs:(\d+):.*", r"\1", x) for x in flux}),
                        "first_other_error": other[0][:200] if other else None})
        print(n, kind, line, status, desc, flush=True)
finally:
    src.write_text(orig)
json.dump(results, open(out / "mutants.json", "w"), indent=1)
from collections import Counter
print(Counter((r["kind"], r["status"]) for r in results))
