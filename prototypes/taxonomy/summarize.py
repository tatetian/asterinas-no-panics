#!/usr/bin/env python3
"""Aggregate the agent-produced classification of sampled panic sites into Markdown tables."""
import collections, glob, json, math, os, re

here = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for f in sorted(glob.glob(os.path.join(here, "classified-*.jsonl")))
        for l in open(f) if l.strip()]
sites = [json.loads(l) for l in open(os.path.join(here, "sites.jsonl"))]
real = [r for r in rows if r.get("is_panic_site")]
n = len(real)

CLASS = [
    ("J1-local", "Local", "control flow in the same function"),
    ("J2-caller", "Caller", "a precondition on the arguments"),
    ("J3-callee", "Callee", "a postcondition of a called function"),
    ("J4-type", "Type", "an invariant of an owned data type"),
    ("J5-shared", "Shared", "an invariant of lock-protected / interior-mutable state"),
    ("J6-context", "Context", "the ambient execution context (boot phase, task context, borrow state)"),
    ("J7-structure", "Structure", "the shape of the object graph (dynamic type, `Weak` liveness, membership)"),
    ("J8-environment", "Environment", "well-formedness of unvalidated external data"),
    ("J9-none", "None", "nothing: a real or intentional panic"),
]

def ci(k, n):
    """95% Wilson interval, in percent."""
    if n == 0: return (0, 0)
    z = 1.96; p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (100*(c-h), 100*(c+h))

out = []
out.append(f"Source-level candidates in non-test code: **{len(sites)}** "
           f"(regex census; see `collect_sites.py`). Sample: **{len(rows)}** sites, stratified by "
           f"syntactic kind; **{n}** were real panic sites after inspection "
           f"({len(rows)-n} regex false positives, mostly indexing-like syntax that is not an index expression).\n")
out.append("| Class | Where the justifying fact lives | Sites | Share | 95% CI |")
out.append("|---|---|---:|---:|---:|")
cnt = collections.Counter(r["class"] for r in real)
for key, name, desc in CLASS:
    k = cnt.get(key, 0); lo, hi = ci(k, n)
    out.append(f"| **{key.split('-')[0]} {name}** | {desc} | {k} | {100*k/n:.0f}% | {lo:.0f}–{hi:.0f}% |")
out.append(f"| | **Total** | {n} | 100% | |")
open(os.path.join(here, "results-class.md"), "w").write("\n".join(out) + "\n")

# sink kinds
out = ["| Sink | Sites | Share |", "|---|---:|---:|"]
for k, v in collections.Counter(r["sink"] for r in real).most_common():
    out.append(f"| `{k}` | {v} | {100*v/n:.0f}% |")
open(os.path.join(here, "results-sink.md"), "w").write("\n".join(out) + "\n")

# can_panic
out = ["| Can it fire? (agent's judgement) | Sites | Share |", "|---|---:|---:|"]
for k, v in collections.Counter(r["can_panic"] for r in real).most_common():
    out.append(f"| {k} | {v} | {100*v/n:.1f}% |")
open(os.path.join(here, "results-canpanic.md"), "w").write("\n".join(out) + "\n")

# phase
ph = collections.Counter(r.get("phase") for r in real)
# sub-kinds of J6 / J7 by keyword heuristics on the 'why' text
def sub(r):
    w = (r.get("why") or "").lower(); s = r.get("sink")
    if r["class"] == "J6-context":
        if s == "refcell_borrow" or "borrow" in w and "refcell" in w: return "`RefCell` borrow state"
        if re.search(r"regist|duplicate|conflict", w): return "boot-time registration cannot fail"
        if re.search(r"\bonce\b|initiali[sz]", w): return "init-once global already initialised"
        if re.search(r"teardown|exit|live posix|before thread", w): return "thread lifecycle (not yet torn down)"
        if re.search(r"task|posix|threadlocal|current", w): return "task context / current thread is a POSIX thread"
        return "other"
    if r["class"] == "J7-structure":
        if re.search(r"downcast|dynamic type|concrete type|posix|any\b|erased", w): return "dynamic type of a trait object / `dyn Any`"
        if re.search(r"weak|upgrade|alive|live |retain", w): return "`Weak` referent is alive (owner outlives user)"
        return "membership / parent-child relation between objects"
    return None
out = ["| Class | Sub-kind | Sites |", "|---|---|---:|"]
for cls in ("J6-context", "J7-structure"):
    c = collections.Counter(sub(r) for r in real if r["class"] == cls)
    for k, v in c.most_common():
        out.append(f"| {cls.split('-')[0]} | {k} | {v} |")
open(os.path.join(here, "results-subkinds.md"), "w").write("\n".join(out) + "\n")

summary = {"candidates": len(sites), "sampled": len(rows), "real": n,
           "class": dict(cnt), "phase": dict(ph),
           "can_panic": dict(collections.Counter(r["can_panic"] for r in real)),
           "kind_candidates": dict(collections.Counter(s["kind"] for s in sites))}
json.dump(summary, open(os.path.join(here, "summary.json"), "w"), indent=1)
print(json.dumps(summary, indent=1))
print(open(os.path.join(here, "results-subkinds.md")).read())
