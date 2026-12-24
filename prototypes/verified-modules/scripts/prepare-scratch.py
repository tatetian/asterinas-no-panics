#!/usr/bin/env python3
from pathlib import Path
import shutil, subprocess
MAIN=Path('/root/no-panic-tools/aster-exp2')
SCRATCH=Path('/root/no-panic-tools/aster-exp2-negative')
OUT=Path(__file__).resolve().parent.parent
if not SCRATCH.exists():
    subprocess.run(['git','clone','--local','--no-hardlinks',str(MAIN),str(SCRATCH)],check=True)
changed=subprocess.check_output(['git','diff','--name-only'],cwd=MAIN,text=True).splitlines()
for name in changed:
    shutil.copy2(MAIN/name,SCRATCH/name)
shutil.copytree(MAIN/'flux-vendor',SCRATCH/'flux-vendor',dirs_exist_ok=True)
# This experiment's OSTD extern specs must refer to the same OSTD crate as the scratch target.
dest=SCRATCH/'scratch-specs/stoic-ostd-specs'
shutil.copytree(OUT/'specs/stoic-ostd-specs',dest,dirs_exist_ok=True)
p=dest/'Cargo.toml';s=p.read_text().replace(str(MAIN/'ostd'),str(SCRATCH/'ostd'))
s=s.replace('"../flux-core"',f'"{OUT}/specs/flux-core"').replace('"../flux-alloc"',f'"{OUT}/specs/flux-alloc"');p.write_text(s)
p=SCRATCH/'kernel/libs/ring-buffer/Cargo.toml';p.write_text(p.read_text().replace(str(OUT/'specs/stoic-ostd-specs'),str(dest)))
for rel in ['kernel/libs/cpio-decoder','kernel/core','kernel/libs/ring-buffer','kernel/libs/jhash']:
    p=SCRATCH/rel/'Cargo.toml';p.write_text(p.read_text().replace('enabled = false','enabled = true'))
p=SCRATCH/'Cargo.toml';p.write_text(p.read_text().replace('exclude = [','exclude = [\n    "scratch-specs/stoic-ostd-specs",',1))
print(SCRATCH)
