# Task: classify 165 panic sites by the LOGICAL FORM of the fact that justifies them

You are a careful program-verification engineer. Work autonomously; do not ask questions.

## Context

`/root/Workspace/asterinas-no-panic` is a checkout of the Asterinas kernel (Rust). READ-ONLY: do not
modify anything under `kernel/` or `ostd/`. A previous study sampled panic sites of the core kernel
(`kernel/core/src`) and classified each by WHERE the fact that makes the panic impossible lives (classes
J1..J9). The records are in

    /root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/classified-0.jsonl
    /root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/classified-1.jsonl
    /root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/classified-2.jsonl

One JSON object per line with fields `id, file, line, kind, is_panic_site, sink, class, why, can_panic,
secondary, ...`. Only records with `"is_panic_site": true` matter (there are 165).

A reviewer objected that "where a fact lives" does not say whether a refinement type checker with
quantifier-free logic can PROVE it. What decides that is the fact's logical form. Your job is to add that
second axis.

## What to do

For each of the 165 real sites: open the source file at the given line (path relative to
`/root/Workspace/asterinas-no-panic`), read enough surrounding code to understand why the panic cannot
happen (the record's `why` field is a starting point, verify it against the code), and assign:

1. `form` — exactly one of
   * `F1-unary`: a predicate on ONE scalar or one value in scope, e.g. `n < 64`, `x != 0`, `opt` is `Some`
     because it was just checked or just constructed, a constant is in range.
   * `F2-intra`: a relation between fields/parts of ONE object, or between an argument and one object,
     expressible without quantifiers, e.g. `idx < self.len`, `self.head <= self.cap`, "bitmap bit i set
     implies queue i non-empty" for a fixed i is NOT this (that is F4); "len field equals vec.len()" is.
   * `F3-cross`: a relation between two or more SEPARATE objects or collections (possibly behind
     different locks or pointers): "this id is a key of that map", "the child's parent pointer is the node
     that holds the child", "the Weak's referent is kept alive by an Arc held elsewhere", "this object's
     dynamic type is T because the table it came from only holds T".
   * `F4-quantified`: a universally quantified statement over the contents of a collection or over all
     indices: "every element of the vec is non-zero", "all slots are Some", "for every set bit the
     corresponding queue is non-empty", "the map contains every key in 0..n".
   * `F5-temporal`: a fact about ORDER or PHASE of execution or about protocol state: "init ran before",
     "we are in task context", "this RefCell is not currently borrowed", "the thread has not exited",
     "no spin lock is held", "registration happens once at boot".
   * `F0-none`: no such fact exists (the site can really fire, or depends on unvalidated external data).
2. `qf_local` — `true` if a quantifier-free refinement on the types of the values in scope at the site
   (function parameters, locals, fields of ONE struct, possibly behind one lock) would suffice to state the
   fact, with at most signature contracts on directly involved functions; `false` otherwise.
3. `note` — at most 25 words: the fact, stated concretely.
4. `agree_class` — `true`/`false`: after reading the code, do you agree with the record's `class`
   (J1 local, J2 caller, J3 callee, J4 type invariant, J5 shared/locked state, J6 execution context,
   J7 object-graph structure, J8 environment, J9 none)? If `false`, add `your_class`.
   This is an independent second opinion; be honest, do not defer to the existing label.

Rules: judge from the code, not from the label. When two forms apply, choose the one that is HARDEST to
state (F4 > F3 > F5 > F2 > F1) and mention the other in `note`. Do not skip sites; if a file moved or the
line no longer matches, search nearby and say so in `note`.

## Output (write ONLY under /root/Workspace/asterinas-no-panic/no-panic/prototypes/taxonomy/)

* `form.jsonl` — one line per real site: `{"id":..., "file":..., "line":..., "class": <existing>,
  "form":..., "qf_local":..., "note":..., "agree_class":..., "your_class": ...}`.
* `form.py` — a script that reads `form.jsonl` and the three classified files and prints (and writes to
  `results-form.md`) : (a) a Markdown cross-table class (J1..J9) x form (F0..F5) with counts and totals;
  (b) count and percentage of `qf_local = true`, overall and per class; (c) agreement rate with the
  existing classes, and the confusion pairs (existing -> yours) with counts.
* `FORM-REPORT.md` — half a page: method, the three tables, five representative examples (one per form
  F1..F5) with file:line and the fact, and an honest statement of how confident you are and where the
  boundaries were hard.

Run `python3 form.py` at the end and make sure it succeeds and that `form.jsonl` has exactly 165 lines.
No network. No git commits. Do not create files anywhere else.
