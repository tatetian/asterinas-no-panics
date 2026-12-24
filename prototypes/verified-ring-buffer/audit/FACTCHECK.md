# Ring-buffer write-up: fact check

Reviewed 24 December 2026. No kernel build, Flux run, mutant execution, or QEMU run was performed. I reread the supplied sources, recounted JSON and logs, reran the saved-MIR comparator, and compiled and ran only the small `core_contracts.rs` host program. The latter passed.

Paths below use these abbreviations:

| Name | Path |
|---|---|
| `P/` | `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/` |
| `K/` | `/root/Workspace/asterinas-no-panic/` |
| `B/` | `K/no-panic/src/` |
| `L/` | `/root/no-panic-tools/logs/` |
| `BT/` | `/root/no-panic-tools/boot-test/` |
| Chapter | `B/appendix/ring-buffer.md` |
| README | `P/README.md` |
| Ledger | `P/LEDGER.md` |
| Callers | `P/results/callers.md` |
| G.14 | `B/appendix/findings.md`, section G.14 |
| Introduction | `B/README.md` |
| Status | last row of `B/appendix/generated/status-table.md` |
| Original / final | `K/kernel/libs/ring-buffer/src/lib.rs` / `P/tree/kernel/libs/ring-buffer/src/lib.rs` |
| Specs | `P/specs/rb-specs/src/lib.rs` |

Repeated claims are grouped below; a finding applies to each listed text. “Confirmed” means supported by the saved evidence, not independently rerun verification. Numerical recounts are also in `recount.json`, `negative-control-delta.txt`, and `flux-fix-delta.txt` beside this report.

## 1. Wrong

1. **The regression suite did not pass.** README: “all pass; 8 of the 9 runs have summaries identical to the baseline”; Chapter: “The regression suite, 208 test programs in a virtual machine, gives identical results … 1,843 checks passed, none failed”. Every one of the **16** supplied runs has `BT/<run>/verdict = FAIL`. Their `run.log` files end with `Regression test failed`, a make error, and `exit: 2`; none has the runner's required `All regression tests passed.` marker. Correct: **7 baseline and 8 modified runs produced matching partial summaries before stopping in the same test; the first modified run stopped earlier. Zero successful whole-suite runs are recorded.** Matching failures do not establish that the suite passed.

2. **208 and 205 count test-function summaries, not completed programs.** README: “Seven runs of the unmodified kernel and eight runs of the modified one each complete all 208”; Chapter: “stopped three programs before the end”. `BT/*/qemu.log` contains 208 `test_* summary:` lines (205 in `rb`), including several functions from the single `process/signal/fault_signals` executable. The runner selected by `BT/run.sh` is in another checkout of the kernel, under its `test/initramfs/src/regression/`; its `process/run_test.sh` has more executables after `fault_signals`. Correct: **208 completed test cases in partial output; three additional case summaries beyond the first run**, not the end of the regression suite. The final unfinished case is `test_non_canonical_rip_to_sigsegv`.

3. **1,843 is not the sum of passed checks in completed summaries.** Same regression sentences, README result table, and Chapter. In each usual 208-summary log, the summaries sum to **1,752 passed, 0 failed**. **1,843** counts individual printed `passed [got …]` lines, including duplicated output around forks and output from the unfinished case. `rb-8` has **1,844** such lines, as `P/results/tests/regression-runs.txt` itself records. The first run has **1,742** summary passes and **1,826** printed pass lines. Correct the units and disclose the duplicate; “each … 1,843” is literally false for `rb-8`.

4. **The negative control changed more than five diagnostics.** Callers: “It reported exactly five additional precondition errors … and nothing else changed.” Comparing `L/rb-core-neg.log` with `L/rb-core-2.log` gives **13,157 versus 13,140: 17 additions, zero removals**, after normalizing crate hashes. Five are the stated constant-capacity calls. The other **12** comprise four extension precondition errors, six extension `limit` calls, and two `limit` calls elsewhere. Thus five intended sites were detected, but the run was not an isolated five-error control. The five locations use **four distinct bad values**, with two Unix-socket call sites; “five constants” is imprecise. See `negative-control-delta.txt`.

