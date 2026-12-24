use flux_attrs::*;
use alloc::{alloc::Allocator, collections::BinaryHeap};
#[extern_spec]
impl<T, A: Allocator> BinaryHeap<T, A> {
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1444; Vec guarantees <= isize::MAX bytes for non-ZSTs.
    #[no_panic]
    #[sig(fn(&BinaryHeap<T, A>) -> usize{n: T::size_of() == 0 || n <= 9223372036854775807})]
    fn len(&self) -> usize;
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1469: reads Vec length only.
    #[no_panic]
    fn is_empty(&self) -> bool;
    // Rust library/alloc/src/collections/binary_heap/mod.rs:1147: checked first-element access, no Ord callback.
    #[no_panic]
    fn peek(&self) -> Option<&T>;
}
