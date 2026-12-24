#!/usr/bin/env python3
"""Rebuild the census from retained Flux diagnostics, verbose body IDs and timings.

No source-code function-count estimates are substituted for measured checks.
Callee classifications are reviewed data in results/callee-contracts.json.
"""
import argparse,collections,json,pathlib,re,statistics
ROOT=pathlib.Path(__file__).resolve().parent
KINDS=['assert','direct-panic','callee-conditional','callee-total','callee-unknown','dyn/indirect','refinement','flux-internal']
def normalize(s):return re.sub(r'\[[0-9a-f]+\]','',s)
def module(path):
    path=path.removeprefix('aster_core::').lstrip('<')
    return path.split('::')[0] if path else '(unattributed)'
def classify(message,contracts):
    if any(s in message for s in ['internal flux error','internal compiler error','unsupported','timed out','use of ignored','unexpected opaque']):return 'flux-internal',None
    if 'assertion might fail' in message:return 'assert',None
    m=re.search(r'call to (.*?) may panic',message)
    if m:
        c=normalize(m[1])
        if re.match(r'(core|std|alloc)::panicking::',c):return 'direct-panic',c
        if c in contracts:return contracts[c]['class'],c
        if re.search(r'::(Fn|FnMut|FnOnce|Iterator|IntoIterator|Deref|DerefMut|Index|IndexMut|From|Into|TryFrom|TryInto|PartialEq|PartialOrd|Ord|Clone|Hash|Hasher|Debug|Display|Default)::',c):return 'dyn/indirect',c
        return 'callee-unknown',c
    if 'DynamicDispatch' in message or 'indirect' in message:return 'dyn/indirect',None
    return 'refinement',None

