#!/usr/bin/env python3
from pathlib import Path
import subprocess,difflib
ROOT=Path('/root/no-panic-tools/aster-exp2')
OUT=Path(__file__).resolve().parent.parent
for name, paths in {
 'cpio-decoder':['kernel/libs/cpio-decoder'],
 'signals':['kernel/core'],
 'ring-buffer':['kernel/libs/ring-buffer'],
 'jhash':['kernel/libs/jhash'],
 'workspace':['Cargo.toml','Cargo.lock'],
}.items():
    patch=subprocess.check_output(['git','diff','--',*paths],cwd=ROOT,text=True)
    (OUT/'patches'/f'{name}.patch').write_text(patch)
port=[]
for name in ['flux-core','flux-alloc']:
    upstream=Path('/root/no-panic-tools/flux-src/lib')/name
    for p in sorted((OUT/'specs'/name).rglob('*')):
        if not p.is_file() or p.name=='Cargo.lock':continue
        rel=p.relative_to(OUT/'specs')
        before=upstream/p.relative_to(OUT/'specs'/name)
        if before.exists():port+=list(difflib.unified_diff(before.read_text().splitlines(True),p.read_text().splitlines(True),fromfile='upstream/'+str(rel),tofile='no_std/'+str(rel)))
(OUT/'specs/UPSTREAM.diff').write_text(''.join(port))