5. **The claimed slice panic after over-commit is misidentified.** Chapter: “the slice `&items[..capacity - offset]` is cut from a slice that is too short”; README: “After that, `push_slice` panics in a slice operation”. Original lines 318–338 test `offset + nitems > capacity` before making that prefix. With `offset < capacity`, this branch cannot have `nitems < capacity - offset`, even accounting for unsigned wrapping. The supplied reproducer, `P/host-model/original/src/test.rs::original_panics_in_push_slice_after_an_overcommit`, expects **`InvalidArgs` from an OSTD-model write, then `Result::unwrap`**, not a slice-bounds panic. Correct: over-commit can admit an oversized transfer and cause an I/O-result unwrap panic. It does not establish the stated too-short-prefix mechanism.

6. **Caller-supplied arbitrary `Deref` is not reachable through the original safe public construction API.** Chapter: “Any type with a `deref` was accepted for `R`, including one whose `deref` panics”; README finding 7 repeats it. The *type bound* allows such an `R`, but original lines 62–75 make both handle fields private. `split` constructs only `Arc<RingBuffer<T>>`; the internal convenience methods construct only `&mut RingBuffer<T>`. There is no public arbitrary-`R` constructor, conversion, or handle clone. Correct: Flux's generic checking lacked a restricted bound; downstream safe callers could not inject a custom dereference implementation into a real handle. Sealing addresses that proof/API abstraction issue, not an exhibited caller-triggerable bug.

7. **“Five randomised tests, about 2.4 million operations each” is false.** Chapter and README validation table. `P/host-model/harness/src/test.rs` defines:

   | Test | Actual coverage from loop bounds |
   |---|---:|
   | `nopanic_new` | deterministic constructor cases; no randomized operation loop |
   | `nopanic_owned_operations` | 2,400,000 iterations |
   | `nopanic_split_operations` | 2,400,000 iterations |
   | `nopanic_commit_read_of_bytes` | 480,000 iterations |
   | `model_queue_behaviour` | 1,800,000 iterations |

   Correct: **five tests, four randomized; 7,080,000 loop iterations total**, of which **5,280,000** belong to the three random no-panic tests. Iterations include observations, counter scrambling and no-ops, so they are not all queue operations. Only the no-panic tests deliberately scramble counters; the queue test preserves its model invariant.

8. **The reported 23 mutant “panics” mix crate failures with test assertions.** Chapter, README, Introduction and Status: “23 … panic when run”. `P/results/mutants-executed.json` does contain 23 `PANICS` labels, but **six** recorded messages are assertions in the harness: IDs **33–36** (`offset_of < capacity`), **43** (`len <= capacity`), **47** (`free_len <= capacity`). `P/scripts/fuzz_mutants.py` labels *any* failing `nopanic_*` test `PANICS`. Correct: **23 no-panic-harness failures; 17 recorded first messages are crate/model failure paths, six are harness invariant failures**. Those six mutants may also permit real panics, but this JSON alone does not demonstrate them. The claimed 23-versus-2 semantic confusion matrix needs a failure-origin audit.

9. **Not all 24 accepted mutants change release queue behavior.** Chapter/README: “The 24 accepted changes make the queue do the wrong thing without making it panic”; Ledger §8: “24 mutants that change behaviour but cannot panic”. IDs **55, 71, 87, 89** only change disabled `debug_assert!` conditions; IDs **64, 80** change which equivalent branch handles the equality case; ID **23** removes a size assertion already implied by the admitted constructor precondition. Correct: 24 accepted mutations, **including behavior-preserving mutations**; 13 detected by the queue test and 11 not detected. Neither acceptance nor finite testing establishes that every mutation is a bug or that none can panic universally.

10. **The second “false alarm” is a read, not a write.** README: “the same mutation in two places (`write_slice(1, ..)` instead of `write_slice(0, ..)`)”. Mutants **70 and 86** change `write_slice` and **`read_slice`**, respectively. “Harmless for real items” is also misleading: both have `queue_test = notices`; they are harmless only with respect to the tested panic property. The ZST explanation concerns weakness of the exported segment invariant, not a demonstrated ZST runtime panic: actual final constructors allocate at least a page.

