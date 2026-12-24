| Measurement | Method | Result |
|---|---|---|
| Source-level candidate sites in `kernel/core/src` (non-test) | syntactic scan for indexing, division, `unwrap`/`expect`, panicking macros, `RefCell` borrows, slice APIs | 1,981 candidates; a classified random sample of 246 puts the share of real sites at 67%, i.e. **about 1,300 sites** |
| Panic call sites in the release kernel image | disassembly of the ELF, calls to `core::panicking::*` and related sinks, attributed through DWARF | **10,535** in the whole image (8,737 excluding allocation-failure paths); **4,960** inside functions of `aster_core` |
| `aster_core` functions in the image that contain a panic call site | same | 1,603 of 4,441 (**36%**) |
| `aster_core` functions that can reach a sink through direct calls | call graph over the disassembly | 2,713 of 4,441 (**61%**) |
| `aster_core` functions with no direct-call path to a sink and no indirect call of their own | same | 1,608 of 4,441 (**36%**); 1,503 (**34%**) when all transitive callees must be free of indirect calls too |
