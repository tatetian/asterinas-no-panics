use flux_attrs::*;
use alloc::{alloc::{Allocator, Global}, collections::BinaryHeap};
#[extern_spec(alloc::collections)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct BinaryHeap<T, A: Allocator = Global>;
#[extern_spec]
impl<T, A: Allocator> BinaryHeap<T, A> {
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1444; Vec guarantees <= isize::MAX bytes for non-ZSTs.
    #[no_panic]
    #[sig(fn(&BinaryHeap<T, A>[@len]) -> usize{n: n == len && ( T::size_of() == 0 || n <= 9223372036854775807)})]
    fn len(&self) -> usize;
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1469: reads Vec length only.
    #[no_panic]
    fn is_empty(&self) -> bool;
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1147: checked first-element access, no Ord callback.
    #[no_panic]
    fn peek(&self) -> Option<&T>;
}

mod ordered {
    use super::*;
    #[extern_spec]
    impl<T: Ord, A: Allocator> BinaryHeap<T, A> {
        #[no_panic]
        #[sig(fn(this: &mut BinaryHeap<T, A>[@n], T)
              requires n < 18446744073709551615 && (n + 1) * T::size_of() <= 4611686018427387903
              ensures this: BinaryHeap<T, A>[n+1])]
        fn push(&mut self, item: T);
        #[no_panic]
        #[sig(fn(this: &mut BinaryHeap<T, A>[@n]) -> Option<T>[n > 0]
              ensures this: BinaryHeap<T, A>[if n > 0 { n-1 } else { 0 }])]
        fn pop(&mut self) -> Option<T>;
    }
}
#[extern_spec]
impl<T: Ord> BinaryHeap<T> {
    #[no_panic]
    #[sig(fn() -> BinaryHeap<T>[0])]
    fn new() -> BinaryHeap<T>;
}