11. **The chapter reverses the `skip` precondition.** Chapter, “What is trusted”: “`VmReader::skip(n)` does not panic if at most `n` bytes remain”. Specs lines 185–187 and OSTD `mm/io/mod.rs:613` require **`n <= bytes remaining`**, i.e. **at least** `n` bytes remain. Ledger O5 has the correct inequality.

12. **“Each core contract” was not tested on 8,201 values.** Chapter: “For the `core` functions, a host program compares each contract with the real function on 8,201 values per argument”; README makes the same universal claim. `core_contracts.rs` tests the mask, power-of-two predicate, ceiling division, checked multiplication and min/max. It checks `size_of::<u8>()` once. It does **not** test the atomic-ordering contracts, Arc contracts, unwrap contracts or slice-indexing contracts. Correct: the listed numerical contracts were sampled; other entries rely on source review. The host program passes, but its copied models do not mechanically validate the Flux declarations themselves.

13. **The contract-ablation description omits cases and attributes.** Chapter: “We removed the contract attributes one at a time”; “Of what is left, 30 attributes make the proof fail … and four do not.” The JSON has **46 attempted removals: 30 NEEDED, 4 UNNEEDED, 12 INVALID**. More importantly, `scripts/contract_deps.py` does not select **`#[no_panic_if(...)]`** (Specs line 82), nor does it ablate `flux-core`, `is_pow2`'s definition or every trusted declaration. Correct: these are counts for a selected ablation of `rb-specs`, not an exhaustive test of the trust ledger. The 12 noncompiling specification variants must be reported.

14. **Zero MIR Assert terminators does not mean zero runtime checks.** README validation table: “0 drops, 0 indirect calls, 0 run-time checks in function bodies”. `P/results/mir-audit.txt` says **zero `assert` terminators**, but also records **two `panic_fmt` calls**, ten unwrap calls and four range-index calls. The constructor's ordinary assertions remain as branches and panic calls. Correct: zero MIR Assert terminators in this dump, not absence of runtime panic checks.

15. **G.14's category split is off by one.** Its 91-location table assigns **4** to `div_ceil` and **5** to the final mixed group. Recounting previously unreported file:line:column locations gives **46 Vec indexes, 26 `is_multiple_of`, 10 Duration sites, 5 `div_ceil`, 4 remaining sites**. There are **93 additional diagnostics at 92 distinct affected positions**, of which **91 positions are new**: `Duration::as_micros` adds an error at an already-reported position, and `device/tty/vt/driver.rs:74:25` adds both an `add` and a `mul` diagnostic. Thus “93 more … at 91 source locations” needs the word **new** and a distinction between locations and calls. See `flux-fix-delta.txt`.

16. **Not every result was produced with the fixed verifier.** README: “All results in this directory were produced, or reproduced, with the fix.” Callers explicitly labels the supplied negative control **unpatched**; the directory also intentionally contains unpatched probe and core-kernel logs. Correct: the final crate run and final mutation/ablation runs used the fix; historical/control results include unpatched runs. No patched copy of the capacity negative control is supplied.

## 2. Unsupported or insufficiently recorded

