use flux_attrs::*;
use alloc::{sync::Arc,alloc::{Allocator,Global}};
use core::ops::Deref;
// T-total. Source: rust/library/alloc/src/rcs/arc.rs:2558; borrows the initialized payload.
#[extern_spec]
impl<T: ?Sized, A: Allocator> Deref for Arc<T,A> {
 #[no_panic] fn deref(&self) -> &T;
}
// T-total. Source: rust/library/core/src/slice/iter/macros.rs; IterMut::next advances inside the valid range and returns None at the end, no element callback.
#[extern_spec]
impl<'a,T> Iterator for core::slice::IterMut<'a,T> {
 #[no_panic] fn next(&mut self) -> Option<&'a mut T>;
}
