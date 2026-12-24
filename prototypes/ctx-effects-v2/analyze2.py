#!/usr/bin/env python3
"""Instance-level, modular ghost-context inference (standard-library Python only)."""
import argparse, collections as co, fnmatch, gzip, json, re, time, tomllib
from pathlib import Path
from legacy import read_json, write_json, closure_set, reverse, witnesses, path_to, is_once, method
HERE=Path(__file__).resolve().parent


def meet(values):
    it=iter(values)
    result=next(it,0)
    for value in it: result &= value
    return result


def cfg_facts(info, effects, universe):
    """Must facts at block entry; call effects apply only on normal-return edges."""
    if not any(effects.values()):return {},0
    blocks={b['bb']:b for b in info['blocks'] if not b['cleanup']}
    if 0 not in blocks:return {},0
    succ={b:set(v['succ']) & blocks.keys() for b,v in blocks.items()}
    reachable=closure_set(succ,[0]);pred=reverse(succ)
    incoming={b:universe for b in reachable};incoming[0]=0
    calls={c['bb']:c for c in info['calls']}
    change=True
    while change:
        change=False
        for b in sorted(reachable-{0}):
            vals=[]
            for p in pred[b]&reachable:
                c=calls.get(p,{})
                gain=effects.get(p,0) if c.get('target')==b else 0
                vals.append(incoming[p]|gain)
            new=meet(vals)
            if new!=incoming[b]:incoming[b]=new;change=True
    returns=[incoming[b] for b in reachable if blocks[b]['return']]
    return incoming,meet(returns)


