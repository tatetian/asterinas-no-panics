#!/usr/bin/env python3
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
p=S/'stoic-ostd-specs/Cargo.toml';p.write_text(p.read_text().replace('[dependencies]','[dependencies]\nbitflags = { path = "/root/no-panic-tools/aster-exp4/flux-vendor/bitflags" }'))
p=S/'stoic-ostd-specs/src/total.rs';s=p.read_text()+'''
// T-total. Source: ostd/src/task/mod.rs:87,286; task/processor.rs:26; cpu/local/cell.rs:244,312; pointer load and wrapping, None in bootstrap.
#[extern_spec]
impl ostd::task::Task {
 #[no_panic] fn current() -> Option<ostd::task::CurrentTask>;
}
// T-total. Source: ostd/src/task/mod.rs:322; valid current-task handle borrows its backing task.
#[extern_spec]
impl Deref for ostd::task::CurrentTask {
 #[no_panic] fn deref(&self) -> &ostd::task::Task;
}
'''
for name,line in [('Iter',30),('IterNames',88)]:
 s+=f'''// T-total. Source: flux-vendor/bitflags/src/iter.rs:{line}; moves fields, no Flags operation or iteration.
#[extern_spec]
impl<B: 'static> bitflags::iter::{name}<B> {{
 #[no_panic]
 fn __private_const_new(flags: &'static [bitflags::Flag<B>], source: B, remaining: B) -> Self;
}}
'''
p.write_text(s)
p=S/'stoic-core-specs/src/total.rs';p.write_text(p.read_text()+'''
// T-total. Source: rust/library/core/src/slice/iter/macros.rs; IterMut::next advances inside the valid range and returns None at the end, no element callback.
#[extern_spec]
impl<'a,T> Iterator for core::slice::IterMut<'a,T> {
 #[no_panic] fn next(&mut self) -> Option<&'a mut T>;
}
''')
