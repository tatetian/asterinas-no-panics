# Logical form of the 165 panic-site justifications

I read every recorded source location and its surrounding control flow, extending the review to relevant constructors, callers, mutation paths, and callee implementations.
All locations matched; no relocation was needed.
Judgments address the recorded sink, not every operation sharing its line.
I applied F4 > F3 > F5 > F2 > F1 when multiple necessary facts applied and independently reviewed the J labels.

`qf_local` measures expressibility, not a completed checker proof.
It permits scalar, length, discriminant, and element refinements plus direct function contracts; it does not hide a global invariant behind an assumed successful unwrap.
Local argument/collection contracts (IDs 44, 138, 167), explicit locked protocol state (2), and bounded array-element types preserved by sorting (74) therefore count as true despite their F3/F5/F4 forms.
Dynamic-type provenance follows the requested F3 example; iteration alone does not turn a per-object type invariant into F4.
No allocation-success assumption was supplied here: IDs 10 and 98 consequently become F0/J9.
F0 also includes unused unconditional stubs, without claiming they are currently reachable.

Counts use the original J classes; proposed revisions do not move table rows.

**Class × logical form** (F0 none; F1 unary; F2 intra; F3 cross; F4 quantified; F5 temporal)

| Class | F0 | F1 | F2 | F3 | F4 | F5 | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| J1 | 0 | 13 | 4 | 0 | 2 | 0 | 19 |
| J2 | 0 | 12 | 5 | 1 | 0 | 0 | 18 |
| J3 | 2 | 11 | 3 | 1 | 0 | 0 | 17 |
| J4 | 0 | 17 | 3 | 1 | 0 | 0 | 21 |
| J5 | 0 | 3 | 3 | 1 | 1 | 3 | 11 |
| J6 | 0 | 0 | 0 | 0 | 0 | 35 | 35 |
| J7 | 0 | 1 | 2 | 33 | 0 | 0 | 36 |
| J8 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| J9 | 7 | 0 | 0 | 0 | 0 | 0 | 7 |
| Total | 10 | 57 | 20 | 37 | 3 | 38 | 165 |

**Local quantifier-free refinements**

| Class | qf_local = true | Sites | Percent |
| --- | --- | --- | --- |
| J1 | 18 | 19 | 94.7% |
| J2 | 18 | 18 | 100.0% |
| J3 | 15 | 17 | 88.2% |
| J4 | 21 | 21 | 100.0% |
| J5 | 7 | 11 | 63.6% |
| J6 | 0 | 35 | 0.0% |
| J7 | 3 | 36 | 8.3% |
| J8 | 0 | 1 | 0.0% |
| J9 | 0 | 7 | 0.0% |
| Overall | 82 | 165 | 49.7% |

**Class agreement:** 157/165 (95.2%). Confusion pairs below include disagreements only.

| Existing | Proposed | Count |
| --- | --- | --- |
| J3 | J9 | 2 |
| J5 | J2 | 1 |
| J5 | J3 | 1 |
| J5 | J4 | 1 |
| J7 | J2 | 1 |
| J7 | J3 | 1 |
| J7 | J5 | 1 |
| Total disagreements |  | 8 |

Representative facts (paths relative to `kernel/core/src`):

- **F1:** `fs/fs_impls/ext2/super_block.rs:226` — the preceding validation establishes `nr_blocks_per_group != 0`.
- **F2:** `arch/x86/ptrace.rs:93` — within one `RegRule`, non-Fixed policy implies `get` is Some.
- **F3:** `fs/fs_impls/overlayfs/inode/mod.rs:231` — a separate VFS owner retains the filesystem Arc needed by the inode's Weak.
- **F4:** `fs/fs_impls/ext2/inode/block_manager/indirect_block_manager.rs:93` — every collected dirty key remains in the cache; exclusive access preserves this relation.
- **F5:** `time/clocks/system_wide.rs:99` — system clock initialization completes before singleton access.

Confidence is high for local bounds and inspected constructor contracts, moderate for lifecycle and ownership assumptions across subsystems.
The hardest boundaries were per-element refinements versus collection-wide relations, immutable presence versus execution phase, and local contracts versus hidden graph invariants.
These results classify supporting facts; they do not establish whole-kernel panic freedom or prove every reported failure reachable.