class Analysis:
    def __init__(self,args):
        self.args=args;self.protocol=tomllib.loads(args.protocol.read_text())
        self.effects={};self.fs={};self.statics={};self.vtables=[];self.boundaries={};self.crates=[];self.duplicates=0
        for p in sorted(args.facts.glob('*.json*')):
            cr=read_json(p);self.crates.extend(cr.get('analyzed_crates',[cr['crate']]))
            for f in cr['functions']:
                if f['id'] in self.fs:self.duplicates+=1
                # Prefer the owning crate's spans for a duplicate instance.
                if f['id'] not in self.fs or f['crate']==cr['crate']:self.fs[f['id']]=f
            self.statics.update({s['id']:s for s in cr['statics']})
            self.vtables.extend(cr.get('vtables',[]))
            self.boundaries.update({b['id']:b['reason'] for b in cr.get('boundaries',[])})
        self.defs=co.defaultdict(set)
        for f,i in self.fs.items():self.defs[i['definition']].add(f)
        self.globals=sorted(self.statics);self.bit={g:1<<i for i,g in enumerate(self.globals)};self.all=(1<<len(self.globals))-1
        self.sites={(f,c['bb']):c for f,i in self.fs.items() for c in i['calls']}
        self.impls=co.defaultdict(set);self.object_impls=co.defaultdict(set)
        for f,i in self.fs.items():
            if i['trait_method']:self.impls[i['trait_method']].add(f)
        for v in self.vtables:
            for f in v['methods']:
                tm=self.fs.get(f,{}).get('trait_method')
                if tm:self.object_impls[tm].add(f)
        self.boot=read_json(args.protocol.parent/self.protocol['lifecycle']['boot_model'])
        self.bootfacts=self.bits(self.boot['phase_facts']['user'])
        self.deferred=[];self.atomic_entries=[];self.gaps=[]
        for k,c in self.sites.items():
            display=c.get('callee_name') or c.get('original') or ''
            cb={x for x in c.get('callbacks',[]) if x in self.fs}
            cls=next((cls for cls,patterns in self.protocol['registration'].items() if any(re.search(p,display) for p in patterns)),None)
            if cls:
                for entry in sorted(cb):self.deferred.append(dict(function=k[0],bb=k[1],entry=entry,entry_class=cls,span=c['span']))
            if any(re.search(p,display) for p in self.protocol['atomic']['synchronous_callbacks']):
                for entry in sorted(cb):self.atomic_entries.append(dict(function=k[0],bb=k[1],entry=entry,entry_class='synchronous-atomic',span=c['span']))
        for f,i in self.fs.items():
            if any(re.fullmatch(p,i.get('trait_method') or '') for p in self.protocol['atomic']['trait_methods']):
                self.atomic_entries.append(dict(entry=f,entry_class='atomic-trait',span=i['span']))
        self.prepare_once()

    def names(self,v):return [g for g in self.globals if v & self.bit[g]]
    def bits(self,gs):return sum(self.bit.get(g,0) for g in set(gs))
    def bounded(self,tm):return any(fnmatch.fnmatchcase(tm or '',p) for p in self.protocol['methods']['non_sleeping_no_init'])
    def row(self,k):return dict(function=k[0],definition=self.fs[k[0]]['definition'],bb=k[1],span=self.sites[k]['span'])
    def targets(self,variant):
        targets={};fallback=[];unknown=[]
        for k,c in self.sites.items():
            kind=c['kind'];tm=c.get('trait_method') or c.get('original') or ''
            if kind=='drop':ts=set(c.get('drop_targets',[]))
            elif kind=='fn-pointer':
                ts=set(c.get('pointer_targets',[]));unknown.append(dict(self.row(k),kind=kind,recovered=sorted(ts)))
            elif kind in ('dyn','trait-generic'):
                if '::ops::function::Fn' in tm:
                    ts=set();unknown.append(dict(self.row(k),kind='dyn-Fn-entry',method=tm))
                elif variant=='direct-only':ts=set()
                elif variant=='declared':ts=set() if self.bounded(tm) else {'@bound:'+tm}
                else:
                    ts=set(self.object_impls.get(tm,()))
                    if not ts:ts=set(self.impls.get(tm,()));fallback.append(dict(self.row(k),method=tm))
                    if not ts:unknown.append(dict(self.row(k),kind=kind,method=tm))
            else:ts={c['callee']} if c.get('callee') else set()
            # Synchronous dyn callback APIs have explicit callable arguments.
            display=c.get('callee_name') or ''
            if any(re.search(p,display) for p in self.protocol['atomic']['synchronous_callbacks']):ts.update(x for x in c.get('callbacks',[]) if x in self.fs)
            targets[k]=ts
        return targets,fallback,unknown

    def prepare_once(self):
        # May origins are propagated through exact argument passing. A singleton set
        # is used only for Once-typed formal parameters, never arbitrary &self fields.
        bindings=co.defaultdict(set)
        changed=True
        while changed:
            changed=False
            for (f,b),c in self.sites.items():
                t=c.get('callee')
                if t not in self.fs:continue
                for a in c.get('args',[]):
                    if not re.search(r'\bOnce<',a['type']):continue
                    origins=set()
                    for g in a['statics']:
                        if g in self.bit:origins.add(g)
                        elif g.startswith('param@'):origins.update(bindings[(f,int(g[6:])-1)])
                    old=len(bindings[(t,a['index'])]);bindings[(t,a['index'])].update(origins)
                    changed |= len(bindings[(t,a['index'])])!=old
        self.init_at={};self.once_at={};self.once_drop={};self.readers=[];self.unassociated=[]
        for k,c in self.sites.items():
            if not is_once(c):continue
            gs=set();origins=c['args'][0]['statics']
            for g in origins:
                if g in self.bit:gs.add(g)
                elif g.startswith('param@'):gs.update(bindings[(k[0],int(g[6:])-1)])
            m=method(c)
            if not gs and m in ('get','call_once','try_call_once','get_or_init'):self.unassociated.append(dict(self.row(k),method=m,origins=origins))
            if m in ('call_once','get_or_init') and gs:
                self.once_at[k]=self.bits(gs)
                self.once_drop[k]=c.get('callback_drop_targets')
                if len(gs)==1:self.init_at[k]=self.bits(gs)
            if m in ('get','get_mut','deref','wait','force'):
                unwraps=[u for u in self.fs[k[0]]['calls'] if method(u) in ('unwrap','expect') and any(a['local']==c.get('destination') for a in u.get('args',[]))]
                for g in sorted(gs):
                    if unwraps:self.readers.append(dict(self.row(k),global_=g,unwraps=[u['span'] for u in unwraps]))
        # Infer a parameterized wrapper summary only for a body whose sole call is
        # an infallible Once operation; instantiate it at each caller separately.
        helpers={}
        for f,i in self.fs.items():
            cs=i['calls']
            if len(cs)!=1:continue
            c=cs[0]
            if not is_once(c) or method(c) not in ('call_once','get_or_init'):continue
            origins=c['args'][0]['statics']
            if len(origins)==1 and origins[0].startswith('param@'):
                _,must=cfg_facts(i,{c['bb']:1},1)
                if must:helpers[f]=(int(origins[0][6:])-1,c.get('callback_drop_targets'))
        self.helper_sites=[]
        for k,c in self.sites.items():
            if c.get('callee') not in helpers:continue
            index,drops=helpers[c['callee']]
            if index>=len(c.get('args',[])):continue
            origins=c['args'][index]['statics']
            if len(origins)==1 and origins[0] in self.bit:
                self.once_at[k]=self.init_at[k]=self.bit[origins[0]]
                self.once_drop[k]=drops
                self.helper_sites.append(dict(self.row(k),global_=origins[0]))
        self.bindings=bindings

    def must(self,targets):
        inits=co.defaultdict(int);before={};rounds=0
        while True:
            changed=False;rounds+=1
            for f,i in self.fs.items():
                gains={c['bb']:self.init_at.get((f,c['bb']),0)|meet(inits[t] for t in targets[(f,c['bb'])]) for c in i['calls']}
                ins,value=cfg_facts(i,gains,self.all)
                if value!=inits[f]:inits[f]=value;changed=True
                for b,v in ins.items():before[(f,b)]=v
            if not changed:break
        return inits,before,rounds

    def incoming(self,targets,before,variant):
        incoming={};todo=co.deque();queued=set()
        def seed(f,v):
            if f not in self.fs:return
            new=incoming.get(f,v)&v
            if f not in incoming or incoming[f]!=new:
                incoming[f]=new
                if f not in queued:queued.add(f);todo.append(f)
        # These are independently recovered lower bounds, not all may-inits.
        for s in self.boot['steps']:
            for f in self.defs.get(s['function'],[]):seed(f,self.bits(s['initialized_before']))
        for f in self.defs.get('aster_core::init::main',[]):seed(f,self.bits(self.boot['phase_facts']['ostd']))
        entries=[]
        # Implementation checking is modular: a method body is checked under its
        # interface precondition; violated bounds remain explicit obligations.
        if variant=='declared':
            used={c.get('trait_method') for c in self.sites.values() if c['kind'] in ('dyn','trait-generic') and '::ops::function::Fn' not in (c.get('trait_method') or '')}
            for tm in used:
                for f in self.object_impls.get(tm,self.impls.get(tm,())):
                    value=0 if self.bounded(tm) else self.bootfacts
                    seed(f,value);entries.append(dict(entry=f,entry_class='method-bound',provided=self.names(value)))
        for f,i in self.fs.items():
            if any(re.fullmatch(p,i['definition']) for p in self.protocol['lifecycle']['syscall']):
                seed(f,self.bootfacts);entries.append(dict(entry=f,entry_class='syscall',provided=self.names(self.bootfacts)))
        for f in self.defs.get('ostd::boot::smp::ap_early_entry',[]):seed(f,self.bits(self.boot['phase_facts']['ap_early']))
        deferred_by=co.defaultdict(list)
        for e in self.deferred:deferred_by[e['function']].append(e)
        while todo:
            f=todo.popleft();queued.discard(f)
            for c in self.fs[f]['calls']:
                k=(f,c['bb']);v=incoming[f]|before.get(k,0)
                for t in targets[k]:seed(t,v)
            for e in deferred_by[f]:seed(e['entry'],incoming[f]|before.get((f,e['bb']),0))
        for e in self.deferred:
            v=incoming.get(e['function'])
            entries.append(dict(e,provided=self.names(v|before.get((e['function'],e['bb']),0)) if v is not None else [],registration_reachable=v is not None))
        return incoming,entries

    def requirements(self,targets,before):
        req=co.defaultdict(int)
        for r in self.readers:req[r['function']] |= self.bit[r['global_']] & ~before.get((r['function'],r['bb']),0)
        for ts in targets.values():
            for t in ts:
                if t.startswith('@bound:'):req[t]=self.bootfacts
        rev=reverse({f:set().union(*(targets[(f,c['bb'])] for c in i['calls'])) for f,i in self.fs.items()})
        todo=co.deque(f for f,v in req.items() if v);queued=set(todo)
        while todo:
            t=todo.popleft();queued.discard(t)
            for f in rev.get(t,()):
                v=req[f]
                for c in self.fs[f]['calls']:
                    k=(f,c['bb'])
                    if t in targets[k]:v |= req[t]&~before.get(k,0)
                if v!=req[f]:
                    req[f]=v
                    if f not in queued:todo.append(f);queued.add(f)
        return req

    def sleep(self,targets,incoming,before,interaction):
        base={f:set().union(*(targets[(f,c['bb'])] for c in i['calls'])) for f,i in self.fs.items()}
        seeds={f for f,i in self.fs.items() if i['definition'].endswith('atomic_mode::might_sleep')}
        seeds.update(t for ts in targets.values() for t in ts if t.startswith('@bound:'))
        basepaths=witnesses(base,seeds);cache={};suppressed={}
        def context(provided):
            if not interaction:return basepaths,{}
            if provided in cache:return cache[provided]
            cut={}
            for k,g in self.once_at.items():
                if (provided|before.get(k,0))&g==g and self.once_drop.get(k) is not None:
                    cut[k]=set(self.once_drop[k]);suppressed[k]=dict(self.row(k),requires=self.names(g))
            graph=base.copy()
            for f in {k[0] for k in cut}:
                graph[f]=set().union(*(cut.get((f,c['bb']),targets[(f,c['bb'])]) for c in self.fs[f]['calls']))
            result=witnesses(graph,seeds),cut
            cache[provided]=result
            return result
        violations=[]
        for k,c in self.sites.items():
            if not c['guards'] or not targets[k]&basepaths.keys():continue
            provided=incoming.get(k[0],0)|before.get(k,0)
            paths,cut=context(provided)
            ts=cut.get(k,targets[k])&paths.keys()
            if not ts:continue
            t=min(ts,key=lambda t:(t.startswith('@bound:'),len(path_to(t,paths)),t))
            gm={g['local']:g for g in self.fs[k[0]]['guard_locals']}
            chain=path_to(t,paths)
            violations.append(dict(self.row(k),kind=c['kind'],source=c.get('source',''),guards=[gm[x] for x in c['guards']],provided=self.names(provided),chain=chain,abstract_bound=chain[-1].startswith('@bound:')))
        violations.sort(key=lambda r:(r['abstract_bound'],not r['function'].startswith('aster_core::'),len(r['chain']),r['span'],r['function'],r['bb']))
        atomic=[]
        for e in self.atomic_entries+[e for e in self.deferred if e['entry_class'] in self.protocol['atomic']['entry_classes']]:
            provided=incoming.get(e.get('function',e['entry']),0)|before.get((e.get('function'),e.get('bb')),0)
            paths,_=context(provided)
            if e['entry'] in paths:atomic.append(dict(e,chain=path_to(e['entry'],paths)))
        neutral,_=context(0)
        return violations,atomic,neutral,list(suppressed.values()),targets

    def run_variant(self,variant):
        print('variant',variant,flush=True);t=time.monotonic()
        self.bootfacts=self.bits(self.boot['phase_facts']['user'])
        targets,fallback,unknown=self.targets(variant)
        print(" targets",round(time.monotonic()-t,1),flush=True)
        inits,before,rounds=self.must(targets)
        print(" must",round(time.monotonic()-t,1),rounds,flush=True)
        for definition in self.protocol['lifecycle'].get('user_completed',[]):
            self.bootfacts |= meet(inits[f] for f in self.defs.get(definition,()))
        incoming,entries=self.incoming(targets,before,variant)
        print(" incoming",round(time.monotonic()-t,1),flush=True)
        req=self.requirements(targets,before)
        print(" requirements",round(time.monotonic()-t,1),flush=True)
        if variant=='join':self.join_sleep_context=(incoming,before)
        sleep_incoming,sleep_before=self.join_sleep_context if variant=='direct-only' else (incoming,before)
        pre,_,_,_,_=self.sleep(targets,sleep_incoming,sleep_before,False)
        violations,atomic,paths,suppressed,effective=self.sleep(targets,sleep_incoming,sleep_before,True)
        readers=[]
        for r in self.readers:
            f=r['function'];v=incoming.get(f,0)|before.get((f,r['bb']),0)
            readers.append(dict(r,reachable=f in incoming,discharged=f in incoming and bool(v&self.bit[r['global_']]),local=bool(before.get((f,r['bb']),0)&self.bit[r['global_']])))
        baseline=read_json(self.args.baseline/'once-inventory.json.gz');original=[]
        for s in baseline:
            for r in s['unwrapping_readers']:
                matches=[v for v in readers if v['definition']==r['function'] and v['bb']==r['bb'] and v['global_']==r['global_']]
                original.append(dict(r,instances=len(matches),discharged=bool(matches) and all(x['discharged'] for x in matches),unreachable=not matches or not any(x['reachable'] for x in matches)))
        for e in entries:e['unproved']=self.names(req[e['entry']]&~self.bits(e['provided']))
        boot_checks=[]
        for step in self.boot['steps']:
            for f in sorted(self.defs.get(step['function'],())):
                boot_checks.append(dict(function=f,phase=step['phase'],provided=step['initialized_before'],unproved=self.names(req[f]&~self.bits(step['initialized_before'])),inits=self.names(inits[f])))
        bounds=[]
        if variant=='declared':
            for f,i in self.fs.items():
                tm=i.get('trait_method')
                if tm and '::ops::function::Fn' in tm:continue  # callbacks have entry contracts
                violated=tm and ((f in paths or req[f]) if self.bounded(tm) else req[f]&~self.bootfacts)
                if violated:
                    bounds.append(dict(function=f,definition=i['definition'],method=i['trait_method'],span=i['span'],may_sleep=f in paths,needs=self.names(req[f]),excess_needs=self.names(req[f] if self.bounded(tm) else req[f]&~self.bootfacts),chain=path_to(f,paths) if f in paths else []))
        grouped={}
        bound_instance_count=len(bounds)
        for b in bounds:
            key=b['definition']
            if key not in grouped:grouped[key]=dict(b,instances=[])
            grouped[key]['instances'].append(b['function'])
            grouped[key]['needs']=sorted(set(grouped[key]['needs'])|set(b['needs']))
            grouped[key]['excess_needs']=sorted(set(grouped[key]['excess_needs'])|set(b['excess_needs']))
            grouped[key]['may_sleep'] |= b['may_sleep']
            if b['chain'] and (not grouped[key]['chain'] or len(b['chain'])<len(grouped[key]['chain'])):grouped[key]['chain']=b['chain']
        bounds=list(grouped.values())
        summary=dict(instances=len(self.fs),edges=sum(len(set().union(*(targets[(f,c['bb'])] for c in i['calls']))) for f,i in self.fs.items()),sleep_sites=len(violations),sleep_unique_source_sites=len({(v['definition'],v['bb']) for v in violations}),sleep_by_crate=dict(co.Counter('aster_core' if v['function'].startswith('aster_core::') else 'ostd' if v['function'].startswith('ostd::') else 'others' for v in violations)),atomic_entry_violations=len(atomic),bound_violations=len({b['definition'] for b in bounds}),bound_instances=bound_instance_count,once_warnings_removed=len(pre)-len(violations),once_suppressed_sites=len(suppressed),readers=len(readers),original_readers=len(original),original_discharged=sum(r['discharged'] for r in original),original_core_discharged=sum(r['discharged'] and r['function'].startswith('aster_core::') for r in original),original_unreachable=sum(r['unreachable'] for r in original),vtable_fallback_sites=len(fallback),unresolved_sites=len(unknown),boot_unproved_obligations=sum(len(s['unproved']) for s in boot_checks),entry_unproved_obligations=sum(len(e['unproved']) for e in entries),must_rounds=rounds,seconds=time.monotonic()-t)
        out=self.args.out
        for name,obj in [('sleep',violations),('atomic-entries',atomic),('bound-violations',bounds),('readers',original),('instance-readers',readers),('entries',entries),('boot-checks',boot_checks),('gaps',dict(fallback=fallback,unknown=unknown)),('once-suppression',suppressed)]:write_json(out/f'{variant}-{name}.json.gz',obj)
        for f in self.fs:
            if not req[f] and not inits[f] and f not in paths:continue
            self.effects.setdefault(f,{})[variant]=[hex(req[f]),hex(inits[f]),hex(incoming[f]) if f in incoming else None,f in paths]
        print(json.dumps(summary,indent=2),flush=True)
        return summary


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--facts',type=Path,required=True);ap.add_argument('--out',type=Path,default=HERE/'results');ap.add_argument('--protocol',type=Path,default=HERE/'ctx-protocol.toml');ap.add_argument('--baseline',type=Path,default=HERE.parent/'ctx-effects/results');args=ap.parse_args();args.out.mkdir(exist_ok=True,parents=True)
    start=time.monotonic();a=Analysis(args);summary={v:a.run_variant(v) for v in ('join','declared','direct-only')}
    calls=list(a.sites.values());unresolved=[c for c in calls if c['kind'] in ('dyn','trait-generic','fn-pointer')]
    dyn=[c for c in calls if c['kind']=='dyn'];lib=lambda c:(c.get('trait_method') or '').split('::',1)[0] not in a.crates
    escapes=[dict(function=f,**e) for f,i in a.fs.items() for e in i['escapes']]
    for k,c in a.sites.items():
        if any(x in (c.get('callee_name') or '') for x in ('::forget','ManuallyDrop','Box::new','Arc::new')) and any(g['local']==arg.get('local') for g in a.fs[k[0]]['guard_locals'] for arg in c.get('args',[])):
            escapes.append(dict(a.row(k),kind='escape-call-candidate',callee=c.get('callee_name')))
    summary['graph']=dict(crates=len(a.crates),instances=len(a.fs),duplicate_instances_merged=a.duplicates,calls=sum(c['kind']!='drop' for c in calls),drops=sum(c['kind']=='drop' for c in calls),dyn_std_library=sum(lib(c) for c in dyn),dyn_kernel=sum(not lib(c) for c in dyn),dyn_fn=sum('::ops::function::Fn' in (c.get('trait_method') or '') for c in dyn),fn_pointer=sum(c['kind']=='fn-pointer' for c in calls),trait_unresolved=sum(c['kind']=='trait-generic' for c in calls),generic_calls_resolved=sum(c.get('was_generic',False) and c['kind'] in ('direct','closure') for c in calls),closure_calls=sum(c['kind']=='closure' for c in calls),guard_sites=sum(bool(c['guards']) for c in calls),guard_unique_source_sites=len({(a.fs[f]['definition'],b) for (f,b),c in a.sites.items() if c['guards']}),vtables=len(a.vtables),unhandled_unsizes=sum(v['trait'] is None and 'dyn ' in v['target_type'] for v in a.vtables),external_targets=len({t for k,c in a.sites.items() for t in ([c['callee']] if c.get('callee') else c.get('drop_targets',[])) if t not in a.fs}),assembly_bodies=sum(bool(i['assembly']) for i in a.fs.values()),assembly_sites=sum(len(i['assembly']) for i in a.fs.values()),guard_escape_candidates=len(escapes),unassociated_once=len(a.unassociated))
    old_sites={}
    for p in sorted((args.baseline/'facts').glob('*.json*')):
        for f in read_json(p)['functions']:
            for c in f['calls']:
                if c['kind']=='trait-generic':old_sites[(f['id'],c['bb'])]=c
    matched=co.defaultdict(list)
    for (f,b),c in a.sites.items():
        key=(a.fs[f]['definition'],b)
        if key in old_sites:matched[key].append(c)
    summary['graph'].update(v1_generic_sites=len(old_sites),v1_generic_sites_represented=len(matched),v1_generic_sites_now_all_exact=sum(all(c['kind'] in ('direct','closure') for c in cs) for cs in matched.values()),v1_fn_trait_sites_now_all_exact=sum('::ops::function::Fn' in (old_sites[k].get('trait_method') or '') and all(c['kind'] in ('direct','closure') for c in cs) for k,cs in matched.items()),unresolved_single_target_sites=len(unresolved),external_call_incidences=sum(c.get('callee') is not None and c['kind'] in ('direct','closure') and c['callee'] not in a.fs for c in calls),fn_pointer_without_recovered_target=sum(c['kind']=='fn-pointer' and not c.get('pointer_targets') for c in calls),once_parameter_helper_sites=len(a.helper_sites),guard_calls=sum(c['kind']!='drop' and bool(c['guards']) for c in calls),guard_drops=sum(c['kind']=='drop' and bool(c['guards']) for c in calls),guard_sites_by_crate=dict(co.Counter('aster_core' if f.startswith('aster_core::') else 'ostd' if f.startswith('ostd::') else 'others' for (f,b),c in a.sites.items() if c['guards'])),fn_pointer_without_instance_target=sum(c['kind']=='fn-pointer' and not any(t in a.fs for t in c.get('pointer_targets',[])) for c in calls),deferred_callback_entries=len(a.deferred),atomic_trait_and_sync_entries=len(a.atomic_entries),boundaries_by_reason=dict(co.Counter(v for k,v in a.boundaries.items() if k not in a.fs)),assembly_unique_source_sites=len({s for i in a.fs.values() for s in i['assembly']}),dynamic_drop_sites=sum(c['kind']=='drop' and 'dyn ' in c.get('dropped_type','') for c in calls))
    summary['annotation']=dict(bytes=args.protocol.stat().st_size,lines=len(args.protocol.read_text().splitlines()),method_patterns=len(a.protocol['methods']['non_sleeping_no_init']),registration_patterns=sum(map(len,a.protocol['registration'].values())),atomic_trait_patterns=len(a.protocol['atomic']['trait_methods']),atomic_callback_patterns=len(a.protocol['atomic']['synchronous_callbacks']),lifecycle_completed_entries=len(a.protocol['lifecycle'].get('user_completed',[])),syscall_patterns=len(a.protocol['lifecycle']['syscall']))
    write_json(args.out/'effects.json.gz',dict(globals=a.globals,fields=['needs_hex','inits_hex','provided_hex','may_sleep'],functions=a.effects))
    for variant in ('join','declared','direct-only'):
        old=args.out/f'{variant}-effects.json.gz'
        if old.exists():old.unlink()
    summary['analysis_seconds']=time.monotonic()-start
    write_json(args.out/'summary.json',summary);write_json(args.out/'guard-escapes.json.gz',escapes);write_json(args.out/'once-unassociated.json.gz',a.unassociated);write_json(args.out/'vtables.json.gz',a.vtables)
    write_json(args.out/'boundaries.json.gz',{k:v for k,v in a.boundaries.items() if k not in a.fs})
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
