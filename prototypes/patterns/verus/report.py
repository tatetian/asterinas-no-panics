#!/usr/bin/env python3
"""Render measured tables; descriptive analysis is maintained in RESULTS.md."""
from pathlib import Path
import json
r=Path(__file__).resolve().parent
rows=json.loads((r/'logs/results.json').read_text());metrics={m['file']:m for m in json.loads((r/'logs/metrics.json').read_text())}
verdicts={'01':'verified-annotated','02':'verified-rewritten','03':'verified-rewritten','04':'needs-trusted','12':'verified-rewritten','13':'verified-rewritten','14':'verified-rewritten','15':'verified-rewritten','16':'verified-rewritten','17':'needs-trusted','18':'needs-trusted'}
features={
'01':'Attribute marking; branch-sensitive bounds',
'02':'TryFromSpecImpl; constructor/get contracts',
'03':'Loop/field invariants; bounded pow replaced',
'04':'Constructor contracts; trusted ilog2 spec',
'05':'Blocked: RefCell and mapped Ref',
'06':'Blocked: Any trait/type erasure',
'07':'Blocked: Weak; cyclic construction',
'08':'Blocked: static contract, OnceLock',
'09':'Blocked: TLS/RefCell; RAII context restoration',
'10':'Blocked: RefCell and borrow effects',
'11':'Blocked: std Mutex/MutexGuard',
'12':'Exclusive Segment; Result and reader contracts; bit vectors',
'13':'Caller requires; map closure refactor',
'14':'NonZero constructor; loop invariant; bit-vector proof',
'15':'Arc<dyn Inode>; verified trait impls; slice refactors',
'16':'Closure requires/ensures; existential witness; iterator specs',
'17':'Trusted byte/array conversions; native-width fact',
'18':'Trusted Duration view and methods/operators',
'19':'Blocked: formatting/UTF-8 coverage',
'20':'Blocked: TLS, Cell, guard Drop effects',
}
table=['| Pattern | Verdict | Spec/proof lines | Rust Δ (+/−) | rustc | Bad: proof/front end | Good time (s) | Features / blocker |','|---|---|---:|---:|:---:|:---:|---:|---|']
negative=['| Pattern | Independently selected bad functions | Outcome |','|---|---|---|']
for row in rows:
 n=row['file'][1:3];m=metrics[row['file']];bad=row['bad'];reject=sum(b['status']=='REJECTED' for b in bad)
 table.append(f"| [P{n}]({row['file']}) | {verdicts.get(n,'not-expressible')} | {m['spec_lines']} | {m['rust_changed']} (+{m['rust_added']}/−{m['rust_removed']}) | yes | {reject}/{len(bad)-reject} | {row['good']['seconds']:.3f} | {features[n]} |")
 names=', '.join(f"[`{b['function']}`](logs/{b['log']})" for b in bad)
 out=', '.join(f"{b['function']}: {b['status']}" for b in bad)
 negative.append(f'| P{n} | {names} | {out} |')
for name,lines in [('table.md',table),('negatives.md',negative)]:
 (r/'logs'/name).write_text('\n'.join(lines)+'\n')
p=r/'RESULTS.md'
s=p.read_text()
for marker,lines in [('MEASURED_TABLE',table),('NEGATIVE_TABLE',negative)]:
 a=s.index('<!-- '+marker+' -->')+len('<!-- '+marker+' -->');b=s.index('<!-- END_'+marker+' -->',a)
 s=s[:a]+'\n'+ '\n'.join(lines)+'\n'+s[b:]
p.write_text(s)
