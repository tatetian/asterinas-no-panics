#!/usr/bin/env python3
"""Build a diagnostic ledger from captured Flux JSON, verbose body markers and summary.

Only completed, unfiltered traversals are eligible. IDs omit lines, but ordinal IDs
can shift when an earlier obligation in the same body/sink is added or removed.
S6 marks implicit/unclassified refinements; tool limitations have sink=null. Absent Drop edges are NOT invented.
"""
import argparse,collections,gzip,json,pathlib,re,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts'))
import census
CENSUS=ROOT/'results/inputs'
def read(p):
    p=pathlib.Path(p)
    return gzip.open(p,'rt').read() if p.suffix=='.gz' else p.read_text()
def parse(stage):
    original=pathlib.Path(stage).resolve()
    stage_name=pathlib.Path(stage).name
    scratch=tempfile.TemporaryDirectory(prefix='p8-ledger-')
    stage=pathlib.Path(scratch.name)
    for source in original.iterdir():
        if source.is_file(): (stage/source.name).symlink_to(source)
    # census parser uses plain files; transparently expand just while parsing.
    temporary=[]
    for name in ['run.log','driver-stderr.jsonl','aster_core-timings.json']:
        p=stage/name
        if not p.exists() and p.with_name(name+'.gz').exists():
            p.write_text(read(p.with_name(name+'.gz')));temporary.append(p)
    try:
        contracts=json.loads((CENSUS/'callee-contracts.json').read_text())
        inventory={x['path']:x for x in json.loads(read(CENSUS/'inventory.json.gz'))}
        run=census.parse_run(stage,contracts,inventory)
        run['stage']=stage_name
        raw=[]
        for line in (stage/'driver-stderr.jsonl').open():
            if not line.startswith('{'):continue
            d=json.loads(line)
            spans=[sp for sp in d.get('spans',[]) if sp.get('is_primary')]
            if not d.get('level','').startswith('error') or not spans:continue
            sp=spans[0]
            notes=[nsp for child in d.get('children',[]) if 'condition' in child.get('message','') for nsp in child.get('spans',[])]
            raw.append(dict(primary_label=sp.get('label'),source_text=' '.join(t['text'] for t in sp.get('text',[])),conditions=[dict(file=n['file_name'],line=n['line_start'],text=' '.join(t['text'] for t in n.get('text',[]))) for n in notes]))
        if len(raw)!=len(run['errors']):raise ValueError('diagnostic enrichment count mismatch')
        for e,extra in zip(run['errors'],raw):e.update(extra)
        # Flux can reject an impl/trait signature before emitting a body marker.
        # Recover those owners from exact HIR signature coordinates, rather than
        # attributing their diagnostics to the previously visited body.
        baseline=json.loads(read(ROOT/'results/baseline-final.json.gz'))
        expected={b['path'] for b in baseline['bodies']}
        marked={b['path'] for b in run['bodies']}
        missing=expected-marked
        signatures=collections.defaultdict(list)
        for name in missing:
            item=inventory.get(name)
            if item:signatures[item['file'],item['start_line'],item['start_col']].append(item)
        recovered={}
        for e in run['errors']:
            candidates=signatures[e['file'],e['line'],e['column']]
            if len(candidates)==1:
                item=candidates[0];e['previous_marker_owner']=e['function'];e['function']=item['path']
                recovered[item['path']]=item
        for name,item in recovered.items():
            run['bodies'].append(dict(path=name,def_id=None,file=item['file'],signature_line=item['start_line'],expansion=item['expansion'],errors=0,body_kind=item['kind'],verification_phase='interface-rejected-before-body'))
        errors_by_owner=collections.Counter(e['function'] for e in run['errors'])
        for b in run['bodies']:b['errors']=errors_by_owner[b['path']]
        run['interface_rejected_owners']=sorted(recovered)
        run['unvisited_expected_owners']=sorted(missing-recovered.keys())
        if run['unvisited_expected_owners']:raise ValueError('unaccounted expected bodies: '+str(run['unvisited_expected_owners']))
        c=run['counts'];c['bodies_processed']=len(run['bodies']);c['interface_rejected_bodies']=len(recovered)
        c['zero_error_bodies']=sum(b['errors']==0 for b in run['bodies'])
        functions=[b for b in run['bodies'] if b['body_kind']=='function']
        c['functions_processed']=len(functions);c['zero_error_functions']=sum(b['errors']==0 for b in functions)
        c['with_error_functions']=sum(b['errors']>0 for b in functions)
        c['zero_error_function_percent']=100*c['zero_error_functions']/len(functions)
        c['functions_by_origin']={origin:dict(checked=sum('verification_phase' not in b for b in group),processed=len(group),zero_errors=sum(b['errors']==0 for b in group),with_errors=sum(b['errors']>0 for b in group)) for origin,group in [('source',[b for b in functions if b['expansion']==0]),('generated',[b for b in functions if b['expansion']!=0])]}
        run['modules']={}
        for b in run['bodies']:
            mod=census.module(b['path']);row=run['modules'].setdefault(mod,dict(bodies_processed=0,bodies_checked=0,zero_errors=0,with_errors=0,obligations=0))
            row['bodies_processed']+=1;row['bodies_checked']+='verification_phase' not in b
            row['zero_errors' if b['errors']==0 else 'with_errors']+=1
        for e in run['errors']:
            row=run['modules'][census.module(e['function'])];row['obligations']+=1
            hist=row.setdefault('histogram',collections.Counter());hist[e['kind']]+=1

        command=json.loads((stage/'command.json').read_text()) if (stage/'command.json').exists() else {}
        log=(stage/'run.log').read_text(errors='replace')
        run['summary_lines']=[l for l in log.splitlines() if 'summary' in l.lower() or 'checked' in l and 'functions' in l]
        run['full']=command.get('full',True) and not any(x in command.get('fluxflags','') for x in ['-Finclude','only-check'])
        if not run['full']: raise ValueError('filtered run cannot produce a proof ledger')
        if not run['completed']: raise ValueError('incomplete traversal cannot mark bodies clean')
        if not run['bodies'] or run['unattributed_errors']: raise ValueError('missing body inventory or unattributed diagnostics')
        return run
    finally:
        scratch.cleanup()
