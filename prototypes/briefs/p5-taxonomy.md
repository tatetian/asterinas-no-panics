# Task: classify sampled panic sites of the Asterinas core kernel by *justification*

Context: research prototype for *formally proving that the Asterinas kernel (safe Rust, on top of
the OSTD framework) never panics*. We need an empirical taxonomy: for each potential panic site in
`kernel/core/src`, **why do the developers believe it cannot fire, and where does the fact that
justifies it "live"?** This determines which verification technique is needed.

Repository (read-only): `/root/Workspace/asterinas-no-panic` (`kernel/core/src` = crate `aster_core`;
`ostd/` = the OS framework with the only `unsafe` code; kernel is concurrent, preemptible, SMP).
Assumptions: release build (integer `+ - *` wrap silently, they do not panic; but `/ %` by zero,
out-of-bounds index, `unwrap` on `None`/`Err`, `assert!` etc. do panic); allocation never fails.

## Input

`/root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/sample.jsonl` — one JSON object per
line: `{"id", "file", "line", "kind", "text"}`. Sites were found by regex, so some are false
positives (not a panic site at all). **You are assigned the sites with `id % __NSHARDS__ == __SHARD__`.**

## For each assigned site

Open the file, read the enclosing function, and follow callers/definitions as far as needed (use
`grep`/`rg`) to understand why the operation is believed safe. Then emit one JSON object with:

* `id`, `file`, `line`, `kind` (copied)
* `is_panic_site`: true/false (false if the regex matched something that cannot panic, e.g. an array
  *type*, a slice *pattern*, indexing with a compile-time constant into a fixed-size array that the
  compiler checks, `/` on floats or by a nonzero literal/const, a macro pattern, a doc comment,
  `Path` join etc.). If false, set `class` = "N/A" and give `why` briefly.
* `sink`: the precise operation: one of `unwrap_option`, `unwrap_result`, `expect_option`,
  `expect_result`, `index`, `range_slice`, `div`, `rem`, `assert`, `panic`, `unreachable`, `todo`,
  `refcell_borrow`, `lib_api` (name it in `why`), `other`.
* `class`: exactly one of the following **justification classes** — "where does the fact live?"
  - `J1-local`: established by control flow in the same function (a guard, a `match`, a length
    check, a loop bound, a constant) — provable by looking at this function alone.
  - `J2-caller`: a fact about the function's arguments that every caller is expected to ensure
    (a precondition); includes `assert!`s of argument properties.
  - `J3-callee`: a fact about the *result* of a called function/method (a postcondition), e.g.
    "`alloc_id()` returns an id < capacity", "`split()` returns at least one element",
    "`checked_x()` cannot fail here because of what the callee guarantees".
  - `J4-type`: an invariant of a data type that holds for every value of the type (private field
    range of a newtype, relation between fields like `len <= cap`, "`Vec` field is never empty",
    enum-discriminant ranges, constants sizes) — for data that is owned / not behind interior mutability.
  - `J5-shared`: an invariant of state behind interior mutability — inside a `Mutex`/`SpinLock`/
    `RwLock`/`RwMutex`, an atomic, a `Cell`/`RefCell` *content* invariant — that every critical
    section preserves. (If the code reads a fact in one critical section and relies on it in a later
    one, still use J5 but set `toctou_risk` = true.)
  - `J6-context`: a fact about the ambient execution context rather than any value: boot phase
    ("this global `Once`/`static` was initialised earlier", registration at init cannot fail because
    the registry is empty), "we are in task context / the current task is a POSIX thread /
    has a thread-local", preemption/IRQ state, `RefCell` *borrow state* (not currently borrowed),
    lifecycle stage of the current thread (not yet exited).
  - `J7-structure`: a fact about the shape of the object graph: the dynamic type behind a
    `dyn Any`/trait object (`downcast().unwrap()`), liveness of a `Weak` referent
    (`upgrade().unwrap()`), "this object is registered in that table", parent/child or
    self-reference relations, "this inode belongs to this file system".
  - `J8-environment`: relies on well-formedness of data from outside the kernel's control that is
    not validated here: firmware/ACPI/boot-loader info, hardware register contents, device
    responses, on-disk file-system data, the initramfs image, user-space memory content.
  - `J9-none`: nothing justifies it: it can fire under some reachable condition (a real bug),
    or it is an intentional fatal error (`todo!`, `unimplemented!`, `panic!("unsupported ...")`,
    boot-time "cannot continue" failures). Say which in `why` and set `intentional` true/false.
  If two classes apply, choose the one that is the *hardest link* in the argument (the later in
  the list above, J1 easiest → J8), and list the other in `secondary`.
* `secondary`: optional second class.
* `confidence`: `high` / `medium` / `low`.
* `why`: 1–3 sentences: the concrete argument, naming the functions/fields/locks involved.
* `can_panic`: `no` / `maybe` / `yes` — your honest judgement whether this site can actually fire
  in some reachable execution (including under a race, malformed user input, or wrapping overflow).
  If `maybe`/`yes`, describe the scenario in `scenario`.
* `fix_style`: how you would make it provably panic-free with least disruption, one of:
  `none-needed` (provable as is by local reasoning), `signature-contract` (refined argument/return
  types), `type-invariant` (refine a struct field / newtype), `lock-invariant` (invariant on
  lock-protected data), `context-effect` (init-phase / task-context / atomic-mode fact),
  `refactor-types` (make it static: typed handle instead of downcast, `&Arc<Self>` receiver,
  enum instead of `Option` state, pass context object), `return-error` (it should be an error path),
  `validate-input` (add validation at the trust boundary), `trusted-axiom` (must be assumed).
* `phase`: `boot` if the code runs only during kernel initialisation, else `runtime`.

Write all objects to
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/classified-__SHARD__.jsonl`
(one per line, valid JSON). Work through ALL assigned sites; do not skip. Quality over speed for
`class`, `can_panic` and `why`, but do not spend more than a few minutes on any single site —
mark `confidence: low` instead.

Final message: counts per class for your shard, and a list of the sites you marked
`can_panic: yes` or `maybe` with file:line and the scenario.
