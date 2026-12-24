# Provenance note for P10

This file below is the copied prior-experiment README. Its counts and active contracts describe that seed, not the final P10 specs. See [IPC-CONTRACTS.md](IPC-CONTRACTS.md) for P10 changes, active assumptions and counts.

# Target-compatible contract seed

`flux-core` and `flux-alloc` are copied from Flux commit
`94a22733fc198adc88b5f84855c2846dea4874d6`. See `UPSTREAM.diff` for every change:
standalone manifests, paths to the existing procedural macro crate, `#![no_std]`,
`extern crate alloc`, imports normally supplied by the std prelude, and `std::`
paths replaced by their `core::`/`alloc::` equivalents. Upstream signatures,
panic effects, and bodies are otherwise unchanged. The inherited trusted
`flux_alloc::string::mk_string` helper remains trusted (one item); it is not
called by the demonstrated kernel code. Extern specifications are also trusted.

The source of standard-library citations in `stoic-core-specs` is
`/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/`.
The OSTD citations refer to the baseline Asterinas tree at
`b995536e38d08dd850ff82ef6146aa8e63cbba47`. They can also be read in `aster-exp2/ostd`.

The seed adds 16 core function contracts and 7 OSTD function contracts.
The atomic macro expands to three methods for each of AtomicU64 and AtomicUsize.
It also supplies two core type models (Ordering and Atomic) and two OSTD type
models (VmReader and VmWriter). This is deliberately incomplete; no claim is
made that all APIs of these types have been modeled.

## Integration

Add an ordinary path dependency on `stoic-core-specs` (and on
`stoic-ostd-specs` where needed), then add `#[cfg(flux)] extern crate
stoic_core_specs;` to the kernel crate. The core seed brings both upstream
spec crates into Flux's metadata dependency closure. These are compiled for
`x86_64-unknown-none`, not loaded from the host Flux sysroot. Do not enable
`-Fstd-extern-specs` simultaneously: it selects incompatible host artifacts.

All added kernel specifications use `#[cfg_attr(flux, flux::...)]`. Ordinary
rustc sees no Flux attributes or unstable atomic features. Ordinary Cargo
still builds the small no_std dependency stubs and the macro dependency;
there is no runtime call into them. The atomic model needs
`generic_atomic`/`atomic_internals` only when Flux is active, because this
Rust version makes AtomicU8 an alias of Atomic<u8>.

## Contract boundaries

* `Atomic<u8>` carries stable allowed bounds, **not** its current value. U8 stores
  must preserve those bounds; loads return a value inside them. The U8
  constructor contract is sufficient only for the signal-number domain
  `0..=64`, not a complete contract for all valid AtomicU8 construction.
  Unmodeled mutators, `get_mut`, `into_inner`, pointer aliases and arbitrary
  external construction must not be used to bypass this model. A production
  library needs complete invariant-preserving coverage, or a typed wrapper.
* U64/Usize methods intentionally retain no relation between successive
  values; their shared underlying type indices carry no value information. In particular, these specs do not establish SPSC counter relations.
  Load excludes Release/AcqRel; store excludes Acquire/AcqRel. Unrestricted
  user-supplied orderings are not declared safe.
* `VmReader`/`VmWriter` model remaining/available bytes. `skip(k)` requires
  `k <= remaining`/`available` and decrements the length. The definitions are
  trusted against OSTD's documented assertions and cursor/end invariant.
  This seed has no Segment-size relation, Pod-size model, or read/write-value
  success contract. It cannot prove the ring-buffer data path.
* `FrameAllocOptions::alloc_segment` is trusted **only** for
  `1 <= nframes <= floor(isize::MAX / 4096)` on the required x86-64 target,
  with the global frame allocator initialized and its physical-range and
  metadata invariants intact. Its source does not document these panic
  conditions. `Layout::from_size_align(...).unwrap()`, global initialization,
  and `Segment::from_unused(...).unwrap()` need a later OSTD proof. The result
  can be Err; neither allocation success nor infinite memory is assumed.
* Generic Read, Write, Into, Deref, formatting callbacks and custom allocator
  implementations are not given blanket no-panic contracts. Their actual
  implementations can panic. Allocation failure is not declared success.

All 16 new core and 7 new OSTD contracts compile through Flux on the target.
This checks specification syntax/type compatibility, not their mathematical
soundness. Their semantic justification remains part of the trusted base.
