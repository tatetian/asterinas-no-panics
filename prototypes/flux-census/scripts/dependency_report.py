#!/usr/bin/env python3
import pathlib,json,collections,re
O=pathlib.Path(__file__).resolve().parents[1];state=O/'results/dependency-status.json';rows=json.loads(state.read_text());by_crate={n.replace('-','_'):n for n in rows};attempts=[]
for d in sorted((O/'results').glob('deps-attempt-*')):
 if not (d/'time.json').exists():continue
 records={}
 for f in d.glob('*-driver-stderr.jsonl'):
  name=by_crate.get(f.name.removesuffix('-driver-stderr.jsonl'))
  if not name:continue
  errors=[]
  for line in f.open(errors='replace'):
   if not line.startswith('{'):continue
   try:x=json.loads(line)
   except json.JSONDecodeError:continue
   if not x.get('level','').startswith('error') or x['message'].startswith('aborting'):continue
   errors.append(dict(message=x['message'],level=x['level'],spans=[dict(file=s['file_name'],line=s['line_start'],column=s['column_start']) for s in x.get('spans',[]) if s.get('is_primary')]))
  records[name]=dict(errors=errors,diagnostics_file=str(f.relative_to(O)))
 attempts.append(dict(stage=d.name,time=json.loads((d/'time.json').read_text()),crates=records))
metas=list(pathlib.Path('/root/no-panic-tools/target-flux').rglob('*.fluxmeta'))
for name,row in rows.items():
 history=[dict(stage=a['stage'],**a['crates'][name]) for a in attempts if name in a['crates']]
 row['attempts']=history
 row['metadata_files']=[str(p) for p in metas if p.name.startswith('lib'+name.replace('-','_')+'-')]
 row['latest_metadata_artifact']=str(max((p for p in metas if str(p) in row['metadata_files']),key=lambda p:p.stat().st_mtime)) if row['metadata_files'] else None
 row['verification_attempt_observed']=bool(history)
 if not row['enabled']:
  failures=[h for h in history if h['errors']]
  if failures:
   last=failures[-1];count=collections.Counter(e['message'].split('\n')[0] for e in last['errors']);parts=[f'{n} × {m}' for m,n in count.most_common(3)]
   row['reason']='Disabled: '+'; '.join(parts)+f". Evidence: {last['stage']} ({len(last['errors'])} diagnostics)."
 elif row['metadata_files']:
  row['reason']='Verified without no-panic requirement; .fluxmeta export confirmed.'
 elif history:
  row['reason']='Verification completed, but no .fluxmeta emitted (host proc-macro/link-only build); not a runtime effect-metadata contributor.'
 else:row['reason']='Enabled in manifest, but no verification invocation observed in this target/feature configuration.'
state.write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
(O/'results/dependency-attempts.json').write_text(json.dumps(attempts,indent=2)+'\n')
print('Local packages',len(rows),'enabled',sum(r['enabled'] for r in rows.values()),'metadata contributors',sum(r['enabled'] and bool(r['metadata_files']) for r in rows.values()),'disabled',sum(not r['enabled'] for r in rows.values()))
for n,r in rows.items():
 if r['enabled']:print(n,r['reason'])
