# In-place Flux no-panic experiment

## Result and claim

**One whole crate was completed: `jhash`. A, B and C were not completed.**
All eight jhash functions pass whole-crate `no-panic = true` with
`check-overflow = "lazy"`, no runtime changes, no input-length restriction,
zero trusted kernel functions and zero ignored kernel functions. The final
forced recheck solved 30 constraints, took 0.741 seconds inside Flux and 1.074
seconds wall time with warm Rust dependencies.

The CPIO hex parser and a separately proposed fallible ring-buffer constructor
also pass selected-function checks. These are useful partial results, **not**
proofs of their containing crates. All four main patched crates pass ordinary
Cargo checking with `nightly-2026-11-16`. The fallible constructor passes an
ordinary ring-buffer-only build; its kernel callers have not been migrated.

The theorem is panic freedom under Flux's lazy-overflow arithmetic model and
trusted external contracts, not total correctness, progress, absence of OOM,
functional hash correctness, or correctness of unsafe OSTD internals. No
monotonicity assumption about wrapping addition was introduced. Flux's Cargo
profile inherits `dev`, so it also presents debug assertions to the checker;
lazy overflow is the requested release-arithmetic model. Ordinary `cargo check`
confirms compilation compatibility, not execution or a separate debug-build
panic-freedom theorem. Tests and ktests were not included in the proof scope.

Final disk observation: target-flux2 is 1.8 GiB and the filesystem has 21 GiB
free. Every recorded disk check stayed within the requested limits. The output
artifacts occupy approximately 1.3 MiB including compressed full logs.

## Measurements

LOC means original physical production-source lines, including comments and
blanks. Separate test files are excluded. D has 339 total lines, of which 255
precede its inline test module. A includes `error.rs`. B includes all three
requested files. Generated code is not counted in LOC.

| Target | LOC | Initial compiler errors | Final compiler errors | Flux invocations in loop | Explicit trusted kernel items | Final wall seconds | Ordinary check |
|---|---:|---:|---:|---:|---:|---:|---|
| A: cpio-decoder | 421 | 72 + crash | 86 + crash | 7 | 0 | 0.831, failed | pass, 14.242 s |
| B: signal files | 441 | 41 + crash | 38 | 8 | 0 | 22.400, failed | pass, 37.140 s |
| C: ring-buffer | 494 | 98 | 30 + 5 crashes | 6 | 0 | 1.113, failed | pass, 5.579 s |
| D: jhash | 255 | 43 | **0** | 5 | **0** | **1.074** | pass, 3.433 s |

Loop counts include the baseline, contract compilation failures, and explicit
final reruns: A00–A06, B01–B08, C00–C05, D00–D04. B00 is an additional setup
failure: A was still enabled as a dependency, preventing B from being reached.
The wrapper was corrected to isolate targets. D required three substantive
attempts (D00–D02); D03 was a cached recheck with Cargo-lock contention, and D04
was forced by touching the source to obtain a fresh uncontended measurement.
Negative-test and normal-build invocations are separate from these counts.
Failed runs are not complete proof times. Initial cold dependency compilation
is included in the initial wall times recorded in the logs.

Newly established deterministic panic cases: A 0, B 0, C 3 constructor cases, D 0.
C also has the allocation-failure panic path. These are counts of findings in
this run, not a claim that the unfinished targets contain no other bugs.

### Annotation and contract cost

| Target | Signature lines | Field lines | Invariant lines | Trait lines | Other proof lines | Runtime lines refactored | New core / alloc / OSTD function contracts |
|---|---:|---:|---:|---:|---:|---:|---|
| A | 1 | 0 | 0 | 0 | 0 | 0 | 6 / 0 / 0 |
| B | 3 | 2 | 1 | 0 | 1 refined-by schema | 1 | 6 / 0 / 0 |
| C, main patch | 0 | 0 | 0 | 0 | 0 | 0 | 3 / 0 / 7 |
| D | 0 | 0 | 0 | 0 | 3 qualifier-block lines | 0 | 1 / 0 / 0 |

