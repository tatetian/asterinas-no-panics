# Ghost Context: Effects for Ambient Facts

About one panic site in five is justified by the **context** in which code runs rather than
by any value it can name (class J6 in the [taxonomy](../background/motivating-examples.md)):

| Sub-kind | Example | Share of J6 in the sample |
|---|---|---|
| Init-once global is initialised | `MISC_MAJOR.get().unwrap()` | 11 of 35 |
| Task context / POSIX thread | `current_thread!().as_posix_thread().unwrap()`, `Task::current().unwrap()` | 11 of 35 |
| `RefCell` is not (mutably) borrowed | `thread_local.fs.borrow_mut()` | 5 of 35 |
| Boot-time registration cannot fail | `register(&SockFsType).unwrap()` in an `init` function | 5 of 35 |
| Thread not yet torn down | `file_table.as_ref().unwrap()` | 3 of 35 |

To these we add the context-dependent panics inside OSTD that kernel code can trigger,
above all the *sleep-in-atomic-mode* check.

This chapter proposes a uniform mechanism for all of them.
It is the main extension this design makes to the verifier.

## Why contracts are the wrong tool

Suppose we expressed "`MISC_MAJOR` is initialised" as a precondition.
The constructor `HwRngDevice::new` needs it. So does everything that calls it: the device-open path,
the VFS lookup above it, the `open` system call handler, the system call dispatcher.
The precondition would have to be written on every function on every path from an entry
point to the reader — hundreds of signatures for one fact, thousands for all of them —
and each new reader of a global would ripple through the kernel.

Contracts are the right tool for facts that *vary* from call to call.
Context facts do not vary: they are the same at every call in a given execution context.
The right tool for those is an **effect**: a summary that is *inferred* bottom-up over the
call graph and *checked* at the few places where the context is established.

## The model

A **ghost context** is a record of specification-only state that every function implicitly
receives and returns. It has no run-time representation.
We allow exactly two kinds of components, chosen so that concurrent interference cannot
invalidate what a thread knows:

* **Monotone components.** Shared by all threads; can only grow.
  A fact that has become true stays true, so it is stable under any interleaving.
* **Thread-local components.** Belong to the current thread of execution and are changed
  only by that thread's own actions, so no other thread can affect them.

"Thread-local" needs care, because other code runs *as* the current thread without being
called by it: an interrupt handler, and the handlers that OSTD invokes on the thread's
stack when it switches tasks or takes a page fault. A thread-local component is safe
under three conditions, all of which the design must establish and none of which is
automatic:

1. no other thread can read or change it (true of thread-local and CPU-local data
   under A1);
