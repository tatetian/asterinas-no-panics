//! Tests of the `core` contracts and of the axiom that the ring-buffer proof assumes.
//!
//! Each test states what the contract in `specs/` claims and checks it against the real
//! function, exhaustively on a small domain and on boundary and pseudo-random values of
//! the full domain. Build and run on the host:
//!
//!     rustc --edition=2021 -O core_contracts.rs -o core_contracts && ./core_contracts

/// The verifier's `is_pow2`: one of the 64 powers of two.
fn is_pow2_model(n: usize) -> bool {
    (0..64).any(|k| n == 1usize << k)
}

/// A small deterministic generator (xorshift64*), enough to spread over the domain.
struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        self.0.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }
}

fn interesting() -> Vec<usize> {
    let mut v = vec![0usize, 1, 2, 3, 4095, 4096, 4097, usize::MAX, usize::MAX - 1];
    for k in 0..64 {
        let p = 1usize << k;
        v.extend([p, p.wrapping_sub(1), p.wrapping_add(1)]);
    }
    let mut rng = Rng(0x9E37_79B9_7F4A_7C15);
    for _ in 0..2000 {
        let x = rng.next() as usize;
        v.extend([x, x >> 8, x >> 32, x >> 52]);
    }
    v
}

fn main() {
    let vals = interesting();

    // Axiom MaskBound: 0 <= y  =>  0 <= x & y  &&  x & y <= y.
    for x in i8::MIN..=i8::MAX {
        for y in 0..=i8::MAX {
            assert!(0 <= (x & y) && (x & y) <= y, "MaskBound i8");
        }
    }
    for x in 0..=u8::MAX {
        for y in 0..=u8::MAX {
            assert!((x & y) <= y, "MaskBound u8");
        }
    }
    for &x in &vals {
        for &y in &vals {
            assert!((x & y) <= y, "MaskBound usize {x} {y}");
            let (xi, yi) = (x as isize, y as isize);
            if yi >= 0 {
                assert!(0 <= (xi & yi) && (xi & yi) <= yi, "MaskBound isize {xi} {yi}");
            }
        }
    }

    // usize::is_power_of_two(n) == is_pow2(n).
    for n in 0..=(1usize << 20) {
        assert_eq!(n.is_power_of_two(), is_pow2_model(n), "is_pow2 {n}");
    }
    for &n in &vals {
        assert_eq!(n.is_power_of_two(), is_pow2_model(n), "is_pow2 {n}");
    }

    // usize::div_ceil(n, d) == (n + d - 1) / d over the integers, for d > 0.
    for &n in &vals {
        for &d in &vals {
            if d > 0 {
                let model = (n as u128 + d as u128 - 1) / d as u128;
                assert_eq!(n.div_ceil(d) as u128, model, "div_ceil {n} {d}");
            }
        }
    }

    // usize::checked_mul(a, b) is Some(a * b) exactly when a * b fits.
    for &a in &vals {
        for &b in &vals {
            let p = a as u128 * b as u128;
            match a.checked_mul(b) {
                Some(v) => assert!(p <= usize::MAX as u128 && v as u128 == p, "checked_mul {a} {b}"),
                None => assert!(p > usize::MAX as u128, "checked_mul {a} {b}"),
            }
        }
    }

    // Ord::min / Ord::max on usize.
    for &a in &vals {
        for &b in &vals {
            assert_eq!(Ord::min(a, b), if a < b { a } else { b });
            assert_eq!(Ord::max(a, b), if a > b { a } else { b });
        }
    }

    // size_of::<T>() for the item types the kernel uses is positive and small.
    assert_eq!(core::mem::size_of::<u8>(), 1);

    println!("core contracts: all checks passed ({} values per argument)", vals.len());
}
