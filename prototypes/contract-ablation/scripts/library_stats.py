#!/usr/bin/env python3
"""Count source declaration schemas and their panic effects at each saved stage."""
import collections,json,pathlib,re,sys,tarfile,tempfile
OUT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(OUT));import trust_ledger
stages=[s for s in ['S1','S2','S3','S4','S5'] if (OUT/'results'/s/'specs.tar.gz').exists()]
allstats=[];previous={};first={}
for stage in stages:
 with tempfile.TemporaryDirectory(prefix='p8-stats-') as tmp:
  with tarfile.open(OUT/'results'/stage/'specs.tar.gz') as tar:tar.extractall(tmp,filter='data')
  active=['flux-core','flux-alloc'] if stage=='S1' else None
  rows=trust_ledger.specs(pathlib.Path(tmp)/'specs',active)
  bycrate=collections.Counter();effects=collections.Counter();schemas={};duplicates=collections.Counter()
  for row in rows:
   bycrate[row['crate']]+=row['function_schemas']
   contract=row['contract'];matches=list(re.finditer(r'(?m)^[ \t]*(?:(?:const|unsafe)\s+)*fn[ \t]+(\w+)',trust_ledger.mask_attributes(contract)));previous_end=0
   for m in matches:
    # The signature's own inline effect is included in this slice.
    before=contract[previous_end:m.end()];end=contract.find(';',m.end());previous_end=end+1 if end>=0 else m.end()
    effect='conditional' if re.search(r'#\[(?:flux::|flux_rs::)?no_panic_if',before) else 'total-under-signature' if re.search(r'#\[(?:flux::|flux_rs::)?no_panic\]',before) else 'no-explicit-panic-effect'
    key=row['file']+'::'+row['item']+'::'+m[1];duplicates[key]+=1;key+='::'+str(duplicates[key])
    schemas[key]=effect;effects[effect]+=1;first.setdefault(key,stage)
  added=[k for k in schemas if k not in previous]
  upgraded=[k for k in schemas if k in previous and schemas[k]!=previous[k]]
  byfirst=collections.Counter(first[k] for k in schemas)
  allstats.append(dict(stage=stage,source_function_schemas=sum(bycrate.values()),by_spec_crate=dict(bycrate),by_introduction_stage=dict(byfirst),effects=dict(effects),extern_blocks=len(rows),macro_template_blocks=sum(r['macro_template'] for r in rows),new_schemas=len(added),changed_effects_on_existing_schemas=len(upgraded),changed_effect_keys=upgraded,note='Physical source schemas, macro templates counted once; refined preconditions can restrict no_panic. Added effect attributes are not new signatures.'))
  previous=schemas
(OUT/'results/library-stats.json').write_text(json.dumps(allstats,indent=2)+'\n')
print(json.dumps([{k:v for k,v in s.items() if k!='changed_effect_keys'} for s in allstats],indent=2))
