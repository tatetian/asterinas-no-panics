#!/usr/bin/env python3
"""Copy unchanged cached macro crates below the workspace so Flux can filter their spans."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else '/root/no-panic-tools/aster-exp2')
cache=Path('/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f')
for name,version in [('bitflags','2.13.0'),('inventory','0.3.24')]:
    shutil.copytree(cache/f'{name}-{version}',root/'flux-vendor'/name,dirs_exist_ok=True)
