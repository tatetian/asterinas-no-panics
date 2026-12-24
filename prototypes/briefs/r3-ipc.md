# Round 3: complete one kernel module under an explicit trust ledger

You are continuing a verification experiment on the Asterinas OS kernel (Rust). An earlier
agent ran the Flux refinement type checker in whole-crate "no-panic" mode on the kernel's
`aster-core` crate and reduced, but did not eliminate, the diagnostics in one module.
Most of what remained was *not* about the module's own logic: it was missing knowledge
about library functions (core/alloc/OSTD/third-party), formatting, generated atomic
wrappers, and locks. The earlier agent was told not to assume anything it could not prove.

Your job is different: **reach zero open diagnostics in the module, with every assumption
written down in a machine-readable trust ledger.** This is the "conditional completion"
step of a design called Stoic: library and context facts are *declared* contracts
(trusted, cited, categorised), kernel facts are *proved*.

Read the previous agent's report first (path given below); reuse its clone, patches, spec
crates and scripts. Work in a NEW copy of its clone so that its state stays intact.

## Environment (same as before)

- Kernel worktree (READ ONLY, never modify): `/root/Workspace/asterinas-no-panic`
- All work in clones under `/root/no-panic-tools/`. Output directory for your results is
  given below; it is under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/`.
- Flux is installed (`cargo flux`, `flux`), tied to `nightly-2026-11-23`; the kernel's own
  toolchain is `nightly-2026-11-16`. Kernel builds need `VDSO_LIBRARY_DIR=/root/linux_vdso`.
- A full unfiltered `cargo flux check -p aster-core` takes 7–10 minutes and about 7 GiB of
  RAM. Other agents are running: before each full run check `free -g` and wait until at
  least 9 GiB are available. Use filtered runs (the previous agent's `scripts/check.py`
  shows how to scope a filter to `aster-core` only) for iteration, and unfiltered runs for
  evidence. Never run two full runs at once.
- Disk is limited: keep your cargo target directory below 3 GB and report its final size.
  No network access is needed; do not install packages.
- Do not use `git stash`, do not commit, do not push.

## Acceptance criteria (fixed in advance; report against each, honestly)

A1. **Zero open diagnostics** for the module in a final *unfiltered* whole-crate run with
    `no-panic = true` and `check-overflow = "lazy"`: zero diagnostics whose primary span is
    in the module's files, and zero diagnostics attributed to definitions owned by the
    module (macro-generated code included). Report both counts.
A2. **No `flux::trusted` / `flux::ignore` on kernel items of the module**, except items on
    which Flux itself crashes; list each such exclusion with the crash signature.
A3. **Every assumption is in `trust-ledger.json`** in your output directory. One record
    per trusted item, with fields:
    `id` (path of the function/type), `category`, `tier`, `contract` (the Flux signature or
    effect, verbatim), `evidence` (file:line in the library/OSTD source that justifies
    it, and one sentence), `condition_not_modelled` (anything the real function requires
    that the contract leaves out, or `null`), `used_by` (how many module diagnostics it
    discharged).
    Categories:
    - `LIB`  — semantics of a core/alloc/third-party function (e.g. `Vec::len` never panics;
      `slice::split_at(mid)` needs `mid <= len`).
    - `OSTD` — semantics of an OSTD function, from its source and `# Panics` docs.
    - `CTX`  — a fact about execution context that a separate whole-program analysis is
      meant to establish: "not called in atomic mode", "this global is initialised",
      "there is a current task". Use this for lock acquisition that may sleep, `Once`
      reads, `current!()`-style accessors. Write the context condition in
      `condition_not_modelled`.
    - `FMT`  — formatting: the contract assumes the user-supplied `fmt` implementations and
      the sink neither panic nor invent errors.
    - `GEN`  — an effect bound on a generic/trait/callback parameter that Flux cannot
      express (state the bound).
    - `INV`  — a kernel invariant you could NOT prove and therefore assume (see A5). These
      are failures of the experiment to be counted, not swept away.
    Tiers: 1 = unconditional no-panic; 2 = conditional (precondition); 3 = indexed
    (postcondition/refined result).
    Contracts must be *true as far as you can tell from the source*: read the callee.
    If a function really can panic under a condition on its arguments, give it that
    precondition (tier 2) and prove the precondition at the call sites — do not make it
    unconditional. If you find that a callee can panic in a way the kernel code does not
    rule out, that is a finding: report it, do not assume it away.
