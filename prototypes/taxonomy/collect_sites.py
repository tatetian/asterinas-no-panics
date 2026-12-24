#!/usr/bin/env python3
"""Collect syntactic panic-site candidates in kernel/core/src (non-test code).

Heuristic, source-level census: complements the MIR-level (Flux) and binary-level counts.
Test code is excluded: files whose path contains 'test', and everything after the first
`#[cfg(ktest)]` attribute that precedes a `mod` item in a file.
"""
import json, os, random, re, sys

ROOT = "kernel/core/src"
PATTERNS = [
    ("unwrap",        re.compile(r"\.unwrap\(\)")),
    ("expect",        re.compile(r"\.expect\(")),
    ("unwrap_err",    re.compile(r"\.(unwrap_err|expect_err)\(")),
    ("panic",         re.compile(r"\bpanic!\(")),
    ("unreachable",   re.compile(r"\bunreachable!\(")),
    ("todo",          re.compile(r"\b(todo|unimplemented)!\(")),
    ("assert",        re.compile(r"\bassert(_eq|_ne|_matches)?!\(")),
    ("index",         re.compile(r"[A-Za-z0-9_\)\]]\[[^\]\n]*\]")),
    ("div_rem",       re.compile(r"[A-Za-z0-9_\)\]]\s(/|%)\s[A-Za-z_(]")),
    ("refcell",       re.compile(r"\.borrow(_mut)?\(\)")),
    ("slice_api",     re.compile(r"\.(copy_from_slice|clone_from_slice|split_at|split_at_mut|swap_remove|split_off|drain)\(")),
]
ATTR_OR_TYPE = re.compile(r"^\s*(#\[|//|\*|///|//!)")

def is_index_false_positive(line, m):
    s = m.group(0)
    inner = s[s.index("[")+1:-1]
    if inner.strip() == "":            # `x[]`
        return True
    # array type / repeat expr / attribute / generic slices like `&[u8]`
    if re.search(r";\s*[A-Za-z0-9_]", inner):  # [T; N] or [0; N]
        return True
    before = line[:m.start()+1]
    if re.search(r"(vec!|matches!|#|&|:\s*|->\s*|<|\(\s*|,\s*|=\s*)$", before[:-1]):
        return True
    return False

def main():
    sites = []
    nfiles = 0
    for d, _, files in os.walk(ROOT):
        for f in files:
            if not f.endswith(".rs"):
                continue
            path = os.path.join(d, f)
            if "test" in path.lower():
                continue
            nfiles += 1
            lines = open(path, encoding="utf-8").read().split("\n")
            cutoff = len(lines)
            for i, l in enumerate(lines):
                if "cfg(ktest)" in l:
                    nxt = " ".join(lines[i+1:i+3])
                    if re.search(r"\bmod\b", nxt) or re.search(r"\bmod\b", l):
                        cutoff = i
                        break
            for i, l in enumerate(lines[:cutoff]):
                if ATTR_OR_TYPE.match(l):
                    continue
                code = l.split("//")[0]
                for kind, pat in PATTERNS:
                    for m in pat.finditer(code):
                        if kind == "index" and is_index_false_positive(code, m):
                            continue
                        sites.append({"file": path, "line": i+1, "kind": kind, "text": l.strip()[:160]})
    return sites, nfiles

if __name__ == "__main__":
    sites, nfiles = main()
    from collections import Counter
    c = Counter(s["kind"] for s in sites)
    out = sys.argv[1] if len(sys.argv) > 1 else "no-panic/prototypes/taxonomy/sites.jsonl"
    with open(out, "w") as fh:
        for s in sites:
            fh.write(json.dumps(s) + "\n")
    print("files scanned (non-test):", nfiles)
    for k, v in c.most_common():
        print(f"{k:12} {v}")
    print("total", len(sites))
    # stratified sample
    random.seed(20261223)
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    total = len(sites)
    sample = []
    bykind = {}
    for s in sites:
        bykind.setdefault(s["kind"], []).append(s)
    for k, lst in bykind.items():
        q = max(4, round(n * len(lst) / total))
        sample += random.sample(lst, min(q, len(lst)))
    random.shuffle(sample)
    for i, s in enumerate(sample):
        s["id"] = i
    with open(os.path.join(os.path.dirname(out), "sample.jsonl"), "w") as fh:
        for s in sample:
            fh.write(json.dumps(s) + "\n")
    print("sample size", len(sample))
