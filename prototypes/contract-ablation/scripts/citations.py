#!/usr/bin/env python3
"""Attach local standard-library source paths to inherited extern blocks."""
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
rust=Path('/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library')
for crate in ['core','alloc']:
 for p in (S/f'flux-{crate}/src').rglob('*.rs'):
  rel=p.relative_to(S/f'flux-{crate}/src');impl=Path(crate)/'src'/rel
  if not (rust/impl).exists() and (rust/impl.parent/'rcs'/impl.name).exists():impl=impl.parent/'rcs'/impl.name
  if str(impl)=='core/src/alloc/allocator.rs':impl=Path('core/src/alloc/mod.rs')
  if not (rust/impl).exists():
   print('unmapped',impl);continue
  s=p.read_text();lines=[]
  for line in s.splitlines():
   if line.strip().startswith('#[extern_spec'):
    lines.append(' '*(len(line)-len(line.lstrip()))+f'// Source: rust/library/{impl}; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.')
   lines.append(line)
  p.write_text('\n'.join(lines)+'\n')