2. every piece of code that can start on top of a running frame, without a call edge
   from it, is listed in the context protocol, with a statement of what it may do to
   the component ([nested entries](#nested-entries) below);
3. OSTD switches tasks only when the preemption count is zero and interrupts are enabled, so that no guard is
   carried across a switch, and it restricts access to
   thread-local data to task context. Both are trusted facts about OSTD and are recorded
   as such.

For Asterinas we instantiate the model with six components.

| Component | Kind | Domain | Changed by | Consulted by |
|---|---|---|---|---|
| `init` | monotone | set of once-initialised globals | `Once::call_once`, `get_or_init` | `Once::get`, lazy derefs |
| `phase` | monotone | chain of boot stages | boot sequence | code that needs a stage to be *reached* (like `init`), and code that needs it *not to be over*, such as `boot_fatal`. The second kind is an [ordering requirement](#surfacing-facts-to-the-refinement-checker) |
| `task` | thread-local | `NoTask < Kernel < Posix` | fixed per entry point | `Task::current`, `current_thread!`, `as_posix_thread`, `as_thread_local` |
| `atomic` | thread-local, scoped | set of live atomic-mode guards, of kind `preempt` or `irq` | creating / dropping preemption, spin-lock, and IRQ guards | `might_sleep` |
| `borrow` | thread-local, scoped | per thread-local `RefCell`: free / shared / exclusive | creating / dropping `Ref`, `RefMut` | `borrow`, `borrow_mut` |
| `level` | thread-local, fixed per entry | `Task < BottomHalf < TopHalf` | fixed per entry class | `CurrentTask::local_data` and everything built on it |

The sixth component is needed because `Task::current()` returns `Some` inside an
interrupt handler, so the `task` component cannot tell a handler from the task it
interrupted. OSTD can: `local_data()` asserts that the interrupt level is task context
(`ostd/src/task/mod.rs`), which is a context-dependent panic like the others. Primitives
that reach thread-local data need `level = Task`; the entry classes for handlers provide
a higher level. The prototype does not have this component.

Three shapes of requirement occur:

* **Positive requirements** (`init`, `phase >= p`, `task`):
  "this fact must hold when I am called".
  They propagate from callee to caller until they reach an entry point, where the context
  protocol must supply them.
* **Fixed requirements** (`level`): "I must be entered at this interrupt level". They
  propagate like positive requirements and are checked against the entry class.
* **Negative, scoped requirements** (`atomic`, `borrow`):
  "this guard must not be alive when I am called".
  They propagate from callee to caller as well, and are checked at every call site against
  the guards that are live there.

A fourth shape exists in the kernel, and the prototype does not have it: a fact that is positive *and* scoped. The futex code reads user
memory while it holds a spin lock. This is correct, because it does so inside the closure of `with_page_fault_disabled`, and the page-fault
handler returns at once while that flag is set. To accept such code, the primitive is declared as a *bracket*: it provides the fact
"page faults are disabled" to the call of its closure and to nothing else. The entry "a page fault may sleep" in a summary then carries the
condition "unless page faults are disabled". Conditions of this kind only weaken an entry, so the equations below stay monotone.

## Declaring primitives

Only the primitives that read or change the context are annotated — in OSTD and in a
handful of kernel modules. Illustrative syntax:

```rust
// the crate `spin`: once-initialised cell
impl<T> Once<T> {
    #[ctx(establishes(init(self)))]
    pub fn call_once(&self, f: impl FnOnce() -> T) -> &T;

    #[spec(fn(&Once<T>[@o]) -> Option<&T>[ctx::init(o)])]   // Some iff initialised
    pub fn get(&self) -> Option<&T>;
}

// OSTD: atomic mode
#[ctx(guard(atomic))]            pub struct DisabledPreemptGuard { .. }
#[ctx(guard(atomic))]            pub struct SpinLockGuard<'a, T, G> { .. }
#[ctx(forbids(atomic))]          pub fn might_sleep();

// OSTD / kernel: task context
#[spec(fn() -> Option<Arc<Task>>[ctx::task >= Kernel])]
pub fn current() -> Option<Arc<Task>>;
```

`#[ctx(..)]` declares what a primitive does to the context. `#[spec(..)]` is an ordinary refinement signature that mentions a context fact.
The two kinds of atomic-mode guards, `preempt` and `irq`, are written as one here. They have to be told apart in a few places. Starting a task, for example,
is allowed with preemption disabled and panics with only interrupts disabled if the new task takes over at once.

Besides these primitives, the only context annotations are effect bounds on a few
interface traits and the context protocol for entry points, both described below.
Ordinary kernel functions carry none.

## Inferring requirements

For every function instance `f` the analysis computes a **context summary**:

```text
ensures(f)   ⊆ Facts          facts that hold whenever f has returned
needs(f)     ⊆ Facts          positive facts f requires on entry
forbids(f)   ⊆ GuardKinds     guards that must not be live when f is called
```

Each is the smallest solution of its equation, computed by repeating the equation from the empty set until nothing changes (a *least
fixpoint*):

```text
ensures(f) = facts established on every path of f to a return, by f itself or by ensures(g) of a callee g
needs(f)   = prim_needs(f)   ∪  ⋃ { needs(g) \ established_before(f, p)  |  f calls g at p }
forbids(f) = prim_forbids(f) ∪  ⋃ { forbids(g)                            |  f calls g at p }
```

`established_before(f, p)` is the set of facts that were definitely established on every path from the start of `f` to `p`, by
primitives or by the `ensures` of the functions called on the way;
it matters only in boot code, where initialisation and use interleave.
`ensures` is computed first, then `needs` with `ensures` fixed, then `forbids`.
All three range over finite sets and only grow during the iteration, so the
iteration terminates, and no solver is needed.
Its cost is that of a dataflow analysis over the instance graph — bounded by the number of
edges times the number of facts, and in practice much less, since most functions need
nothing. The prototype's whole-kernel analysis takes five and a half minutes, most of it
spent extracting the instance graph.

Summaries are per monomorphic instance, and the refinement checker checks a generic body
once. When it checks a generic `f`, it may assume only the part of `needs(f)` that is the
same for every instance: the facts consumed by primitives that `f` calls directly or
through non-generic callees. A fact that only some instances need (because it comes from
a method of a type parameter) is not assumed in the generic body; it is a requirement on
the instance's callers and nothing more.

**Where the inference stops.** The [theorem](../overview/theorem.md) trusts OSTD by contract. So the public functions of OSTD have *declared* context
summaries, recorded in the trust ledger with category `CTX`: whether the function may sleep, and whether it calls a closure argument at once, and in which mode. Kernel code is checked against
these declarations. The inference also runs over OSTD's bodies, as a cross-check of the declarations. It cannot replace them, because those
bodies contain `unsafe` code, assembly, and guards that are deliberately forgotten. The prototype has no declarations for OSTD and only infers.

Three choices in how the call graph is built decide whether this is precise enough to be
useful. We learned them the hard way: the first prototype made the obvious choices and
discharged only a quarter of the initialisation sites
([Ghost-context prototype](../appendix/ctx-prototype.md)).

**Monomorphic instances, not generic bodies.**
The graph's nodes are function *instances*, as in the panic-effect inference and in the
compiler's own collection of items to generate code for.
A generic function is analysed once per instantiation that occurs in the image, with its
callees resolved for those type arguments. In particular, a closure passed to a
higher-order function is resolved exactly: `<{closure#3} as FnOnce>::call_once` *is* the
closure's body. Joining "all closures" or "all implementations of `Debug`" at each generic
call — which is what an analysis of generic bodies must do — connects everything to
everything: in the first prototype, 92% of the unresolved initialisation obligations were
paths through a callback that could never be the one called.

**Declared effect bounds on interfaces, not joins over implementations.**
A call through `dyn Trait` has no single callee.
The summary used at the call is a *bound declared on the trait method*;
every implementation is checked against it, and a violating implementation is reported
once, at its definition.
For the library traits that are called everywhere — `Debug`, `Clone`, `PartialEq`, `Ord`,
`Hash`, `Deref`, `Iterator` — the bound is the strictest one: needs nothing, forbids nothing.
For the kernel's own interface traits (`Inode`, `FileSystem`, `FileLike`, `Socket`, …) the
default is the most permissive one: may sleep, may rely on the fully initialised kernel.
That default is the kernel's actual convention: file-system code runs in process context.
Individual methods can be declared stricter when the kernel wants to call them under a
spin lock.

This is the same behavioural-subtyping rule as for panic contracts
([Indirect Calls](dispatch.md)), applied to context. It keeps the analysis modular where
modularity matters, and it turns an analysis artefact ("some implementation somewhere
might sleep") into an interface decision ("may `Inode::ino` sleep?") that kernel
developers can make once.

**Stored callbacks are entry points for scoped and per-entry facts, and calls for monotone ones.**
A closure boxed and handed to a work queue, a timer, or an interrupt line does not run at
the point where it is registered. For the scoped components it is a new entry point,
whose context is what its entry class guarantees (below): the guards live at the
registration site are irrelevant to it.
For monotone facts the registration *is* treated as a call:
`needs(register_site) ⊇ needs(callback) \ established_before`. A callback cannot run
before it is registered, and a monotone fact that holds then holds whenever it runs. This
keeps the analysis within the fixpoint above.

`task` and `level` need care. They are positive, but they are not monotone: they depend on who runs the callback. A closure that is registered by a system call and
unwraps `as_posix_thread()` must not inherit "this is a POSIX thread" from the system call, because a worker thread will run it.

| Component | At the registration | When the callback starts |
|---|---|---|
| `init`, `phase >= p` | counts as a call: the needs flow to the registering function | — |
| `task`, `level` | nothing flows | provided by the entry class of the code that runs the callback |
| `atomic`, `borrow` | guards alive at the registration do not matter | provided by the entry class |

**Callbacks that kernel code stores and calls itself have a bound on the storing type.**
Observer lists, `Box<dyn Fn()>` fields, and notifier chains are called synchronously by
kernel functions, possibly under a lock. Such a call has no single callee and no entry
class. The summary used at the call is a bound declared on the *field or parameter type
that stores the callback* (`needs` nothing and `forbids` nothing by default; a type may
declare "may sleep"), and every closure is checked against the bound where it is
coerced to that type. This is the context half of rule
[R-Unsize](hardening.md#the-hardened-rule-set-effects). The strict default would reject
closures that sleep, and the kernel will need to say, type by type, which callback lists
are run in atomic mode. The prototype's 31 declared bounds are on trait methods; bounds
on callback types are designed and not prototyped.

**Destructors of trait objects have a bound on the trait.**
Dropping an `Arc<dyn Inode>` may run any implementation's destructor. What that
destructor may do (sleep, take locks) is declared once per trait, next to the bounds of
its methods, and checked at the same coercion.

## Checking

**At call sites (scoped components).**
For each call or drop `f → g` at point `p`, the rule is:

```text
live(f, p) ∩ forbids(g) = ∅
```

Here `live(f, p)` is the set of guard kinds held by locals of `f` that *may* be initialised at `p`. If one of two branches
drops a guard, it still counts after they join. Two cases need care:

* At a call, a local that is moved into the call does not count. The callee owns it as a parameter.
* At a drop, the dropped local itself *does* count. Its fields are destroyed one after another, and a destructor may run while a guard in a later field is still
  held:

  ```rust
  struct Both { cache: Arc<SleepsOnDrop>, g: SpinLockGuard<'static, State> }
  fn f(b: Both) { }        // drops `cache` first, with the lock held
  ```

A local *holds* a guard kind if its type contains a guard of that kind anywhere: in a field, a captured variable, or a type argument. So a `Box<Guard>`
and a `Vec<Guard>` hold the guard.
A local whose type hides its contents (`Box<dyn Any>`, a `dyn Trait` without a declared
"holds no guard" bound, an opaque `impl Trait`) is taken to hold every kind. Erring this
way costs precision and is what keeps the rule sound.

A violation is an open obligation: "call to a function that may sleep while a spin lock is
held", with the call chain to the primitive as evidence.

The rule is local to one stack frame, and that suffices. Suppose `might_sleep` executes
while some frame `F` up the stack holds a live guard. Then `F` is suspended at a call site
where that guard is live and whose callee transitively reaches `might_sleep`: the rule
flags that site. No whole-program notion of "functions that may be called in atomic mode"
is needed — the first prototype computed one, and with it lost most of its precision for
no gain in soundness.
Entry points that OSTD invokes in atomic mode (interrupt handlers, scheduler callbacks) are
covered by requiring `forbids(e)` to exclude `atomic` for those entry classes.

<a id="nested-entries"></a>

**Nested entries.** The argument above assumes that a forbidden primitive is reached from
frame `F` through *call edges*. The kernel has control transfers that are not call edges
and that run on the stack of the thread that triggered them. OSTD keeps function
pointers that the kernel injected, and calls them from inside its own primitives:

| Injection point | Kernel function | Invoked by OSTD |
|---|---|---|
| `inject_post_schedule_handler` | `thread::post_schedule_handler` | after every switch back to a task: inside every OSTD function that reaches `switch_to_task`. That includes `Task::start`, `halt_cpu` and `UserMode::execute`, not only functions that wait |
| `inject_pre_schedule_handler` | `thread::pre_schedule_handler` | before every switch away: the same functions |
| `inject_user_page_fault_handler` | `thread::exception::page_fault_handler` | when kernel code touches user memory that is not mapped: inside the fallible user-memory readers and writers |
| `inject_scheduler` | the scheduler's methods | inside every primitive that may block, yield, wake, or spawn; and on timer ticks |
| `inject_logger` | the kernel's logger | inside every OSTD function that logs |
| `register_bottom_half_handler_l1/l2` | soft-interrupt dispatch | at the end of interrupt handling |
| `inject_poweroff_handler`, `inject_restart_handler` | the power-management hooks | inside `poweroff` and `restart` |
| RCU callbacks | destructors of values that were replaced behind an RCU pointer | at the end of a grace period, on the stack of whichever task switches next |
| `#[global_heap_allocator]` | the heap allocator | inside every allocation and every release of heap memory |
| `#[global_frame_allocator]` | the frame allocator | inside every allocation and release of a page frame |

Three of them matter for the `borrow` component today. `pre_schedule_handler` saves processor state into three thread-local
cells and borrows them *exclusively*. Any borrow of such a cell across a call that may switch tasks would make it panic.
`post_schedule_handler` borrows the
thread-local `vmar` cell, and so does `page_fault_handler`. If a kernel function held an
exclusive borrow of that cell across a call that may block, or across a read of user
memory, the handler's `borrow()` would panic with "already mutably borrowed": the panic
this component exists to exclude, through an edge the instance graph does not have.
(This is not a bug in today's kernel. The two exclusive borrows of the `vmar` cell are
temporaries that die in the same statement. The point is that the rule without nested entries
would not catch one.)

The rule: for each injection point, the context protocol lists the OSTD primitives that
may invoke the handler synchronously, and the summary of each such primitive *includes
the handler's summary*. "May block" then forbids an exclusive borrow of `vmar`, and
"reads user memory" forbids it too, together with whatever else the page-fault handler
forbids. With these edges added, the frame-local argument holds again. The table must be complete: this is part of condition C5 of the
[theorem](../overview/theorem.md), and an injection point without a
row silently breaks the argument. A table that people maintain is a weak basis. Its first version had only the
nine functions named `inject_*` or `register_bottom_half_*`, and a review found the last three rows. The table should therefore be computed. A nested entry is a call in OSTD
whose target is not known statically: a function pointer or trait object loaded from a static, or a symbol without a body. The tool lists these calls, and
the check is that none is left without a row. The prototype counts such calls (98 through function pointers, 179 to functions without a body) and does not
assign them. It classifies the schedule
handlers and RCU callbacks as independent entry points, which is right for `atomic` and `init` and wrong
for `borrow`, and it does not mention the page-fault handler.

For code that starts *asynchronously* on top of a running frame (interrupt handlers),
there is no primitive to attach a summary to. For each such entry class and each scoped
component the protocol must say one of two things: the class cannot start while a guard
of the component is live, and why; or the class may start at any time, and then its `forbids` must exclude the
component (an interrupt handler must not sleep) and, for `borrow`, it must not touch the
cell at all (which `level` enforces for thread-local data).

**Which preemption model this assumes.** The rule for the schedule handlers treats a task
switch as something that happens *inside* a call to an OSTD primitive. In the tree we
examined that is how OSTD behaves: `might_preempt()` is called on return to user mode, in
the idle path, and when a task is spawned, and dropping a preemption guard only
decrements a counter. Kernel-mode code is therefore rescheduled at explicit points and
not between two arbitrary statements. We read this from the source; it should be
confirmed by OSTD's maintainers, and it is recorded as an `OSTD` condition. The
arguments about *values* in [Soundness Under Concurrency](concurrency.md) assume the
stronger model, arbitrary interleaving, and do not depend on this. Only the `borrow`
component does. If OSTD became fully preemptive, the schedule handlers would become
asynchronous nested entries, and the rule of the previous paragraph would apply: an
exclusive borrow of a cell that a schedule handler reads would have to be held only with
preemption disabled.

The sleep check needs one fact about the run-time state: *if the CPU is in atomic mode, then a guard is live in some stack
frame, or the entry class is atomic.* This holds if no guard is leaked. The
 pattern suite confirmed that this is not a formality: a
capability-style encoding of atomic mode verified a program that leaks a guard with
`mem::forget`, after which the real preemption count stays raised.
The analysis therefore also reports, as obligations, the ways a guard can escape. These are the operations that end the life of a guard without running its destructor, or
that hide it: `mem::forget`, `ManuallyDrop::new`, `Box::leak` and similar functions, at a type that contains a guard; an `Rc`, an `Arc` or a `static` whose content contains a
guard; and turning such a value into a trait object. The check scans the instantiated types and calls in the instance graph. (Returning a guard to the caller is benign: the function is a guard constructor,
and the guard is live in the caller's frame from then on.) The prototype checks less. It looks for `forget`, `ManuallyDrop`, `Box::new` and `Arc::new` by name and for stores into
fields, and it does not see a guard inside a `Box` or a `Vec`.

The converse, *if an interrupt guard is live, then interrupts are off*, is not needed for the sleep check, and it is **false**. An interrupt guard remembers whether interrupts were
enabled when it was created, and restores that state:

```rust
let g1 = irq::disable_local();   // remembers "enabled"
let g2 = irq::disable_local();   // remembers "disabled"
drop(g1);                        // enables interrupts, although g2 is still live
```

A rule that needs the converse, such as the one for CPU-local cells below, must also require that interrupt guards are dropped in the reverse order of their creation.
We found this by reading the source and did not run it. It may also matter for OSTD itself, whose `CpuLocal::get_with` takes such a guard as evidence that interrupts are off.

**At entry points (positive components).**
A small declarative **context protocol** states which facts hold when each class of entry
point starts executing:

```text
entry  user_thread          : task = Posix, init ⊇ ALL
entry  kernel_thread(f)     : task = Kernel, init ⊇ init_at(spawn site)
entry  irq_handler(h)       : atomic ∋ irq, init ⊇ init_at(registration site)
entry  boot_main            : phase = Boot, init = ∅
```

The line `init ⊇ ALL` is a trusted statement, and not a small one. Asterinas initialises itself in four contexts, one after the other: the boot stack, the idle task, the first kernel
thread, and the first user thread. The last step runs only `if tid == FIRST_POSIX_TID`. For every other user thread the reason is "I descend from a thread that has completed the start-up", which the
analysis cannot derive. The prototype has six hand-written facts of this kind. A small change of the kernel would remove the need for them: give the first process its own
task function, `startup(); user_loop()`, and let all others run `user_loop()`. The needs then flow through the spawn sites to the boot code like any others.

The same relay means that the *boot phase* of the [theorem](../overview/theorem.md#fatal-sinks), which is the initial thread up to `finish_boot`, does not contain most of today's initialisation.
Either that code moves, or the definition is extended to a chain of contexts in which each ends by spawning the next. We prefer the second and have not worked it out.

For each entry point `e` the check is `needs(e) ⊆ provided(e)`.
For closures spawned or registered during boot, `init_at(site)` is not computed by a
separate analysis: as said above, registration counts as a call for monotone facts, so
the callback's needs flow to the registering function and from there up to `boot_main`,
minus what each function on the way has established before the call.
A callback cannot run before it is registered, so this is both sound and much stronger
than assuming callbacks may run "from the first interrupt on".

The protocol is part of OSTD's trusted contract: it describes how OSTD invokes kernel code.
It is short — the prototype's has 46 entries in its first form and about 60 in its last — but it is not written once. It changes
with every entry point or injection point that OSTD gains, and after the library
contracts it is the most consequential trusted specification in the design.

## Interaction between components

Context facts refine each other's effects. The important case:
`X.call_once(|| init())` runs `init` only if `X` is not yet initialised.
Where `init(X)` is known to hold, the closure's *body* does not run, so its effects — it
may allocate, sleep, read other globals — do not occur.
One must not feed this back into the computation of `needs`. "If the fact is known, drop the effects" would make a
summary shrink when a requirement is added, and the iteration need no longer end. The prototype avoids this by an order: it computes `init` first and ignores
the interaction there. The sleep analysis runs afterwards and treats `call_once` on `X` as the mere destruction of the closure wherever `init(X)` is already known to hold.
At a module boundary, a declaration on the accessor can say the same: with `#[ctx(requires(init(X)))]` the
closure's body is dead, and every caller must provide the fact.
The closure *value* is still destroyed: what remains of the call is the drop of the
closure's captured variables, with whatever effects their destructors have.
(The same care applies to every combinator that may or may not call its argument:
`unwrap_or_else`, `get_or_insert_with`, `map_or_else`.)
Singleton accessors of the form
`fn get() -> &'static T { X.call_once(|| ..) }` are common in the kernel, and without this
rule every call to one under a lock looks like a potential sleep:
in the first prototype, 16 of the 30 highest-ranked sleep warnings were of this kind.

## A worked example

Five functions, in the order the analysis sees them.

```rust
static TABLE: Once<Table> = Once::new();

fn init_table() {                      // called from boot_main
    TABLE.call_once(Table::new);       //   establishes init(TABLE)
}

fn lookup(k: Key) -> Entry {
    TABLE.get().unwrap().find(k)       //   prim_needs = { init(TABLE) }
}

fn flush(dev: &Device) {
    dev.queue.lock_sleeping().drain(); //   a Mutex: reaches might_sleep
}                                      //   prim_forbids = { atomic }

fn update(s: &SpinLock<State>, k: Key) {
    let mut g = s.lock();              //   g: a spin-lock guard, kind `atomic`
    let e = lookup(k);                 //   (1)
    g.apply(&e);
    drop(g);
    flush(e.dev());                    //   (2)
}

fn update_bad(s: &SpinLock<State>, k: Key) {
    let g = s.lock();
    flush(g.dev());                    //   (3)
}
```

Summaries, bottom-up:

| Function | `needs` | `forbids` | Why |
|---|---|---|---|
| `init_table` | ∅ | ∅ | establishes `init(TABLE)`, requires nothing |
| `lookup` | {`init(TABLE)`} | ∅ | reads the global and unwraps |
| `flush` | ∅ | {`atomic`} | may sleep |
| `update` | {`init(TABLE)`} | {`atomic`} | inherits both from its callees |
| `update_bad` | ∅ | {`atomic`} | inherits from `flush` |

Call-site checks (`live ∩ forbids(callee) = ∅`):

* (1) `live = {atomic}` (the guard `g`), `forbids(lookup) = ∅` — fine.
* (2) `live = ∅` (the guard was dropped), `forbids(flush) = {atomic}` — fine.
* (3) `live = {atomic}`, `forbids(flush) = {atomic}` — **rejected**: may sleep while a spin
  lock is held. The report names the guard, the call, and the chain `flush → lock_sleeping
  → … → might_sleep`.

Note the direction of each summary. `forbids(update) = {atomic}` constrains `update`'s
*callers*: none of them may hold a spin lock across the call. It says nothing against
`update` taking a lock itself.

Entry-point checks (`needs(e) ⊆ provided(e)`):

* A system call handler that calls `update` needs `init(TABLE)`; the protocol provides all
  boot-time facts to system calls, among them `init(TABLE)`. In this small example, where `boot_main` calls
  `init_table` on every path, that is easy to see — fine.
* An interrupt handler registered *before* `init_table` runs, and calling `lookup`,
  is provided only what was established before its registration — **rejected**: the
  interrupt may arrive before the table exists.
* The same handler may never call `update` or `flush` at all: interrupt handlers run in
  atomic mode, so their `forbids` must not contain `atomic`.

For a trait method the same table has one row per *interface*, written by hand:
declaring `Inode::ino` as `forbids = ∅` ("callable under a spin lock") lets (1)-style calls
through a `dyn Inode` pass, and obliges every implementation to have that summary.
A permissive declaration (`forbids = {atomic}`: "may sleep") is permissive for
*implementations* and restrictive for *callers*.

## Surfacing facts to the refinement checker

Effect inference decides *whether* context requirements are met.
The refinement checker needs the consequences *as values*:
that `MISC_MAJOR.get()` returns `Some`, that `Task::current()` returns `Some`.
The bridge is one rule:

> When checking function `f`, assume every fact in `needs(f)`.

Concretely, context facts appear in refinements as uninterpreted predicates
(`ctx::init(o)`, `ctx::task >= Kernel`), and `needs(f)` is added as hypotheses at the start
of `f`'s body. The specification of `Once::get` above then gives `Option<&T>[true]` and the
existing contract of `unwrap` does the rest.

This is sound because (a) the hypotheses are exactly what the effect analysis guarantees at
every call of `f` (they were propagated to all callers and checked at all entry points), and
(b) nothing can falsify them between `f`'s entry and their use.

Condition (b) restricts *which* facts may be assumed this way. It holds for

* **upward-closed facts about monotone state** — `init(X)`, `phase >= p`: no thread,
  the current one included, can undo them;
* **facts fixed for the duration of an entry** — the kind of the current task.

It does *not* hold for a fact that the running thread can end by its own actions.
"The boot phase is not over" (`phase < Running`) is a fact about monotone state, but not an
upward-closed one: the boot thread ends it itself.
"This thread's file table has not been taken" ends when the exit path takes it.
No concurrency is needed to break such a fact — a function that tears down and then
calls a reader does it sequentially — so assuming it for the whole body of every
function that needs it would be unsound.

Facts of this kind are **ordering requirements**: nothing that needs the fact may run
*after* the action that ends it, in the same thread. They are checked as such.
Each has a designated terminator (`finish_boot`, the exit path's `take`), and the rule is:
for every call site of a terminator, no function with the fact in its `needs` is reachable
from the *continuation* of that call — the rest of the calling function, and the rest of
every function up the stack to the entry point. The same instance graph answers this.
Where the kernel can be changed, typestate does it better: the terminator *consumes* a
value that readers need, and the borrow checker enforces the order.
(This rule is designed, not prototyped.)

How is `prim_needs` seeded, that is, how does the analysis know that `f` *relies* on a fact
rather than merely inspects it?
A function that handles `None` gracefully — an early-boot logger that checks whether the
console exists — must not acquire a requirement.
The seed is therefore the *use*: `needs` is seeded where a context-indexed value flows into
a conditional panic contract (`get().unwrap()`), which is a local def-use check on MIR.
The rule is syntactic and over-approximates: a function that unwraps on a path it never
takes still acquires the requirement. Soundness does not depend on this rule. If a seed is missed, the refinement checker has no
hypothesis, and the `unwrap` stays open. The rule must also follow the value through functions that return it (`fn table_opt() -> Option<&'static Table>`).
We prefer that to the alternative of asking the
refinement checker which hypotheses its proofs consumed, because a solver's proof is
neither unique nor stable across versions, and what a function requires of its callers
must not depend on it.

<a id="declared-effects-at-boundaries"></a>

## Declared effects at boundaries

Inferred summaries are whole-program facts. That is their strength, since ordinary
functions carry no annotation, and it has a price that the rest of this book must not
hide. A refinement signature is a declaration: changing a function's body without
changing its signature cannot break a proof elsewhere. An inferred effect is not.
Adding a `Mutex::lock` three levels down changes `forbids` for every transitive caller
and breaks each one that holds a spin lock. Adding a read of a once-initialised global
changes what every entry point above it must provide. The same holds for the inferred
panic effect: one `assert!` in a leaf helper turns all its callers from "will not panic"
to "might panic".

Three consequences follow. Workers on different modules do not compose automatically
where they meet through inferred effects. The context analysis runs on the whole image
for every change. And an unrelated edit in one subsystem can turn another subsystem's
proof red.

The remedy is the one already used for trait methods, applied to ordinary functions:
**declare effects at boundaries and infer below them**. Every `pub` item of a crate, and
of a top-level module of `aster-core`, has a declared panic effect and a declared context
bound. The default declarations are the common case (`no_panic`, needs the initialised
kernel, may sleep), so only exceptions are written. Bodies are checked against their
declaration; callers use the declaration and not the inferred summary. Inference keeps
its role inside a module, where a change and its consequences have one owner.
How many non-default declarations the kernel needs is not known. The prototype's
experience with trait methods is
the only evidence, and it is about a different boundary. There, 31 bounds reduced the flagged sites from 1,285 to 133. Most of the rest wait for a decision
on 21 more interfaces, so we do not know yet where the number of bounds levels off.

## Sub-kinds revisited

**Init-once globals.** Covered directly by `init`.
The typical accessor `fn table() -> &'static Table { TABLE.get().unwrap() }` gets
`needs = {init(TABLE)}`, every caller inherits it, and system call handlers discharge it
because the protocol provides all boot-time facts.
What the analysis adds beyond today's implicit reasoning is the check on the *boot sequence
itself* — that no init function reads a global a later init function sets — and on
*early* entry points such as interrupt handlers registered before initialisation completes.

**Boot-time registration cannot fail.**
`register(&FS).unwrap()` succeeds because the registry is empty of that name at that point.
This is a value fact about boot code, where control flow is a fixed straight line.
The preferred treatment is not to verify it but to *restructure* it: registration during
boot returns a value that the boot code handles (propagating a fatal boot error through one
designated, audited exit), or uses an infallible API available only in the boot phase —
an ordering requirement with `finish_boot` as its terminator, as discussed above.
Either way the many scattered `unwrap`s become one reviewed decision.

**Task context.** Covered by `task`, when the code reaches for the ambient
`Task::current()`.
Where a `ctx: &Context` is already in scope — in all system call handlers — the kernel
should use `ctx.posix_thread` instead, which needs no verification at all
([Catalog](catalog.md)).

**Atomic mode.** Covered by `atomic` with `forbids`. The tool `klint` checks the same property for Rust code in Linux. It infers for each function how it changes
the preemption count and in which range it expects it. The analysis here follows guard values in each frame instead and needs no arithmetic. This works because guards in Rust are
scoped, and its price is the check that no guard escapes.

**`RefCell` borrows.** Covered by `borrow` with `forbids`, per thread-local cell field:
`borrow_mut()` on field `F` forbids a live `Ref`/`RefMut` of `F`.
The same call-site check as for atomic mode applies.
It finds re-entrancy — a callback invoked under a borrow that borrows again — which is how
`RefCell` panics arise in practice.

CPU-local cells need a second rule. The kernel image has several `RefCell`s in CPU-local variables: the timer callbacks, the lists of deferred work, the queue of completed block requests, and the
caches of the two allocators. They are reached with an interrupt guard. One has a documented panic: a timer callback must not register another timer callback, because the list is borrowed while it is
walked. In these cases the cell is identified by its static, a borrow is tracked like any other, and calls that OSTD makes under a borrow forbid that borrow to the callback. An interrupt handler is kept out only if
interrupt guards are dropped in order, as explained above. The prototype has neither rule.

**Thread lifecycle.** "`file_table` is `Some` until the thread exits."
This is an ordering requirement in the sense above, not a stable fact.
The clean solution is typestate at the entry points: the exit path consumes the live
context, so code that needs the file table cannot be reached afterwards.
The alternative is the continuation check, with the exit path's `take` as terminator.

## What is new here, and what is not

Effect systems, typestate, and inferred preemption-count checking are established ideas.
The contribution is the combination tailored to verifying a kernel:

* restricting ghost state to **monotone** and **thread-local** components, and persistent
  assumptions to facts no thread can undo. The restriction itself is known: monotonic
  state in F\* (a predicate that is *witnessed* once and can be *recalled* forever is
  exactly "once initialised, always initialised") and persistent or monotone ghost state
  in Iris are the same idea with proofs. What is specific here is that the facts are
  *inferred* and need no interleaving argument, given the list of nested entries;
* **inferring** requirements as effects over the same instance graph as the panic effect,
  so that ordinary kernel functions carry no context annotations. Inferred "may block" summaries exist in Facebook's Infer, and declared ones in Clang's thread-safety analysis and in the
  interrupt-level annotations of Windows drivers. Specific here are the check that is local to one frame, and the treatment of a registration as a call for monotone facts;
* **declaring** effect bounds on interface traits, which turns the imprecision of dynamic
  dispatch into a short list of checked interface decisions;
* most of all, **feeding** the inferred facts into a modular refinement checker, so that context-dependent
  values (`Option`s returned by `get()` and `current()`) are discharged by the ordinary
  machinery for contracts. This part is not built.

## Prototype evidence

{{#include ../appendix/generated/ctx-summary.md}}

## Limitations

* **Lazy and conditional initialisation.** A global initialised on first use, or only when
  a device is present, is not "initialised after boot". Its readers need either the
  `Option`-handling they should have anyway or a value-level argument.
* **Per-CPU facts.** "This CPU's slot is initialised" is a fact indexed by CPU.
  The model treats a CPU-local cell as one global; a sound treatment needs the index, or
  the invariant "all slots are initialised before any CPU-local code runs" as an axiom
  about the boot sequence.
* **Success-dependent initialisation.** `init()?; X.call_once(..)` initialises `X` only if
  `init` succeeds. The must-analysis is path-insensitive about `Result`s; boot code
  structured as "fail the boot or continue fully initialised" (the boot-fatal exit) makes
  the distinction disappear.
* **Value-dependent requirements** ("needs the table of *this* network namespace") are
  outside the model and fall back to contracts.
* **Function pointers and assembly** are outside the call graph and must be covered by
  declared bounds, like trait objects, or by rows of the nested-entry table.
* **Not prototyped:** the `level`, `task` and `borrow` components, brackets, declared summaries for OSTD, the nested-entry table, bounds on callback
  types and on destructors of trait objects, declared effects on public functions, and
  the conservative treatment of locals with hidden types. The prototype's numbers were
  obtained without them.
* **Configuration.** The image-level analysis is per build configuration.
* The mechanism is not implemented in Flux today. The prototype is a separate compiler
  driver; integrating it is part of the [research agenda](../discussion/research.md).
