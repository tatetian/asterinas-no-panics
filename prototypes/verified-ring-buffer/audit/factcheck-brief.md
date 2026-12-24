# Task: fact-check a write-up against its artefacts

You are a careful, sceptical reviewer. Do NOT modify any file outside
`/root/no-panic-tools/rb-factcheck/`. Do not run long builds, the verifier, or QEMU.
Reading files, `zcat`, `grep`, `python3` one-liners and `rustc` on small host programs are fine.

## What to check

A case study claims that the Rust crate `kernel/libs/ring-buffer` of the Asterinas kernel
was fixed and annotated until the Flux verifier (no-panic mode) reports nothing, and that
the result was validated. The write-up consists of:

1. `/root/Workspace/asterinas-no-panic/no-panic/src/appendix/ring-buffer.md` (book chapter)
2. `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/README.md`
3. `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/LEDGER.md`
4. `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/results/callers.md`
5. Section "G.14" at the end of `/root/Workspace/asterinas-no-panic/no-panic/src/appendix/findings.md`
6. The paragraphs mentioning the ring buffer in `/root/Workspace/asterinas-no-panic/no-panic/src/README.md`
   and the last row of `/root/Workspace/asterinas-no-panic/no-panic/src/appendix/generated/status-table.md`

The artefacts are under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/`:
`tree/` (final sources), `patches/`, `specs/rb-specs/src/lib.rs` (contracts), `results/`
(`mutants.json`, `mutants-executed.json`, `contract-deps.json`, `*.md`, `mir-audit.txt`,
`same-program/`, `tests/`, `logs/*.log`, `logs/*.diagnostics.gz`), `host-model/`,
`contract-tests/`, `audit/REPORT.md`, `flux-assert-fix.patch`, `probes/`.
The unmodified crate is `/root/Workspace/asterinas-no-panic/kernel/libs/ring-buffer/src/lib.rs`;
the unmodified kernel-side extension is `/root/Workspace/asterinas-no-panic/kernel/core/src/util/ring_buffer.rs`.
Further raw logs: `/root/no-panic-tools/logs/` (`sched-patched-release.log`,
`ipc-patched-release.log`, `rb-core-2.log`, `rb-core-patched.log`, `rb-core-patched2.log`,
`rb-core-neg.log`), and regression/boot logs under `/root/no-panic-tools/boot-test/`.

## What to report

For EVERY number and every factual claim in the six texts, check it against the artefacts
or the sources. Report, in `/root/no-panic-tools/rb-factcheck/REPORT.md`:

1. **Wrong**: claims contradicted by the artefacts (quote the sentence, give the evidence,
   give the correct value).
2. **Unsupported**: claims for which you found no artefact (say what you looked for).
3. **Inconsistent**: places where two of the texts disagree with each other.
4. **Technically doubtful**: statements about Rust, the crate, OSTD, or the verifier that
   you believe are wrong or misleading on technical grounds. In particular examine:
   - the seven "findings" about the original crate: is each one true of the original source?
     (e.g. does `RingBuffer::<()>::new(n)` really panic in the original? can two threads
     really over-commit through `commit_write(&self)` in safe Rust? does `Producer<T, R>`
     really accept any `R: Deref`?)
   - whether each entry of LEDGER.md matches what `specs/rb-specs/src/lib.rs` actually says;
   - whether the final `lib.rs` could still panic in a release build under the stated
     precondition and assumptions, in a way the ledger does not list;
   - the description of the Flux defect and of `flux-assert-fix.patch`.
5. **Confirmed**: a short list of the main numbers you verified.

Be concrete and terse. Do not praise. If something is correct, it needs one line at most.
End your final message with the path of the report.