Counts charge a new shared contract to the experiment that introduced it. C
reuses A's `usize::is_power_of_two` contract. The seed contains 16 new core
function contracts and seven new OSTD function contracts in total, plus type
models for Ordering, Atomic, VmReader and VmWriter. Upstream ported contracts
are additional trusted library content, not newly invented entries. No new
alloc panic contracts were completed. The missing alloc contracts remain a
blocker for A and C.

Wiring is excluded from proof-annotation counts: A adds two nonblank extern-crate
lines, B two plus the custom-inner-attribute compatibility edit, C four, and D
two. Each package adds metadata and path-dependency entries. B's one runtime
line expands `RangeInclusive::contains` into equivalent lower/upper comparisons.
Its six other inserted annotation lines and the annotation on AtomicSigNum's
existing field account for the seven proof lines above. D's qualifier block is
one annotation expressed on three lines.

The separate constructor proposal has 27 added and 20 removed physical lines,
including documentation and retained context changes; it has no Flux-specific
kernel annotation and no explicit trusted body. It changes the public return
type to `Result`, so it is not included in the main patch's zero-refactor count.

**Implicit trust from include filters is separate from explicit `trusted`.**
The successful A helper check reports 41 functions processed: one checked and
40 trusted by exclusion. The constructor check reports 44: one checked and 43
trusted by exclusion. The full D result is eight checked, zero trusted, zero
ignored. The upstream flux-alloc helper `mk_string` is explicitly trusted in
the copied library (one item) and unused by these demonstrations. All extern
contracts are trusted assumptions. There are no kernel `flux::ignore` or
`flux::trusted` attributes in any main or proposal patch.

### Initial errors grouped by kind

Short diagnostics can collapse multiple errors from generated code. Grouping
below counts rendered E0999 diagnostic lines; the compiler totals above are
retained separately rather than pretending these counts always coincide.

| Target | Bounds | Transitive panic effect | Unresolved generic call | NotInCallGraph | NoMIRAvailable | Rendered total / compiler total |
|---|---:|---:|---:|---:|---:|---|
| A | 0 | 49 | 9 | 7 | 7 | 72 / 72 |
| B | 4 | 10 | 1 | 13 | 13 | 41 / 41 |
| C | 0 | 20 | 5 | 39 | 20 | 84 / 98 |
| D | 30 | 13 | 0 | 0 | 0 | 43 / 43 |

B's baseline contains 24 diagnostics in the requested signal files and 17
outside them due to the include-filter problem. Three of the four bounds
errors are the requested disposition-array accesses. Crashes are not counted
as successful negative proofs. All per-run groupings, including final-state
refinement errors, are in `logs/measurements.json`.

## A: CPIO

The target is the actual generic decoder in `kernel/libs/cpio-decoder`, including
its error conversion and derives. The archive parsing, assertions, allocation,
I/O, Drop implementation and lending-iterator structure were retained.

The six new contracts cover UTF-8 validation, radix validation (2 through 36),
`usize::is_power_of_two`, the two checked CStr operations, and slice-to-array
TryFrom with the relation `is_ok == (slice_length == N)`. A signature fixes the
hex parser's input length at eight, matching its real fixed-size header fields.
The helper passes in place under `--only-check def:read_hex_bytes_to_u32`.

The whole crate still fails. Flux crashes on the GAT/lending-iterator `next`
projection. Missing panic effects remain for generic Read/Write, Result
residual conversion, formatting, Vec construction/indexing and string methods.
The imported Vec refinement also exposes bounds obligations that were absent
from the no-spec baseline; thus a larger final error count is not a regression
in runtime behavior. Header construction and streaming-buffer proofs were not
completed. No malformed-archive panic in the original code was established.

An unconditional generic theorem would be false without restrictions on caller
implementations: an otherwise valid `Read` implementation can panic in
`read_exact`, and a `Write` implementation can panic in `write_all`. Derived
Debug may invoke caller-supplied formatting behavior. These were not declared
infallible to force a green result. A production proof needs conditional effects
for these traits and checked caller instantiations, plus the library contracts.

