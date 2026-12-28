// expect: accepted, although it panics when run. This is p11_locked_collection.rs with one bug, `resize(id)`,
// in the trusted function `prepare`. A trusted body is not checked.
#![feature(allocator_ext)]
// P11: Collection invariant behind a lock.
// Sources: kernel/core/src/process/process/timer_manager.rs:185-217;
// kernel/core/src/vm/page_cache/vmo/mod.rs:875-912 (nonempty batch variant).
// Timer insertion grows storage before indexing, and lookup holds the same lock
// across its length check and access. A bounded allocator prevents timer_id + 1
// overflow. Verification needs invariants preserved by every critical section;
// the local nonpoisoning Mutex matches OSTD's lock() return shape.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::sync::{Arc, Mutex as StdMutex, MutexGuard};

struct Mutex<T>(StdMutex<T>);
impl<T> Mutex<T> {
    fn new(value: T) -> Self {
        Self(StdMutex::new(value))
    }
    // ASSUMPTION: this OSTD-shaped lock recovers poisoning, has no reentrant
    // acquisition in these clients, and returns an exclusive guard without panic.
    #[flux::trusted]
    #[flux::no_panic]
    fn lock(&self) -> MutexGuard<'_, T> {
        self.0.lock().unwrap_or_else(|poison| poison.into_inner())
    }
}

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    // ASSUMPTION: while this guard is held, growing a bounded timer vector
    // sets its length and returns the same storage with length > id. Clone and
    // Drop of Option<Arc<u64>> cannot panic and allocation succeeds.
    // Flux loses the length update through MutexGuard's borrowed dereference.
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(&mut Vec<Option<Arc<u64>>>, id: usize{id < 64}) -> &mut [Option<Arc<u64>>]{n: id < n})]
    fn prepare(v: &mut Vec<Option<Arc<u64>>>, id: usize) -> &mut [Option<Arc<u64>>] {
        if v.len() <= id {
            v.resize(id, None);
        }
        v
    }
    // ASSUMPTION: Option discriminant and Arc identity survive this clone;
    // Global Arc clone cannot unwind (refcount overflow aborts).
    #[flux::trusted]
    #[flux::no_panic]
    fn clone_timer(v: &Option<Arc<u64>>) -> Option<Arc<u64>> {
        v.clone()
    }
    fn insert(timers: &Mutex<Vec<Option<Arc<u64>>>>, id: usize, value: u64) -> bool {
        if id >= 64 {
            return false;
        }
        let mut guard = timers.lock();
        let timers = &mut *guard;
        let slice = prepare(timers, id);
        slice[id] = Some(Arc::new(value));
        true
    }
    fn lookup(timers: &Mutex<Vec<Option<Arc<u64>>>>, id: usize) -> Option<Arc<u64>> {
        let guard = timers.lock();
        let timers: &[_] = &*guard;
        if id >= timers.len() {
            return None;
        }
        clone_timer(&timers[id])
    }
    pub fn client(id: usize, query: usize, value: u64) -> Option<u64> {
        let timers = Arc::new(Mutex::new(Vec::new()));
        insert(&timers, id, value);
        lookup(&timers, query).map(|value| *value)
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: resizing to id instead of id + 1 leaves the indexed slot absent.
    #[cfg(any(not(flux_one_bad), flux_bad_short_resize))]
    pub fn short_resize(id: usize) {
        if id >= 64 {
            return;
        }
        let timers = Mutex::new(Vec::<Option<u64>>::new());
        let mut timers = timers.lock();
        timers.resize(id, None);
        timers[id] = Some(1);
    }
    // BAD: a mutation between separate locks invalidates the earlier bounds fact.
    #[cfg(any(not(flux_one_bad), flux_bad_split_check))]
    pub fn split_check(id: usize) -> u64 {
        let timers = Arc::new(Mutex::new(vec![1]));
        if id >= timers.lock().len() {
            return 0;
        }
        let alias = timers.clone();
        alias.lock().clear(); // A deterministic intervening critical section.
        let value = timers.lock()[id];
        value
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn locked_lookup() {
        assert_eq!(good::client(63, 63, 42), Some(42));
        assert_eq!(good::client(0, usize::MAX, 42), None);
        assert_eq!(good::client(usize::MAX, 0, 42), None);
    }
    #[test]
    #[should_panic]
    fn missing_slot() {
        bad::short_resize(0);
    }
    #[test]
    #[should_panic]
    fn stale_bounds() {
        bad::split_check(0);
    }
}

extern crate flux_attrs;
#[path = "../arc_specs.rs"]
mod arc_specs;