A4. **Kernel facts are proved, not assumed.** Value ranges, index bounds, non-emptiness,
    non-zero divisors, relations between fields: establish them with refinements on types
    and fields, signatures, loop rewrites, or small behaviour-preserving refactorings.
    Behaviour-preserving refactorings are allowed (and counted). If a proof needs a
    behaviour-*changing* edit (e.g. returning an error instead of unwrapping), you may
    apply it in the clone, but list it separately as a "fix proposal" with its rationale.
A5. **What you cannot prove stays visible.** For an obligation about the module's own
    state that you cannot discharge (for instance a relation between a bitmap and a set of
    queues), make the single smallest trusted helper or precondition that isolates it,
    record it as category `INV` with a precise statement of the unproved invariant and why
    the tool could not express or check it, and count it. Fewer `INV` entries is better;
    zero is the goal; an honest non-zero number is far more valuable than a hidden one.
A6. **The ordinary build still works**: `cargo check` of the kernel with the kernel's own
    toolchain passes on your final tree.
A7. **Negative controls on a clean module.** After reaching A1, apply at least 8 seeded
    defects (one at a time, restoring afterwards): off-by-one bounds, removed validation,
    `checked` → `unwrap`, wrong divisor, weakened invariant, etc. Each must produce a
    diagnostic *in the otherwise clean module* in a filtered run. Report which are detected.
    Because the module is now clean, these are true negative controls, not differential
    ones. Also insert `assert!(false)` in at least 5 different functions (one at a time);
    each must be rejected (this shows the contracts and invariants are not contradictory).
A8. **Report the cost**: number of kernel annotation lines by kind; lines of executable
    code changed (behaviour-preserving vs. fix proposals); number of ledger entries by
    category and tier; number of Flux runs and wall time; and, for each diagnostic that was
    open when you started, which technique closed it (a table by technique).

If you cannot meet A1, stop when further progress is not possible, and report exactly what
remains and why. Do not weaken criteria silently.

## Honesty rules

- Never claim something verified that the tool did not check. Distinguish "checked by
  Flux", "assumed (ledger id ...)", and "excluded".
- Record the exact command and flags of the final run, its exit status, and the tree's
  source hashes (`sha256sum` of every file you changed) in your output directory.
- Keep your patches (`git diff` against the clone's starting state) in the output directory.
- Write `REPORT.md` in the output directory: result against A1–A8 first, then details.
  Plain, precise prose; tables for counts. Include a short section "What a kernel developer
  would have to review" listing the fix proposals and `INV`/`CTX` entries.
- The kernel under `/root/Workspace/asterinas-no-panic` must stay untouched except for
  your output directory.

## Your module: System V IPC

- Module: `kernel/core/src/ipc/` plus `kernel/core/src/syscall/semget.rs`, `semop.rs`,
  `semctl.rs`.
- Previous agent's report: `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ipc/REPORT.md`
  (residuals: `logs/final-residuals.md`, `logs/final-target-residuals.md`,
  `logs/final-diagnostics.json` — 142 diagnostics with primary span in the module, 227
  including macro-generated definitions owned by it; the open kernel facts are: queued
  semaphore indices versus the locked array, ID-allocator state, linked-list cursor
  correlations; the rest is library, lock, and formatting knowledge).
- Previous clone: `/root/no-panic-tools/aster-exp6` (do not modify). Copy it to
  `/root/no-panic-tools/aster-exp8` and work there. Use
  `/root/no-panic-tools/target-flux8` as cargo target directory (you may seed it by copying
  `/root/no-panic-tools/target-flux6`; delete what you do not need).
- Output directory: `/root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/`
  (create it).
- Hints: for "every queued operation's semaphore index is below the array length", try
  carrying the bound in the *type* of the queued element (a refined field of `PendingOp`
  tied to an index of the semaphore set) so that it survives storage in `Vec` and
  `LinkedList`; where Flux loses element refinements through a container method
  (`get`, `iter`, cursors), an indexed loop or a small tier-3 `LIB` contract that returns
  the element type unchanged is acceptable. For cursor correlations
  (`current()` is `Some` implies `remove_current_as_list()` is non-empty), a tier-3 `LIB`
  contract with a citation is appropriate. For the allocator, prefer the previous agent's
  capacity-check proposal (a fix proposal) over an assumption.
