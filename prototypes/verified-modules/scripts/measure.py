#!/usr/bin/env python3
from pathlib import Path
from collections import Counter
import subprocess,re,json
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp2')
files={
'A':['kernel/libs/cpio-decoder/src/lib.rs','kernel/libs/cpio-decoder/src/error.rs'],
'B':['kernel/core/src/process/signal/sig_num.rs','kernel/core/src/process/signal/sig_mask.rs','kernel/core/src/process/signal/sig_disposition.rs'],
'C':['kernel/libs/ring-buffer/src/lib.rs'],
'D':['kernel/libs/jhash/src/lib.rs'],
}
measures={}
for name,paths in files.items():
    old=''.join(subprocess.check_output(['git','show','HEAD:'+p],cwd=ROOT,text=True) for p in paths)
    # D has an inline test module; other targets keep tests in separate files.
    production=old.split('#[cfg(test)]\nmod tests {')[0]
    if name=='D':
        production=re.split(r'#\[cfg\(test\)\]\s*mod \w+\s*\{',old)[0]
    measures[name]={'source_files':paths,'physical_lines':len(old.splitlines()),'production_physical_lines':len(production.splitlines()),'flux_kernel_attributes':sum((ROOT/p).read_text().count('cfg_attr(flux, flux::') for p in paths)}
logs={}
for p in sorted((OUT/'logs').glob('*.log')):
    s=p.read_text();diagnostics=[line for line in s.splitlines() if 'error[E0999]' in line]
    kinds=Counter()
    for line in diagnostics:
        if 'call to ' in line:
            m=re.search(r'MightPanic\((\w+)',line);kinds['panic_effect/'+(m.group(1) if m else 'other')]+=1
        elif 'out-of-bounds' in line:kinds['bounds']+=1
        elif 'refinement type error' in line:kinds['refinement']+=1
        else:kinds['other']+=1
    total=re.findall(r'due to (\d+) previous errors?',s)
    elapsed=re.findall(r'ELAPSED_SECONDS: ([\d.]+)',s)
    logs[p.stem]={'diagnostic_lines':len(diagnostics),'kinds':dict(kinds),'compiler_error_total':int(total[-1]) if total else None,'crashes':s.count('internal compiler error'),'seconds':float(elapsed[-1]) if elapsed else None,'exit':re.findall(r'EXIT: (-?\d+)',s)[-1:]}
(OUT/'logs/measurements.json').write_text(json.dumps({'targets':measures,'runs':logs},indent=2))
print(json.dumps(measures,indent=2))
for name in ['A00-baseline','A05-final','B01-baseline','B07-final','C00-baseline','C04-final','D00-baseline','D03-final']:
    print(name,logs.get(name))
