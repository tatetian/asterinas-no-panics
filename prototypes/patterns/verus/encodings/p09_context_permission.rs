//! Alternative: task context is an explicit permissioned cell, not TLS.
//! Scheduler entry/exit explicitly saves and restores; no RAII/OS linkage proved.
use vstd::prelude::*;
use vstd::cell::pcell::{PCell, PointsTo};
verus! {
struct Task { local: Option<u64> }
mod good {
    use super::*;
    fn root_inode(current: &PCell<Option<Task>>, Tracked(p): Tracked<&PointsTo<Option<Task>>>) -> u64
        requires p.id() == current.id(), (*p.value()) is Some,
            p.value()->0.local is Some,
    {
        let task = current.borrow(Tracked(p)).as_ref().unwrap();
        task.local.unwrap()
    }
    pub fn client(namespace: u64, mask: u64) -> u64 {
        let (current, Tracked(mut p)) = PCell::new(None);
        let previous = current.replace(Tracked(&mut p), Some(Task { local: Some(namespace) }));
        let result = root_inode(&current, Tracked(&p)) ^ mask;
        current.replace(Tracked(&mut p), previous);
        let _ = current.into_inner(Tracked(p));
        result
    }
}
#[cfg(bad_task)]
mod bad {
    use super::*;
    pub fn kernel_task() -> u64 {
        let (current, Tracked(p)) = PCell::new(Some(Task { local: None }));
        current.borrow(Tracked(&p)).as_ref().unwrap().local.unwrap()
    }
}
}
