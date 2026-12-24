#!/usr/bin/env python3
"""Remove unsupported universal iterator-size assumptions; keep concrete slice iterators."""
from pathlib import Path
import sys,tarfile,shutil
OUT=Path(__file__).resolve().parents[1];S=OUT/'specs';sys.path.insert(0,str(OUT));from trust_ledger import close
root=S/'flux-core/src/iter'
(OUT/'results').mkdir(exist_ok=True)
with tarfile.open(OUT/'results/rejected-iterator-models.tar.gz','w:gz') as tar:
 tar.add(root,arcname='old-iterator-models')
shutil.rmtree(root/'adapters');(root/'range.rs').unlink()
(root/'mod.rs').write_text('// Generic iterator adapters/ranges use lifted Rust signatures; see rejected-iterator-models.tar.gz.\nmod traits;\n')
p=root/'traits/iterator.rs';s=p.read_text()
# Keep the associated-refinement vocabulary used by concrete slice iterators,
# but remove every stronger signature from the generic trait's methods.
while True:
 import re
 m=re.search(r'#\[(?:spec|sig)\(',s)
 if not m:break
 end=close(s,m.start()+1,'[',']');s=s[:m.start()]+s[end:]
s=s.replace('trait Iterator {','// The default size/done functions are uninterpreted; generic methods make no claims about them.\n// Source: rust/library/core/src/iter/traits/iterator.rs; Iterator may be infinite or non-fused.\ntrait Iterator {')
p.write_text(s)
