#!/usr/bin/env python3
"""Add only diagnostic-backed item exclusions, using Rust's HIR source ranges."""
import sys,re,json,pathlib
ROOT=pathlib.Path('/root/no-panic-tools/aster-exp')
OUT=pathlib.Path(__file__).resolve().parents[1]
record=OUT/'results/exclusions.json';rows=json.loads(record.read_text())
inv=json.loads((OUT/'results/inventory.json').read_text());by_path={x['path']:x for x in inv}
log=pathlib.Path(sys.argv[1]);text=log.read_text();errors=[]
verbose=[]
for v in re.finditer(r'FLUX checking: DefId\(0:\d+ ~ aster_core\[[^]]+\]::(.*?)\) (.*?\.rs):(\d+):',text):
    verbose.append((v.start(),v[1]))
    if v[1] in by_path:
        by_path[v[1]]=dict(by_path[v[1]],file=v[2],start_line=int(v[3]))

for m in re.finditer(r'^(.*?\.rs):(\d+):(\d+): error[^\n]*?(internal flux error[^\n]*|internal compiler error[^\n]*|fixpoint query timed out|unsupported statement)',text,re.M):
    end=text.find('\n',m.end());chunk=text[end:end+2500]
    note=re.search(r'(?:uncaught panic|bug caught) \[def_id: DefId\(0:\d+ ~ aster_core\[\w+\]::(.*?)\), span:',chunk)
    # A catch note belongs to this diagnostic only if no intervening diagnostic exists.
    if note and re.search(r'\.rs:\d+:\d+: error',chunk[:note.start()]):note=None
    prior=[v for v in verbose if v[0]<m.start()]
    active=prior[-1][1] if prior else None
    errors.append((m[1],int(m[2]),int(m[3]),m[4],note[1] if note else active))
for m in re.finditer(r'uncaught panic \[def_id: DefId\(0:\d+ ~ aster_core\[\w+\]::(.*?)\), span: (.*?\.rs):(\d+):(\d+):',text):
    errors.append((m[2],int(m[3]),int(m[4]),'hard panic: '+text[max(0,m.start()-400):m.start()].split('panicked at')[-1].strip(),m[1]))
changes={};pending=[]
for file,line,col,reason,path in errors:
    item=by_path.get(path) if path else None
    if not item:
        candidates=[x for x in inv if x['file']==file and (x['start_line'],x['start_col']) <= (line,col) <= (x['end_line'],x['end_col'])]
        if candidates:
            width=lambda x:(x['end_line']-x['start_line'],x['end_col']-x['start_col'])
            candidates.sort(key=width);item=candidates[0]
            if len(candidates)>1 and width(candidates[0])==width(candidates[1]):item=None
    if not item:
        pending.append(dict(file=file,line=line,reason=reason,path=path,problem='no unique HIR function'));continue
    p=ROOT/item['file']
    if not p.resolve().is_relative_to(ROOT):
        pending.append(dict(file=file,line=line,reason=reason,path=item['path'],problem='external macro definition'));continue
    lines=p.read_text().splitlines();i=item['start_line']-1
    if not re.search(r'\bfn\s+',lines[i]):
        pending.append(dict(file=file,line=line,reason=reason,path=item['path'],problem='generated item is not an editable function definition'));continue
    if any('flux::ignore' in s or 'flux::trusted' in s for s in lines[max(0,i-3):i]):continue
    signature=' '.join(lines[i:min(i+8,len(lines))]).split('{')[0]
    attr='ignore' if 'flux-desugar' in reason and 'impl ' in signature else 'trusted'
    feature=('return-position impl Trait / opaque type' if 'flux-desugar' in reason else 'unsizing coercion (check_unsize_cast)' if 'checker.rs:1739' in reason else 'solver timeout' if 'timed out' in reason else 'existential predicate / trait-object subtyping' if 'infer.rs:1107' in reason else 'associated-type projection normalization' if 'projections.rs' in reason else 'unsupported MIR statement' if 'unsupported statement' in reason else 'internal type inference; not independently minimized')
    changes.setdefault(item['file'],{})[i]=(attr,item['path'],reason,feature,line)
for file,items in changes.items():
    p=ROOT/file;lines=p.read_text().splitlines()
    for i,(attr,name,reason,feature,line) in sorted(items.items(),reverse=True):
        rows.append(dict(file=file,line_before=i+1,diagnostic_line=line,item=name,attribute=attr,reason=reason,feature=feature,run=str(log)))
        indent=re.match(r'\s*',lines[i])[0];lines.insert(i,indent+'#[cfg_attr(flux, flux::'+attr+')]')
    p.write_text('\n'.join(lines)+'\n')
record.write_text(json.dumps(rows,indent=2)+'\n')
(OUT/'results/pending-exclusions.json').write_text(json.dumps(pending,indent=2)+'\n')
print('Added',sum(map(len,changes.values())),'exclusions; total',len(rows),'pending',len(pending))
for p in pending:print(p)
