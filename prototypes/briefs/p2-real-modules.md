# Task: prove real Asterinas kernel modules panic-free, in place, with Flux

Context: research prototype for *formally proving that the Asterinas kernel never panics*.
We build on Flux (refinement types for Rust) in whole-crate **no-panic** mode with
`check-overflow = "lazy"` (release builds wrap on overflow, so the verifier must not assume
`a + 1 > a`). Earlier experiments showed that Flux's reasoning is adequate for kernel patterns
(newtype range invariants, invariants on lock-protected data, trait-level contracts through `dyn`),
and that the practical gaps are (1) missing *panic contracts* for `core`/`alloc`/OSTD functions and
(2) coarse panic-effect inference for external callees. This task demonstrates the end-to-end
workflow on **real, unmodified-in-spirit kernel code** and measures its cost.

## Environment

* Flux: `cargo flux`, `flux`; toolchain `nightly-2026-11-23`; sources/book/tests/spec libs of the same
  version in `/root/no-panic-tools/flux-src` (read `book/src/guide/specifications.md`,
  `book/src/reference/{manifest,config}.md`, `tests/tests/**/no_panic*.rs`, `lib/flux-core`,
  `lib/flux-alloc`, `lib/flux-rs`).
* Make your own experiment clone: `git clone --local /root/Workspace/asterinas-no-panic
  /root/no-panic-tools/aster-exp2` and use `CARGO_TARGET_DIR=/root/no-panic-tools/target-flux2`.
  (Another agent is using `/root/no-panic-tools/aster-exp` and `target-flux` — do not touch them.)
  Never modify `/root/Workspace/asterinas-no-panic` except writing outputs under
  `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules/`.
* The kernel targets `x86_64-unknown-none` with build-std. A working invocation pattern:

```bash
cd /root/no-panic-tools/aster-exp2/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-flux2 \
       CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins \
       CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem \
       VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
cargo flux check -p <package> --target x86_64-unknown-none --message-format short
```

  A package is checked by Flux only if its `Cargo.toml` has
  `[package.metadata.flux]` with `enabled = true` (add `no-panic = true`, `check-overflow = "lazy"`,
  and optionally `include = [...]` to restrict to some files). For `aster-core` you must also change
  `#![feature(custom_inner_attributes)]` in `kernel/core/src/lib.rs` to
  `#![cfg_attr(not(flux), feature(custom_inner_attributes))]`.
* Known obstacles: the precompiled spec crates in the Flux sysroot (`flux_core`, `flux_alloc`) are
  built for the host target and cannot be loaded for `x86_64-unknown-none`
  (`-Fstd-extern-specs` fails with "couldn't find crate flux_core with expected target triple");
  `lib/flux-alloc` uses `std::` paths. So step 1 below is needed.

## Steps

1. **Contract-library seed (`no_std`).** Create, under
   `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules/specs/`, path-dependency
   crates that work for `x86_64-unknown-none`:
   * a `no_std` port of Flux's `flux-core` / `flux-alloc` extern specs (copy from
     `/root/no-panic-tools/flux-src/lib`, fix `std::` paths; keep upstream content intact otherwise);
   * `stoic-core-specs`: *additional* panic contracts (`#[no_panic]` / `#[no_panic_if(..)]` +
     refined signatures) for the `core`/`alloc` functions your target modules call and upstream does
     not cover (atomics, integer helpers, `Vec`/slice/`str` methods, ...). Every contract must
     cite the std documentation/source that justifies it (one-line comment).
   * `stoic-ostd-specs`: extern specs for the OSTD APIs your targets call, derived from the
     `# Panics` sections and the implementation in `/root/Workspace/asterinas-no-panic/ostd/src`
     (cite file:line). Contracts for OSTD are *trusted* at this stage; flag any OSTD function whose
     panic condition is undocumented or unclear.
   Work out the least intrusive way to make a kernel crate use them (path dependency +
   `#[cfg(flux)] extern crate ...;`? `cfg_attr(flux, ...)`? detached specs via `flux_rs::specs!`?),
   so that the kernel still builds unchanged with plain `rustc`. Document it.
2. **Targets**, in this order (each is a separate measured experiment):
   A. `kernel/libs/cpio-decoder` (≈420 lines; parses the untrusted initramfs archive; no OSTD dependency).
   B. `kernel/core/src/process/signal/sig_num.rs`, `sig_mask.rs`, `sig_disposition.rs` inside the
      `aster-core` crate (use `include` patterns so only these files are checked; other files of the
      crate are then outside the verified set — say exactly what is assumed about them).
   C. `kernel/libs/ring-buffer` (≈490 lines; lock-free SPSC ring buffer on an OSTD `Segment`;
      heavy use of OSTD APIs that panic on out-of-range offsets, atomics, `Arc`).
   D. (if time permits) one more of your choice with a different flavour, e.g.
      `kernel/libs/sparse-id-alloc`, `kernel/libs/jhash`, or `kernel/core/src/util/ring_buffer.rs`.
   For each target, run the **proof loop**: run Flux → read errors → add the minimal annotation /
   contract / idiomatic refactor → repeat until zero errors. Rules:
   * Preference order: no change > Flux annotations (signatures, field refinements, invariants,
     trait specs) > library contracts in the spec crates > small semantics-preserving idiomatic
     refactors > `#[flux::trusted]` on kernel code (last resort; each use needs a written
     justification and counts against the result).
   * Do NOT weaken behaviour to silence the verifier (no `unwrap_or_default`, no deleting asserts,
     no infinite loops, no `flux::ignore` on kernel functions). If a site **can really panic**
     (e.g. on malformed input), do not paper over it: record it as a finding with a concrete
     witness input, and then show the fix you would propose (returning an error), verified.
   * Test code (`#[cfg(test)]`, `#[cfg(ktest)]`) is out of scope.
3. **Measure and report** per target: lines of code; number of Flux errors at the start (grouped by
   kind); number of proof-loop iterations; annotation lines added to kernel code (by kind:
   signature / field / invariant / trait); contract-library entries added (core/alloc vs OSTD);
   lines of kernel code refactored; number of `trusted` items; real bugs found; Flux check time for
   the final state; every Flux crash/limitation hit and how you worked around it.
   Also confirm the modified kernel crates still build with the normal toolchain flow
   (`cargo check -p <pkg> --target x86_64-unknown-none -Zbuild-std=core,alloc,compiler_builtins` with
   the repo's pinned toolchain `nightly-2026-11-16`, same RUSTFLAGS) — i.e. annotations are inert
   for ordinary builds.
4. **Negative tests.** For each target, introduce 3 seeded bugs (one at a time, in a scratch copy)
   that make a panic reachable (remove a check, off-by-one, break an invariant in a mutator) and
   confirm Flux rejects each. Report any that slip through.

## Output

Under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules/`:
`README.md` (reproduction instructions), `specs/` (the spec crates), `patches/<target>.patch`
(`git diff` of the clone for each target), `REPORT.md` (the measurements of step 3, findings,
seeded-bug results, and a section "Lessons for scaling to 140 KLoC": what was repetitive and could
be automated, what needed insight, what the contract library must contain, estimated annotation
density), and `logs/` (trimmed Flux logs before/after).

## Constraints

* Disk: `/root/no-panic-tools/target-flux2` < 5 GB; check `df -h /` and stop if free space < 10 GB.
* No system package installs; network not needed.
* Honesty over success. If a target cannot be finished, report exactly how far you got and why.
* Final message: the per-target table and the lessons, ≤ 40 lines.
