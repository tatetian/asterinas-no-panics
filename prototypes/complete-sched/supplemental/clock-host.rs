use std::mem;
fn old_factors(freq: u64) -> (u64,u64) {
        assert_ne!(freq, 0);
        let mut a = 1_000_000_000;
        let mut b = freq;
        if a < b {
            mem::swap(&mut a, &mut b);
        }
        while a > 1 && b > 1 {
            let t = a;
            a = b;
            b = t % b;
        }

        let gcd = if a <= 1 { b } else { a };
        (1_000_000_000 / gcd, freq / gcd)
}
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
struct GcdState {
    #[cfg_attr(flux, flux::field(u64{a: 0 < a && a <= 1000000000}))]
    a: u64,
    #[cfg_attr(flux, flux::field(u64{b: b < 1000000000}))]
    b: u64,
}

fn main() {
    for f in (1..10000).chain([1_000_000_001, 2_500_000_000, u64::MAX]) {
        let (a,b) = compute_tsc_factors(f);
        assert!(a > 0 && b > 0);
        assert_eq!(u128::from(a)*u128::from(f), u128::from(b)*1_000_000_000);
    }
    assert_eq!(old_factors(1_000_000_001), (1,1));
    assert_eq!(compute_tsc_factors(1_000_000_001), (1_000_000_000,1_000_000_001));
    assert_eq!(old_factors(1), (1,0));
    assert_eq!(compute_tsc_factors(1), (1_000_000_000,1));
    let total=u64::MAX; let current=1_u64; let period=750_000_u64;
    assert_eq!(total.wrapping_add(current),0);
    assert_eq!(u128::from(period)*u128::from(current)/(u128::from(total)+u128::from(current)),0);
    println!("10002 positive-frequency ratio checks passed; two old GCD counterexamples reproduced; widened divisor boundary checked");
}
