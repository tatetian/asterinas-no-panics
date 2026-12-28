#![allow(unconditional_panic, unused)]
use std::cell::Cell;
pub struct C<T>(Cell<T>);
pub fn control_cell() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); a[c.get()] as usize }
pub fn control_c() -> usize { let a = [0u8; 3]; let c = C(Cell::new(1usize)); a[c.0.get()] as usize }
