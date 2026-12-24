#!/usr/bin/env python3
"""Apply a contract tier after the previous measurement has completed."""
from pathlib import Path
import sys,re
OUT=Path(__file__).resolve().parents[1]; SPECS=OUT/'specs'; ROOT=Path('/root/no-panic-tools/aster-exp4')
if sys.argv[1]=='total':
 # Replace the experiment-specific stoic modules with broadly applicable audited contracts.
 (SPECS/'stoic-core-specs/src/lib.rs').write_text('''#![no_std]
#![cfg_attr(flux, feature(allocator_api))]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] mod total;
''')
 (SPECS/'stoic-ostd-specs/src/lib.rs').write_text('''#![no_std]
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] mod total;
''')
 s='''use flux_attrs::*;
use core::ops::{Deref,DerefMut};
use ostd::{log::{Level,LevelFilter,Record},sync::*};
// T-total. Source: ostd/src/log/level.rs:136; numeric comparison only.
#[extern_spec]
impl LevelFilter {
 #[no_panic] fn is_enabled(self, level: Level) -> bool;
}
// T-total. Source: ostd/src/log/logger.rs:191 and log/level.rs:157; Relaxed load, clamped enum conversion.
#[extern_spec(ostd::log)]
#[no_panic] fn max_level() -> LevelFilter;
// T-total. Source: ostd/src/log/logger.rs:100; moves fields, does not format.
#[extern_spec]
impl<'a> Record<'a> {
 #[no_panic]
 fn new(level: Level, prefix: &'static str, args: core::fmt::Arguments<'a>, module_path: &'static str, file: &'static str, line: u32) -> Record<'a>;
}
'''
 for name,file,line,mutable,generic in [('MutexGuard','mutex',124,True,False),('RwMutexReadGuard','rwmutex',248,False,False),('RwMutexWriteGuard','rwmutex',309,True,False),('RwMutexUpgradeableGuard','rwmutex',394,False,False),('SpinLockGuard','spin',148,True,True),('RwLockReadGuard','rwlock',291,False,True),('RwLockWriteGuard','rwlock',324,True,True),('RwLockUpgradeableGuard','rwlock',405,False,True)]:
  gen="'a,T: ?Sized"+(', G: SpinGuardian' if generic else '');typ=f"{name}<'a,T"+(',G' if generic else '')+'>'
  for trait,method,mut in [('Deref','deref','')]+([('DerefMut','deref_mut','mut ')] if mutable else []):
   target=f'<{typ} as Deref>::Target' if trait=='DerefMut' or name=='MutexGuard' else 'T'
   s+=f'// T-total. Source: ostd/src/sync/{file}.rs:{line}; dereferences valid guard backing pointer; no guardian callback.\n#[extern_spec]\nimpl<{gen}> {trait} for {typ} {{\n #[no_panic] fn {method}<'b>(&'b {mut}self) -> &'b {mut}{target};\n}}\n'
 for name,file,line,generic in [('Mutex','mutex',22,False),('RwMutex','rwmutex',112,False),('SpinLock','spin',44,True),('RwLock','rwlock',133,True)]:
  gen='T'+(',G' if generic else '');typ=f'{name}<{gen}>'
  s+=f'// T-total. Source: ostd/src/sync/{file}.rs:{line}; moves value into fresh lock; no allocation/callback.\n#[extern_spec]\nimpl<{gen}> {typ} {{\n #[no_panic] fn new(value: T) -> {typ};\n}}\n'
 (SPECS/'stoic-ostd-specs/src/total.rs').write_text(s)
 s='''use flux_attrs::*;
use alloc::{sync::Arc,alloc::{Allocator,Global}};
use core::ops::Deref;
// T-total. Source: rust/library/alloc/src/rcs/arc.rs:2558; borrows the initialized payload.
#[extern_spec]
impl<T: ?Sized, A: Allocator> Deref for Arc<T,A> {
 #[no_panic] fn deref(&self) -> &T;
}
'''
 (SPECS/'stoic-core-specs/src/total.rs').write_text(s)
 # Effects on existing upstream contracts must be added in place (no duplicate extern spec).
 for rel,names in [('flux-alloc/src/vec/mod.rs',['new','len','pop','is_empty','deref','deref_mut','into_iter']),('flux-core/src/option.rs',['is_some','is_none','as_ref','as_mut','as_slice','as_mut_slice','branch','from_residual']),('flux-core/src/result.rs',['branch']),('flux-core/src/cmp.rs',['min','max'])]:
  p=SPECS/rel;s=p.read_text()
  # cmp only concrete usize implementation: generic Ord methods can panic.
  cut=s.index('impl Ord for usize') if rel.endswith('cmp.rs') else 0
  prefix,s=s[:cut],s[cut:]
  for name in names:
   # Insert directly before the Rust fn, after signature attribute.
   s=re.sub(r'(?m)^(\s*)((?:const )?fn '+name+r'\b)',r'\1#[no_panic]\n\1\2',s)
  p.write_text(prefix+s)
 # Optional feature imports only; no proof annotations in kernel.
 p=ROOT/'kernel/core/Cargo.toml';s=p.read_text().replace('"dep:flux-alloc"]','"dep:flux-alloc", "dep:stoic-core-specs", "dep:stoic-ostd-specs"]')
 for name in ['stoic-core-specs','stoic-ostd-specs']:s+=f'\n[dependencies.{name}]\npath = "{SPECS/name}"\noptional = true\n'
 p.write_text(s)
 p=ROOT/'kernel/core/src/lib.rs';s=p.read_text().replace('extern crate alloc;','#[cfg(flux)]\nextern crate stoic_core_specs;\n#[cfg(flux)]\nextern crate stoic_ostd_specs;\n\nextern crate alloc;');p.write_text(s)
elif sys.argv[1]=='effect':
 for file,mapping in [('option.rs',{'unwrap_or_else':'!b','ok_or_else':'!b','and_then':'b','map':'b'}),('result.rs',{'map':'b','map_err':'!b'})]:
  p=SPECS/'flux-core/src'/file;s=p.read_text()
  for name,condition in mapping.items():
   effect='O' if name=='map_err' else 'F'
   # b names the bound discriminator except Option::and_then, which also uses b.
   pat=r'(?m)^(    )(fn '+name+r'\b)'
   s=re.sub(pat,rf'\1// T-effect: rust/library/core/src/{file}; certify only the arm consuming the closure, avoiding unused-capture Drop.\n\1#[no_panic_if({condition} && {effect}::no_panic())]\n\1\2',s)
  p.write_text(s)
else:raise SystemExit('tier must be total or effect')
