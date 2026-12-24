# Asterinas modules checked in place with Flux

This is a measured, **partially completed** experiment. `jhash` is verified as a
whole crate. CPIO, the three signal files, and ring-buffer remain incomplete.
The CPIO hex helper and a separate fallible ring-buffer constructor proposal
have successful selected-function proofs. See [REPORT.md](REPORT.md) for the
scope, assumptions, errors, mutations, and limitations.

## Recorded environment

* Asterinas baseline: `b995536e38d08dd850ff82ef6146aa8e63cbba47`.
* Flux sources/spec libraries: `94a22733fc198adc88b5f84855c2846dea4874d6`
  at `/root/no-panic-tools/flux-src` (clean working tree when recorded).
* Flux toolchain: `nightly-2026-11-23`; ordinary toolchain: `nightly-2026-11-16`.
* Target: `x86_64-unknown-none`, build-std `core,alloc,compiler_builtins`.
* All targets: `enabled = true`, `no-panic = true`, `check-overflow = "lazy"`.
* Main clone: `/root/no-panic-tools/aster-exp2`.
* Negative-test clone: `/root/no-panic-tools/aster-exp2-negative`.
* Shared target directory for this experiment only: `/root/no-panic-tools/target-flux2`.

The main clone and scratch clone are retained. Neither `aster-exp` nor
`target-flux` was used. The original repository was only written under this
output directory. No network access or system package installation was used.

## Reproduce from a clean environment

The paths below are deliberately concrete. To relocate the experiment, also
update the OSTD path in `specs/stoic-ostd-specs/Cargo.toml` and the scripts.
The archived spec sources themselves are supplied here; their procedural macro
dependency uses the existing Flux source checkout.

```bash
OUT=/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules
git clone --local --no-hardlinks /root/Workspace/asterinas-no-panic /root/no-panic-tools/aster-exp2
cd /root/no-panic-tools/aster-exp2
git checkout b995536e38d08dd850ff82ef6146aa8e63cbba47
python3 "$OUT/scripts/vendor-macros.py"
git apply "$OUT/patches/workspace.patch"
git apply "$OUT/patches/cpio-decoder.patch"
git apply "$OUT/patches/signals.patch"
git apply "$OUT/patches/ring-buffer.patch"
git apply "$OUT/patches/jhash.patch"

python3 "$OUT/scripts/check.py" cpio-decoder reproduce-A
python3 "$OUT/scripts/check.py" aster-core reproduce-B
python3 "$OUT/scripts/check.py" ring-buffer reproduce-C
python3 "$OUT/scripts/check.py" jhash reproduce-D
```

Only D is expected to exit zero as a whole target. `--no-hardlinks` was required
because the requested `git clone --local` failed with a cross-device hardlink
error. `vendor-macros.py` copies unchanged cached bitflags and inventory sources
under the clone to mitigate Flux's include-filter handling of external macro
spans; it does not change those sources. `workspace.patch` includes their Cargo
patch entries and the shared lockfile changes. Individual target patches are
ordinary `git diff` output and can be reviewed independently; apply the shared
patch once.

`check.py` temporarily enables only the named experiment and disables the other
three targets, restoring their manifests after the command. This matters when
checking aster-core, which depends on the other libraries. The spec packages
remain enabled. Run checks sequentially; simultaneous use of this wrapper on
the same clone would race its temporary manifest edits.

The wrapper sets the exact environment, including offline Cargo and the target
directory. It records command, root, Flux flags, elapsed time and exit status in
`logs/<label>.log`. It checks for 10 GiB free space and a 5 GB target-directory
limit before each invocation. Do not launch another large build concurrently.

Equivalent manual invocation, after disabling Flux on other target packages:

```bash
cd /root/no-panic-tools/aster-exp2/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-flux2
export CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins
export CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
export VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
cargo +nightly-2026-11-23 flux check -p jhash --target x86_64-unknown-none --message-format short
```

Do not add `-Fstd-extern-specs`: these dependencies replace the incompatible host
spec artifacts. [specs/README.md](specs/README.md) documents integration and trust.

## Ordinary builds and negative tests

```bash
python3 "$OUT/scripts/check.py" cpio-decoder reproduce-A-normal --normal
python3 "$OUT/scripts/check.py" aster-core reproduce-B-normal --normal
python3 "$OUT/scripts/check.py" ring-buffer reproduce-C-normal --normal
python3 "$OUT/scripts/check.py" jhash reproduce-D-normal --normal

python3 "$OUT/scripts/prepare-scratch.py"
python3 "$OUT/scripts/negative-tests.py"
```

`--normal` invokes the pinned nightly's `cargo check` with
`-Zbuild-std=core,alloc,compiler_builtins`, the same target and RUSTFLAGS. All four
main patches passed. Negative tests restore source after each mutant, check
clean baselines where possible, and write `logs/negative-results.json`. B's
baselines fail on unrelated expanded code; its result is differential detection
at the seeded sites, not a clean pass/fail test. D's mutants additionally run on
the host with overflow checking disabled and confirm actual bounds panics.

The C group creates [proposals/ring-buffer-fallible.patch](proposals/ring-buffer-fallible.patch)
in the scratch clone. It changes `new` to return `Result` and verifies only that
constructor. **Do not apply this proposal to aster-core without migrating its
callers.** It is separate from the main, ordinary-build-compatible ring patch.
For a constructor-only recheck, use the `--only-check span:...` command recorded
in `logs/C-negative-baseline-1.log`. The scratch constructor also passed ordinary
`cargo check -p ring-buffer`; the rest of the kernel was not migrated to it.

## Artifacts

* `REPORT.md`: measured results and scaling lessons.
* `specs/`: complete no_std seed, provenance, upstream-port diff and license.
* `patches/`: four target diffs plus shared workspace/lockfile changes.
* `proposals/`: separately verified, API-changing constructor proposal.
* `logs/`: trimmed diagnostics, full compressed logs, measurements and mutation
  results. Source files ending in `-runtime.rs` are the tiny D mutant drivers.
* `scripts/`: reproducible checks, mutations, patch export and measurement.

`measure.py` counts physical lines including comments and blanks, excluding
separate test files and the inline jhash test module. `export-patches.py` refreshes
patches from the main clone. Run exports only while no check wrapper is active.
