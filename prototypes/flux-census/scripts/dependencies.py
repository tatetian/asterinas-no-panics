#!/usr/bin/env python3
"""Enable workspace dependencies, or disable crates which cannot export metadata.
No trusted blanket defaults, no panic contracts, no proof signatures are introduced.
"""
import pathlib,json,re,sys
O=pathlib.Path(__file__).resolve().parents[1]
packages=json.loads((O/'results/local-dependencies.json').read_text())
state=O/'results/dependency-status.json'
rows=json.loads(state.read_text()) if state.exists() else {}
mode=sys.argv[1]
if mode=='enable':
 for pkg in packages:
  p=pathlib.Path(pkg['manifest_path']);s=p.read_text()
  if '[package.metadata.flux]' in s:raise SystemExit('Existing metadata requires review: '+str(p))
  p.write_text(s+'\n[package.metadata.flux]\nenabled = true\ncheck-overflow = "lazy"\n')
  rows[pkg['name']]=dict(manifest=str(p),enabled=True,attempted=True,reason='Enabled for effect metadata; no no-panic requirement',target_kinds=[t['kind'] for t in pkg['targets']])
elif mode=='disable-failures':
 log=pathlib.Path(sys.argv[2]);s=log.read_text()
 failed=set(re.findall(r'error: could not compile `([^`]+)`',s))
 for name in sorted(failed):
  if name=='aster-core' or name not in rows:continue
  p=pathlib.Path(rows[name]['manifest']);text=p.read_text()
  text=text.replace('[package.metadata.flux]\nenabled = true','[package.metadata.flux]\nenabled = false')
  p.write_text(text)
  # Cargo's final diagnostics identify the crate. Source diagnostics and complete logs
  # are retained for classifying the cause; do not infer it from the crate's name.
  rows[name].update(enabled=False,failed_run=str(log),reason='Flux could not finish verification/export metadata; see retained diagnostic log')
 print('disabled',sorted(failed-{'aster-core'}))
elif mode in ('restore-enabled','disable-all'):
 for name,row in rows.items():
  p=pathlib.Path(row['manifest']);s=p.read_text()
  enabled=row['enabled'] if mode=='restore-enabled' else False
  s=re.sub(r'(\[package.metadata.flux\]\nenabled = )(true|false)',lambda m:m[1]+str(enabled).lower(),s)
  p.write_text(s)
else:raise SystemExit(mode)
if mode=='disable-all':
 # Sidecar metadata is not a Cargo-declared output; prevent reuse in control runs.
 for p in pathlib.Path('/root/no-panic-tools/target-flux').rglob('*.fluxmeta'):p.unlink()
if mode=='restore-enabled':
 # Force recreation of sidecars removed by disable-all, even if Cargo sees cached rmeta.
 for pkg in packages:
  if rows[pkg['name']]['enabled']:
   for target in pkg['targets']:pathlib.Path(target['src_path']).touch()
state.write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
