// P18: Time arithmetic and ordered clock readings.
// Sources: kernel/core/src/time/clocks/system_wide.rs:167-170;
// kernel/core/comps/time/src/lib.rs:47-59; kernel/core/src/time/mod.rs:54-67.
// System time is boot time plus nonnegative monotonic elapsed time, so subtracting
// boot time from a later coarse sample cannot underflow. Normalized nanoseconds
// avoid a carry in Duration::new; bounded sample seconds model representable time.
// Verification needs temporal ordering and Duration contracts, even in release.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::time::Duration;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

// TRUST: these Duration contracts encode total nanoseconds and exactly the
// release-mode panic domains. The standard-library implementation is not verified.
#[cfg(verus_keep_ghost)]
verus! {
    pub uninterp spec fn ns(d: Duration) -> int;
    pub open spec fn max_ns() -> int { (u64::MAX as int) * 1_000_000_000 + 999_999_999 }
    pub assume_specification [Duration::from_secs](s: u64) -> (r: Duration)
        ensures ns(r) == (s as int) * 1_000_000_000;
    pub assume_specification [Duration::new](s: u64, n: u32) -> (r: Duration)
        requires (s as int) * 1_000_000_000 + n <= max_ns(),
        ensures ns(r) == (s as int) * 1_000_000_000 + n;
    pub assume_specification [Duration::checked_sub](a: Duration, b: Duration) -> (r: Option<Duration>)
        ensures r is Some <==> ns(a) >= ns(b),
            r is Some ==> ns(r->0) == ns(a) - ns(b);
}
// TRUST: Duration + and - have the specified value and do not panic on this domain.
#[cfg_attr(verus_keep_ghost, verus_verify(external_body))]
#[cfg_attr(verus_keep_ghost, verus_spec(r => requires 0 <= ns(a) + ns(b) <= max_ns() ensures ns(r) == ns(a) + ns(b)))]
fn add(a: Duration, b: Duration) -> Duration {
    a + b
}
#[cfg_attr(verus_keep_ghost, verus_verify(external_body))]
#[cfg_attr(verus_keep_ghost, verus_spec(r => requires 0 <= ns(b) <= ns(a) ensures ns(r) == ns(a) - ns(b)))]
fn subtract(a: Duration, b: Duration) -> Duration {
    a - b
}

// TRUST: ordinary Duration ordering agrees with the total-nanosecond view.
#[cfg_attr(verus_keep_ghost, verus_verify(external_body))]
#[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r == (ns(a) > ns(b))))]
fn later(a: Duration, b: Duration) -> bool {
    a > b
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Clock {
    boot: Duration,
    coarse: Duration,
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Clock {
    #[cfg_attr(verus_keep_ghost, verus_spec(r => requires nanos < 1_000_000_000
        ensures 0 <= ns(r.boot) <= ns(r.coarse)))]
    fn new(boot_secs: u32, elapsed_secs: u32, nanos: u32) -> Self {
        let boot = Duration::from_secs(boot_secs as u64);
        let elapsed = Duration::new(elapsed_secs as u64, nanos);
        Self {
            boot,
            coarse: add(boot, elapsed),
        }
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec(requires 0 <= ns(clock.boot) <= ns(clock.coarse)))]
    fn elapsed(clock: &Clock) -> Duration {
        subtract(clock.coarse, clock.boot)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn remaining(deadline: Duration, now: Duration) -> Option<Duration> {
        if later(now, deadline) {
            return None;
        }
        Some(deadline.checked_sub(now).unwrap())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(boot: u32, ticks: u32, nanos: u32) -> Option<Duration> {
        if nanos >= 1_000_000_000 {
            return None;
        }
        let clock = Clock::new(boot, ticks, nanos);
        let time = elapsed(&clock);
        remaining(time, Duration::from_secs(0))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: independent samples can go backwards; Duration subtraction always checks.
    #[cfg(any(test, bad_all, bad_backwards))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn backwards(start: u64, now: u64) -> Duration {
        subtract(Duration::from_secs(now), Duration::from_secs(start))
    }
    // BAD: nanosecond normalization carries one second beyond u64::MAX.
    #[cfg(any(test, bad_all, bad_normalization_overflow))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn normalization_overflow(nanos: u32) -> Duration {
        Duration::new(u64::MAX, nanos)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn ordered_samples() {
        assert_eq!(good::client(100, 3, 5), Some(Duration::new(3, 5)));
        assert_eq!(
            good::client(u32::MAX, u32::MAX, 999_999_999),
            Some(Duration::new(u32::MAX as u64, 999_999_999))
        );
        assert_eq!(good::client(0, 0, 1_000_000_000), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn time_reversal() {
        bad::backwards(2, 1);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn carry_overflow() {
        bad::normalization_overflow(1_000_000_000);
    }
}