## B: Signal numbers, masks and dispositions

The main refinements describe `SigNum` as a value in 1..=64, expose that value
through `as_u8`, and make `num_to_idx` return precisely `n - 1`. This discharges
the three direct array-index obligations in `get`, `set` and `set_default`.
`from_u8` retains its original panic and is checked under its documented input
precondition. The equivalent explicit comparisons in TryFrom allow the
constructor to establish the invariant.

AtomicSigNum holds an atomic whose allowed values are 0..=64. This is a stable
allowed range, not a claim that a shared atomic retains its last loaded value.
The modeled stores must preserve the range; loads use valid memory orderings.
The refined atomic constructor is deliberately restricted to this signal
number domain. Its API model is not complete enough for arbitrary atomic use.

Unresolved obligations remain for the enumerate/map closure's signal number,
mutable iteration panic effects, generic Into calls, derived/custom formatting,
and generated AtomicSigSet APIs that accept arbitrary orderings and callbacks.
For example, `AtomicSigSet::load(Ordering::Release)` can actually panic; a
blanket atomic no-panic contract would be wrong. Some documented preconditions
therefore require conditional contracts or error-returning APIs, not merely
more solver hints. These APIs were not redesigned in this experiment.

### Exactly what is outside B's verified set

The final include patterns are the definition prefixes for
`process::signal::sig_num::`, `sig_mask::`, and `sig_disposition::`. The other
aster-core bodies, including signal actions, signal implementations, error
construction, constants' initialization paths, callers and generic conversion
implementations, are outside the intended checked set. Dependencies are built
normally unless they are spec packages.

Excluded local bodies are trusted to meet their signatures and preserve the
refinements they expose. Additionally, Flux's crate-wide no-panic default applies
to local items independently of inclusion: `flux-middle/src/queries.rs:762–795`
returns the crate default after checking explicit attributes, without checking
the include filter. Thus excluded local callees/trait methods can supply an
**assumed** no-panic effect. This includes the local Signal trait and SigAction
operations; their implementations and all outside callers have not been proved.
B cannot imply a panic-free aster-core or kernel, even if its selected files
were to pass. No trusted contract was added asserting that arbitrary external
Into/Deref/formatting code is safe.

Because external macro spans conservatively match include filters, a few
`thread/work_queue/work_item.rs` generated functions are still checked in the
final run. They cause four rendered diagnostics (five compiler errors in the
selected-function controls). No trust/ignore attribute was added to suppress
them. This unintended extra scope and the selected signal failures remain
visible in the logs.

## C: Ring-buffer and real panic findings

The original SPSC algorithm, wrapping counters, Segment backing, Arc ownership,
assertions and unwraps are retained in the main patch. Only spec wiring is added.
Atomic effects and the documented VmReader/VmWriter skip contracts are supplied,
but no relational concurrent-counter invariant or Segment/Pod size relation was
completed. Generic Deref effects, Arc allocation/cloning, iterator/index effects
and Result-success obligations remain. Loading the richer specs additionally
triggers five fixpoint sort crashes in the generic producer/consumer methods.

Three deterministic constructor witnesses expose undocumented cases beyond the
published power-of-two condition, on the specified 64-bit target:

| Witness | Actual panic path |
|---|---|
| `RingBuffer::<()>::new(1)` | Zero-sized item produces zero frames; `alloc_segment(0)` returns InvalidArgs, then the constructor unwraps it. |
| `RingBuffer::<u16>::new(1usize << 63)` | `checked_mul(2)` returns None, then unwrap panics. |
| `RingBuffer::<u8>::new(1usize << 63)` | Multiplication fits; nframes is `2^51`; OSTD constructs Layout with size `2^63`, and its Layout unwrap panics. |

These are source-traced witnesses, not claimed QEMU executions. The third path
fails before reaching the global allocator. Allocation failure also reaches the
constructor's Result unwrap even for ordinary capacities when memory is
exhausted. The existing documented panics for non-power-of-two capacity and
oversized commit/skip requests are additional reasons the entire unrestricted
API cannot be proved infallible as written.

