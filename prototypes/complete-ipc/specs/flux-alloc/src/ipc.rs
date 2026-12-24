use core::ops::Deref;
use alloc::{alloc::Allocator, sync::Arc};
use flux_attrs::*;

#[extern_spec]
impl<T> Arc<T> {
    // Rust library/alloc/src/rcs/arc.rs:438: allocates fixed-sized ArcInner<T>; assumes abundant memory.
    #[no_panic]
    fn new(value: T) -> Arc<T>;
}
#[extern_spec]
impl<T: ?Sized, A: Allocator> Deref for Arc<T, A> {
    // Rust library/alloc/src/rcs/arc.rs:2563: dereferences owned data, no callbacks.
    #[no_panic]
    fn deref(&self) -> &T;
}

#[extern_spec]
impl<T: ?Sized, A: core::alloc::AllocatorClone> Clone for Arc<T, A> {
    // GEN: allocator clone must not panic. Reference-count overflow aborts, rather than panicking.
    #[no_panic]
    #[assume_parametric(T)]
    fn clone(&self) -> Arc<T, A>;
}

#[cfg(flux)]
mod btree_completion {
 use flux_attrs::*;
 use core::{borrow::Borrow, alloc::{Allocator, AllocatorClone}};
 use alloc::collections::{BTreeMap, btree_map::{Entry, OccupiedEntry}};
 #[extern_spec]
 impl<K, V, A: AllocatorClone> BTreeMap<K, V, A> {
  #[no_panic]
  #[assume_parametric(K, V)]
  fn get<'b, Q: ?Sized>(&'b self, key: &Q) -> Option<&'b V> where K: Borrow<Q> + Ord, Q: Ord;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn insert(&mut self, key: K, value: V) -> Option<V> where K: Ord;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn entry<'b>(&'b mut self, key: K) -> Entry<'b, K, V, A> where K: Ord;
 }
 #[extern_spec]
 impl<'a, K: Ord, V, A: AllocatorClone> OccupiedEntry<'a, K, V, A> {
  #[no_panic]
  #[assume_parametric(K, V)]
  fn get<'b>(&'b self) -> &'b V;
  #[no_panic]
  #[assume_parametric(K, V)]
  fn remove(self) -> V;
 }
}
