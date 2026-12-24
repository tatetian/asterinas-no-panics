#!/usr/bin/env python3
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
p=S/'stoic-ostd-specs/src/conditional.rs';s=p.read_text().replace('use ostd::mm::io::Fallible;', 'use ostd::mm::io::{Fallible,Infallible};')
s=s.replace('#[invariant(0 <= remaining)]','#[invariant(0 <= remaining && remaining <= usize::MAX)]').replace('#[invariant(0 <= available)]','#[invariant(0 <= available && available <= usize::MAX)]')
s+='''
// T-cond. Source: ostd/src/mm/io/mod.rs:622; valid borrowed slice supplies its exact byte length.
#[extern_spec]
#[assoc(fn from_no_panic() -> bool { true })]
impl<'a> From<&'a [u8]> for VmReader<'a,Infallible> {
 #[no_panic]
 #[sig(fn(&[u8][@n]) -> VmReader<Infallible>[n])]
 fn from(slice: &'a [u8]) -> Self;
}
// T-cond. Source: ostd/src/mm/io/mod.rs:960; valid mutable slice supplies its exact byte length.
#[extern_spec]
#[assoc(fn from_no_panic() -> bool { true })]
impl<'a> From<&'a mut [u8]> for VmWriter<'a,Infallible> {
 #[no_panic]
 #[sig(fn(&mut [u8][@n]) -> VmWriter<Infallible>[n])]
 fn from(slice: &'a mut [u8]) -> Self;
}
'''
for typ,base,method,line in [('VmReader','remain','has_remain',593),('VmWriter','avail','has_avail',910)]:
 anchor=f'fn {base}(&self) -> usize;'
 extra=f"\n // T-cond. Source: ostd/src/mm/io/mod.rs:{line}; compares remaining bytes to zero.\n #[no_panic]\n #[sig(fn(&{typ}<Fallibility>[@n]) -> bool[n > 0])]\n fn {method}(&self) -> bool;"
 s=s.replace(anchor,anchor+extra,1)
p.write_text(s)
