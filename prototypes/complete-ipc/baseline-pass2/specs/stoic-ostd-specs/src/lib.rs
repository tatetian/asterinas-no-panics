#![no_std]
extern crate alloc;
#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate flux_alloc;

#[cfg(flux)]
mod ipc_guards {
    use flux_attrs::*;
    use core::ops::{Deref, DerefMut};
    use ostd::sync::{Mutex, MutexGuard, RwMutex, RwMutexReadGuard, RwMutexWriteGuard};

    #[extern_spec]
    impl<T> Mutex<T> {
        // ostd/src/sync/mutex.rs:22: initializes AtomicBool, empty WaitQueue, UnsafeCell.
        #[no_panic]
        fn new(val: T) -> Mutex<T>;
    }
    #[extern_spec]
    impl<T: ?Sized> Mutex<T> {
        #[no_panic]
        #[assume_parametric(T)]
        fn lock(&self) -> MutexGuard<'_, T>;
        // ostd/src/sync/mutex.rs:62: UnsafeCell::get_mut, exclusive access.
        #[no_panic]
        fn get_mut(&mut self) -> &mut T;
    }
    #[extern_spec]
    impl<T> RwMutex<T> {
        // ostd/src/sync/rwmutex.rs:112: constructs the unlocked lock and empty wait queues.
        #[no_panic]
        fn new(val: T) -> RwMutex<T>;
    }
    #[extern_spec]
    impl<'a, T: ?Sized> Deref for MutexGuard<'a, T> {
        // ostd/src/sync/mutex.rs:127: guard owns access; dereferences UnsafeCell, no callback.
        #[no_panic]
        fn deref<'b>(&'b self) -> &'b <MutexGuard<'a, T> as Deref>::Target;
    }
    #[extern_spec]
    impl<'a, T: ?Sized> DerefMut for MutexGuard<'a, T> {
        // ostd/src/sync/mutex.rs:134: exclusive guard dereference, no callback.
        #[no_panic]
        fn deref_mut<'b>(&'b mut self) -> &'b mut <MutexGuard<'a, T> as Deref>::Target;
    }
    #[extern_spec]
    impl<'a, T: ?Sized> Deref for RwMutexReadGuard<'a, T> {
        // ostd/src/sync/rwmutex.rs:251: guard owns access; dereferences UnsafeCell, no callback.
        #[no_panic]
        fn deref<'b>(&'b self) -> &'b T;
    }
    #[extern_spec]
    impl<'a, T: ?Sized> Deref for RwMutexWriteGuard<'a, T> {
        // ostd/src/sync/rwmutex.rs:312: guard owns access; dereferences UnsafeCell, no callback.
        #[no_panic]
        fn deref<'b>(&'b self) -> &'b T;
    }
    #[extern_spec]
    impl<'a, T: ?Sized> DerefMut for RwMutexWriteGuard<'a, T> {
        // ostd/src/sync/rwmutex.rs:319: exclusive guard dereference, no callback.
        #[no_panic]
        fn deref_mut<'b>(&'b mut self) -> &'b mut <RwMutexWriteGuard<'a, T> as Deref>::Target;
    }
}

#[cfg(flux)]
mod ipc_spin {
    use flux_attrs::*;
    use core::ops::{Deref, DerefMut};
    use ostd::sync::{SpinLockGuard, SpinGuardian};
    #[extern_spec]
    impl<'a, T: ?Sized, G: SpinGuardian> Deref for SpinLockGuard<'a, T, G> {
        // ostd/src/sync/spin.rs:151: dereferences locked UnsafeCell, no guardian callback.
        #[no_panic]
        fn deref<'b>(&'b self) -> &'b T;
    }
    #[extern_spec]
    impl<'a, T: ?Sized, G: SpinGuardian> DerefMut for SpinLockGuard<'a, T, G> {
        // ostd/src/sync/spin.rs:158: dereferences locked UnsafeCell, no guardian callback.
        #[no_panic]
        fn deref_mut<'b>(&'b mut self) -> &'b mut <SpinLockGuard<'a, T, G> as Deref>::Target;
    }
}

