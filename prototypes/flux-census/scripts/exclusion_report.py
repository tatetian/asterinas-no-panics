#!/usr/bin/env python3
"""Reconcile explicit exclusion records against the compiled HIR body inventory."""
import pathlib,json,sys,re,collections
O=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(O));import census
ROOT=pathlib.Path('/root/no-panic-tools/aster-exp')
rows=json.loads((O/'results/exclusions.json').read_text());inv=json.loads((O/'results/inventory.json').read_text())
stage=sys.argv[1] if len(sys.argv)>1 else 'baseline-final'
run=census.parse_run(O/'results'/stage,inventory={x['path']:x for x in inv});checked={b['path'] for b in run['bodies']}
exact={r['item']:r for r in rows}
def match(x):
 if x['path'] in exact:return exact[x['path']], 'recorded item'
 options=[r for r in rows if r['file']==x['file'] and r['item'].split('::')[-1]==x['path'].split('::')[-1]]
 if options:return min(options,key=lambda r:abs(r['line_before']-x['start_line'])), 'same item or shared macro template'
 options=[r for r in rows if x['path'].startswith(r['item']+'::')]
 if options:return max(options,key=lambda r:len(r['item'])), 'nested in excluded owner'
 options=[r for r in rows if r['attribute']=='trusted_derive' and r['file']==x['file'] and abs(r['line_before']-x['start_line'])<20]
 if options:return min(options,key=lambda r:abs(r['line_before']-x['start_line'])), 'trusted_derive scope'
 if x['file']=='kernel/core/comps/systree/src/utils.rs' and x['path'].split('::')[-1] in ['child','remove_child']:
  return dict(attribute='trusted (macro method)',reason='Arc child -> Arc<dyn SysObj> unsizing in generated forwarding closure; shared template exclusion',feature='macro-generated trait-object coercion',run='results/baseline-02/run.log'), 'shared macro template (expanded coverage)'
 return None,'UNEXPLAINED'
coverage=[]
for x in inv:
 if not x['body'] or x['path'] in checked:continue
 r,how=match(x)
 if x['kind']=='static':
  candidates=[r for r in rows if r['file']==x['file'] and r['item']==x['path'].split('::')[-1]]
  if candidates:r=candidates[0];how='single-static ignored module'
 coverage.append(dict(**x,attribution=how,exclusion=r))
unknown=[x for x in coverage if x['exclusion'] is None]
physical=[]
for p in list((ROOT/'kernel/core').rglob('*.rs'))+[ROOT/'flux-vendor/bitflags/src/public.rs']:
 for lineno,line in enumerate(p.read_text().splitlines(),1):
  if re.search(r'cfg_attr\(flux,\s*flux::(trusted|ignore|trusted_derive)',line):physical.append(dict(file=str(p.relative_to(ROOT)),line=lineno,attribute=line.strip()))
result=dict(stage=stage,record_count=len(rows),physical_attribute_sites=len(physical),body_inventory=sum(x['body'] for x in inv),excluded_function_bodies=sum(x['kind']=='function' for x in coverage),excluded_static_initializers=sum(x['kind']=='static' for x in coverage),attribution_counts=dict(collections.Counter(x['attribution'] for x in coverage)),unexplained=len(unknown),physical_attributes=physical,items=coverage)
(O/'results/exclusion-coverage.json').write_text(json.dumps(result,indent=2)+'\n')
lines=['# Exclusion ledger','',f"{len(rows)} diagnostic-backed ledger records; {len(physical)} physical attribute sites (some shared templates and duplicate trusted+ignore attributes). HIR reconciliation for `{stage}` finds **{result['excluded_function_bodies']} unvisited function bodies and {result['excluded_static_initializers']} excluded static initializers**. Nested functions and all derives affected by the attribute granularity are counted explicitly below. Trait declarations without bodies are retained in the original-record table, but are not part of the checked-body denominator.",'','The exclusions are experimental workarounds, not proofs. A trusted body retains the crate’s implicit no-panic contract. Shared macro attributes affect every expansion; a trusted parent can also suppress its nested items. The features below name the observed compiler path; only the cases in `repros/` were independently minimized.','',f"Unexplained unvisited bodies: {len(unknown)}.",'','## Every affected compiled body (final source coordinates)','','| File:line | Item | Attribute / scope | Failure | Rust feature |','|---|---|---|---|---|']
def esc(x):return str(x).replace('|','\\|').replace('\n',' ')
for x in sorted(coverage,key=lambda x:(x['file'],x['start_line'],x['path'])):
 r=x['exclusion'] or {};lines.append('| '+' | '.join(esc(t) for t in [x['file']+':'+str(x['start_line']), '`'+x['path']+'`',r.get('attribute','unknown')+'; '+x['attribution'],r.get('reason','unknown'),r.get('feature','unknown')])+' |')
lines+=['','## Original diagnostic-backed records','','These coordinates are from the run when the exclusion was introduced; insertions move later lines. The first table uses final HIR locations. Registry bitflags locations identify the failing original macro; the actual patch is confined to `flux-vendor/bitflags`.','','| File:line at insertion | Item | Attribute | Error/crash | Feature | Evidence log |','|---|---|---|---|---|---|']
for r in rows:lines.append('| '+' | '.join(esc(t) for t in [r['file']+':'+str(r['line_before']),'`'+r['item']+'`',r['attribute'],r['reason'],r['feature'],r['run']])+' |')
(O/'exclusions.md').write_text('\n'.join(lines)+'\n')
print({k:v for k,v in result.items() if k not in ['items','physical_attributes']})
for x in unknown:print('UNEXPLAINED',x['path'],x['file'],x['start_line'])
