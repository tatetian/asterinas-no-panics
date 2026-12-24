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

struct Clock {
    boot: Duration,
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

mod good {
    use super::*;
    fn elapsed(clock: &Clock) -> Duration {
        clock.coarse - clock.boot
    }
    fn remaining(deadline: Duration, now: Duration) -> Option<Duration> {
        if now > deadline {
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

mod bad {
    use super::*;
    // BAD: independent samples can go backwards; Duration subtraction always checks.
    pub fn backwards(start: u64, now: u64) -> Duration {
        Duration::from_secs(now) - Duration::from_secs(start)
    }
    // BAD: nanosecond normalization carries one second beyond u64::MAX.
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
