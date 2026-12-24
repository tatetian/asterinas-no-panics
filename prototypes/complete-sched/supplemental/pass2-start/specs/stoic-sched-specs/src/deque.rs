use flux_attrs::*;
use alloc::{collections::VecDeque, alloc::{Allocator, Global}};
#[extern_spec(alloc::collections)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct VecDeque<T, A: Allocator = Global>;
#[extern_spec]
impl<T> VecDeque<T> {
    #[no_panic]
    #[sig(fn() -> VecDeque<T>[0])]
    fn new() -> VecDeque<T>;
}
#[extern_spec]
impl<T, A: Allocator> VecDeque<T, A> {
    #[no_panic]
    #[sig(fn(this: &mut VecDeque<T, A>[@n], T)
          requires n < 18446744073709551615 && (n + 1) * T::size_of() <= 4611686018427387903
          ensures this: VecDeque<T, A>[n+1])]
    fn push_back(&mut self, value: T);
    #[no_panic]
    #[sig(fn(this: &mut VecDeque<T, A>[@n]) -> Option<T>[n > 0]
          ensures this: VecDeque<T, A>[if n > 0 { n-1 } else { 0 }])]
    fn pop_front(&mut self) -> Option<T>;
    #[no_panic]
    #[sig(fn(&VecDeque<T, A>[@n]) -> bool[n == 0])]
    fn is_empty(&self) -> bool;
}