| Quoted claim | What I checked; what remains unsupported |
|---|---|
| “A body made to depend on the configuration on purpose is detected.” (Chapter/README) | `P/results/same-program/`, `P/scripts/same_program*`, `L/rb-mir/`: only the matching pair is saved. No differing-MIR negative-control pair or result was found. The comparator exists; the claimed experiment is not archived there. |
| “Changing the literal to 23 produces no error”; “A literal that makes the statement too weak … is rejected.” (Callers; Ledger C10 refers to it) | No size-control source diff or before/after log was found in `P/results`, `P/probes`, or the named/raw `rb*.log` files. The arithmetic for 23 versus 24 is correct: both allow power-of-two capacities only through `2^58`; `2^59` fails both bounds. That is not evidence that the stated verifier experiments occurred. The rejecting literal is not even named. |
| “`open` is excluded … because Flux crashes on it (an internal error on an unsizing coercion…)” (Callers; Chapter/README) | The older `aster-exp9m` source does mark `open` `flux::trusted`; the submitted `aster-core.patch` does not include this exclusion. In the named raw core logs the recorded caught ICEs concern `Clone::cloned` in exfat/mount code, not this evdev coercion. Exclusion is supported; the specific crash/cause has no corresponding supplied log located. |
| “Five randomised tests … No panic”; “four tests, all pass” against the original | Test sources exist, and their library copies are byte-identical to the final/original files. No standalone baseline host-test stdout was found in `P/results` or top-level raw `rb*.log` files. Mutant execution JSON is evidence about mutants, not a recorded execution of the unmutated five/four tests. I did not run these harnesses. |
| Before-column “3 pass” / “184 pass” (README unit tests) | Original source contains three ring-buffer tests; final extracted and raw `BT` logs establish five and 184 passes. Searching the boot logs did not locate separate unmodified-crate/core unit-test results supporting both before-column execution claims. |
| “A different AI model…” (Chapter/README) | `P/audit/brief.md`, `audit/REPORT.md`, and `L/rb-audit-codex.log` establish an instructed independent review; the latter names `gpt-6-astra`. These artefacts do not identify the proving/writing model, so **different model** is not independently established. The two findings, earlier reviewed revision and allocator/destructor caveats are documented. |
| Whole-kernel counts “undercount by somewhat less than one percent” (G.14) | **93/13,140 ≈ 0.708%** for this paired experiment is supported. Extrapolation to an unrepeated whole-kernel run on a different tree is an estimate, not a checked count or upper bound. |
| “the invariant … cannot be stated”; “most findings came from writing contracts” | Sources establish the chosen arbitrary-load model and identify two findings from allocator-contract work. They do not establish a general impossibility theorem or a majority attribution. Say “not represented/proved in this model” and identify the attributed findings. |

The claimed **8 checked caller sites** have a reasonable but limited evidence chain: six direct constructions and three forwarding calls are present; the three signatures are in the patch; no precondition diagnostics occur at those eight locations in the final log; five constant sites have a negative control. There is no per-function proof certificate here for the other three sites. Do not turn absence of messages in an errored whole-core run into a proof of the whole core kernel; the write-up correctly disclaims the latter.

## 3. Inconsistent between texts

| Texts | Disagreement |
|---|---|
| Introduction versus Ledger/README/Status | Introduction says “27 assumptions” and “The **20** that describe library and OSTD functions”. Ledger has **11 + 8 = 19** such entries, **one axiom**, and **seven assumptions**, totaling 27 grouped entries. Twenty counts the axiom too, but the axiom is not a library/OSTD function contract. |
| Chapter conclusion versus Chapter/README matrix | “the verifier's answer agreed with execution on **every one of 49 mutants**” conflicts with its own **two reported/no-panic-found** cells, even before the failure-origin issue above. |
| Chapter versus Ledger O5 | Chapter says `skip(n)` needs **at most** `n` remaining bytes; Ledger correctly requires **at least** `n`. |
| Chapter/README versus Ledger O7 prose | Chapter/README say both overbroad contracts “were narrowed”/“fixed”. Ledger admits that O7's **no-panic promise remains unconditional** at trait scope and has only been justified for the reached implementation. Only its result guarantee was made opt-in. |
| README's “all results … with the fix” versus Callers' Logs section | Callers explicitly records an unpatched capacity negative control. |

The apparent **13,233 versus 13,241** discrepancy is **not** an inconsistency: removing the old `Arc::deref` contract adds exactly eight errors elsewhere. The apparent **48 versus 51** discrepancy is also explained: 48 function bodies versus the comparator's 51 chunks including constants/preamble material.

## 4. Technical review

### The seven original-crate findings

