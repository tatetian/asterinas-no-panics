// Host witness using the actual aster-seed scheduler Nice source and ranged-integer source.
#![allow(dead_code)]
extern crate self as aster_util;
#[path = "/root/no-panic-tools/aster-seed/kernel/libs/aster-util/src/ranged_integer.rs"]
pub mod ranged_integer;
#[path = "/root/no-panic-tools/aster-seed/kernel/core/src/sched/nice.rs"]
mod nice;
use nice::{AtomicNice, Nice};
use std::{fmt::Write, panic::{catch_unwind, AssertUnwindSafe}, sync::atomic::Ordering};
struct PanickingConversion;
impl From<PanickingConversion> for Nice {
    fn from(_: PanickingConversion) -> Nice { panic!("conversion callback") }
}
struct PanickingSink;
impl std::fmt::Write for PanickingSink {
    fn write_str(&mut self, _: &str) -> std::fmt::Result { panic!("formatting sink") }
}
fn check(name: &str, f: impl FnOnce()) {
    assert!(catch_unwind(AssertUnwindSafe(f)).is_err(), "witness did not panic: {name}");
    println!("CONFIRMED {name}");
}
fn main() {
    let atomic = AtomicNice::new(Nice::default());
    check("load Release", || { atomic.load(Ordering::Release); });
    check("store Acquire", || { atomic.store(Nice::default(), Ordering::Acquire); });
    check("compare_exchange failure Release", || {
        let _ = atomic.compare_exchange(Nice::default(), Nice::default(), Ordering::Relaxed, Ordering::Release);
    });
    check("new arbitrary Into callback", || { AtomicNice::new(PanickingConversion); });
    check("update callback", || { atomic.update(Ordering::Relaxed, Ordering::Relaxed, |_| panic!("update callback")); });
    check("try_update callback", || { let _ = atomic.try_update(Ordering::Relaxed, Ordering::Relaxed, |_| panic!("try_update callback")); });
    check("Debug formatting sink", || { let _ = write!(&mut PanickingSink, "{:?}", Nice::default()); });
}