def sink(e):
    k=e['kind'];c=e.get('callee') or ''
    if k=='assert':return 'S1'
    if k=='direct-panic':return 'S2'
    if k=='dyn/indirect':return 'S5'
    if k=='refinement':
        notes=' '.join(n['file'] for n in e.get('conditions',[]))
        if '/stoic-ostd-specs/' in notes:return 'S4'
        if '/specs/' in notes:return 'S3'
        if 'precondition' in (e.get('primary_label') or ''):return 'S3'
        return 'S6'
    if k=='flux-internal':return None
    if c.startswith(('core::','alloc::','std::')):return 'S3'
    return 'S4'
def records(run):
    grouped={}
    for e in run['errors']:
        key=(e['function'],e['file'],e['line'],e['column'],sink(e))
        grouped.setdefault(key,[]).append(e)
    ordinals=collections.Counter();rows=[]
    for (fn,file,line,col,sk),errors in grouped.items():
        ordinals[fn,sk]+=1
        kinds=sorted({e['kind'] for e in errors})
        conditions=list(dict.fromkeys(e.get('callee') or '; '.join(n['text'].strip() for n in e.get('conditions',[])) or e['message'] for e in errors))
        context=any(re.search(r'ostd::(?:sync::(?:mutex|rwmutex)|task::).*::(?:lock|read|write|upread|current)$',c) for c in conditions)
        rows.append(dict(record='obligation' if sk else 'limitation',id=f'aster_core::{fn}::{sk or "tool"}::{ordinals[fn,sk]}',function='aster_core::'+fn,span=dict(file=file,line=line,column=col),sink=sk,condition='; '.join(conditions),status='open',diagnostic_kinds=kinds,diagnostic_count=len(errors),context='ctx-assumption: requires non-atomic context; other lock invariants remain open' if context else None,details=list(dict.fromkeys(e['message'] for e in errors)),condition_spans=[n for e in errors for n in e.get('conditions',[])]))
    for b in run['bodies']:
        rows.append(dict(record='body',id='aster_core::'+b['path']+'::body',function='aster_core::'+b['path'],span=dict(file=b['file'],line=b['signature_line']),status='open' if b['errors'] else 'clean',diagnostic_count=b['errors'],body_kind=b['body_kind'],verification_phase=b.get('verification_phase','body-checked')))
    return rows

def emit(run,out):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);rows=records(run)
    with gzip.open(out/'ledger.jsonl.gz','wt') as f:
        for row in rows:f.write(json.dumps(row,separators=(',',':'))+'\n')
    ids=sorted(r['id'] for r in rows if r['record'] in ['obligation','limitation'])
    (out/'baseline.txt').write_text('\n'.join(ids)+'\n')
    mods=collections.defaultdict(collections.Counter)
    for r in rows:
        mod=census.module(r['function']);m=mods[mod]
        if r['record']=='body':m['bodies']+=1;m['clean']+=r['status']=='clean'
        else:m[r['sink'] or 'TOOL']+=1
    lines=['# Panic obligation ledger','',f"Stage: {run['stage']}. {len(ids):,} distinct open obligation/limitation records from {run['error_count']:,} diagnostics.",'','Clean means zero reported diagnostics in a completed unfiltered traversal. Existing exclusions and soundness gaps remain outside that claim. S6 marks implicit/unclassified refinement conditions. Tool limitations have separate records with sink=null. This is not a count of invisible Drop/function-pointer/async obligations.','','| Module | Bodies | Clean | S1 checks | S2 panic | S3 library | S4 external | S5 indirect | S6 implicit/model | Tool limitations |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for mod,c in sorted(mods.items()):lines.append('| '+mod+' | '+' | '.join(str(c[k]) for k in ['bodies','clean','S1','S2','S3','S4','S5','S6','TOOL'])+' |')
    lines+=['','IDs use def path + sink + occurrence ordinal, never line numbers. Def-path impl numbering and ordinal shifts limit cross-refactor stability; use this as a review ratchet, not a semantic correspondence proof.','', 'Flux summary:', '```', *run['summary_lines'],'```']
    (out/'ledger-summary.md').write_text('\n'.join(lines)+'\n')
    with gzip.open(out/f"{run['stage']}.json.gz",'wt') as f:json.dump(run,f,separators=(',',':'))
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage');p.add_argument('--out',default=str(ROOT/'results'));a=p.parse_args()
    run=parse(a.stage);rows=emit(run,a.out)
    print(json.dumps(dict(stage=run['stage'],counts=run['counts'],histogram=run['histogram'],obligations=sum(r['record']=='obligation' for r in rows),limitations=sum(r['record']=='limitation' for r in rows)),indent=2))
