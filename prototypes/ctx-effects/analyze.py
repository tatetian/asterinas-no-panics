#!/usr/bin/env python3
"""MIR effect inference. Python standard library only; see README for proof boundaries."""
import argparse
import collections as co
import gzip
import json
from pathlib import Path
import re


def read_json(path):
    with (gzip.open(path, 'rt') if str(path).endswith('.gz') else open(path)) as f:
        return json.load(f)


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--facts', type=Path, required=True)
    ap.add_argument('--kernel', type=Path, required=True)
    ap.add_argument('--metadata', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    crates = [read_json(p) for p in sorted(args.facts.glob('*.json*'))]
    fs = {f['id']: f for cr in crates for f in cr['functions']}
    statics = {s['id']: dict(s, crate=cr['crate']) for cr in crates for s in cr['statics']}
    globals_ = sorted(statics)
    bit = {g: 1 << i for i, g in enumerate(globals_)}
    def names(bits):
        return [g for g in globals_ if bits & bit[g]]
    impls = co.defaultdict(set)
    for f in fs.values():
        if f['trait_method']:
            impls[f['trait_method']].add(f['id'])
    graph = {f: set() for f in fs}
    direct = {f: set() for f in fs}
    targets = {}
    callbacks = {}
    unresolved = []
    external = co.Counter()
    cha_sites, cha_edges = 0, 0
    deferred = []
    # Ordinary trait CHA includes all available impl methods, regardless of receiver type.
    # Compiler-generated Fn implementations need a separate synthetic dispatch node.
    fn_candidates = {f for f in fs if fs[f]['closure']}
    for f, info in fs.items():
        for c in info['calls']:
            fn_candidates.update(x for x in c.get('callbacks', []) if x in fs)
    for f, info in fs.items():
        for c in info['calls']:
            key = (f, c['bb'])
            cs = set()
            if c['kind'] == 'drop':
                cs.update(c.get('drop_targets', []))
                unresolved.append(dict(site(f, c), kind='drop-glue', type=c['dropped_type']))
            elif c['kind'] in ('trait-generic', 'dyn'):
                tm = c.get('trait_method') or c.get('original')
                cs.update(impls.get(tm, ()))
                if tm in fs:
                    cs.add(tm)  # Default trait bodies remain possible targets.
                if tm and '::ops::function::Fn' in tm:
                    cs.add('@fn_dispatch')
                if cs:
                    cha_sites += 1
                    cha_edges += len(cs)
                else:
                    unresolved.append(dict(site(f, c), kind=c['kind'], callee=tm))
            elif c['kind'] == 'fn-pointer':
                cs.update(c.get('pointer_targets', []))
                if not cs:
                    unresolved.append(dict(site(f, c), kind='fn-pointer'))
            elif c.get('callee'):
                cs.add(c['callee'])
                direct[f].add(c['callee'])
            cb = set(c.get('callbacks', [])) & fs.keys()
            # Moving a closure into a container does not execute it. Its eventual dynamic
            # call remains represented by Fn CHA and its registration by lifecycle edges.
            display = c.get('callee_name') or ''
            if method(c) in ('new', 'new_in', 'from', 'pin', 'into') and re.search(r'(?:^|::)(?:Box|Arc|Rc|Option|Result)(?=::|<)', display):
                cb = set()
            cls = callback_class(c)
            if cls:
                for entry in sorted(cb):
                    deferred.append(dict(site(f, c), entry=entry, entry_class=cls))
                cb = set()
            # Closure arguments to ordinary synchronous APIs are may-call edges. They are
            # never treated as unconditional effects (call_once may skip the callback).
            callbacks[key] = cb
            targets[key] = cs
            graph[f].update(cs | cb)
            direct[f].update(cb)
            for x in cs:
                if x not in fs and not x.startswith('@'):
                    external[x] += 1
    graph['@fn_dispatch'] = fn_candidates
    direct['@fn_dispatch'] = set()
    # Seed effects at checks; the bootstrap exception is retained in witness paths.
    sleep_seeds = {f for f in fs if f.endswith('atomic_mode::might_sleep')}
    sleep_path = witnesses(graph, sleep_seeds)
    direct_sleep = witnesses(direct, sleep_seeds)
    may_sleep = fs.keys() & sleep_path.keys()
    atomic_seeds = set()
    for f, info in fs.items():
        if any(l['parameter'] for l in info['guard_locals']):
            atomic_seeds.add(f)
        for c in info['calls']:
            if c.get('guards'):
                atomic_seeds.update(targets[(f, c['bb'])] | callbacks[(f, c['bb'])])
    atomic_seeds.update(e['entry'] for e in deferred if e['entry_class'] in ('interrupt_or_hook', 'softirq', 'timer'))
    atomic = closure_set(graph, atomic_seeds)
    direct_atomic = closure_set(direct, atomic_seeds)
    violations, core_sleep = [], []
    guard_sites = 0
    for f, info in fs.items():
        guard_map = {g['local']: g for g in info['guard_locals']}
        for c in info['calls']:
            key = (f, c['bb'])
            sleep_targets = (targets[key] | callbacks[key]) & sleep_path.keys()
            if c.get('guards'):
                guard_sites += 1
            if sleep_targets:
                best = min(sleep_targets, key=lambda t: (t not in direct_sleep, len(path_to(t, sleep_path)), t))
                row = dict(site(f, c), callee=best, kind=c['kind'], source=c.get('source', ''), guards=[guard_map[i] for i in c['guards']], chain=path_to(best, direct_sleep if best in direct_sleep else sleep_path), direct_witness=best in direct_sleep)
                if c['guards']:
                    violations.append(row)
                if info['crate'] == 'aster_core' and c['kind'] != 'drop':
                    row['graph_safe'] = not c['guards'] and f not in atomic
                    row['conservative_dispatch_only'] = not c['guards'] and f not in direct_atomic and f in atomic
                    core_sleep.append(row)
    violations.sort(key=lambda r: (not r['direct_witness'], not r['function'].startswith('aster_core::'), len(r['chain']), r['function'], r['bb']))
    write_json(args.out/'sleep-violations.json.gz', violations)
    write_json(args.out/'sleep-core-sites.json.gz', core_sleep)
    write_json(args.out/'graph-gaps.json.gz', {'unresolved': unresolved, 'external': dict(external), 'deferred_callbacks': deferred})

    # Inventory the Once receiver at read/initialization calls; connect read result to
    # Option unwrap/expect by MIR destination local or preserved static provenance.
    readers, initializers, handled, unknown_once = [], [], [], []
    local_needs = {f: 0 for f in fs}
    init_at = co.defaultdict(int)
    for f, info in fs.items():
        calls = [c for c in info['calls'] if c['kind'] != 'drop']
        for c in calls:
            if not is_once(c):
                continue
            m = method(c)
            gs = set(c['args'][0]['statics']) & statics.keys()
            if not gs and m in ('get', 'call_once', 'call_once_force', 'get_or_init', 'get_or_try_init', 'try_call_once', 'wait', 'deref'):
                unknown_once.append(dict(site(f, c), method=m, provenance=c['args'][0]['statics'], source=c['source']))
            if m in ('call_once', 'call_once_force', 'get_or_init', 'get_or_try_init', 'try_call_once', 'set'):
                for g in sorted(gs):
                    initializers.append(dict(site(f, c), global_=g, method=m, source=c['source']))
                # Only infallible calls with a unique static receiver establish a must fact.
                if len(gs) == 1 and len(c['args'][0]['statics']) == 1 and m in ('call_once', 'call_once_force', 'get_or_init'):
                    init_at[(f, c['bb'])] = bit[next(iter(gs))]
            if m in ('get', 'get_mut', 'deref', 'wait', 'force'):
                unwraps = [u for u in calls if method(u) in ('unwrap', 'expect') and any(a['local'] == c['destination'] for a in u.get('args', []))]
                for g in sorted(gs):
                    row = dict(site(f, c), global_=g, method=m, source=c['source'], unwraps=[{'bb': u['bb'], 'span': u['span']} for u in unwraps])
                    if unwraps:
                        readers.append(row)
                        local_needs[f] |= bit[g]
                    else:
                        handled.append(row)
    # Instantiate direct &Once parameter helpers at callers (e.g. pseudofs singleton).
    # Object fields reached through &self remain unassociated; a Once-typed actual
    # argument is required, so field-insensitive provenance cannot collapse an object.
    helper_inits = co.defaultdict(list)
    for f, info in fs.items():
        _, must = dominators(info)
        for c in info['calls']:
            if c['kind'] == 'drop' or not is_once(c) or method(c) not in ('call_once', 'get_or_init'):
                continue
            ps = c['args'][0]['statics']
            if len(ps) == 1 and ps[0].startswith('param@'):
                helper_inits[f].append((int(ps[0][6:])-1, c, c['bb'] in must))
    for f, info in fs.items():
        for c in info['calls']:
            for index, origin, must in helper_inits.get(c.get('callee'), []):
                if index >= len(c.get('args', [])) or not re.search(r'\bOnce<', c['args'][index]['type']):
                    continue
                gs = set(c['args'][index]['statics']) & statics.keys()
                for g in sorted(gs):
                    initializers.append(dict(site(f, c), global_=g, method='helper:'+method(origin), source=c['source'], helper=c['callee'], helper_span=origin['span']))
                if must and len(gs) == 1 and len(c['args'][index]['statics']) == 1:
                    init_at[(f, c['bb'])] |= bit[next(iter(gs))]
    # needs(f): monotone union along the graph. Bitsets keep CHA convergence cheap.
    def union_effect(seed):
        effect = co.defaultdict(int, seed)
        rev = reverse(graph)
        todo = co.deque(f for f, v in effect.items() if v)
        queued = set(todo)
        while todo:
            f = todo.popleft()
            queued.discard(f)
            for parent in rev.get(f, ()):
                v = effect[parent] | effect[f]
                if v != effect[parent]:
                    effect[parent] = v
                    if parent not in queued:
                        todo.append(parent)
                        queued.add(parent)
        return effect
    needs = union_effect(local_needs)
    init_seed = co.defaultdict(int)
    for (f, _), value in init_at.items():
        init_seed[f] |= value
    may_inits = union_effect(init_seed)
    doms, must_blocks = {}, {}
    for f, info in fs.items():
        doms[f], must_blocks[f] = dominators(info)
    inits = co.defaultdict(int)
    def call_inits(f, c):
        ts = targets[(f, c['bb'])]
        effect = init_at[(f, c['bb'])]
        if ts:
            vals = [inits[t] for t in ts]
            common = vals[0]
            for v in vals[1:]:
                common &= v
            effect |= common
        return effect
    rounds = 0
    while True:
        changed = False
        rounds += 1
        for f, info in fs.items():
            v = 0
            for c in info['calls']:
                if c['bb'] in must_blocks[f]:
                    v |= call_inits(f, c)
            if v != inits[f]:
                inits[f] = v
                changed = True
        if not changed:
            break
    before = {}
    for f, info in fs.items():
        ci = {c['bb']: call_inits(f, c) for c in info['calls']}
        for c in info['calls']:
            v = 0
            for b in doms[f].get(c['bb'], set()) - {c['bb']}:
                v |= ci.get(b, 0)
            before[(f, c['bb'])] = v
    # Entry preconditions subtract only dominating initialization; raw needs above is
    # intentionally retained to show how much order-insensitive union overstates needs.
    req = co.defaultdict(int)
    local_req = co.defaultdict(int)
    for r in readers:
        local_req[r['function']] |= bit[r['global_']] & ~before[(r['function'], r['bb'])]
    while True:
        changed = False
        for f, info in fs.items():
            v = local_req[f]
            for c in info['calls']:
                key = (f, c['bb'])
                for t in targets[key] | callbacks[key]:
                    v |= req[t] & ~before[key]
            if v != req[f]:
                req[f] = v
                changed = True
        # Synthetic dispatch has no MIR body.
        v = 0
        for t in fn_candidates:
            v |= req[t]
        if v != req['@fn_dispatch']:
            req['@fn_dispatch'] = v
            changed = True
        if not changed:
            break

    # Reconstruct component priority using the same dependency-height rule as the
    # component macro. Equal priorities form an unordered group (inventory order).
    meta = read_json(args.metadata)
    packages = {p['name']: p for p in meta['packages']}
    comp_pkgs = {n: p for n, p in packages.items() if any(d['name'] == 'component' for d in p['dependencies'])}
    priorities = {}
    def priority(n):
        if n not in priorities:
            priorities[n] = max([priority(d['name']) + 1 for d in comp_pkgs[n]['dependencies'] if d['name'] in comp_pkgs] or [0])
        return priorities[n]
    components = []
    for n, p in comp_pkgs.items():
        path = Path(p['manifest_path']).parent
        if not path.is_relative_to(args.kernel):
            continue
        for source in (path/'src').rglob('*.rs'):
            text = source.read_text()
            for match in re.finditer(r'#\[(?:component::)?init_component(?:\((\w+)\))?\]\s*(?:pub(?:\([^)]*\))?\s+)?fn\s+(\w+)', text):
                rel = str(source.relative_to(args.kernel))
                candidates = [f for f, i in fs.items() if f.startswith(n.replace('-', '_')+'::') and f.endswith('::'+match[2]) and rel in i['span'] and '{impl#' not in f]
                for f in candidates:
                    components.append({'function': f, 'stage': (match[1] or 'bootstrap').lower(), 'priority': priority(n), 'source': rel, 'line': text[:match.start()].count('\n')+1})
    components.sort(key=lambda c: (c['stage'], c['priority'], c['function']))
    boot_steps = []
    available = 0
    phase_facts = {}
    boot_cases = []
    witness_cache = {}
    def reader_path(entry, g):
        if g not in witness_cache:
            gb = bit[g]
            remaining = co.defaultdict(set)
            for caller, info in fs.items():
                if not req[caller] & gb:
                    continue
                for c in info['calls']:
                    key = (caller, c['bb'])
                    if before[key] & gb:
                        continue
                    remaining[caller].update(t for t in targets[key] | callbacks[key] if req[t] & gb)
            remaining['@fn_dispatch'] = {t for t in fn_candidates if req[t] & gb}
            witness_cache[g] = witnesses(remaining, {r['function'] for r in readers if r['global_'] == g and not before[(r['function'], r['bb'])] & gb})
        return path_to(entry, witness_cache[g])
    def step(f, phase, add=True):
        nonlocal available
        if f not in fs:
            return
        missing = req[f] & ~available
        boot_steps.append({'function': f, 'phase': phase, 'initialized_before': names(available), 'initializes_definitely': names(inits[f]), 'initializes_maybe': names(may_inits[f]), 'unproved': names(missing)})
        for g in names(missing):
            boot_cases.append({'entry': f, 'phase': phase, 'global_': g, 'path': reader_path(f, g), 'judgement': 'unproved: inspect dispatch/conditional initialization/order'})
        if add:
            available |= inits[f]
    def component_stage(stage):
        nonlocal available
        by_priority = co.defaultdict(list)
        for c in components:
            if c['stage'] == stage:
                by_priority[c['priority']].append(c['function'])
        for p, group in sorted(by_priority.items()):
            old = available
            added = 0
            for f in group:
                available = old
                step(f, stage+'-components-priority-'+str(p))
                added |= available
            available = old | added
    # The boot protocol setup functions are alternatives, not sequential boot steps.
    early = []
    early_bit = bit.get('ostd::boot::EARLY_INFO', 0)
    for f, info in fs.items():
        if not f.startswith('ostd::arch::boot::'):
            continue
        for c in info['calls']:
            if c.get('callee') == 'ostd::boot::start_kernel' and before[(f, c['bb'])] & early_bit:
                early.append(f)
    if early:
        available |= early_bit
    phase_facts['boot_protocol'] = available
    # Walk OSTD's immediate calls in MIR order. Conditional calls are *not* accumulated
    # as definite here: only blocks dominating all normal returns contribute.
    ostd_init = fs.get('ostd::init', {'calls': []})
    for c in ostd_init['calls']:
        f = c.get('callee')
        if f and f.endswith('::enable_local'):
            phase_facts['first_irq'] = available
        if f in fs:
            for inner in fs[f]['calls']:
                if inner.get('callee') == 'ostd::boot::smp::boot_all_aps':
                    phase_facts['ap_early'] = available | before[(f, inner['bb'])]
            step(f, 'ostd', c['bb'] in must_blocks.get('ostd::init', set()))
    available |= inits['ostd::init']
    phase_facts['ostd'] = available
    component_stage('bootstrap')
    phase_facts['bootstrap_components'] = available
    init_root = 'aster_core::init::init'
    for c in fs.get(init_root, {'calls': []})['calls']:
        if c.get('callee') in fs:
            step(c['callee'], 'kernel-global', c['bb'] in must_blocks[init_root])
    step('aster_core::init::init_on_each_cpu', 'bsp-per-cpu')
    phase_facts['ap_and_idle'] = available
    component_stage('kthread')
    for c in fs.get('aster_core::init::init_in_first_kthread', {'calls': []})['calls']:
        if c.get('callee') in fs and c['callee'] != 'component::init_all':
            step(c['callee'], 'first-kthread')
    phase_facts['kthread'] = available
    component_stage('process')
    for c in fs.get('aster_core::init::on_first_process_startup', {'calls': []})['calls']:
        if c.get('callee') in fs and c['callee'] != 'component::init_all':
            step(c['callee'], 'first-process')
    phase_facts['user'] = available
    # Minimal, explicit lifecycle declarations. Registered asynchronous callbacks are
    # conservatively assigned the earliest relevant class phase, never registration-time
    # initialization without a separate happens-before proof.
    entries = list(deferred)
    for f, info in fs.items():
        if (info.get('trait_method') or '').endswith('::TimerFn::call'):
            entries.append({'entry': f, 'entry_class': 'timer'})
    for f in fs:
        if f.endswith('::syscall::handle_syscall') or f.endswith('::syscall::syscall_handler') or f.endswith('::syscall::dispatch'):
            entries.append({'entry': f, 'entry_class': 'syscall'})
    if not any(e['entry_class'] == 'syscall' for e in entries):
        for f in fs:
            if f.startswith('aster_core::syscall::') and f.endswith('::handle_syscall'):
                entries.append({'entry': f, 'entry_class': 'syscall'})
    entries.append({'entry': 'ostd::boot::smp::ap_early_entry', 'entry_class': 'ap_early'})
    phase_for = {'ap_early': 'ap_early', 'syscall': 'user', 'ap': 'ap_and_idle', 'kernel_thread': 'ap_and_idle', 'work_queue': 'ap_and_idle', 'timer': 'first_irq', 'softirq': 'first_irq', 'interrupt_or_hook': 'first_irq'}
    entry_cases, entry_results = [], []
    for e in entries:
        f = e['entry']
        phase = phase_for[e['entry_class']]
        avail = phase_facts.get(phase, 0)
        missing = req[f] & ~avail
        entry_results.append(dict(e, phase=phase, needs=names(needs[f]), unproved=names(missing)))
        for g in names(missing):
            entry_cases.append(dict(e, phase=phase, global_=g, path=reader_path(f, g), judgement='unproved: earliest phase is conservative; registration and device guards need refinement'))
    def judge_init(case):
        chain = case['path']
        g = case['global_']
        if '@fn_dispatch' in chain:
            return 'analysis imprecision: Fn CHA connects unrelated callbacks; witness is not an executable trace'
        for caller, callee in zip(chain, chain[1:]):
            if callee not in direct.get(caller, set()):
                return 'analysis imprecision: witness uses receiver-insensitive trait CHA; target feasibility unproved'
        init_rows = [x for x in initializers if x['global_'] == g]
        if case.get('entry_class') in ('timer', 'interrupt_or_hook', 'softirq'):
            return 'unproved registration order: class starts at first IRQ; actual handler can run only after registration/enabling'
        if not init_rows:
            return 'unproved initializer: parameter, CPU-local or inventory/FFI path not recovered; not evidence of dead code'
        if not any(inits[x['function']] & bit[g] for x in init_rows):
            return 'unproved conditional/lazy initialization: may-init is not a must fact; needs path predicates'
        return 'unproved boot/entry order: initialization exists, but no recovered happens-before proof; review required'
    for case in boot_cases + entry_cases:
        case['judgement'] = judge_init(case)
    # Propagate guaranteed entry facts by meet over all callers. Only report a candidate
    # when reachable from a declared lifecycle root. Closed-world proof requires gaps
    # to be eliminated; candidate counts are kept separate from unconditional proofs.
    start_facts = {}
    def seed(f, value):
        if f in fs:
            start_facts[f] = start_facts.get(f, value) & value
    for s in boot_steps:
        value = 0
        for g in s['initialized_before']:
            value |= bit[g]
        seed(s['function'], value)
    for e in entry_results:
        seed(e['entry'], phase_facts.get(e['phase'], 0))
    incoming = dict(start_facts)
    todo = co.deque(incoming)
    queued = set(todo)
    while todo:
        f = todo.popleft()
        queued.discard(f)
        edges = []
        if f == '@fn_dispatch':
            edges.append((fn_candidates, incoming[f]))
        for c in fs.get(f, {'calls': []})['calls']:
            k = (f, c['bb'])
            edges.append((targets[k] | callbacks[k], incoming[f] | before[k]))
        for ts, value in edges:
            for t in ts:
                if t not in graph:
                    continue
                new = incoming.get(t, value) & value
                if t not in incoming or new != incoming[t]:
                    incoming[t] = new
                    if t not in queued:
                        todo.append(t)
                        queued.add(t)
    for r in readers:
        f, b, g = r['function'], r['bb'], r['global_']
        r['local_dominance_discharge'] = bool(before[(f, b)] & bit[g])
        r['phase_candidate'] = f in incoming and bool((incoming[f] | before[(f, b)]) & bit[g])
        r['entry_reachable'] = f in incoming
    for s in statics.values():
        s['initializers'] = [r for r in initializers if r['global_'] == s['id']]
        s['unwrapping_readers'] = [r for r in readers if r['global_'] == s['id']]
        s['handled_or_other_reads'] = [r for r in handled if r['global_'] == s['id']]
    write_json(args.out/'once-inventory.json.gz', list(statics.values()))
    write_json(args.out/'once-unassociated.json', unknown_once)
    write_json(args.out/'boot.json.gz', {'components': components, 'steps': boot_steps, 'boot_protocol_alternatives': early, 'phase_facts': {p: names(v) for p, v in phase_facts.items()}, 'cases': boot_cases})
    write_json(args.out/'entry-checks.json.gz', {'entries': entry_results, 'cases': entry_cases, 'phase_declarations': phase_for})
    write_json(args.out/'effects.json.gz', {f: {'needs': names(needs[f]), 'entry_needs': names(req[f]), 'inits_must': names(inits[f]), 'inits_may': names(may_inits[f]), 'may_sleep': f in may_sleep, 'called_in_atomic': f in atomic} for f in sorted(fs)})
    summary = {
        'crates': len(crates), 'functions': len(fs), 'calls': sum(c['kind'] != 'drop' for f in fs.values() for c in f['calls']),
        'drop_sites': sum(c['kind'] == 'drop' for f in fs.values() for c in f['calls']),
        'cha_sites': cha_sites, 'cha_edges': cha_edges, 'fn_dispatch_candidates': len(fn_candidates), 'graph_edges': sum(map(len, graph.values())),
        'unresolved_sites_including_drop_glue': len(unresolved), 'external_callee_count': len(external),
        'once_globals': len(statics), 'once_globals_aster_core': sum(s['crate'] == 'aster_core' for s in statics.values()),
        'unwrapping_reader_sites': len(readers), 'unwrapping_reader_sites_aster_core': sum(r['function'].startswith('aster_core::') for r in readers),
        'handled_or_nonunwrap_reader_sites': len(handled), 'functions_with_needs': sum(bool(needs[f]) for f in fs),
        'functions_with_must_inits': sum(bool(inits[f]) for f in fs), 'init_fixedpoint_rounds': rounds,
        'local_dominance_discharged': sum(r['local_dominance_discharge'] for r in readers),
        'phase_candidate_discharged': sum(r['phase_candidate'] for r in readers), 'entry_unreachable_readers': sum(not r['entry_reachable'] for r in readers),
        'initializer_sites_via_once_parameter': sum('helper' in r for r in initializers), 'unassociated_once_sites': len(unknown_once), 'boot_unproved_obligations': len(boot_cases), 'entry_unproved_obligations': len(entry_cases),
        'entry_classes': dict(co.Counter(e['entry_class'] for e in entry_results)),
        'may_sleep_functions': len(may_sleep), 'direct_may_sleep_functions': len(fs.keys() & direct_sleep.keys()),
        'called_in_atomic_functions': len(fs.keys() & atomic), 'call_sites_with_live_guard_including_drop': guard_sites,
        'sleep_violations_including_drop': len(violations), 'sleep_violations_direct_witness': sum(r['direct_witness'] for r in violations),
        'aster_core_may_sleep_calls': len(core_sleep), 'aster_core_graph_safe_calls': sum(r['graph_safe'] for r in core_sleep),
        'aster_core_unproved_dispatch_only': sum(r['conservative_dispatch_only'] for r in core_sleep),
        'unconditional_whole_program_proofs': 0,
    }
    write_json(args.out/'summary.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
