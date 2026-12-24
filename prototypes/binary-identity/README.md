# Binary identity of annotation-only changes

Question: if a change adds only `#[cfg_attr(flux, ..)]` attributes, is the compiled kernel
unchanged?

* `run.sh` — copies the tree, builds the release kernel, rebuilds it, applies the six
  `SigNum` annotation lines (`annotate.py`), and builds again.
* `run2.sh` — same pair with `-Zlocation-detail=none` injected through a `RUSTC_WRAPPER`
  (`rustc-noloc.sh`), from a clean target directory.
* `run3.sh` — additionally inserts one attribute line above a function that contains log
  statements.
* `compare.py A.elf B.elf` — section-by-section comparison.
* `results.md`, `sha256.txt` — output.

Summary: unchanged source rebuilds to identical sections. The annotations leave `.text`
and every other loaded section identical except three 32-bit line numbers in `.rodata`
(panic locations below the inserted lines). With location detail stripped, every section
is identical. A line inserted above log statements changes 12 bytes of `.text`
(`line!()` immediates) even then.

(The whole-file hashes differ in one byte of the ELF header, `e_machine`, which the OSDK
patches in place after linking; it is unrelated to the source change.)
