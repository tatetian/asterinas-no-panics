#!/usr/bin/env python3
import collections,gzip,json,pathlib
O=pathlib.Path(__file__).resolve().parents[1];R=O/'results';allrows=[];lines=['# Flux limitations by stage','','Every listed diagnostic remains open. No new kernel exclusion was added. Full per-body messages/spans are in tool-problems.json.gz; the original stage JSON retains all diagnostics.','','| Stage | Failure class | Diagnostics | Example function |','|---|---|---:|---|']
for stage in ['S1','S2','S3','S4','S5']:
 p=R/(stage+'.json.gz')
 if not p.exists():continue
 d=json.load(gzip.open(p,'rt'));group=collections.defaultdict(list)
 for e in d['errors']:
  if e['kind']!='flux-internal':continue
  m=e['message'];kind='unsupported associated function' if 'unsupported associated function' in m else 'solver timeout' if 'timed out' in m else 'use of ignored static' if 'use of ignored static' in m else 'fixpoint sort/encoding crash' if 'fixpoint crash' in m else m.splitlines()[0][:150]
  group[kind].append(e);allrows.append(dict(stage=stage,failure_class=kind,**e))
 for kind,errors in group.items():lines.append(f"| {stage} | {kind} | {len(errors)} | `{errors[0]['function']}` |")
lines+=['','## Setup failures and controls','','- Cargo cannot resolve target.cfg(flux) dependencies introduced only by Flux; optional feature wiring solves this.','- Arc<Global> Clone specialization does not match the generic extern impl parameters. The final library uses the generic allocator-dependent effect.','- Guard Deref signatures require exact explicit lifetimes and associated-type projection; Self::Target was ambiguous.','- Splitting anonymous-lifetime VM specs across impl blocks duplicates extern lifetime specs. Methods now share one block.','- Imported Iterator trait signatures reject valid infinite iterators. The one-body control in repros/iterator-control reproduces this and passes after repair.','- A direct invalid atomic ordering control is rejected by a rustc lint, so it is not counted as Flux evidence. The negative Flux control takes arbitrary Ordering.','- Include filters applied to spec declarations can hide the very library under test. The capture wrapper removes include filtering for dependencies; only unfiltered kernel runs supply measurements.','','Inherited exclusion reasons and source locations are preserved in inputs/exclusions.json and inputs/exclusion-coverage.json. The final trust ledger records every physical inherited annotation.']
with gzip.open(R/'tool-problems.json.gz','wt') as f:json.dump(allrows,f,separators=(',',':'))
(R/'tool-problems.md').write_text('\n'.join(lines)+'\n')
print('tool diagnostics retained',len(allrows))
