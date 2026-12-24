use flux_attrs::*;
use core::ops::{Deref,DerefMut};
use ostd::{log::{Level,LevelFilter,Record},sync::*};
// T-total. Source: ostd/src/log/level.rs:136; numeric comparison only.
#[extern_spec]
impl LevelFilter {
 #[no_panic] fn is_enabled(self, level: Level) -> bool;
}
// T-total. Source: ostd/src/log/logger.rs:191 and log/level.rs:157; Relaxed load, clamped enum conversion.
#[extern_spec(ostd::log)]
#[no_panic] fn max_level() -> LevelFilter;
// T-total. Source: ostd/src/log/logger.rs:100; moves fields, does not format.
#[extern_spec]
impl<'a> Record<'a> {
 #[no_panic]
 fn new(level: Level, prefix: &'static str, args: core::fmt::Arguments<'a>, module_path: &'static str, file: &'static str, line: u32) -> Record<'a>;
}
// T-total. Source: ostd/src/sync/mutex.rs:124; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> Deref for MutexGuard<'a,T> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b <MutexGuard<'a,T> as Deref>::Target;
}
// T-total. Source: ostd/src/sync/mutex.rs:124; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> DerefMut for MutexGuard<'a,T> {
 #[no_panic] fn deref_mut<'b>(&'b mut self) -> &'b mut <MutexGuard<'a,T> as Deref>::Target;
}
// T-total. Source: ostd/src/sync/rwmutex.rs:248; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> Deref for RwMutexReadGuard<'a,T> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/rwmutex.rs:309; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> Deref for RwMutexWriteGuard<'a,T> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/rwmutex.rs:309; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> DerefMut for RwMutexWriteGuard<'a,T> {
 #[no_panic] fn deref_mut<'b>(&'b mut self) -> &'b mut <RwMutexWriteGuard<'a,T> as Deref>::Target;
}
// T-total. Source: ostd/src/sync/rwmutex.rs:394; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized> Deref for RwMutexUpgradeableGuard<'a,T> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/spin.rs:148; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> Deref for SpinLockGuard<'a,T,G> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/spin.rs:148; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> DerefMut for SpinLockGuard<'a,T,G> {
 #[no_panic] fn deref_mut<'b>(&'b mut self) -> &'b mut <SpinLockGuard<'a,T,G> as Deref>::Target;
}
// T-total. Source: ostd/src/sync/rwlock.rs:291; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> Deref for RwLockReadGuard<'a,T,G> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/rwlock.rs:324; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> Deref for RwLockWriteGuard<'a,T,G> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/rwlock.rs:324; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> DerefMut for RwLockWriteGuard<'a,T,G> {
 #[no_panic] fn deref_mut<'b>(&'b mut self) -> &'b mut <RwLockWriteGuard<'a,T,G> as Deref>::Target;
}
// T-total. Source: ostd/src/sync/rwlock.rs:405; dereferences valid guard backing pointer; no guardian callback.
#[extern_spec]
impl<'a,T: ?Sized, G: SpinGuardian> Deref for RwLockUpgradeableGuard<'a,T,G> {
 #[no_panic] fn deref<'b>(&'b self) -> &'b T;
}
// T-total. Source: ostd/src/sync/mutex.rs:22; moves value into fresh lock; no allocation/callback.
#[extern_spec]
impl<T> Mutex<T> {
 #[no_panic] fn new(value: T) -> Mutex<T>;
}
// T-total. Source: ostd/src/sync/rwmutex.rs:112; moves value into fresh lock; no allocation/callback.
#[extern_spec]
impl<T> RwMutex<T> {
 #[no_panic] fn new(value: T) -> RwMutex<T>;
}
// T-total. Source: ostd/src/sync/spin.rs:44; moves value into fresh lock; no allocation/callback.
#[extern_spec]
impl<T,G> SpinLock<T,G> {
 #[no_panic] fn new(value: T) -> SpinLock<T,G>;
}
// T-total. Source: ostd/src/sync/rwlock.rs:133; moves value into fresh lock; no allocation/callback.
#[extern_spec]
impl<T,G> RwLock<T,G> {
 #[no_panic] fn new(value: T) -> RwLock<T,G>;
}

// T-total. Source: ostd/src/task/mod.rs:87,286; task/processor.rs:26; cpu/local/cell.rs:244,312; pointer load and wrapping, None in bootstrap.
#[extern_spec]
impl ostd::task::Task {
 #[no_panic] fn current() -> Option<ostd::task::CurrentTask>;
}
// T-total. Source: ostd/src/task/mod.rs:322; valid current-task handle borrows its backing task.
#[extern_spec]
impl Deref for ostd::task::CurrentTask {
 #[no_panic] fn deref(&self) -> &<ostd::task::CurrentTask as Deref>::Target;
}
// T-total. Source: flux-vendor/bitflags/src/iter.rs:30; moves fields, no Flags operation or iteration.
#[extern_spec]
impl<B: 'static> bitflags::iter::Iter<B> {
 #[no_panic]
 fn __private_const_new(flags: &'static [bitflags::Flag<B>], source: B, remaining: B) -> Self;
}
// T-total. Source: flux-vendor/bitflags/src/iter.rs:88; moves fields, no Flags operation or iteration.
#[extern_spec]
impl<B: 'static> bitflags::iter::IterNames<B> {
 #[no_panic]
 fn __private_const_new(flags: &'static [bitflags::Flag<B>], source: B, remaining: B) -> Self;
}