| Finding | Verdict against the original source |
|---|---|
| 1. ZST construction panics | **True.** Original `new`, lines 97–104, requests zero frames; real OSTD `mm/frame/allocator.rs:87–88` returns `InvalidArgs`; the unwrap panics. `new` has no `T: Pod` bound, so `RingBuffer::<()>::new` is a valid example. Final `.max(1)` addresses it. |
| 2. Large allocation panics in OSTD | **True, but not eliminated globally.** Original checked multiplication does not enforce Layout's signed-size limit; OSTD line 90 unwraps the Layout. Final `new` rejects the request earlier by assertion. It is panic-free only under its new precondition, not a fallible fix for every caller input. Page-rounding multiplication can also wrap for extreme direct OSTD requests; the final contract excludes that domain. |
| 3. Shared `commit_write` permits over-commit | **True for ordinary `T`, including `u8`.** A producer is shareable (`Sync` follows from its fields); safe Rust permits concurrent calls to its `&self` method. The free-space check and later tail load/store are not one atomic reservation. Exclusive `&mut self` on *other* methods does not protect this method. The host test injects the bad counter state directly; it does not execute the race. The claimed subsequent slice-panic mechanism is wrong (Wrong 5). |
| 4. Rewrite `offset+nitems` | **Proof-oriented simplification, not a demonstrated original overflow bug.** With admitted queue counts and `offset < capacity`, the old arithmetic is bounded; the new subtraction form makes the local proof easier. “needs nothing” still needs `offset < capacity`. |
| 5. Clamp `len` | **The source change and its bounds are correct.** The invariant can be written mathematically; it is not encoded in the chosen independent-load model. Concurrent atomics are not literally arbitrary unconstrained values in Rust's memory model; this is a conservative proof abstraction. |
| 6. Commit/skip assertions | **True:** three method names, **four implementations** (`RingBuffer<u8>::commit_read`, producer commit, consumer commit and consumer skip). Final release clamps replace the four ordinary assertions; debug assertions remain. |
| 7. Arbitrary `R` | **The generic bound is broad, but the alleged downstream injection is unavailable**, as explained in Wrong 6. The sealed trait really has only Arc and mutable-reference implementations. |

Consequently “seven problems/real problems” (Introduction, README, Chapter, Status) should not be read as seven demonstrated runtime defects. Items 4, 5 and 7 concern proof representation or abstraction. The four grouped panic findings 1, 2, 3 and 6 have source support, with the qualifications above.

The maintainers' alternative “none that keeps the queue intact” for changing `commit_write` is too strong: synchronization or an atomic reservation protocol are other designs. Sealing and clamping are choices made for this proof, not uniquely necessary repairs. The byte-size guard moves the large-input panic; “two panics removed” should say which inputs remain admitted.

### Does the final library have an unlisted release panic?

**I found no additional concrete panic path in the final library under the constructor precondition, actual shipped handle implementations, and the project's allocation, allocator, destruction, no-UB and no-stack-overflow assumptions.** This is a source review, not a fresh proof run.

The arithmetic argument is local: construction gives positive `C`, `C * size_of::<T>() <= segment bytes`, and a representable allocation size. `len` and `free_len` lie in `[0,C]`; the mask yields an offset below `C`; scalar transfers and both slice fragments then fit the segment. Wrapping counter updates do not weaken those bounds. Arbitrary head/tail values do not invalidate that argument. `T: Pod` implies `Copy`; there is no stored `T` destructor or user `Clone` call on these paths. Actual scalar I/O uses **unaligned** volatile operations, so a greater-than-page element alignment alone is not a new alignment-assertion panic.

However, “everything … is in LEDGER.md” is incomplete. The audit explicitly relies on **no stack overflow, no UB, 64-bit `usize`, PAGE_SIZE=4096**, and release flags for dependencies as well as the crate. These are not all recorded among A1–A7. “Release build” alone does not enforce flags in an arbitrary Cargo configuration. The final file's constant assertion and literal predicate tie it to the chosen 64-bit/page-size geometry. A1 also excludes allocator size-limit failures, not merely memory shortage. A6 and A7 deliberately leave allocator and destruction behavior assumed.

### Every ledger entry versus the contracts

