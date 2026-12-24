from pass2_common import *
# Callback bounds on standard forwarding implementations are explicit ledger effects.
p=OUT/'specs/flux-core/src/result.rs';s=p.read_text().replace('    #[spec(fn(Result<core::convert::Infallible, E>)','    #[no_panic]\n    #[spec(fn(Result<core::convert::Infallible, E>)');p.write_text(s)
record('core::result::FromResidual::from_residual','GEN',2,'#[no_panic]\n#[spec(fn(Result<core::convert::Infallible, E>) -> Result<T, F>[false])]\nfn from_residual(residual: Result<core::convert::Infallible, E>) -> Result<T, F>;','library/core/src/result.rs:2055; matches the uninhabited residual and returns Err(From::from(e)).','F::from(E) does not panic. Kernel error-conversion implementations remain bodies in the unfiltered check; their effect is an explicit bound here.')
append('stoic-core-specs/src/lib.rs','''
#[cfg(flux)]
mod forwarding_effects {
 use flux_attrs::*;
 use core::marker::{PointeeSized, DiscriminantKind};
 #[extern_spec(core::intrinsics)]
 #[no_panic]
 fn discriminant_value<T>(v: &T) -> <T as DiscriminantKind>::Discriminant;
 #[extern_spec(core::cmp)]
 impl<A: PointeeSized, B: PointeeSized> PartialEq<&B> for &A where A: PartialEq<B> {
  #[no_panic]
  fn eq(&self, other: &&B) -> bool;
 }
 #[extern_spec(core::convert)]
 impl<T, U> Into<U> for T where U: From<T> {
  #[no_panic]
  fn into(self) -> U;
 }
}
''')
p=OUT/'specs/stoic-core-specs/src/lib.rs';s=p.read_text().replace('fmt_helpers_for_derive)','fmt_helpers_for_derive, core_intrinsics, discriminant_kind)');p.write_text(s)
record('core::intrinsics::discriminant_value','LIB',1,'#[no_panic]\nfn discriminant_value<T>(v: &T) -> <T as DiscriminantKind>::Discriminant;','library/core/src/intrinsics/mod.rs:2316; safe rustc intrinsic marked rustc_nounwind, returns the tag or zero without callbacks.')
record('core::cmp::PartialEq<&B> for &A::eq','GEN',2,'#[no_panic]\nfn eq(&self, other: &&B) -> bool;','library/core/src/cmp.rs:2431; forwards to A::eq after dereferencing both arguments.','A::eq(B) does not panic; module use is str byte comparison.')
record('core::convert::Into<U> for T::into','GEN',2,'#[no_panic]\nfn into(self) -> U;','library/core/src/convert/mod.rs:778; forwards directly to U::from(self).','U::from(T) does not panic; this is a generic conversion effect bound, not a kernel implementation exclusion.')
# retain: predicate effect is modelled, allocator and Drop effects are recorded.
p=OUT/'specs/flux-alloc/src/lib.rs';p.write_text(p.read_text().replace('linked_list_cursors)','linked_list_cursors, linked_list_retain)'))
p=OUT/'specs/flux-alloc/src/list.rs';s=p.read_text();anchor='    fn push_back(&mut self, elt: T);';new='''
    #[assume_parametric(T)]
    #[no_panic_if(F::no_panic())]
    #[sig(fn(&mut LinkedList<T, A>, F) where F: FnMut(&mut T) -> bool)]
    fn retain<F>(&mut self, f: F) where F: FnMut(&mut T) -> bool;
''';s=s.replace(anchor,anchor+new);p.write_text(s)
record('alloc::collections::LinkedList::retain','GEN',2,new.strip(),'library/alloc/src/collections/linked_list.rs:1188; current() returning Some establishes remove_current().unwrap() is safe; each iteration invokes F and may drop a removed node.','T::drop and allocator deallocation do not panic; F::no_panic is a checked effect bound.')
code='''
#[cfg(flux)]
mod wait_completion {
 use flux_attrs::*;
 use alloc::sync::Arc;
 use ostd::sync::{Waiter, Waker};
 #[extern_spec]
 impl Waiter {
  #[no_panic]
  fn new_pair() -> (Waiter, Arc<Waker>);
 }
 #[extern_spec]
 impl Waker {
  #[no_panic]
  fn wake_up(&self) -> bool;
 }
 #[extern_spec]
 impl<T, R: spin::RelaxStrategy> spin::Once<T, R> {
  #[no_panic_if(F::no_panic())]
  #[sig(fn(&Self, F) -> &T where F: FnOnce() -> T)]
  fn call_once<F: FnOnce() -> T>(&self, f: F) -> &T;
 }
}
''';append('stoic-ostd-specs/src/lib.rs',code)
record('ostd::sync::Waiter::new_pair','CTX',2,'#[no_panic]\nfn new_pair() -> (Waiter, Arc<Waker>);','ostd/src/sync/wait.rs:168; allocates the waker and unwraps Task::current().','A current task exists; allocation succeeds.')
record('ostd::sync::Waker::wake_up','CTX',2,'#[no_panic]\nfn wake_up(&self) -> bool;','ostd/src/sync/wait.rs:249 and ostd/src/task/scheduler/mod.rs:489; valid atomic swap then scheduler enqueue and preemption notification.','Scheduler singleton and CPU-local state are initialized; scheduler callbacks and wake notification do not panic.')
record('spin::Once::call_once','GEN',2,'#[no_panic_if(F::no_panic())]\n#[sig(fn(&Self, F) -> &T where F: FnOnce() -> T)]\nfn call_once<F: FnOnce() -> T>(&self, f: F) -> &T;','/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/spin-0.9.9/src/once.rs:173,233; calls the initializer once, panics on prior poison, and invokes RelaxStrategy while waiting.','Once is not poisoned by an earlier initializer; R::relax does not panic (IPC uses Spin). The current initializer effect F::no_panic is checked.')
code='''
#[cfg(flux)]
mod vm_value_effects {
 use flux_attrs::*;
 use ostd::{Pod, Result};
 #[extern_spec(ostd::mm)]
 trait VmIo {
  #[no_panic]
  fn read_val<T: Pod>(&self, offset: usize) -> Result<T>;
  #[no_panic]
  fn write_val<T: Pod>(&self, offset: usize, value: &T) -> Result<()>;
 }
}
''';append('stoic-ostd-specs/src/lib.rs',code)
for name,line,sig,condition in [('read_val',93,'fn read_val<T: Pod>(&self, offset: usize) -> Result<T>;','Self::read/read_bytes and Pod zero-initialization/byte projection do not panic.'),('write_val',155,'fn write_val<T: Pod>(&self, offset: usize, value: &T) -> Result<()>;','Self::write/write_bytes and Pod byte projection do not panic.')]:
 record('ostd::mm::VmIo::'+name,'GEN',2,'#[no_panic]\n'+sig,f'ostd/src/mm/io/mod.rs:{line}; default method builds an exactly size_of::<T>() byte buffer and delegates to fallible byte I/O; no caller length precondition exists. VmReader::read_val (:431/:517) and VmWriter::write_val (:690/:795) reject short buffers with Err.',condition+' Kernel CurrentUserSpace read/write validate the address and create a reader/writer for exactly the buffer length (kernel/core/src/context.rs:224); no successful I/O is assumed.')
