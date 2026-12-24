#!/usr/bin/env python3
"""Which trusted contracts does the proof depend on?

Usage: contract_deps.py <spec-file> <flux-runner> <out-dir>

Removes one attribute at a time from the contract file (`#[no_panic]`, `#[spec(..)]`,
`#[sig(..)]`, `#[assoc(..)]`, `#[refined_by(..)]`, `#[reflect]`), runs Flux on the
ring-buffer crate, and records whether the proof still goes through.

  NEEDED    Flux reports a diagnostic in the ring-buffer crate: the proof uses the entry
  UNNEEDED  the proof goes through without the entry: it can leave the ledger
  INVALID   the contract file itself no longer compiles (another entry refers to this one)
"""
import json, pathlib, re, subprocess, sys

spec, runner, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
orig = spec.read_text()
lines = orig.split("\n")
out.mkdir(parents=True, exist_ok=True)

sites = []
for i, l in enumerate(lines):
    t = l.strip()
    if re.match(r"#\[(no_panic|reflect)\]$", t):
        sites.append((i, i))
    elif re.match(r"#\[(spec|sig|assoc|refined_by)\(", t):
        j = i
        while not lines[j].rstrip().endswith(")]"):
            j += 1
        sites.append((i, j))

def item_after(j):
    for k in range(j + 1, len(lines)):
        t = lines[k].strip()
        if t and not t.startswith("#[") and not t.startswith("//"):
            return t[:90]
    return "?"

results = []
try:
    for n, (a, b) in enumerate(sites):
        ls = lines[:a] + lines[b + 1:]
        spec.write_text("\n".join(ls))
        log = out / f"c{n:02d}.log"
        subprocess.run([runner, str(log)], capture_output=True, text=True)
        text = log.read_text(errors="replace")
        in_crate = [x for x in text.split("\n") if "error[E0999]" in x and "ring-buffer/src/lib.rs" in x]
        other = [x for x in text.split("\n") if re.search(r"\berror(\[E\d+\])?:", x)
                 and x not in in_crate and "could not compile" not in x]
        status = "NEEDED" if in_crate else "INVALID" if (other or "exit 0" not in text) else "UNNEEDED"
        results.append({"id": n, "line": a + 1, "attribute": " ".join(x.strip() for x in lines[a:b + 1])[:160],
                        "item": item_after(b), "status": status, "diagnostics": len(in_crate),
                        "first_other_error": other[0][:200] if other else None})
        print(n, a + 1, status, lines[a].strip()[:50], "|", item_after(b)[:60], flush=True)
finally:
    spec.write_text(orig)
json.dump(results, open(out / "contract-deps.json", "w"), indent=1)
