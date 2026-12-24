#!/usr/bin/env python3
"""Record diagnostic-driven, function-level exclusions; review generated changes."""
import sys,re,json,pathlib
ROOT=pathlib.Path('/root/no-panic-tools/aster-exp')
OUT=pathlib.Path(__file__).resolve().parents[1]
record=OUT/'results/exclusions.json'
rows=json.loads(record.read_text()) if record.exists() else []
log=pathlib.Path(sys.argv[1]).read_text()
errors=[]
for m in re.finditer(r'^(.*?\.rs):(\d+):\d+: error[^\n]*?(internal flux error[^\n]*|internal compiler error[^\n]*|fixpoint query timed out|unsupported statement)',log,re.M):
    errors.append((m[1],int(m[2]),m[3]))
for m in re.finditer(r'(?:uncaught panic|bug caught) \[def_id: .*?, span: (.*?\.rs):(\d+):',log):
    errors.append((m[1],int(m[2]),'hard panic: '+log[max(0,m.start()-400):m.start()].split('panicked at')[-1].strip()))
changes={}
for file,line,reason in errors:
    p=ROOT/file
    if not p.exists():
        print('NOT FOUND',file);continue
    lines=p.read_text().splitlines()
    # Diagnostics are in function bodies or signatures. Nearest preceding fn is
    # reviewed; never infer a whole-module exclusion from a source diagnostic.
    candidates=[i for i in range(min(line,len(lines))) if re.search(r'\bfn\s+\w+',lines[i]) and not lines[i].lstrip().startswith('//')]
    if not candidates:
        print('NO FN',file,line);continue
    i=candidates[-1]
    name=re.search(r'\bfn\s+(\w+)',lines[i])[1]
    if any('flux::ignore' in s or 'flux::trusted' in s for s in lines[max(0,i-3):i]):
        print('ALREADY',file,line,name,reason);continue
    signature=' '.join(lines[i:min(i+6,len(lines))]).split('{')[0]
    attr='ignore' if 'flux-desugar' in reason and 'impl ' in signature else 'trusted'
    feature=('return-position impl Trait / opaque type' if 'flux-desugar' in reason else 'unsizing coercion (check_unsize_cast)' if 'checker.rs:1739' in reason else 'solver timeout' if 'timed out' in reason else 'dyn Fn / existential predicate subtyping' if 'infer.rs:1107' in reason else 'associated-type projection normalization' if 'projections.rs' in reason else 'unsupported MIR statement' if 'unsupported statement' in reason else 'internal type inference; see diagnostic (not minimized)')
    changes.setdefault(file,{})[i]=(attr,name,reason,feature,line)
for file,items in changes.items():
    p=ROOT/file; lines=p.read_text().splitlines()
    for i,(attr,name,reason,feature,line) in sorted(items.items(),reverse=True):
        rows.append(dict(file=file,line_before=i+1,diagnostic_line=line,item=name,attribute=attr,reason=reason,feature=feature,run=sys.argv[1]))
        indent=re.match(r'\s*',lines[i])[0]
        lines.insert(i,indent+'#[cfg_attr(flux, flux::'+attr+')]')
    p.write_text('\n'.join(lines)+'\n')
record.write_text(json.dumps(rows,indent=2)+'\n')
print('Added',sum(map(len,changes.values())),'exclusions; total',len(rows))
