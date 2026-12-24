// P18: Time arithmetic and ordered clock readings.
// Sources: kernel/core/src/time/clocks/system_wide.rs:167-170;
// kernel/core/comps/time/src/lib.rs:47-59; kernel/core/src/time/mod.rs:54-67.
// System time is boot time plus nonnegative monotonic elapsed time, so subtracting
// boot time from a later coarse sample cannot underflow. Normalized nanoseconds
// avoid a carry in Duration::new; bounded sample seconds model representable time.
// Verification needs temporal ordering and Duration contracts, even in release.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::time::Duration;

#[flux::refined_by(boot: int, coarse: int)]
#[flux::invariant(boot <= coarse)]
struct Clock {
    #[flux::field(Duration[boot])]
    boot: Duration,
    #[flux::field(Duration[coarse])]
    coarse: Duration,
}
impl Clock {
    fn new(boot_secs: u32, elapsed_secs: u32, nanos: u32) -> Self {
        let boot = Duration::from_secs(boot_secs as u64);
        let elapsed = Duration::new(elapsed_secs as u64, nanos);
        Self {
            boot,
            coarse: boot + elapsed,
        }
    }
}

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    fn elapsed(clock: &Clock) -> Duration {
        clock.coarse - clock.boot
    }
    fn remaining(deadline: Duration, now: Duration) -> Option<Duration> {
        if now.as_nanos() > deadline.as_nanos() {
            return None;
        }
        Some(deadline.checked_sub(now).unwrap())
    }
    pub fn client(boot: u32, ticks: u32, nanos: u32) -> Option<Duration> {
        if nanos >= 1_000_000_000 {
            return None;
        }
        let clock = Clock::new(boot, ticks, nanos);
        let time = elapsed(&clock);
        remaining(time, Duration::ZERO)
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: independent samples can go backwards; Duration subtraction always checks.
    #[cfg(any(not(flux_one_bad), flux_bad_backwards))]
    pub fn backwards(start: u64, now: u64) -> Duration {
        Duration::from_secs(now) - Duration::from_secs(start)
    }
    // BAD: nanosecond normalization carries one second beyond u64::MAX.
    #[cfg(any(not(flux_one_bad), flux_bad_normalization_overflow))]
    pub fn normalization_overflow(nanos: u32) -> Duration {
        Duration::new(u64::MAX, nanos)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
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
    fn time_reversal() {
        bad::backwards(2, 1);
    }
    #[test]
    #[should_panic]
    fn carry_overflow() {
        bad::normalization_overflow(1_000_000_000);
    }
}

// ASSUMPTIONS: the standard Duration implementation obeys these exact contracts.
// Total nanoseconds range from 0 through (u64::MAX+1)*1e9-1. Normalization
// and + panic only above that maximum; subtraction panics on a negative result.
extern crate flux_attrs;
use flux_attrs::extern_spec;
#[extern_spec(std::time)]
#[flux::refined_by(ns: int)]
#[flux::invariant(0 <= ns && ns <= 18446744073709551615999999999)]
struct Duration;
#[extern_spec]
impl Duration {
    #[flux::no_panic]
    #[flux::sig(fn(&Duration[@n]) -> u128[n])]
    fn as_nanos(&self) -> u128;
    #[flux::no_panic]
    #[flux::sig(fn(s: u64) -> Duration[s * 1000000000])]
    fn from_secs(secs: u64) -> Duration;
    #[flux::no_panic]
    #[flux::sig(fn(s: u64, n: u32) -> Duration[s * 1000000000 + n] requires s * 1000000000 + n <= 18446744073709551615999999999)]
    fn new(secs: u64, nanos: u32) -> Duration;
    #[flux::no_panic]
    #[flux::sig(fn(Duration[@a], Duration[@b]) -> Option<Duration[a-b]>[b <= a])]
    fn checked_sub(self, rhs: Duration) -> Option<Duration>;
}
#[extern_spec]
impl std::ops::Add for Duration {
    #[flux::no_panic]
    #[flux::sig(fn(Duration[@a], Duration[@b]) -> Duration[a+b] requires a+b <= 18446744073709551615999999999)]
    fn add(self, rhs: Duration) -> Duration;
}
#[extern_spec]
impl std::ops::Sub for Duration {
    #[flux::no_panic]
    #[flux::sig(fn(Duration[@a], Duration[@b]) -> Duration[a-b] requires b <= a)]
    fn sub(self, rhs: Duration) -> Duration;
}