### Proposed and checked constructor fix

`proposals/ring-buffer-fallible.patch` changes `new` to return
`Result<Self, ostd::Error>`. It rejects invalid capacity and zero-sized items,
returns Overflow for multiplication failure, checks a nonzero frame count bounded
by `isize::MAX / PAGE_SIZE`, and propagates allocation errors. The original
capacity assertion remains after validation, so it is proved unreachable on
invalid input rather than deleted. Normal successful initialization is retained.

The selected constructor passes with two solved constraints, one checked body,
zero explicit trusted kernel bodies, and 43 other bodies excluded. The successful
run took 0.503 seconds wall time (0.098 seconds inside Flux). It trusts seven OSTD
contracts, particularly bounded allocation with an initialized global allocator
and valid allocator/metadata invariants. OSTD is **not** proved by this result.

This fix was built and checked only in the scratch ring-buffer crate. Migrating
aster-core's pipe, PTY, TTY, evdev and Unix-stream callers is unfinished. The
commit/skip APIs and data-path proofs are also unfinished. The proposal must not
be described as a verified complete ring buffer or as a merged kernel fix.

### OSTD trust and documentation gaps

* `mm/frame/allocator.rs:71–104`: no `# Panics` section for alloc_segment; its
  implementation uses multiplication, Layout unwrap, a global allocator, and a
  Segment-from-unused unwrap. The bounded allocation contract is conditional on
  boot initialization and allocator/metadata invariants. These assumptions are
  explicit in `specs/README.md`; they need independent OSTD verification.
* `mm/io/mod.rs:608–618,925–935`: skip's exact bounds are documented and enforced
  by assertions. The seed preserves those preconditions and length updates.
* `mm/frame/untyped.rs:81–99`: reader/writer constructors depend on valid physical
  mappings and segment lengths; a complete length relation is still missing.
* `mm/io/mod.rs:431,690` and `mm/io/util.rs`: value/slice operations need size,
  remaining-space and error-result contracts before their unwraps can be proved.
  No unconditional success contract was invented for them.

## D: jhash

This is the existing non-cryptographic hash-table utility, checked as a whole
crate. One contract says `u32::rotate_left` does not panic for any shift argument.
The only kernel proof addition is the qualifier
`i + left <= n`. It lets Flux retain the relation between processed index,
remaining length and actual slice length across both loops and their tail cases.
The inequality, rather than equality, is appropriate because the existing code
casts slice length to u32. No change was made to that truncation or to wrapping
arithmetic. No contract restricts input length to u32::MAX.

The final result is eight checked functions, zero trusted/ignored kernel
functions, and 30 constraints solved. All statements about D are no-panic
statements; no cryptographic or hash-distribution property was investigated.

## Negative tests

Each mutation was applied alone in `aster-exp2-negative` and the source restored.
A and C use the successful selected-function controls, D the whole crate. B's
controls remain red, so a new diagnostic at the intended site is reported as
**differential detection**, not clean whole-target rejection. The source changes,
selectors, logs and results are reproducible via `scripts/negative-tests.py`.

