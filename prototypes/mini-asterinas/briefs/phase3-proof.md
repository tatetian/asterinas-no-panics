# Task: drive MiniAsterinas to zero Flux panic reports, honestly

`kernel/` is MiniAsterinas (~6,000 lines, safe Rust on OSTD). The contract library in `specs/` is done and
cuts the whole-crate reports from 1,226 to 319 (`flux-logs/reports.txt`, `CONTRACTS.md`). Your job: get the number
as close to zero as you honestly can, module by module, and write down exactly what each remaining proof rests on.

Read first: `CONTRACTS.md`, `reference/LEDGER.md` (the format of an honest trust ledger), the book chapters
`/root/Workspace/asterinas-no-panic/no-panic/src/design/{ledger,verifier,catalog,hardening,ghost-context}.md` (read-only),
and `/root/no-panic-tools/flux-src` for Flux syntax. Never edit anything under `asterinas/`.

## Rules (these decide whether the result means anything)

1. **A filtered run trusts what it leaves out.** The number that counts is `minicheck.py . --full` (one unfiltered run).
   Use `minicheck.py . --only <group>` while working (fast), but confirm with `--full` before you report a module done.
2. **Never weaken a contract to silence a report.** Contracts describe the real library function; if you change one,
   re-run `contract-tests/` and the negative probes. A contract with an unconditional `no_panic` on a function that can panic is a bug, not a fix.
3. **Fixing the kernel is allowed and expected**, the way a kernel developer removes a panic: add a bound check that
   returns `EINVAL`, replace `unwrap` by `?` or a default, rewrite `a[i]` as `a.get(i)`, hoist a slice bound, clamp a
   length, split a function that times out. **Do not change what the kernel does for valid inputs**, and do not special-case
   anything. Every kernel change must keep all tests passing: after a batch of edits run, from `/root/Workspace/asterinas-no-panic/no-panic/prototypes/mini-asterinas`,
   `scripts/run.py regression --expect tests/regression.expected` and `scripts/run.py ltp --expect tests/ltp.expected` (KVM, ~30 s each) — **zero regressions allowed**.
   That tree is the real kernel; `kernel/src` here is a copy of it. Keep the two identical: apply every kernel edit to BOTH
   `/root/no-panic-tools/mini-flux/kernel/src` and `/root/Workspace/asterinas-no-panic/no-panic/prototypes/mini-asterinas/kernel/src` (same bytes).
4. **A real obligation that needs a fact Flux cannot see** (a lock-protected invariant, a value set at init, a caller
   contract) is discharged by recording it in `specs/ledger.json` with a precise condition and category, exactly as
   `reference/LEDGER.md` does, and a one-line justification. Prefer a code change that removes the obligation (a clamp, a
   `.min()`, a local recheck) over a ledger entry — the ring-buffer case study (`reference/`) shows the pattern. Count how many you removed vs recorded.
5. **Flux crashes (8 projection ICEs, 1 internal error) and 5 timeouts** are not proofs. For a timeout, split the function or
   raise `--timeout`. For an ICE, reduce it to a small case under `probes/ice/`, then work around it in the kernel (avoid the
   construct) and record it as a tool limitation. A module with an ICE or timeout in it is not done.

## Order and output

Work module by module, cheapest first; `syscall/files.rs`, `syscall/mod.rs` and `signal.rs` are the big ones. Aim to get whole
modules to zero and keep a running tally. After each module, append to `PROOF.md`: the module, reports before/after, kernel
changes (obligations removed), ledger entries added (obligations recorded, with category), and any tool limitation hit.

Finish `PROOF.md` (<= 300 lines) with: the final `--full` report count and the per-module table; totals of obligations removed
vs recorded; the full list of ledger assumptions by category; the remaining reports with, for each, why (real-but-recorded,
Flux-limitation, or honestly-still-open); and the single most important thing a kernel developer must review to trust the result.
Do not commit. Keep going across modules until the whole crate is done or you can go no further; say which.
