//! Alternative: initialized resources and collections behind a vstd invariant lock.
//! Replaces OnceLock/std Mutex; lock release is explicit, not RAII.
use vstd::prelude::*;
use vstd::rwlock::{RwLock, RwLockPredicate};
verus! {
struct Ready;
impl RwLockPredicate<Option<u64>> for Ready {
    open spec fn inv(self, v: Option<u64>) -> bool { v is Some }
}
struct Bounded;
impl RwLockPredicate<Vec<Option<u64>>> for Bounded {
    open spec fn inv(self, v: Vec<Option<u64>>) -> bool { v.len() <= 64 }
}
mod good {
    use super::*;
    fn initialized_read(clock: &RwLock<Option<u64>, Ready>) -> u64 {
        let guard = clock.acquire_read();
        let value = guard.borrow().unwrap();
        guard.release_read();
        value
    }
    pub fn callback_client(seed: u64) -> u64 {
        // Publishing this handle proves initialization; Ready cannot admit None.
        let clock = RwLock::new(Some(seed), Ghost(Ready));
        let callback = || initialized_read(&clock);
        callback()
    }
    pub fn collection(id: usize, query: usize, value: u64) -> Option<u64> {
        let timers: RwLock<Vec<Option<u64>>, Bounded> = RwLock::new(Vec::<Option<u64>>::new(), Ghost(Bounded));
        if id < 64 {
            let (mut data, guard) = timers.acquire_write();
            if data.len() <= id { data.resize(id + 1, None); }
            data.set(id, Some(value));
            guard.release_write(data);
        }
        let guard = timers.acquire_read();
        let data = guard.borrow();
        let result = if query < data.len() { data[query] } else { None };
        guard.release_read();
        result
    }
}
#[cfg(bad_init)]
mod bad {
    use super::*;
    pub fn early_publish() { let _: RwLock<Option<u64>, Ready> = RwLock::new(None::<u64>, Ghost(Ready)); }
}
#[cfg(bad_lock)]
mod bad {
    use super::*;
    pub fn split_check(id: usize) -> u64 {
        let lock: RwLock<Vec<Option<u64>>, Bounded> = RwLock::new(vec![Some(1u64)], Ghost(Bounded));
        let r = lock.acquire_read();
        let len = r.borrow().len(); r.release_read();
        if id >= len { return 0; }
        let (mut data, w) = lock.acquire_write(); data.clear(); w.release_write(data);
        let r = lock.acquire_read(); let value = r.borrow()[id].unwrap(); r.release_read(); value
    }
}
}