| Target / seed | Mutation and panic witness | Observed result |
|---|---|---|
| A1 | Slice the eight-byte hex field as `[..9]`. Any ordinary header reaching the helper suffices. | Flux bounds/precondition rejection; clean baseline. |
| A2 | Change radix 16 to 1. Any eight-byte hex field suffices. | Flux radix-precondition rejection; clean baseline. |
| A3 | Replace checked UTF-8 propagation with unwrap. Eight bytes `0xff` in the name-size field suffice. | Flux Result precondition rejection; clean baseline. |
| B1 | Allow 65 in TryFrom. `SigDispositions::get` on the resulting number can index 64. | New invariant-construction diagnostic at the seed; baseline has unrelated errors. |
| B2 | Return `num` instead of `num - 1` from num_to_idx. Signal 64 reaches index 64. | New postcondition diagnostic; baseline and mutant also hit the unrelated filter/opaque-lifetime problems. |
| B3 | Store 65 in AtomicSigNum::clear. Subsequent as_sig_num panics in from_u8. | New atomic-store precondition diagnostic; baseline has unrelated errors. |
| C1 | Remove constructor input validation, retaining its assertion. Capacity 3 fails. | Flux panic-effect rejection; clean constructor baseline. |
| C2 | Replace checked multiplication/error return with unwrap. `u16`, capacity `2^63` fails. | Flux Option precondition rejection; clean constructor baseline. |
| C3 | Remove the frame-count limit check. `u8`, capacity `2^63` reaches OSTD's Layout panic. | Flux allocation-precondition rejection; clean constructor baseline. |
| D1 | Change tail guard `length == 12` to `length <= 12`. Empty byte slice panics. | Whole-crate Flux rejection; host witness confirmed. |
| D2 | Advance byte index by 13 instead of 12. A 25-byte zero slice panics at index 26. | Whole-crate Flux rejection (24 bounds diagnostics); host witness confirmed. |
| D3 | Allow `length == 0` into final u32-array access. Empty array panics. | Whole-crate Flux rejection; host witness confirmed. |

Nine mutations have clean positive controls and genuine Flux rejection. Three
signal mutations produce the expected extra diagnostic but cannot establish a
clean whole-target negative-test result. No mutant was accepted in a completed
clean-control test; **this does not establish soundness of unfinished A–C or of
the trusted contract library**. Host witnesses for D were compiled with the
pinned ordinary toolchain and `-C overflow-checks=off`; each run caught the actual
bounds panic from the mutated source.

An initial negative-test launch failed at Cargo metadata because the nested
scratch spec package needed workspace exclusion. Another early B launch saw the
API-changing C proposal as a dependency and stopped at Rust type errors. Those
were harness failures, not negative-test successes. The runner now isolates the
proposal to C and resets the ring source before B; the retained final B logs are
the corrected runs. `negative-infrastructure.log` preserves the metadata issue.

## Flux crashes and practical limitations

| Issue | Evidence | Workaround or remaining limit |
|---|---|---|
| Host spec artifacts incompatible with bare-metal target | Environment's known `-Fstd-extern-specs` limitation | Compile copied no_std spec crates as path dependencies for the target. The host-artifact failure was not redundantly rerun. |
| Lending/GAT escaping-bound projection | A: `flux-infer/src/projections.rs:402`, CpioDecoder::next | `-Fcatch-bugs` collects additional diagnostics; it does not repair or prove the function. Whole A blocked. |
| External macro spans defeat include filters | B: `flux-middle/src/global_env.rs:766–784` returns true for paths not relativizable to the workspace | Copy unchanged bitflags/inventory under the workspace. File and definition filters alone both failed. More copies of intrusive-collections/memoffset did not eliminate work_item spillover and were not retained as active patches. |
| Bitflags associated-type mismatch | B: `type_env/place_ty.rs:917`, underlying `infer.rs:1142`, InternalBitFlags versus projected Internal | Local macro copies remove the unrelated bitflags checks/crashes from the final whole-B run. No kernel ignore/trust added. B04 caught many repeated instances (1797 reported errors), not 1797 independent kernel bugs. |
| Opaque lifetime lowering failure | B2 selected-function baseline and mutant: rustc_ast_lowering/lib.rs:759, opaque lifetime under SigDispositions::iter | No workaround completed. B2 remains differential-only. |
| Fixpoint ADT/int sort mismatch | C: `fixpoint_encoding.rs:827`, `Adt0 is not numeric` | With imported specs, push, push_slice, pop, pop_slice and skip crash. Catch-bugs gives five failure locations; constructor-only proof avoids these bodies but does not prove them. |
| AtomicU8 is a type alias in this toolchain | Initial AtomicU8 extern struct rejected | Model underlying Atomic<T>; gate generic_atomic and atomic_internals under cfg(flux). |
| Refinement parameters lo/hi could not be inferred at atomic construction | B03 undetermined-parameter errors | Use a conservative constructor contract specialized to 0..=64. A general reusable API remains future work. |
| Extern spec generic names must match | OSTD F versus Fallibility rejected | Use exact source parameter names; explicit output-reference lifetime needed for skip. |
| Methods with same receiver can belong to different Rust impl blocks | u32 rotate_left and from_str_radix in one extern block rejected | Split their extern impl blocks. |
| Panic contracts do not compose automatically with refinements | A Vec bounds, B generic calls, C OSTD/Arc | Refinement signatures alone do not certify panic effects; filling this gap remains substantial work. |

