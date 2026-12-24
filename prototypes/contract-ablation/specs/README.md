# Contract library for the P8 ablation

This is the final S5 library. `flux-core`/`flux-alloc` began as the no_std port of Flux 94a22733fc198adc88b5f84855c2846dea4874d6 from the verified-modules experiment. `UPSTREAM.diff` records their final differences from the installed upstream source. The macro dependency is the installed local Flux source; no network is required.

`stoic-core-specs` adds total, effect-dependent and conditional standard-library/align_ext contracts. `stoic-ostd-specs` adds source-audited OSTD and bitflags contracts. Every extern declaration is trusted; accepted clients do not prove these library implementations. Citations use `rust/library/...` below `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/`, or source paths in `/root/no-panic-tools/aster-exp4`. The inherited `flux_alloc::string::mk_string` helper remains trusted.

## Boundaries

- No specialized AtomicU8 signal range or initialized frame allocator assumption is loaded. Atomic load/store contracts constrain ordering only.
- Generic Iterator next and adapter/range models were removed after discovering that they overconstrained infinite/non-fused iterators. Concrete slice iterator models remain. The rejected models are archived outside the active library.
- Option/Result callback contracts certify only the arm that consumes the closure, with its panic effect. They do not assume unused generic captures have panic-free Drop. Several inherited unconditional effects were removed for the same reason.
- Generic From and Clone effects default to false. Identity From, Global Clone and Arc Clone conditional on its allocator provide reviewed instances. No generic conversion/equality/formatting implementation is declared total.
- Atomics require valid orders; slice copying requires equal lengths; Duration arithmetic requires representable nanoseconds; align_up/down require a power of two at least two, and align_up also requires checked-add success.
- VmReader/VmWriter retain exact remaining/available lengths. Slice construction supplies length; skip requires sufficient bytes. There is no general typed read/write or Pod-layout model.
- Sleeping Mutex/RwMutex operations remain open: non-atomic context is necessary, and no checked ambient context capability is available. Task::current remains an unknown Option, including bootstrap None.
- Abundant memory excludes allocation failure, not capacity overflow, arbitrary allocator callbacks or destructors. Known Flux Drop/function-pointer/async gaps limit every measurement.

## Integration and reproduction

The kernel has optional path dependencies activated by the `flux-specs` feature and imports gated by `cfg(flux)`. The Flux runner enables that feature; ordinary rustc does not. Do not combine this target-compatible library with `-Fstd-extern-specs`, which loads host artifacts. Stage snapshots in `results/S*/specs.tar.gz` are authoritative for reproducing earlier measurements. Counts, trust entries and the measured curve are in `../REPORT.md` and `../results/`.
