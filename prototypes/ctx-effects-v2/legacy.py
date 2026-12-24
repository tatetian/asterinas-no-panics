#!/usr/bin/env python3
"""Small graph, JSON and MIR helpers retained from iteration 1."""
import argparse
import collections as co
import gzip
import json
from pathlib import Path
import re


def read_json(path):
    with (gzip.open(path, 'rt') if str(path).endswith('.gz') else open(path)) as f:
        data=json.load(f)
    if isinstance(data,dict) and data.get('encoding')=='interned-strings-v1':
        strings=data['strings']
        def decode(v):
            if isinstance(v,int) and v<0:return strings[-v-1]
            if isinstance(v,list):
                for j,x in enumerate(v):v[j]=decode(x)
                return v
            if isinstance(v,dict):
                for k,x in v.items():v[k]=decode(x)
                return v
            return v
        return decode(data['payload'])
    return data


def write_json(path, obj):
    path = Path(path)
    with (gzip.open(path, 'wt', compresslevel=9) if str(path).endswith('.gz') else open(path, 'w')) as f:
        json.dump(obj, f, separators=(',', ':'), sort_keys=True)


def closure_set(graph, seeds):
    seen = set(seeds)
    todo = list(seen)
    while todo:
        n = todo.pop()
        for child in graph.get(n, ()):
            if child not in seen:
                seen.add(child)
                todo.append(child)
    return seen


def reverse(graph):
    rev = co.defaultdict(set)
    for f, cs in graph.items():
        for c in cs:
            rev[c].add(f)
    return rev


def witnesses(graph, seeds):
    """Shortest successor-to-seed paths, also used for explainable fixed points."""
    seeds = sorted(seeds)
    rev = reverse(graph)
    nxt = {s: None for s in seeds}
    todo = co.deque(seeds)
    while todo:
        node = todo.popleft()
        for parent in sorted(rev.get(node, ())):
            if parent not in nxt:
                nxt[parent] = node
                todo.append(parent)
    return nxt


def path_to(start, nxt):
    out = []
    while start is not None and start not in out:
        out.append(start)
        start = nxt.get(start)
    return out


def site(f, c):
    return {'function': f, 'bb': c['bb'], 'span': c['span']}


def method(c):
    return (c.get('callee_name') or c.get('callee') or '').rsplit('::', 1)[-1]


def is_once(c):
    return any(re.search(r'\b(?:Once|OnceLock|OnceCell|Lazy|LazyLock)<', a['type']) for a in c.get('args', [])[:1])


def callback_class(c):
    n = c.get('callee_name') or c.get('callee') or ''
    if 'register_ap_entry' in n:
        return 'ap'
    if ('ThreadOptions' in n or 'TaskOptions' in n) and n.endswith('::new'):
        return 'kernel_thread'
    if 'submit_work_func' in n or ('WorkItem' in n or 'WorkQueue' in n) and n.endswith('::new'):
        return 'work_queue'
    if 'Timer' in n and n.endswith(('::new', '::new_with_callback', '::create_timer')) or 'register_callback_on_cpu' in n:
        return 'timer'
    if 'SoftIrqLine' in n and n.endswith('::enable') or 'register_bottom_half_handler' in n:
        return 'softirq'
    if 'on_active' in n or 'register_callback' in n or 'register_handler' in n or 'inject_pre_schedule_handler' in n or 'inject_post_schedule_handler' in n:
        return 'interrupt_or_hook'
    return None


def dominators(f):
    blocks = {b['bb']: b for b in f['blocks'] if not b['cleanup']}
    if 0 not in blocks:
        return {}, set()
    succ = {i: set(b['succ']) & blocks.keys() for i, b in blocks.items()}
    reachable = closure_set(succ, [0])
    pred = reverse(succ)
    dom = {b: ({0} if b == 0 else set(reachable)) for b in reachable}
    changed = True
    while changed:
        changed = False
        for b in sorted(reachable - {0}):
            ps = pred[b] & reachable
            new = {b} | (set.intersection(*(dom[p] for p in ps)) if ps else set())
            if new != dom[b]:
                dom[b] = new
                changed = True
    returns = [b for b in reachable if blocks[b]['return']]
    must = set.intersection(*(dom[b] for b in returns)) if returns else set()
    return dom, must


