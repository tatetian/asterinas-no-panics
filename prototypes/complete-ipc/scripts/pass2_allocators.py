from pass2_common import *
p=OUT/'specs/stoic-ostd-specs/Cargo.toml';s=p.read_text().replace('[package.metadata.flux]','id-alloc = { path = "/root/no-panic-tools/aster-exp8/ostd/libs/id-alloc" }\nspin = "0.9.9"\n[package.metadata.flux]');p.write_text(s)
code='''
#[cfg(flux)]
mod allocator_completion {
 use flux_attrs::*;
 use id_alloc::IdAlloc;
 #[extern_spec(id_alloc)]
 #[refined_by(capacity: int, floor: int, fresh: bool)]
 #[invariant(0 <= floor && floor <= capacity && capacity <= 2147483648)]
 struct IdAlloc;
 #[extern_spec]
 impl IdAlloc {
  #[no_panic]
  #[sig(fn(n: usize{n <= 2147483648}) -> IdAlloc[n, 0, true])]
  fn with_capacity(n: usize) -> IdAlloc;
  #[no_panic]
  #[sig(fn(&mut IdAlloc[@s]) -> Option<usize{v: s.floor <= v && v < s.capacity}> requires !s.fresh)]
  fn alloc(&mut self) -> Option<usize>;
  #[no_panic]
  #[sig(fn(a: &mut IdAlloc[@s], id: usize{id < s.capacity}) -> Option<usize[id]>{o: s.fresh => o.is_some} ensures a: IdAlloc[s.capacity, if s.fresh && id == 0 { 1 } else { s.floor }, false])]
  fn alloc_specific(&mut self, id: usize) -> Option<usize>;
  #[no_panic]
  #[sig(fn(&mut IdAlloc[@s], usize{v: s.floor <= v && v < s.capacity}) requires !s.fresh)]
  fn free(&mut self, id: usize);
 }
}
'''
append('stoic-ostd-specs/src/lib.rs',code)
record('id_alloc::IdAlloc','LIB',3,'#[refined_by(capacity: int, floor: int, fresh: bool)]\n#[invariant(0 <= floor && floor <= capacity && capacity <= 2147483648)]','ostd/libs/id-alloc/src/lib.rs:12; capacity is bitset length; all IDs below floor are allocated; fresh means all bits clear. The model intentionally limits capacity to 2^31 bits, safely below bitvec addressing limits.')
import re
for name,line,cat,cond in [('with_capacity',20,'LIB','Allocation succeeds; accepted capacity is at most 2^31 bits.'),('alloc',33,'LIB',None),('alloc_specific',139,'LIB',None),('free',119,'INV','The supplied id is currently allocated in this allocator. The bitmap/map membership relation is not expressed by the floor/capacity model; it is assumed once here for all three IPC release sites. Bounds and the reserved-zero floor are still checked.')]:
 m=re.search(r'  #\[no_panic\]\n  #\[sig\([^\n]*\n  fn '+name+r'[^;]*;',code)
 record('id_alloc::IdAlloc::'+name,cat,3,m[0].strip(),f'ostd/libs/id-alloc/src/lib.rs:{line}; '+{'with_capacity':'initializes every bit false and first_available_id to zero.','alloc':'returns first_available_id only below len, sets that bit, and finds the next free bit.','alloc_specific':'checks the selected bit and sets it; on a fresh allocator the bounded ID is free; reserving zero establishes floor one.','free':'indexes the bitmap and debug_asserts that the ID is allocated before clearing it.'}[name],cond)
# Refine the fixed per-table capacity and carry the reserved-zero invariant through the lock.
p=ROOT/'kernel/core/src/ipc/ipc_ids.rs';s=p.read_text().replace('pub(super) struct IpcIds<T> {','#[cfg_attr(flux, flux::refined_by(max: int))]\npub(super) struct IpcIds<T> {').replace('    max_id: IpcId,','    #[cfg_attr(flux, flux::field(IpcId[max]))]\n    max_id: IpcId,').replace('    id_allocator: SpinLock<IdAlloc>,','    #[cfg_attr(flux, flux::field(SpinLock<IdAlloc[max + 1, 1, false]>))]\n    id_allocator: SpinLock<IdAlloc>,');s=s.replace('    pub(super) fn new(max_id: IpcId) -> Self {','    #[cfg_attr(flux, flux::sig(fn(IpcId[@n]) -> IpcIds<T>[n]))]\n    pub(super) fn new(max_id: IpcId) -> Self {');needle='''        use alloc::collections::btree_map::Entry;

        let mut objects''';s=s.replace(needle,'''        use alloc::collections::btree_map::Entry;

        if id.get() > self.max_id.get() {
            return Err(errno!(EINVAL, "the ID does not exist"));
        }
        let mut objects''');p.write_text(s)