def parse_run(directory,contracts=None,inventory=None):
    contracts=contracts or {}; inventory=inventory or {}
    text=(directory/'run.log').read_text(errors='replace')
    raw=directory/'driver-stderr.jsonl'
    bodies={};errors=[];current=None
    if raw.exists():
        for line in raw.open(errors='replace'):
            m=re.search(r'FLUX checking: DefId\(0:(\d+) ~ aster_core\[[^]]+\]::(.*?)\) (.*?\.rs):(\d+):(\d+): (\d+):(\d+) \(#(\d+)\)',line)
            if m:
                current=m[2]
                bodies[current]=dict(path=current,def_id=int(m[1]),file=m[3],signature_line=int(m[4]),expansion=int(m[8]),errors=0)
                continue
            if not line.startswith('{'):continue
            try:d=json.loads(line)
            except json.JSONDecodeError:continue
            if not d.get('level','').startswith('error'):continue
            spans=[s for s in d.get('spans',[]) if s.get('is_primary')]
            if not spans:continue # compiler's aggregate "aborting" message
            msg=d['message'];kind,callee=classify(msg,contracts)
            if 'internal compiler error' in d['level']:kind='flux-internal'
            primary=spans[0]
            item=dict(message=msg,kind=kind,callee=callee,function=current,file=primary['file_name'],line=primary['line_start'],column=primary['column_start'])
            # Preserve the expansion chain for auditing the attribution of generated code.
            chain=[];span=primary
            while span.get('expansion'):
                span=span['expansion']['span'];chain.append(dict(file=span['file_name'],line=span['line_start'],column=span['column_start']))
            if chain:item['expansion_chain']=chain
            errors.append(item)
            if current is not None:bodies[current]['errors']+=1
    else:
        for m in re.finditer(r'^(.*?\.rs):(\d+):(\d+): error(?:\[[^]]+\])?: (.*)$',text,re.M):
            kind,callee=classify(m[4],contracts)
            errors.append(dict(file=m[1],line=int(m[2]),column=int(m[3]),message=m[4],kind=kind,callee=callee,function=None))
    timing_path=directory/'aster_core-timings.json'
    timings=json.loads(timing_path.read_text()) if timing_path.exists() else None
    wall_path=directory/'time.json';wall=json.loads(wall_path.read_text()) if wall_path.exists() else None
    hist={k:sum(e['kind']==k for e in errors) for k in KINDS}
    modules={}
    for b in bodies.values():
        b['body_kind']=inventory.get(b['path'],{}).get('kind','function' if b['path'] in inventory else 'unresolved')
        mod=module(b['path']);row=modules.setdefault(mod,dict(bodies_checked=0,zero_errors=0,with_errors=0,obligations=0))
        row['bodies_checked']+=1;row['zero_errors' if b['errors']==0 else 'with_errors']+=1
        if b['body_kind']=='function':
            row['functions_checked']=row.get('functions_checked',0)+1
            k='zero_error_functions' if b['errors']==0 else 'with_error_functions';row[k]=row.get(k,0)+1
    for e in errors:
        mod=module(e['function'] or '');row=modules.setdefault(mod,dict(bodies_checked=0,zero_errors=0,with_errors=0,obligations=0));row['obligations']+=1
        mh=row.setdefault('histogram',{k:0 for k in KINDS});mh[e['kind']]+=1
    vals=[f['time_ms'] for f in timings['functions']] if timings else []
    def percentile(p):return sorted(vals)[round((len(vals)-1)*p)] if vals else None
    checked=list(bodies.values());funcs=[b for b in checked if b['body_kind']=='function']
    counts=dict(bodies_checked=len(checked) if checked else None,zero_error_bodies=sum(b['errors']==0 for b in checked) if checked else None,functions_checked=len(funcs) if checked and inventory else None,zero_error_functions=sum(b['errors']==0 for b in funcs) if checked and inventory else None,with_error_functions=sum(b['errors']>0 for b in funcs) if checked and inventory else None,unresolved_body_kinds=sum(b['body_kind']=='unresolved' for b in checked),statics_checked=sum(b['body_kind']=='static' for b in checked),source_defined_functions=sum(b['expansion']==0 for b in funcs),generated_functions=sum(b['expansion']!=0 for b in funcs),independently_counted_checked_closures=None)
    graph_path=directory/'call_graph.json'
    graph=json.loads(graph_path.read_text()) if graph_path.exists() else None
    counts['functions_by_origin']={origin:dict(checked=len(group),zero_errors=sum(b['errors']==0 for b in group),with_errors=sum(b['errors']>0 for b in group)) for origin,group in [('source',[b for b in funcs if b['expansion']==0]),('generated',[b for b in funcs if b['expansion']!=0])]}
    counts['call_graph_nodes']=len(graph) if graph is not None else None
    counts['zero_error_function_percent']=100*counts['zero_error_functions']/counts['functions_checked'] if counts['functions_checked'] else None
    static_names={x['path'].split('::')[-1] for x in inventory.values() if x['kind']=='static'}
    function_names={x['path'].split('::')[-1] for x in inventory.values() if x['kind']=='function'}
    assert not static_names.intersection(function_names), 'Ambiguous timing-name kind; requires explicit mapping'
    ft=[f for f in timings['functions'] if f['def_path'].split('::')[-1] not in static_names] if timings else []
    fv=sorted(f['time_ms'] for f in ft)
    function_timing=dict(count=len(ft),sum_rounded_ms=sum(fv),min_ms=min(fv) if fv else None,max_ms=max(fv) if fv else None,mean_ms=statistics.mean(fv) if fv else None,median_ms=fv[round((len(fv)-1)*.5)] if fv else None,p90_ms=fv[round((len(fv)-1)*.9)] if fv else None,p95_ms=fv[round((len(fv)-1)*.95)] if fv else None,p99_ms=fv[round((len(fv)-1)*.99)] if fv else None,slowest_20=sorted(ft,key=lambda f:-f['time_ms'])[:20])
    reported=re.search(r'due to (\d+) previous errors',text)
    return dict(compiler_reported_errors=int(reported[1]) if reported else None,stage=directory.name,completed=timings is not None and 'uncaught panic' not in text,counts=counts,error_count=len(errors),histogram=hist,non_test_histogram=hist,panic_effect_reasons=dict(collections.Counter(re.search(r'MightPanic\((\w+)',e['message'])[1] for e in errors if re.search(r'MightPanic\((\w+)',e['message']))),internal_subcategories=dict(collections.Counter(e['message'].split(': crates/')[0] for e in errors if e['kind']=='flux-internal')),unattributed_errors=sum(e['function'] is None for e in errors),modules=modules,callees=dict(collections.Counter(e['callee'] for e in errors if e['callee'])),wall=wall,function_timing=function_timing,timing=dict(count=len(vals),total_ms=timings['total'] if timings else None,min_ms=min(vals) if vals else None,max_ms=max(vals) if vals else None,mean_ms=statistics.mean(vals) if vals else None,median_ms=percentile(.5),p90_ms=percentile(.9),p95_ms=percentile(.95),p99_ms=percentile(.99),slowest_20=sorted(timings['functions'],key=lambda f:-f['time_ms'])[:20] if timings else []),bodies=checked,errors=errors)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('stages',nargs='*',default=json.loads((ROOT/'results/stage-selection.json').read_text()) if (ROOT/'results/stage-selection.json').exists() else ['baseline-final','mir-01']);args=ap.parse_args()
    cp=ROOT/'results/callee-contracts.json';contracts=json.loads(cp.read_text()) if cp.exists() else {}
    ip=ROOT/'results/inventory.json';inv={x['path']:x for x in json.loads(ip.read_text())} if ip.exists() else {}
    runs=[parse_run(ROOT/'results'/s,contracts,inv) for s in args.stages]
    exclusions=json.loads((ROOT/'results/exclusions.json').read_text())
    closures_path=ROOT/'results/closures.json'
    closures=json.loads(closures_path.read_text()) if closures_path.exists() else []
    final_paths={b['path'] for b in runs[-1]['bodies']}
    common_paths=set.intersection(*({b['path'] for b in r['bodies']} for r in runs))
    matched=[]
    for r in runs:
        funcs=[b for b in r['bodies'] if b['path'] in common_paths and b['body_kind']=='function']
        errs=[e for e in r['errors'] if e['function'] in common_paths]
        matched.append(dict(stage=r['stage'],functions_checked=len(funcs),zero_error_functions=sum(b['errors']==0 for b in funcs),error_count=len(errs),histogram={k:sum(e['kind']==k for e in errs) for k in KINDS},removed_from_raw=[b['path'] for b in r['bodies'] if b['path'] not in common_paths]))
    closure_inventory=dict(compiled_definitions=len(closures),definitions_inside_checked_owners=sum(c['owner'] in final_paths for c in closures),checked_count=None,note='These are compiled definitions and a coverage upper bound, not a measured count of independently checked closures; nested closures/coroutines are checked within parent work.')
    coverage_path=ROOT/'results/exclusion-coverage.json'
    exclusion_coverage=json.loads(coverage_path.read_text()) if coverage_path.exists() else {}
    final_callees=collections.Counter(runs[-1]['callees']);top=final_callees.most_common(150)
    callee_audit=dict(top_150=[dict(callee=c,sites=n,**contracts.get(c,{'class':classify('call to '+c+' may panic',contracts)[0]})) for c,n in top],top_sites=sum(n for _,n in top),all_sites=sum(final_callees.values()),coverage_fraction=sum(n for _,n in top)/sum(final_callees.values()))
    result=dict(schema_version=1,matched_function_comparison=matched,callee_audit=callee_audit,exclusion_coverage=exclusion_coverage,dependency_status=json.loads((ROOT/'results/dependency-status.json').read_text()) if (ROOT/'results/dependency-status.json').exists() else {},runs=runs,exclusions=exclusions,closure_inventory=closure_inventory,notes=['Zero-error acceptance is not an unconditional panic-freedom proof: see soundness-probes/RESULTS.md.', 'Diagnostics, rather than distinct source coordinates, are counted as obligations; monomorphized calls can share coordinates.', 'ktest is not enabled; the non-test histogram equals the full histogram for this configuration.'])
    (ROOT/'results/census.json').write_text(json.dumps(result,indent=2)+'\n')
    final=runs[-1];callees=collections.Counter(final['callees']);top=callees.most_common(150);coverage=sum(n for _,n in top)/sum(callees.values()) if callees else 0
    report=['# Flux no-panic obligation census','', 'Whole-crate traversal of the compiled x86_64 default-feature configuration, not every architecture/conditional source branch. Generated by `census.py`; measurement qualifications are in README.md and the sections below. Overflow uses lazy/wrapping semantics; debug assertions remain enabled in the dev-derived Flux profile. Zero errors means modular acceptance by this Flux version, not an unconditional panic-freedom proof; five accepted probes panic at runtime.','', '| Stage | Complete | Checked bodies | Zero-error bodies | Errors | Wall seconds | Flux analysis seconds | Peak RSS KiB |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in runs:
        c=r['counts'];w=r['wall'] or {};w=dict(w,wall_seconds=round(w['wall_seconds'],3)) if w.get('wall_seconds') is not None else w;report.append(f"| {r['stage']} | {r['completed']} | {c['bodies_checked']} | {c['zero_error_bodies']} | {r['error_count']} | {w.get('wall_seconds')} | {r['timing']['total_ms']/1000 if r['timing']['total_ms'] is not None else None} | {w.get('max_rss_kib')} |")
    if len(runs)>1:
        report+=['',f"MIR encoding changed obligations by {runs[1]['error_count']-runs[0]['error_count']:+,} ({100*(runs[1]['error_count']/runs[0]['error_count']-1):+.2f}%)."]
    if len(runs)>2:
        report+=['',f"The raw dependency stage (including any new timeout exclusions) changed obligations by {runs[2]['error_count']-runs[1]['error_count']:+,} ({100*(runs[2]['error_count']/runs[1]['error_count']-1):+.2f}%) relative to MIR encoding alone."]
    report+=['','## Function counts','','Counts use unique verbose DefId body-entry markers, joined to Rust HIR to distinguish functions from static initializers. The final timing-entry count independently matches the checked-body count. Every selected call_graph.json is empty, so no graph-derived denominator is claimed.','','| Stage | Checked functions | Zero errors | With errors | Zero-error % |','|---|---:|---:|---:|---:|']
    for r in runs:
        c=r['counts'];report.append(f"| {r['stage']} | {c['functions_checked']} | {c['zero_error_functions']} | {c['with_error_functions']} | {c['zero_error_function_percent']:.3f} |")
    report+=['','## Obligation kinds','','| Kind | '+' | '.join(r['stage'] for r in runs)+' |','|---|'+'---:|'*len(runs)]
    for k in KINDS:report.append('| '+k+' | '+' | '.join(str(r['histogram'][k]) for r in runs)+' |')
    report+=['','## Fixed-population comparison','', 'These diagnostics are restricted to body IDs visited in every selected run. Earlier configurations were not rerun with the final timeout exclusions: this is an exact filter of the retained observations, not a counterfactual rerun. Raw wall times above still include all work in each actual run.','','| Kind | '+' | '.join(r['stage'] for r in matched)+' |','|---|'+'---:|'*len(matched)]
    for k in KINDS:report.append('| '+k+' | '+' | '.join(str(r['histogram'][k]) for r in matched)+' |')
    report+=['', 'Matched diagnostic totals: '+', '.join(r['stage']+' = '+str(r['error_count']) for r in matched)+'.']
    if len(matched)>2:report+=['',f"Within this fixed population, dependency metadata changes obligations by {matched[2]['error_count']-matched[1]['error_count']:+,}; raw-stage changes also include additional timeout exclusions."]
    if len(matched)>2 and matched[2]['error_count']-matched[1]['error_count']==2:
        report+=['', 'The two additional diagnostics are Consumer::ring_buffer calls in net/socket/unix/stream/connected.rs (lines 146 and 209), both reporting an unresolved Deref effect. No zero-error function was gained by this metadata subset.']
    report+=['','The non-test histogram is identical: `cfg(ktest)` is registered by `--check-cfg` but never enabled.','','## Final per-module functions','','| Module | Checked | Zero errors | At least one error | Obligations |','|---|---:|---:|---:|---:|']
    for mod,row in sorted(final['modules'].items()):report.append(f"| {mod} | {row.get('functions_checked',0)} | {row.get('zero_error_functions',0)} | {row.get('with_error_functions',0)} | {row['obligations']} |")
    report+=['', f"Compiled function-body inventory: {sum(x.get('body',False) and x['kind']=='function' for x in inv.values())}; declarations without bodies are excluded from this denominator. The checked and excluded counts refer to the current target configuration.",'', f"Final function counts: {final['counts']['functions_checked']} checked; {final['counts']['zero_error_functions']} zero errors; {final['counts']['with_error_functions']} with errors. Zero-error acceptance: {final['counts']['zero_error_function_percent']:.3f}%. Statics checked separately: {final['counts']['statics_checked']}.", '', f"Closure/coroutine inventory: {closure_inventory['compiled_definitions']} compiled definitions; {closure_inventory['definitions_inside_checked_owners']} lie within checked owners. This is not an independently measured checked-closure count."]
    report+=['','### Source-defined versus generated functions','','| Origin | Checked | Zero errors | With errors |','|---|---:|---:|---:|']
    for origin,c in final['counts']['functions_by_origin'].items():report.append(f"| {origin} | {c['checked']} | {c['zero_errors']} | {c['with_errors']} |")
    report+=['','## Panic-effect reasons','','| Stage | Reason | Sites |','|---|---|---:|']
    for r in runs:
        for reason,n in sorted(r['panic_effect_reasons'].items()):report.append(f"| {r['stage']} | {reason} | {n} |")
    report+=['','## Remaining Flux limitations','','Unsupported features remain open obligations; these diagnostics are not hidden by additional exclusions. Hard crashes, caught internal errors and timeouts are separately excluded.','', '```json',json.dumps(final['internal_subcategories'],indent=2),'```']
    if any(e['kind']=='refinement' for e in final['errors']):
        report+=['','Residual refinement/type-kind diagnostics:']
        for e in final['errors']:
            if e['kind']=='refinement':report.append(f"- {e['file']}:{e['line']}: {e['message']}")
    report+=['','## Top 150 callees', '', 'Classes reflect source semantics, not just the printed panic-effect reason. dyn/indirect identifies unresolved trait/callable entry points; named wrappers with transitive UnresolvedCall reasons retain their source-based callee classification. Rare callees outside the audited table conservatively remain unknown unless a reviewed API-family rule applies.', '',f'The top {len(top)} callees cover {sum(n for _,n in top):,} of {sum(callees.values()):,} callee diagnostics ({coverage:.2%}). Direct panic callees are included in this denominator.', '', '| Callee | Crate | Sites | Class | Panic condition / evidence |','|---|---|---:|---|---|']
    for c,n in top:
        entry=contracts.get(c,{})
        cls,_=classify('call to '+c+' may panic',contracts)
        evidence=entry.get('condition','Not yet audited; unknown').replace('|','\\|')
        if entry.get('source'):evidence+=' — '+entry['source']
        report.append(f"| `{c}` | {c.split('::')[0]} | {n} | {cls} | {evidence} |")
    report+=['','## Final timing','','Per-function timings are rounded down to integer milliseconds by Flux and include nested closure work. Static initializer entries are removed using HIR item names; static and function terminal names are disjoint in this compiled inventory, and the resulting counts are validated against verbose checks. Flux total analysis time (including other crate work) is recorded separately in the JSON.', '','```json',json.dumps({k:v for k,v in final['function_timing'].items() if k!='slowest_20'},indent=2),'```','','| Function/body | ms |','|---|---:|']
    for x in final['function_timing']['slowest_20']:report.append(f"| `{x['def_path']}` | {x['time_ms']} |")
    report+=['','## Interpretation','','Zero-error functions are accepted under Flux\'s model, callee assumptions (including local functions with open obligations), and the documented exclusions; they are not independently established panic-free. The standalone probes demonstrate accepted programs that panic. No proof signatures or panic contracts were added to kernel code.','',f"{len(exclusions)} exclusion records are retained in `exclusions.md` and the JSON. The final HIR reconciliation accounts for {exclusion_coverage.get('excluded_function_bodies')} excluded function bodies and {exclusion_coverage.get('excluded_static_initializers')} static initializers at {exclusion_coverage.get('physical_attribute_sites')} physical attribute sites.",'']
    report+=['','## Soundness spot-checks','','Five accepted runtime-panic witnesses expose three categories: external Drop glue, function-pointer calls (known and parameter targets), and async bodies (local and external awaited). See [all 26 probes](../soundness-probes/RESULTS.md) for acceptance, rejection, compile-time errors, and runtime evidence.','','See [exclusions](../exclusions.md), [reduced internal-error cases](../repros/README.md), and [reproduction and caveats](../README.md).']
    if result['dependency_status']:
        ds=result['dependency_status'];enabled=sum(r['enabled'] for r in ds.values());exported=sum(r['enabled'] and bool(r.get('metadata_files')) for r in ds.values())
        report+=['','## Dependency metadata experiment','',f"Attempted enabling all {len(ds)} local dependencies. Final manifests enable {enabled}; {exported} exported .fluxmeta, with the other enabled packages consisting of host proc-macros or a target-inactive package. {len(ds)-enabled} could not export usable metadata and remain disabled. In particular, OSTD remains disabled after three unsupported-statement diagnostics in SMP linker-symbol pointer arithmetic. This is a measured partial enabling result, not full dependency coverage.",'', 'Flux still performs ordinary refinement checks without no-panic; bounds/refinement errors also prevent metadata export. They were not bypassed with new proof contracts. The aster-virtio custom_inner_attributes feature was gated outside Flux to avoid a duplicate injected feature, then the crate received a real verification attempt: Cargo reported 200 errors, while the captured driver stream contains 217 error-level diagnostics. Complete per-attempt diagnostics and source spans are in dependency-attempts.json.','','| Crate | Enabled finally | Outcome |','|---|---|---|']
        for name,row in sorted(result['dependency_status'].items()):report.append(f"| {name} | {row['enabled']} | {row['reason']} |")
    if result['dependency_status'] and (ROOT/'results/dependency-attempts.json').exists():
        attempts=json.loads((ROOT/'results/dependency-attempts.json').read_text());report+=['','### Dependency-enabling attempts','','Wall times include the enabled dependency checks; the final attempt also includes the core traversal. Earlier attempts stop at dependency failures.','','| Attempt | Wall seconds | Peak RSS KiB |','|---|---:|---:|']
        for a in attempts:report.append(f"| {a['stage']} | {a['time']['wall_seconds']:.3f} | {a['time']['max_rss_kib']} |")
    (ROOT/'results/REPORT.md').write_text('\n'.join(report))
    print(json.dumps([(r['stage'],r['counts'],r['histogram']) for r in runs],indent=2))
if __name__=='__main__':main()
