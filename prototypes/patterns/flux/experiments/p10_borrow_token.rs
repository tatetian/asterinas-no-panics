#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::{
    cell::{Ref, RefCell, RefMut},
    marker::PhantomData,
};
// A token *borrowed from the actual cell*, rather than a freely duplicable ZST.
// The exclusive borrow prevents another token for the same cell.
struct BorrowToken<'a>(PhantomData<&'a mut RefCell<u64>>);
struct ScopedCell<'a> {
    cell: &'a RefCell<u64>,
    token: BorrowToken<'a>,
}
impl<'a> ScopedCell<'a> {
    fn new(cell: &'a mut RefCell<u64>) -> Self {
        Self {
            cell,
            token: BorrowToken(PhantomData),
        }
    }
    fn read(&self) -> Ref<'_, u64> {
        self.cell.borrow()
    }
    fn write(&mut self) -> RefMut<'_, u64> {
        self.cell.borrow_mut()
    }
}
pub fn client(cell: &mut RefCell<u64>) -> u64 {
    let mut scope = ScopedCell::new(cell);
    let old = *scope.read();
    *scope.write() = old ^ 1;
    old
}
