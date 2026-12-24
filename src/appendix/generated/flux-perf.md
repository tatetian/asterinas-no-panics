| Measure (Flux, whole-crate no-panic mode, `aster-core`, `x86_64-unknown-none`) | Value |
|---|---:|
| Bodies checked | 21,231 |
| Wall-clock time, 8 cores | 6.5 min |
| Peak memory | 6.6 GiB |
| Time per body: median / 90th / 99th percentile | < 1 ms / 21 ms / 106 ms |
| Slowest body (`syscall::arch::syscall_dispatch`) | 54 s |

This is a run *without* contracts or annotations, in which most bodies fail early; a fully annotated kernel generates more constraints per function. The per-function distribution is the meaningful figure: cost is dominated by a handful of very large functions, and everything else is interactive.
