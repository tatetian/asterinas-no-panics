#!/usr/bin/env python3
"""Regenerate aggregate curve and residual tables from frozen stage JSON."""
import collections,gzip,json,pathlib,sys
OUT=pathlib.Path(__file__).resolve().parents[1];R=OUT/'results'
def load(p):
 with gzip.open(p,'rt') as f:return json.load(f)
runs=[load(R/'baseline-final.json.gz')]+[load(R/f'{s}.json.gz') for s in ['S1','S2','S3','S4','S5'] if (R/f'{s}.json.gz').exists()]
curve=[]
for r in runs:
 c=r['counts'];curve.append(dict(stage=r['stage'],complete=r['completed'],bodies=c.get('bodies_processed',c['bodies_checked']),body_checks=c['bodies_checked'],interface_rejected=c.get('interface_rejected_bodies',0),clean=c['zero_error_bodies'],clean_percent=100*c['zero_error_bodies']/c.get('bodies_processed',c['bodies_checked']),diagnostics=r['error_count'],histogram=r['histogram'],wall_seconds=(r.get('wall') or {}).get('wall_seconds')))
(R/'curve.json').write_text(json.dumps(curve,indent=2)+'\n')
r=runs[-1]
def residual(e):
 k=e['kind'];callee=e.get('callee') or '';notes=' '.join(n['file']+' '+n['text'] for n in e.get('conditions',[]));source=e.get('source_text','')
 if k=='flux-internal':return 'tool limitation'
 if k=='assert':return 'compiler assertion (bounds/division/etc.)'
 if k=='direct-panic':return 'explicit panic'
 if k=='dyn/indirect':return 'indirect/generic effect'
 if k=='callee-total':return 'audited total: missing contract/effect'
 if any(t in callee for t in ['::sync::mutex::','::sync::rwmutex::']) and callee.endswith(('::lock','::read','::write','::upread')):return 'context: requires non-atomic context (ctx-assumption, open)'
 if k=='refinement':
  if e.get('previous_marker_owner') is not None:return 'trait-model compatibility (body blocked, not a panic sink)'
  if '/option.rs' in notes and '[true]' in notes or '/result.rs' in notes and ('[true]' in notes or '[false]' in notes):return 'unwrap/expect precondition'
  if '/slice/' in notes or '/vec/' in notes:return 'library bounds/length precondition'
  if e.get('primary_label') and 'precondition' in e['primary_label']:return 'other library/refinement precondition'
  return 'other refinement obligation'
 if k=='callee-conditional':
  if callee.endswith(('::unwrap','::expect','::unwrap_err','::expect_err')):return 'unwrap/expect effect (contract missing)'
  return 'conditional library effect (contract missing)'
 return 'unknown external effect (unaudited or callback-dependent)'
categories=collections.Counter();files=collections.Counter();modules=collections.defaultdict(collections.Counter)
for e in r['errors']:
 category=residual(e);categories[category]+=1
 fn=e['function'] or '';mod=fn.split('::')[0];modules[mod][category]+=1
 file=e['file']
 if not file.startswith('kernel/core/src/'):
  candidates=[s['file'] for s in e.get('expansion_chain',[]) if s['file'].startswith('kernel/core/src/')]
  if candidates:file=candidates[-1]
 files[file]+=1
coverage={}
for rr in [runs[0],r]:
 counts=sorted(rr['callees'].values(),reverse=True);n=sum(counts);row={}
 for pct in [50,80,90]:
  total=0
  for i,count in enumerate(counts,1):
   total+=count
   if total*100>=pct*n:row[str(pct)]=i;break
 coverage[rr['stage']]=dict(all_call_diagnostics=n,distinct_callees=len(counts),callees_for_percent=row)
assertions=dict(collections.Counter(e['message'] for e in r['errors'] if e['kind']=='assert'))
res=dict(stage=r['stage'],diagnostics=r['error_count'],compiler_assertion_details=assertions,categories=dict(categories),modules={k:dict(v) for k,v in modules.items()},top40_files=files.most_common(40),callee_coverage=coverage)
(R/'residual.json').write_text(json.dumps(res,indent=2)+'\n')
lines=['# Measured curve','','| Stage | Scope bodies | Body checks | Clean bodies | Clean % | Diagnostics | Wall seconds |','|---|---:|---:|---:|---:|---:|---:|']
for c in curve:lines.append(f"| {c['stage']} | {c['bodies']} | {c['body_checks']} | {c['clean']} | {c['clean_percent']:.2f} | {c['diagnostics']} | {c['wall_seconds']:.1f} |")
lines+=['','## Comparable diagnostic kinds','','| Kind | '+' | '.join(x['stage'] for x in curve)+' |','|---|'+'---:|'*len(curve)]
for k in runs[0]['histogram']:lines.append('| '+k+' | '+' | '.join(str(x['histogram'][k]) for x in curve)+' |')
lines+=['','## Final residual provenance','','| Category | Diagnostics |','|---|---:|']
for k,n in categories.most_common():lines.append(f'| {k} | {n} |')
lines+=['','Compiler assertions: '+', '.join(f'{message}: {count}' for message,count in assertions.items())+'.']
lines+=['','## Residual by top-level module','','Counts below are diagnostics, including multiplicity; ledger-summary.md separately counts deduplicated sink records.','','| Module | Diagnostics | Checks | Panic | Refinement | Conditional call | Total call | Unknown call | Indirect | Tool |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for mod,row in sorted(r['modules'].items()):
 h=row.get('histogram',{});lines.append('| '+mod+' | '+str(row['obligations'])+' | '+' | '.join(str(h.get(k,0)) for k in ['assert','direct-panic','refinement','callee-conditional','callee-total','callee-unknown','dyn/indirect','flux-internal'])+' |')
lines+=['','## Top 40 files','','External macro coordinates are mapped to the outermost aster-core expansion when available. Counts retain diagnostic multiplicity.','','| File | Diagnostics |','|---|---:|']
for f,n in files.most_common(40):lines.append(f'| {f} | {n} |')
lines+=['','## Callee concentration','','Counts include direct callees reported by Flux (including explicit panic helpers), not callee-less refinement or indirect diagnostics.','','| Stage | Call diagnostics | Distinct callees | Callees for 50% | For 80% | For 90% |','|---|---:|---:|---:|---:|---:|']
for st,cov in coverage.items():lines.append('| '+st+' | '+str(cov['all_call_diagnostics'])+' | '+str(cov['distinct_callees'])+' | '+' | '.join(str(cov['callees_for_percent'][pct]) for pct in ['50','80','90'])+' |')
(R/'analysis.md').write_text('\n'.join(lines)+'\n')
print(json.dumps(curve,indent=2))
