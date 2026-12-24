//! Alternative to std::RefCell: access permission is threaded through callers.
//! No equivalence proof to the original RefCell/Ref::map APIs is claimed.
use vstd::prelude::*;
use vstd::cell::pcell::{PCell, PointsTo};
verus! {
mod good {
    use super::*;
    fn lookup(cell: &PCell<Option<Vec<u64>>>, fd: usize, Tracked(p): Tracked<&PointsTo<Option<Vec<u64>>>>) -> Option<u64>
        requires p.id() == cell.id(), (*p.value()) is Some,
    {
        let table = cell.borrow(Tracked(p));
        let files = table.as_ref().unwrap();
        files.get(fd).copied()
    }
    pub fn client(files: &[u64], fd: usize) -> Option<u64> {
        let mut v = Vec::new(); v.extend_from_slice(files);
        let (cell, Tracked(mut p)) = PCell::new(Some(v));
        let result = lookup(&cell, fd, Tracked(&p));
        let _ = cell.replace(Tracked(&mut p), None);
        let _ = cell.into_inner(Tracked(p));
        result
    }
    pub fn replace_after_borrow(old: u64, next: u64) -> (u64, u64) {
        let (cell, Tracked(mut p)) = PCell::new(old);
        let first = *cell.borrow(Tracked(&p));
        cell.replace(Tracked(&mut p), next);
        let second = *cell.borrow(Tracked(&p));
        let _ = cell.into_inner(Tracked(p));
        (first, second)
    }
}
#[cfg(bad_lifecycle)]
mod bad {
    use super::*;
    pub fn teardown() {
        let (cell, Tracked(mut p)) = PCell::new(Some(1u64));
        cell.replace(Tracked(&mut p), None);
        let _ = cell.borrow(Tracked(&p)).unwrap();
    }
}
#[cfg(bad_borrow)]
mod bad {
    use super::*;
    pub fn overlap() {
        let (cell, Tracked(mut p)) = PCell::new(1u64);
        let r = cell.borrow(Tracked(&p));
        cell.replace(Tracked(&mut p), 2);
        let _ = *r;
    }
}
}
