#!/usr/bin/env python3
"""Does a 'clean' module export obligations to the rest of the crate?

For the final unfiltered run of each round-3 module, attribute every diagnostic whose
primary location is OUTSIDE the module to the annotation it depends on, using what the
verifier reports: (a) the secondary span "this is the condition that cannot be proved",
which points at the contract or field refinement; (b) "call to <path> may panic" naming a
function of the module. A diagnostic is *induced by the module* if (a) lies in the
module's files or (b) names one of its functions. Diagnostics that depend on a shared
specification crate are counted separately: those contracts are shared, and whether the
module's proof added or strengthened one cannot be told from a single run.
"""
import collections, gzip, json, pathlib, re, sys
H = pathlib.Path(__file__).resolve().parent
RUNS = {
    'scheduler': dict(log=H / '../complete-sched/logs/p2-final-full-raw.jsonl.gz',
                      files='kernel/core/src/sched/', path=r'aster_core\[\w+\]::sched::'),
    'ipc': dict(log=H / '../complete-ipc/logs/P2-FULL2/driver-stderr.jsonl.gz',
                files='kernel/core/src/ipc/', path=r'aster_core\[\w+\]::ipc::'),
}
def secondary(d):
    """Non-primary spans of the diagnostic itself, and every span of its notes."""
    for s in d.get('spans', []):
        if not s.get('is_primary'): yield s
    stack = list(d.get('children', []))
    while stack:
        c = stack.pop()
        yield from c.get('spans', [])
        stack.extend(c.get('children', []))
out = {}
for name, r in RUNS.items():
    c = collections.Counter(); examples = []; spec = collections.Counter()
    for line in gzip.open(r['log'], 'rt', errors='replace'):
        try: j = json.loads(line)
        except Exception: continue
        d = j.get('message') if isinstance(j.get('message'), dict) else j
        if not isinstance(d, dict) or d.get('level') != 'error' or 'aborting due to' in d.get('message', ''):
            continue
        prim = [s for s in d.get('spans', []) if s.get('is_primary')]
        pf = prim[0]['file_name'] if prim else ''
        c['errors'] += 1
        if pf.startswith(r['files']):
            c['inside module'] += 1; continue
        c['outside module'] += 1
        sec = {s['file_name'] for s in secondary(d)}
        by_span = any(f.startswith(r['files']) for f in sec)
        by_call = re.search(r'call to ' + r['path'], d['message']) is not None
        if by_span or by_call:
            c['outside, induced by the module'] += 1
            examples.append([pf, prim[0]['line_start'] if prim else 0, d['message'][:160]])
        elif any('/specs/' in f for f in sec):
            c['outside, depends on a shared specification'] += 1
            for f in sec:
                if '/specs/' in f: spec[f.split('/specs/')[1]] += 1
    out[name] = dict(counts=dict(c), induced_examples=examples[:20], shared_spec_files=spec.most_common(8))
    print(name, dict(c)); [print('   ', e) for e in examples[:10]]
json.dump(out, open(H / 'results.json', 'w'), indent=1)