| Entry | Check |
|---|---|
| X1 | Matches final lines 19–21; only `offset_of` requests it. True for the machine-integer masks used here. Finite tests do not prove a universally quantified integer axiom. |
| C1 | Specs 45–47 match the invalid-load-order restriction; real atomics have it. “Compiler rejects” is true for the literal invalid orderings in these mutants, not for every dynamically supplied ordering or overridden lint setting. |
| C2 | Specs 50–52 match store's restriction; same compiler-enforcement qualification. |
| C3 | Specs 59–60 give unconditional `no_panic` for global `Arc::new`; the source justification relies on A1/A6. |
| C4 | Specs 67–83 actually condition on `AllocatorClone::clone_no_panic()`, default false, true for `Global`. The ledger's Global description matches current registrations, not an intrinsic Global-only test. |
| C5 | Specs 24–29 and 89–91 enumerate exactly 64 powers; matches the stated 64-bit target. |
| C6 | Specs 95–97 match `d>0` and mathematical `(n+d-1)/d`; this is **integer-spec arithmetic**, not a safe replacement using overflowing `usize` addition. |
| C7 | `flux-core/src/num/mod.rs:180–182` gives exact `Some`/product condition and `no_panic`; matches. |
| C8 | `flux-core/src/cmp.rs:39–57` gives numeric min/max and `no_panic` on the usize impl; matches. |
| C9 | `flux-core/src/option.rs:45–47`, `result.rs:90–95` require `Some`/`Ok` and mark unwrap nonpanicking; matches. |
| C10 | `flux-core/src/mem/mod.rs:3–5` gives the size refinement, **without an explicit no-panic annotation**; matches the stated equality, not the unarchived caller-control claim. |
| C11 | `flux-core/src/slice/index.rs:23–34,56–64` bounds the two ranges and specifies returned lengths; matches, though the ledger only summarizes the preconditions. |
| O1 | Specs 118–130 declare the three byte-count indices; matches. No independent nonnegative-size invariant is declared there. |
| O2 | Specs 135–140 mark `new`/`zeroed` nonpanicking; real bodies just initialize/change fields; matches. |
| O3 | Specs 149–152 match the stated frame bound and exact successful size. `0x7_FFFF_FFFF_FFFF = 2^51−1`; times 4096 is `MAX_NBYTES = 2^63−4096`. Conditional truth depends on A1/A6 and valid allocator metadata. |
| O4 | Specs 169–178 match whole-segment cursors; actual `Segment<()>` providers support it under the unsafe-memory assumptions. |
| O5 | Specs 184–187,208–211 match bounded skip and decreased receiver index. Returned borrowed cursor's index is unspecified; the crate ignores that returned reference. |
| O6 | Specs 199–202,223–226 give `Ok` iff enough bytes remain; receiver index is deliberately forgotten after the operation. Matches real infallible-cursor implementations. |
| O7 | Specs 243–266 make **success** conditional on opt-in and bounds, but `#[no_panic]` on both methods is **unconditional**. The table's apparent opt-in qualification is broader than the code; the explanatory prose correctly admits this. Ablation IDs 22 and 44 each produce **six** errors: removing the opt-in override/forwarding restores the false default, supporting that count. |
| O8 | Specs 191–192,215–216 promise only `no_panic`, no remaining-length refinement. Matches the ledger; unused in the crate, used by the extension. |
| A1 | An assumption, not verified; covers heap/frame failure and unsupported allocator request sizes. |
| A2 | A sufficient reference-count restriction; the crate itself clones once. Explicit Arc overflow **abort** is distinct from Rust panic. |
| A3 | Saved normalized MIR equality is supported; complete compiled-program identity is stronger than this check. |
| A4 | Four final `debug_assert!`s; recorded runner sets both debug assertions and overflow checks off. This is configuration-specific. |
| A5 | Assumed verifier/solver correctness; the experiment and patch do not establish it. |
| A6 | Explicitly assumes allocator internals; supported as an audit caveat, not as a proved property. |
| A7 | Explicitly assumes destruction. No local Drop impl or direct MIR Drop terminator is present; caller-side generated drop glue remains outside this count. |

O7 is still **too strong as a universal trait contract**: the open `VmIo` trait's provided slice methods call implementation-specific byte methods, and implementations can override provided methods. Opt-in false weakens the result guarantee but does not remove `no_panic`. The reached `Segment<()>` implementation is different from arbitrary trait dispatch; the defect need not create a ring-buffer counterexample to be an overbroad external specification.