# Broadly used locks: only default preemption guardian, not arbitrary G.
code='''
#[cfg(flux)]
mod spin_acquisition {
 use flux_attrs::*;
 use ostd::sync::{SpinLock, SpinLockGuard, PreemptDisabled};
 #[extern_spec]
 impl<T: ?Sized> SpinLock<T, PreemptDisabled> {
  #[no_panic]
  #[assume_parametric(T)]
  fn lock(&self) -> SpinLockGuard<'_, T, PreemptDisabled>;
 }
}
''';append('stoic-ostd-specs/src/lib.rs',code)
record('ostd::sync::SpinLock<T, PreemptDisabled>::lock','CTX',2,"#[no_panic]\n#[assume_parametric(T)]\nfn lock(&self) -> SpinLockGuard<'_, T, PreemptDisabled>;",'ostd/src/sync/spin.rs:72; creates a PreemptDisabled guardian then spins with valid Acquire/Relaxed atomics; guard.rs:41 and task/preempt/cpu_local.rs:46 increment the CPU-local nesting counter.','CPU-local preemption state is initialized and the nesting counter has space; guardian drop has a matching increment. Does not assume an arbitrary SpinGuardian implementation is total.')
# BTreeMap operations preserve element types but invoke order/allocator callbacks.
code='''
#[cfg(flux)]
mod btree_completion {
 use flux_attrs::*;
 use core::{borrow::Borrow, alloc::{Allocator, AllocatorClone}};
 use alloc::collections::{BTreeMap, btree_map::{Entry, OccupiedEntry}};
 #[extern_spec]
 impl<K, V, A: AllocatorClone> BTreeMap<K, V, A> {
  #[no_panic]
  #[assume_parametric(K, V)]
  fn get<Q: ?Sized>(&self, key: &Q) -> Option<&V> where K: Borrow<Q> + Ord, Q: Ord;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn insert(&mut self, key: K, value: V) -> Option<V> where K: Ord;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn entry(&mut self, key: K) -> Entry<'_, K, V, A> where K: Ord;
 }
 #[extern_spec]
 impl<'a, K, V, A: AllocatorClone> OccupiedEntry<'a, K, V, A> {
  #[no_panic]
  #[assume_parametric(K, V)]
  fn get(&self) -> &V;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn remove(self) -> V;
 }
}
''';append('flux-alloc/src/ipc.rs',code)
for name,line,cond in [('get',731,'K::borrow and Q::cmp do not panic.'),('insert',1059,'K::cmp, allocator clone/allocation, and key Drop do not panic; allocation succeeds.'),('entry',1515,'K::cmp, allocator Clone, and key Drop do not panic.')]:
 sig=re.search(r'  #\[no_panic\]\n  #\[assume_parametric\(K, V\)\]\n  fn '+name+r'[^;]*;',code)[0].strip();record('alloc::collections::BTreeMap::'+name,'GEN',2,sig,f'library/alloc/src/collections/btree/map.rs:{line}; searches the valid tree and returns/replaces/inserts entries, with comparison and allocator callbacks.',cond+' IPC keys are RangedU32 backed by u32; their ordering implementation is in the aster-util library.')
for name,line,cond in [('get',547,None),('remove',651,'Allocator clone/deallocation and key Drop do not panic.')]:
 sig='#[no_panic]\n#[assume_parametric(K, V)]\n'+('fn get(&self) -> &V;' if name=='get' else 'fn remove(self) -> V;');record('alloc::collections::btree_map::OccupiedEntry::'+name,'LIB' if cond is None else 'GEN',1 if cond is None else 2,sig,f'library/alloc/src/collections/btree/map/entry.rs:{line}; '+('reads the live occupied node value.' if name=='get' else 'removes an existing node and rebalances; the occupied handle ensures nonempty tree and positive length.'),cond)
