| # | Pattern | Class | Flux | Flux: annot. / Rust Δ / trusted | Verus | Verus: spec / Rust Δ |
|---|---|---|---|---:|---|---:|
| P01 | Guarded indexing | J1 | ✔ as is | 0 / 0 / 0 | ✔ annotations only | 7 / 0 |
| P02 | Range-restricted newtype as index (`SigNum`) | J4 | ✔ with refactoring | 3 / 2 / 0 | ✔ with rewriting / ghost code | 19 / 0 |
| P03 | Indexed loops over a block-pointer tree | J1/J4 | ✔ with refactoring | 4 / 33 / 0 | ✔ with rewriting / ghost code | 23 / 6 |
| P04 | Non-zero divisors from a validated superblock | J4 | ✔ annotations only | 8 / 0 / 0 | ◐ needs trusted items | 10 / 0 |
| P05 | Lifecycle `Option` in thread-local state | J6 | ◐ needs trusted items | 2 / 37 / 1 | ✘ not verified | 12 / 0 |
| P06 | Downcast of `dyn Any` | J7 | ✔ with refactoring | 20 / 33 / 0 | ✘ not verified | 10 / 0 |
| P07 | `Weak::upgrade` of self / parent pointers | J7 | ◐ needs trusted items | 17 / 41 / 1 | ✘ not verified | 14 / 0 |
| P08 | Once-initialised global | J6 | ◐ needs trusted items | 4 / 18 / 2 | ✘ not verified | 8 / 0 |
| P09 | Current task is a POSIX thread | J6 | ✔ with refactoring | 0 / 41 / 0 | ✘ not verified | 15 / 0 |
| P10 | `RefCell` borrow discipline | J6 | ◐ needs trusted items | 18 / 21 / 1 | ✘ not verified | 8 / 0 |
| P11 | Index into a lock-protected collection | J5 | ◐ needs trusted items | 22 / 23 / 3 | ✘ not verified | 11 / 0 |
| P12 | OSTD contract (`VmReader`, segment writes) | J3 | ✔ with refactoring | 5 / 62 / 0 | ✔ with rewriting / ghost code | 20 / 23 |
| P13 | Caller-side `assert!` | J2 | ✔ with refactoring | 2 / 7 / 0 | ✔ with rewriting / ghost code | 10 / 2 |
| P14 | Value ranges and `unreachable!` | J1 | ✔ with refactoring | 2 / 25 / 0 | ✔ with rewriting / ghost code | 13 / 0 |
| P15 | Contract through a trait object | J3 | ◐ needs trusted items | 3 / 38 / 1 | ✔ with rewriting / ghost code | 18 / 16 |
| P16 | Iterator and closure facts (`position().unwrap()`) | J3 | ◐ needs trusted items | 7 / 43 / 2 | ✔ with rewriting / ghost code | 29 / 12 |
| P17 | Slice-to-array and integer conversions | J1/J2 | ✔ with refactoring | 12 / 6 / 0 | ◐ needs trusted items | 21 / 7 |
| P18 | `Duration` arithmetic | J3/J4 | ✔ with refactoring | 35 / 2 / 0 | ◐ needs trusted items | 29 / 19 |
| P19 | String slicing and formatting | J3 | ✘ not verified | 17 / 4 / — | ✘ not verified | 13 / 0 |
| P20 | Sleep in atomic mode | J6 | ✘ not verified | 0 / 0 / — | ✘ not verified | 21 / 0 |