The ledger also does not explicitly list **`slice::len`'s length/no-panic contract** (`flux-core/src/slice/mod.rs:16–20`), which the slice proofs use, nor all supporting Ordering/range/Option/Result/associated-refinement models. The audit itself lists these. Nineteen rows are **grouped summaries**, not nineteen individual declarations or an exhaustive trust count. The remaining five named inferred operations (Wrapping add/sub, formatting constructor, atomic constructor and concrete Arc dereference) have no dedicated explicit no-panic contract; the recorded MIR contains those calls, consistent with the described inference path.

### Flux defect and fix

The essential defect is supported by the patch, local Flux source (`/root/no-panic-tools/flux-src/crates/flux-opt/src/call_graph.rs`) and paired extension logs: unpatched inference omits `Assert` whose unwind action is **`Unreachable`**; patched inference records every `Assert` as `SynthesizedPanic`. Explicit `Call` handling is unchanged. The two unconstrained external arithmetic probes change from accepted to reported, while local division is reported in both runs.

Three wording corrections matter:

- **“No contract” means no applicable panic guarantee**, not absence of any refinement signature: the experiment removes `no_panic` while keeping the `div_ceil` signature.
- **“Only if the check could unwind” is an approximation of the code's `Unreachable` test.** The patch is not kernel-specific; a host compiled with abort can encounter the same issue. Neither source nor probes prove that every conceivable occurrence is exclusive to abort builds.
- **“One line” means one semantic match-arm replacement.** The actual patch has two hunks, removes the `UnwindAction` import and replaces a guarded multiline arm with an unconditional arm plus comments. It does not prove assertion conditions, alter runtime behavior, or fix all verifier soundness issues.

The same-program check compares normalized **MIR**, not machine code or full dependency graphs. Its normalizer drops module prefixes, so it is not a collision-resistant identity test for callees with equal short names. It also does not prove that Flux checked exactly the MIR stage compared. The recorded match is useful evidence for this source/configuration, but “R-Same … implemented” and A3 “checked” overstate the general guarantee.

## 5. Confirmed main numbers and remaining claim coverage

