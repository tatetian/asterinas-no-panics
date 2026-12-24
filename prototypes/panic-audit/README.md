# Release kernel panic audit

`panic_audit.py` inventories failure transfers in the final x86-64 ELF,
constructs a direct call graph, and resolves available DWARF inline frames.
It reads the ELF and source tree without modifying them or starting a build.
All outputs and temporary files stay in this directory.

Run with Python 3.11+ and the existing Rust LLVM tools plus GNU `addr2line` on PATH:

```sh
python3 no-panic/prototypes/panic-audit/panic_audit.py
PYTHONDONTWRITEBYTECODE=1 python3 no-panic/prototypes/panic-audit/test_panic_audit.py
python3 -B no-panic/prototypes/panic-audit/validate_results.py
```

Defaults refer to this checkout and
`target/x86_64-unknown-none/release/asterinas-osdk-bin`.
Use `--elf PATH`, `--root PATH`, or `--seed INTEGER` to override them.
A missing ELF or `.debug_line` triggers a two-minute wait and one retry.
`--keep-tmp` preserves the disassembly and symbolizer output for inspection;
they are deleted by default.
No Python packages or system packages are required.
The recorded run used about 110 MB of temporary storage; retained results are under 2 MB.
The validation command checks every reported direct transfer against ELF bytes,
repeats the census with a separate objdump parser, and recomputes reachability.
It requires completed manual notes for the 15 sampled sites.

Read [results/REPORT.md](results/REPORT.md) for the findings, sink inventory,
15 source cross-checks, and approximation directions.
Machine-readable artifacts are:

- `results/sites.jsonl.gz` (plain `sites.jsonl` when at most 5 MiB):
  one record per call/jmp targeting a sink, including instruction address,
  symbol/source crate, Result error type, all inline frames,
  and explicit innermost/outermost frames.
- `results/summary.json`: provenance, counts, tables, sink evidence,
  code-size proxy, diagnostics, and sampled source excerpts.
- `results/functions.jsonl.gz`: graph nodes, aliases, direct successors,
  indirect counts, uncertainty flags, and reachability-set membership.
- `results/validation.json`: independent checks recorded for the supplied ELF.

Addresses are hexadecimal strings in the site/graph records.
Function counts coalesce aliases at the same address;
assembly label regions are tracked separately from `STT_FUNC` functions.
Source attribution uses the innermost frame even if its line is zero;
`nearest_aster_core_frame` also preserves a usable aster-core caller frame.
The 15-site sample is drawn reproducibly from aster-core source sites
with nonzero innermost line numbers.
Manual notes in `sample_review.json` are applied only for its recorded ELF hash
and seed; a different input needs a new manual source review.

Sink classification uses inspected runtime API names plus conservative
local CFG discovery of wrappers with no intervening non-sink calls.
Allocation-excluded propagation blocks allocation sink nodes,
including their outgoing paths to ordinary panic helpers.
An ordinary `assert!` can use the `explicit` sink kind;
the classification describes the target API, not source syntax.

The requested “no direct path and no local indirect call/jump” criterion
is **not sufficient for panic freedom**: a direct callee can dispatch indirectly.
The separate `strict_closed_direct_graph_clean` flag propagates indirect and
unresolved control-flow hazards through all direct callees, and excludes traps.
Even that flag is conditional on the graph model:
this prototype does not certify all kernel entry points, interrupt/unwind edges,
mixed-mode boot code, decoder correctness, or sink completeness.
It supplies evidence for a later proof, not a whole-kernel proof.