There was no successful workaround for the GAT, opaque-lifetime, or fixpoint-sort
failures within the requested constraints. No crashed or failed verification was
counted as a proof. Unchecked local bodies were not silently converted to
explicit trusted kernel functions.

## Lessons for scaling to 140 KLoC

**Automatable work.** Manifest setup, cfg-gated extern linkage, target-specific
spec builds, exact-signature extraction, standard source citations, diagnostic
classification, per-target isolation and mutation testing can be scripted. Much
of the repeated work was obtaining the right external panic effect and satisfying
extern-spec syntax/name requirements, not finding mathematical invariants.
The seed port itself is mostly mechanical and can be maintained as a small
upstream diff. Log aggregation should retain compiler totals, rendered locations,
macro provenance and crashes separately.

**Work that needed insight.** The jhash invariant must survive length truncation
and wrapping semantics. SigNum's range must be maintained through shared atomic
stores without assuming an atomic snapshot stays unchanged. Ring-buffer needs
ownership/concurrency relations between two wrapping counters, a byte-size model
for Segment and Pod, and error-sensitive allocation contracts. Those are not
interchangeable with a scalar range annotation. True generic callback panics
must be distinguished from conservative effect inference and from compiler bugs.

**Required contract coverage.** A scalable library needs separate panic and
value contracts for Vec allocation/capacity/indexing, arrays and slice conversion,
str/CStr/String, integer parsing and helpers, all atomic ordering rules and
mutators, Arc/refcount allocation behavior, iterators and their closures,
Read/Write, Into/From/Deref, formatting, and Result residual conversion. It also
needs OSTD allocation/layout/initialization assumptions, Segment byte lengths,
reader/writer remaining lengths, Pod sizes, and success/error conditions for VM
I/O. Lock-protected and SPSC invariants need appropriate shared-state models.
The small atomic/VM seed here is not complete enough to expose arbitrary
unmodeled mutators safely across 140 KLoC.

**Scope tooling is essential.** A successful include-filter run must state which
local bodies and trait contracts were assumed. Whole-crate no-panic defaults
can turn excluded local bodies into assumed panic-free callees. Macro source
spans can accidentally expand the checked set. A production workflow should
emit a machine-readable checked/trusted/ignored list and reject unexpected
scope changes; the global source-prefix fallback needs repair in Flux.

**Annotation density.** D demonstrates three proof-annotation lines for 255
production lines, approximately 11.8 lines/KLoC (plus two extern wiring lines
and one shared library contract). A adds one line, B seven, and C none in the
main patch, but those incomplete attempts are **not** evidence of low sufficient
annotation cost. Extrapolating D alone would suggest about 1,650 proof lines for
140 KLoC, only as arithmetic for similarly self-contained numerical code—not a
credible whole-kernel estimate. The unfinished generic, allocation and concurrent
modules prevent a defensible global density or completion-time estimate.

**Research outcome.** This run demonstrates an actual whole-crate no-panic proof
on unchanged-in-behavior kernel code and a verified fallible-constructor repair
under explicit OSTD assumptions. It does not yet demonstrate whole-module success
for the three primary targets, nor a panic-free Asterinas kernel. The next useful
work is repairing the three compiler failure classes, completing conditional
panic effects and stateful library contracts, and migrating callers of fallible
APIs—not adding broad trust annotations.