| Claim | Evidence/result |
|---|---|
| Original crate 494 lines | Counted; final is 584. Source documentation and six production constructions support its SPSC role and pipe/TTY/PTY/Unix/evdev uses. |
| Earlier 98 → 30 | Confirmed by `K/no-panic/prototypes/verified-modules/logs/C00-baseline.log` and `C05-final.log`; the earlier report also records five crashes. This is a different experiment from the 85-diagnostic baseline. |
| Baseline 85 = 39 + 10 + 5 + 4 + 27 | Recounted source-located E0999 lines in `P/results/logs/ring-buffer-unmodified.log`: dereference, unwrap, explicit panic, range index, other library calls. The “other 58” arithmetic is correct. |
| Final 0; 48 / 0 / 0 | `ring-buffer-final.log`: 48 processed/checked, zero trusted/ignored, 39 constraints, exit 0; there are ordinary build warnings, so “nothing” means no verification errors. |
| 0.45 seconds | Final verifier summary is **448.88 ms**; verifier timing subtotal 392.32 ms, Cargo invocation 0.69 s. It is one warm recorded run, not an end-to-end build guarantee. |
| 161 added, 71 removed; 45 new test lines | Counted in `patches/ring-buffer.patch`; final new tests are ZST and wraparound tests. |
| 30 annotation lines, 12 attributes, 6 signatures | Counted: 26 attribute-block lines plus four contract-import/cfg lines; 6 sig, 2 field, 1 refined_by, 1 invariant, 1 defs, 1 properties. The axiom is inside defs, not a thirteenth attribute. |
| Contract crate 266 lines | Counted; `flux-core`'s local change marks usize min/max nonpanicking. No `trusted`, `ignore`, `opaque`, `assume` or `assume_parametric` annotation occurs in final lib or rb-specs. |
| One axiom; 11 C rows, 8 O rows, 7 A rows | These are the ledger's grouped counts, with the incompleteness/qualification above. |
| 8,201 samples; “67 million” pairs | Program has 8,201 sample entries, hence **67,256,401** usize mask pairs; also 65,536 unsigned and 32,768 premise-satisfying signed 8-bit pairs. Values repeat. Small host program rerun passed. |
| 60 code / 31 annotation mutations | JSON recount: code **25 KILLED, 24 SURVIVED, 11 INVALID**; annotation **26 KILLED, 5 SURVIVED, 0 INVALID**. The archived `L/rb-mutants4`, `5`, `6` runs retain these totals. |
| Five accepted annotation changes | IDs 3, 26, 27, 5, 6 match the stricter precondition, two removed exported signatures, and two stronger false axiom conclusions. Acceptance of axioms is not their validation. |
| 49 compiling executions; 13 queue-test detections | Execution JSON has 60 entries, 11 build failures and 49 runs; accepted mutants have 13 queue failures/11 passes, zero `PANICS` labels. Failure-origin and finite-testing limits are above. |
| 30 / 4 ablation outcomes | Confirmed, plus 12 invalid removals; earlier `L/rb-cdeps*.log` supports removing unused AtomicUsize::new and Arc::deref contracts. |
| 51 matching MIR chunks; no direct drops/indirect calls | Comparator rerun gives 51/51, 0 differences; MIR audit identifies 48 functions, zero Drop/Assert terminators and zero indirect calls, with the runtime-check qualification above. |
| 5 crate unit tests, 184 core unit tests | Confirmed in both extracted results and `BT/rb-ktest/*.log`; three original crate tests plus two added. Baseline 184/3 is not independently established by these final-run excerpts. |
| Final source provenance for unit/MIR checks | SHA-256 of final lib is `7833965e7024a4eac752a33d415b6118bc530dc9f93258a6f1aaef4fd0fc1a69`, matching both saved source manifests; test and extension hashes also match. |
| 9 caller links; constants and element sizes | Six direct calls plus three forwarding links; capacities 8192, 65536 and 64 are present; u8 is 1 byte and repr(C) EvdevEvent is 24 bytes on this target, so 64×24=1536. Line offsets reflect added annotations. |
| Three caller annotations; extension “20 lines” | Patch contains three signatures in **11 physical added lines**; extension diff is **20 additions/19 removals**. “One-line signature each” describes annotations conceptually, not literal line count. |
| Extension four precondition failures → zero | `L/rb-ext-0.log` has four failed skip preconditions; `rb-ext-1.log`/`rb-ext-2.log` have zero. Final whole-core log has zero extension errors. Earlier whole-core `rb-core-1.log` has ten extension errors, including missing limit contracts; qualify “four” by the spec environment. |
| 13,140 → 13,233 → 13,241 | Confirmed source-located E0999 counts in compressed logs and raw runs; final eight additions are Arc dereference calls. Logs also contain a caught ICE/unlocated error, excluded from these counts. |
| Scheduler 0; IPC 1 after fix in release | Confirmed by raw logs and newly archived `P/results/recheck/`; IPC error is Vec index in `sem.rs:79` under the loop guard. |
| IPC returns to 0 with one no-panic attribute | Confirmed by `results/recheck/ipc-vec-index.patch` and `L/ipc-patched-release-fixed.log`; the included `generated/ipc-recheck.md` was updated from pending to confirmed during this review. |
| Four scheduler / three IPC formatting additions with prior flags | Confirmed in `L/sched-patched.log`/`ipc-patched.log`; real core `Arguments::from_str` contains `s.len() << 1 | 1`. The shift amount check cannot fail. |
| 41 prior probes | The referenced hardening material reports 26 panic-path + 15 refinement probes; this is separate from the three supplied extension probes. Host-default configuration does not test abort-specific behavior. |
| Review and trust gaps | Audit documents no concrete final-API panic, two overbroad contracts and unresolved allocation/destruction assumptions; it reviewed an earlier revision. O7 is only partially repaired. |
| Binary audit not repeated; behavior changes are proposals | No crate-specific compiled-kernel panic audit is supplied; source/patches support the enumerated interface, clamp, mask-helper and constructor changes. Functional correctness/concurrency invariants are not proved. |

The two final regression runs are identified as `rb-8`/`rb-9` by the scripts and summary, but their `source-status.sha256` hashes **git-status text**, not file contents. It is not a source-identity certificate. The complete unit-test/MIR manifests are stronger evidence than that regression provenance field.
