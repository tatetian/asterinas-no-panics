use core::alloc::AllocatorClone;
use alloc::{alloc::{Allocator, Global}, collections::{LinkedList, linked_list::{CursorMut, Iter, IterMut, IntoIter}}};
use flux_attrs::*;

#[extern_spec(alloc::collections::linked_list)]
struct Iter<'a, T: 'a>;
#[extern_spec(alloc::collections::linked_list)]
struct IterMut<'a, T: 'a>;
#[extern_spec(alloc::collections::linked_list)]
struct IntoIter<T, A: Allocator = Global>;

#[extern_spec(alloc::collections::linked_list)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct LinkedList<T, A: Allocator = Global>;

#[extern_spec(alloc::collections::linked_list)]
#[refined_by(present: bool)]
struct CursorMut<'a, T: 'a, A: Allocator = Global>;

#[extern_spec]
impl<T> LinkedList<T> {
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn() -> LinkedList<T>[0])]
    fn new() -> LinkedList<T>;
    #[assume_parametric(T)]
    #[no_panic]
    fn append(&mut self, other: &mut LinkedList<T>);
}
#[extern_spec]
impl<T, A: Allocator> LinkedList<T, A> {
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&LinkedList<T, A>[@n]) -> bool[n == 0])]
    fn is_empty(&self) -> bool;
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&LinkedList<T, A>[@n]) -> Option<&T>[n > 0])]
    fn front(&self) -> Option<&T>;
    #[assume_parametric(T)]
    #[no_panic]
    fn cursor_front_mut(&mut self) -> CursorMut<'_, T, A>;
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&LinkedList<T, A>) -> Iter<T>)]
    fn iter(&self) -> Iter<'_, T>;
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&mut LinkedList<T, A>) -> IterMut<T>)]
    fn iter_mut(&mut self) -> IterMut<'_, T>;
    #[sig(fn(self: &mut LinkedList<T, A>) ensures self: LinkedList<T, A>[0])]
    fn clear(&mut self);
    // GEN: allocator allocation is panic-free; fixed node size, no capacity arithmetic.
    #[assume_parametric(T)]
    #[no_panic]
    fn push_back(&mut self, elt: T);
    #[assume_parametric(T)]
    #[no_panic_if(F::no_panic())]
    #[sig(fn(&mut LinkedList<T, A>, F))]
    fn retain<F>(&mut self, f: F) where F: FnMut(&mut T) -> bool;

}
#[extern_spec]
impl<'a, T, A: Allocator> CursorMut<'a, T, A> {
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&mut CursorMut<T, A>[@b]) -> Option<&mut T>[b])]
    fn current<'b>(&'b mut self) -> Option<&'b mut T>;
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(self: &mut CursorMut<T, A>) ensures self: CursorMut<T, A>)]
    fn move_next(&mut self);
}
#[extern_spec]
impl<'a, T, A: Allocator> CursorMut<'a, T, A> {
    // GEN: allocator clone is panic-free.
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(self: &mut CursorMut<T, A>[@b]) -> Option<LinkedList<T, A>[1]>[b] ensures self: CursorMut<T, A>)]
    fn remove_current_as_list(&mut self) -> Option<LinkedList<T, A>> where A: AllocatorClone;
}
#[extern_spec]
impl<'a, T> Iterator for Iter<'a, T> {
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&mut Iter<T>) -> Option<&T>)]
    fn next(&mut self) -> Option<&'a T>;
}
#[extern_spec]
impl<'a, T> Iterator for IterMut<'a, T> {
    #[assume_parametric(T)]
    #[no_panic]
    #[sig(fn(&mut IterMut<T>) -> Option<&mut T>)]
    fn next(&mut self) -> Option<&'a mut T>;
}
#[extern_spec]
impl<T, A: Allocator> Iterator for IntoIter<T, A> {
    // GEN: allocator deallocation is panic-free.
    #[assume_parametric(T)]
    #[no_panic]
    fn next(&mut self) -> Option<T>;
}
