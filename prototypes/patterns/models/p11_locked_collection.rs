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
    fn lock(&self) -> MutexGuard<'_, T> {
        self.0.lock().unwrap_or_else(|poison| poison.into_inner())
    }
}

mod good {
    use super::*;
    fn insert(timers: &Mutex<Vec<Option<Arc<u64>>>>, id: usize, value: u64) -> bool {
        if id >= 64 {
            return false;
        }
        let mut timers = timers.lock();
        if timers.len() <= id {
            timers.resize(id + 1, None);
        }
        timers[id] = Some(Arc::new(value));
        true
    }
    fn lookup(timers: &Mutex<Vec<Option<Arc<u64>>>>, id: usize) -> Option<Arc<u64>> {
        let timers = timers.lock();
        if id >= timers.len() {
            return None;
        }
        timers[id].clone()
    }
    pub fn client(id: usize, query: usize, value: u64) -> Option<u64> {
        let timers = Arc::new(Mutex::new(Vec::new()));
        insert(&timers, id, value);
        lookup(&timers, query).map(|value| *value)
    }
}

mod bad {
    use super::*;
    // BAD: resizing to id instead of id + 1 leaves the indexed slot absent.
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
