# Detailed Design

Each chapter of this part specifies one component or one cross-cutting argument.
They can be read independently; the suggested order follows the life of a proof obligation.

| Chapter | Question it answers |
|---|---|
| [The Panic Obligation Ledger](ledger.md) | What exactly has to be proved, and how do we keep count? |
| [The Verifier](verifier.md) | How does Flux decide that a function cannot panic, how is it configured, and what must be added to it? |
| [Soundness Hardening](hardening.md) | Where does the verifier accept programs that panic, and what rules close the gaps? |
| [The Contract Library](contracts.md) | How are `core`, `alloc`, OSTD, and third-party crates specified? |
| [Discharging Obligations: A Catalog](catalog.md) | Given a panic site of class J*n*, what does one do? |
| [Ghost Context](ghost-context.md) | How are facts about boot phase, task context, atomic mode, and borrow state handled? |
| [Soundness Under Concurrency](concurrency.md) | Why is per-function reasoning valid in a preemptive SMP kernel? |
| [Indirect Calls, Entry Points, and Closure](dispatch.md) | How are trait objects, closures, and callbacks covered, and why can nothing bypass the proof? |
| [The Agentic Proof Loop](agents.md) | How do agents produce the proofs, and what stops them from cheating? |
| [Trust and the TCB](trust.md) | What is assumed, where is it written down, and how is it validated? |
| [The Binary-Level Audit](binary-audit.md) | How is the compiled image checked against the proof? |
| [Integration, CI, and Rollout](rollout.md) | How does this enter the repository and stay true as the kernel evolves? |

Conventions used throughout:

* **J1–J9** are the justification classes of
  [Motivating Examples](../background/motivating-examples.md);
  **S1–S6** the sink classes of [Panics in Rust](../background/panics-in-rust.md);
  **A1–A8** and **C1–C6** the assumptions and conditions of
  [the theorem](../overview/theorem.md);
  **E1–E8** the extensions to Flux listed in [The Verifier](verifier.md);
  **R-*x*** the hardened checking rules of [Soundness Hardening](hardening.md);
  **G1–G8** the checks of the gate in [The Agentic Proof Loop](agents.md).
* Letters that are used twice. Bold **V**, **S**, **T** are the verified, summarised, and
  trusted sets of the theorem, and bold **L** is the trust ledger; S1–S6 with a digit are
  sink classes, and T1–T12 are rows of the TCB table. Upper-case names such as `LIB`,
  `CTX`, `PARAM` are categories of trust-ledger conditions; `A3` and `A8` among them are
  the conditions that fall under the assumptions of the same name. Q1–Q9 in the
  [Research Agenda](../discussion/research.md) are open questions, G.1–G.15 in
  [Appendix G](../appendix/findings.md) are findings, and P01–P20 are the patterns of
  [Appendix C](../appendix/pattern-suite.md).
* Annotation syntax. Each notation in a code block has one of three statuses, and it matters which: it works today, it works today but is
  a trusted statement, or it is proposed.

  | Notation | Status | Meaning |
  |---|---|---|
  | `#[flux::sig(fn(x: i32{x > 0}) -> i32)]` | **works today** (written `#[sig(..)]` or `#[spec(..)]` in examples for brevity; in kernel sources wrapped as `#[cfg_attr(flux, flux::sig(..))]`) | a refined signature: argument and result types with conditions |
  | `T[n]`, `T[@n]`, `T{v: p}` | works today | `T[n]`: a `T` whose index is exactly `n`; `@n` *binds* a name for the index of an argument so the rest of the signature can use it; `T{v: p}`: some `T` whose index satisfies `p` |
  | `#[flux::refined_by(n: int)]`, `#[flux::field(..)]`, `#[flux::invariant(..)]` | works today | indices of a data type, the refined type of a field, a condition every value of the type satisfies |
  | `#[flux::no_panic]`, `#[flux::no_panic_if(..)]` | works today | panic effect of a function |
  | `#[flux::qualifier(..)]`, `#[flux::variant(..)]` | works today | a hint for the inference of loop invariants; the refined type of an enum variant |
  | `#[flux::constant(..)]`; `axiom` and `property` inside `flux::defs! {..}` | works today | the value of a constant; a fact about arithmetic. Both are believed and **not** checked: every use is an entry of the trust ledger |
  | `#[flux::trusted]`, `#[flux::opaque]`, `#[flux::extern_spec]` | works today | body not checked / fields hidden / contract for a function of another crate — every use is an entry of the trust ledger |
  | `#[flux::assume_parametric(T)]` | works today | on an external function: refinements on the type argument `T` pass through it unchanged. A trusted statement that the function creates no `T`; every use is an entry of the trust ledger (category `PARAM`) |
  | `AtomicU8[lo, hi]` | works today as a model in a specification crate | an atomic whose stored value is in `lo..=hi`; `Atomic<usize{v: v > 0}>` in prose means the same thing and is not Flux syntax |
  | `#[ctx(..)]`, `ctx::init(X)`, `ctx::task` | **proposed** (extension E3) | ghost-context declarations and facts |
  | `Thread[Posix]`, a downcast specified against an index | works today with two trusted signatures; a built-in version is **proposed** (E5) | index on a handle type recording an erased type |
  | effect bounds on trait methods (`forbids`, error propagation) | **proposed** | interface contracts for context and formatting |

  Examples that were run are taken from `no-panic/prototypes/`; the chapter says where.
  Examples in the catalog that show a refinement mentioning `self` inside a field type, or
  a binder inside a field, are illustrative: they state the intended fact, and the
  form Flux accepts today moves the relation to the struct's index and invariant.
* Statements about what a tool does today are backed by an experiment in the
  [Appendix](../appendix/README.md); statements about what it *should* do are design.
