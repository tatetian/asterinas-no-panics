// SPDX-License-Identifier: MPL-2.0

use spin::Once;

/// Returns the numerator and denominator of the ratio R:
///
///     R = 10^9 (ns in a sec) / TSC clock frequency
#[cfg_attr(flux, flux::sig(fn() -> (u64{v: v > 0}, u64)))]
fn tsc_factors() -> (u64, u64) {
    #[cfg_attr(flux, flux::spec(Once<(u64{v: v > 0}, u64)>))]
    static FACTORS: Once<(u64, u64)> = Once::new();
    *FACTORS.call_once(|| compute_tsc_factors(ostd::arch::tsc_freq()))
}

#[cfg_attr(flux, flux::sig(fn(u64{f: f > 0}) -> (u64{v: v > 0}, u64)))]
fn compute_tsc_factors(freq: u64) -> (u64, u64) {
    let mut state = GcdState {
        a: 1_000_000_000,
        b: freq % 1_000_000_000,
    };
    while state.b != 0 {
        let remainder = state.a % state.b;
        state = GcdState {
            a: state.b,
            b: remainder,
        };
    }
    (1_000_000_000 / state.a, freq / state.a)
}

/// The base time slice allocated for every thread, measured in nanoseconds.
pub(crate) const BASE_SLICE_NS: u64 = 750_000;

/// The minimum scheduling period, measured in nanoseconds.
pub(crate) const MIN_PERIOD_NS: u64 = 6_000_000;

fn consts() -> (u64, u64) {
    static CONSTS: Once<(u64, u64)> = Once::new();
    *CONSTS.call_once(|| {
        let (a, b) = tsc_factors();
        (BASE_SLICE_NS * b / a, MIN_PERIOD_NS * b / a)
    })
}

/// Returns the base time slice allocated for every thread, measured in TSC clock units.
pub(crate) fn base_slice_clocks() -> u64 {
    consts().0
}

/// Returns the minimum scheduling period, measured in TSC clock units.
pub(crate) fn min_period_clocks() -> u64 {
    consts().1
}

struct GcdState {
    #[cfg_attr(flux, flux::field(u64{a: 0 < a && a <= 1000000000}))]
    a: u64,
    #[cfg_attr(flux, flux::field(u64{b: b < 1000000000}))]
    b: u64,
}