#[cfg(flux)]
mod ipc_logging {
    use flux_attrs::*;
    use core::fmt::Arguments;
    use ostd::log::{Level, LevelFilter, Record};
    #[extern_spec(ostd::log)]
    // ostd/src/log/logger.rs:191: Relaxed atomic load followed by clamping LevelFilter::from_u8.
    #[no_panic]
    fn max_level() -> LevelFilter;
    #[extern_spec]
    impl LevelFilter {
        // ostd/src/log/level.rs:136: compares primitive level discriminants.
        #[no_panic]
        fn is_enabled(self, level: Level) -> bool;
    }
    #[extern_spec]
    impl<'a> Record<'a> {
        // ostd/src/log/logger.rs:100: copies metadata; does not invoke formatting or the logger.
        #[no_panic]
        fn new(level: Level, prefix: &'static str, args: Arguments<'a>, module_path: &'static str, file: &'static str, line: u32) -> Record<'a>;
    }
}

#[cfg(flux)]
mod ipc_ids {
    use flux_attrs::*;
    use aster_util::ranged_integer::RangedU32;
    // kernel/libs/aster-util/src/ranged_integer.rs:11,17-28,38-47: all constructors/mutators enforce MIN..=MAX.
    #[extern_spec(aster_util::ranged_integer)]
    #[refined_by(value: int)]
    #[invariant(MIN <= value && value <= MAX)]
    struct RangedU32<const MIN: u32, const MAX: u32>;
    #[extern_spec]
    impl<const MIN: u32, const MAX: u32> RangedU32<MIN, MAX> {
        // kernel/libs/aster-util/src/ranged_integer.rs:17: asserts precisely MIN <= value <= MAX.
        #[no_panic]
        #[sig(fn(u32[@v]) -> RangedU32<MIN, MAX>[v] requires MIN <= v && v <= MAX)]
        fn new(value: u32) -> RangedU32<MIN, MAX>;
        // kernel/libs/aster-util/src/ranged_integer.rs:27: returns the stored primitive.
        #[no_panic]
        #[sig(fn(RangedU32<MIN, MAX>[@v]) -> u32[v])]
        fn get(self) -> u32;
    }
    #[extern_spec]
    impl<const MIN: u32, const MAX: u32> TryFrom<u32> for RangedU32<MIN, MAX> {
        // kernel/libs/aster-util/src/ranged_integer.rs:41: invalid values return Err, never panic.
        #[no_panic]
        #[sig(fn(u32[@v]) -> Result<RangedU32<MIN, MAX>[v], _>[MIN <= v && v <= MAX])]
        fn try_from(value: u32) -> Result<RangedU32<MIN, MAX>, <RangedU32<MIN, MAX> as TryFrom<u32>>::Error>;
    }
}

#[cfg(flux)]
mod completion_locks {
    use flux_attrs::*;
    use ostd::sync::{Mutex, MutexGuard, RwMutex, RwMutexReadGuard, RwMutexWriteGuard, SpinLock};
    #[extern_spec]
    impl<T: ?Sized> RwMutex<T> {
        // CTX: sleeping permitted and current task/scheduler available on contention.
        #[no_panic]
        fn read(&self) -> RwMutexReadGuard<'_, T>;
        #[no_panic]
        fn write(&self) -> RwMutexWriteGuard<'_, T>;
    }
    #[extern_spec]
    impl<T, G> SpinLock<T, G> {
        #[no_panic]
        fn new(val: T) -> SpinLock<T, G>;
    }
}

#[cfg(flux)]
mod completion_logger {
    use flux_attrs::*;
    #[extern_spec(ostd::log)]
    // FMT: registered logger or early console sink and all argument formatters are panic-free.
    #[no_panic]
    fn __write_log_record(record: &ostd::log::Record<'_>);
}
