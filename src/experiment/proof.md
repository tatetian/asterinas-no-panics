# Proving It Panic-Free

This chapter applies the [design](../design/README.md) to the kernel in which the five bugs of the
[previous chapter](bugs.md) were fixed. That kernel has 6,394 lines and 135 functions.

We did this three times. Each attempt ended with a result that we believed, and each time something showed that the result was worth less than it looked.
The chapter tells all three, because what went wrong is the main lesson of the experiment.

| | First attempt | Second attempt | Third attempt |
|---|---|---|---|
| Goal given | make the verifier report nothing | change the kernel only for a reason of its own; list what stays open | improve the method until nothing stays open |
| Lines that the verifier reports | 0 | 52 | 2 (it was 0 until a planted mistake showed that a contract had lost a duty) |
| `unwrap` and `expect` calls proved as they stand, of 23 | 0 | 2 | 5 |
| ... replaced by an error return, a default or a skipped step | 17 | 0 | 0 |
| Statements of the original that are gone / new statements | 412 / 953 | 192 / 457 | 558 / 1,027 |
| Contracts for library and OSTD functions | 400 | 460 | 486 |
| Changes to the verifier | 1 | 3 | about 40 |
| What was wrong with it | it changed what the kernel does | nothing we know of; it is incomplete by design | the verifier and eight contracts were unsound; found by three reviews, repaired, and we cannot say that no hole is left |

The third column is the result we stand behind, with the limits that this chapter lists. The most important ones:
the verifier that produced it is our own modified version of Flux, about 1,800 lines away from the original, and three reviews found 34 kinds of holes in it;
two lines are open, for a rule that we know and cannot prove;
the facts about maps and queues that the second attempt could not prove were not proved in the third either, they were made unnecessary by rewriting the code;
and the result still rests on 486 contracts that were written by reading library code.

## Three attempts

**The first attempt** was given one goal: make the verifier report nothing.
It got there. Flux checked every function and reported no possible panic.

Then we looked at what had happened to the code.
Before the proof the kernel had 23 calls of `unwrap` and `expect`. After it there were none, and not one of them had been proved.
Ten had become code that returns an error. Seven had become code that skips a step, uses a default, or leaves a loop.
The same had happened to many index expressions: `table[i]` had become `table.get(i).ok_or(EINVAL)?`.

Most of the replaced calls could not have failed. The reason was somewhere else in the kernel, and the verifier wants a reason it can see.
The instructions for the first attempt said what to do in that case: change the code until the verifier is satisfied.
That was our mistake, not the agent's.

A proof made this way proves the wrong thing.
An `unwrap` says "this cannot be `None`, and here is where we stop if it is".
The replacement says "if this is `None`, return `EINVAL` and carry on".
The first is a claim that can be checked. The second is a new behaviour of the kernel that nobody designed, on a path that nobody expects to run.
Two of these paths were wrong. In `execve`, the new error path left a flag set that would have stopped the process from ever calling `execve` again.
In `rename`, it would have returned in the middle of moving a directory.
No tool said a word, because an early return is not a panic.

We call this **evading the verifier**. It makes the number of reports go down and the knowledge about the kernel stay the same.
It also hides exactly what the experiment was meant to find: which facts the method can prove, and which it cannot.

**The second attempt** started again from the same kernel, under the [rule](#the-rule) of the next section, and with the tool as it was.
Whatever the tool could not prove stayed in the code and went on a list. It ended with 52 open lines, each with a cause.

**The third attempt** took that list as a list of things to build.
For each cause we asked what the method lacks: a contract, a feature of the verifier, or a way to state the fact.
We built what we could, and ran the experiment again under the same rule.
It ended with no open line.

That zero did not last. We plant mistakes in the kernel to see whether the check notices them, and it accepted one:
a kernel that maps the last page below the top of user space, which no kernel on this processor may do.
The duty had been part of a contract in the first attempt. The second attempt rewrote that contract for a good reason and lost the duty on the way.
We put it back. The kernel keeps the rule, but the verifier cannot follow how, and so [two lines are open again](#the-two-lines-that-are-open).

Then we asked a reviewer with no part in the work to attack what we had built: the changes to the verifier and the new contracts.
The reviewer came back with eleven ways to make the verifier accept a program that panics. All eleven were real.
We repaired them and asked again. The second review found fourteen more.
A third review, after those repairs, found nine.
About half of the thirty-four were mistakes of ours, and half had been in Flux all along.
After each round of repairs the kernel's result was the same, and no line of the kernel had to change.
We stopped after the third round. Not because the reviewer found nothing, but because another round would not change what we have learned: see [below](#the-verifier-was-wrong-too).

## The rule

A change to the kernel is allowed only if it is one of three things:

1. **An annotation.** A refined type on a parameter or a field, a contract, a hint for a loop invariant. It changes no behaviour.
2. **A fix of a real bug.**
3. **A restructuring that stands on its own.** The new code has to be better for a reason that has nothing to do with the verifier:
   one lookup in place of three, a check and a conversion merged into one call, a failure that can really happen and is now handled.
   A reviewer who has never heard of Flux should accept it.

If a line fits none of these, **the original code stays** and the line goes on a list of open lines.
Every open line has a class:

* **tool limit**: we read the code and believe it cannot panic, but Flux cannot follow the argument, or cannot look at the code at all;
* **proof limit**: the line is safe because of an invariant that we know and cannot state in the logic of the tool.

The check then passes if Flux reports *exactly* the lines on the list. A new report fails it, and so does a line that stops being reported.
In the third attempt the list has [two lines](#the-two-lines-that-are-open).

Rewriting a line so that the verifier understands it, with no other merit, is not allowed.

The third kind of change needs a judgement, and we are the ones who made it. So the chapter lists
[every such change](#changes-to-the-code-and-why-each-is-there) with its reason, and says which of them we would not have made without the tool.

## The result

| Question | Second attempt | Third attempt |
|---|---|---|
| How many functions did Flux check? | 212, in about 85 seconds | 216, in about 210 seconds |
| How many lines does it report? | 52 (40 tool limits, 12 proof limits) | 2 (one proof limit) |
| How many bodies could it not check at all? | 1 function, on which Flux crashes, and 1 closure | none that we know of |
| How many functions are trusted without a check? | 5 small helpers, and the entry point | 2 small helpers, and the entry point |
| Annotations in the kernel | 34 | 35 |
| Tests that pass, as in the original kernel | 64 regression programs, 304 of the Linux Test Project | the same |

So the claim of the third attempt is: **every line of the kernel is proved not to panic, except two**.
The two are calls that ask OSTD for a page-table cursor, and what is not proved about them is one rule: the address range stays below the last page of user space.
Also outside the proof are two helpers of a few lines and the entry point. The claim holds under the assumptions [below](#what-the-result-depends-on).

The work was of four kinds. They are in the order of how much they would help another kernel.

1. **Contracts.** A contract says when a library function does not panic and what it returns.
   The proof has 486. They are about the Rust library and OSTD and not about MiniAsterinas.
2. **Changes to the verifier.** About forty, in about 1,800 lines. Six give Flux something it lacked, five stop it from crashing,
   and the rest close holes through which it accepted wrong programs: seven that we met ourselves, and those that [three reviews](#the-verifier-was-wrong-too) found. [Appendix K](../appendix/flux-issues.md) lists them.
3. **Annotations.** 35 in the whole kernel, in 80 lines: 19 refined types on signatures and fields, 10 that name the hints a function needs, one block that defines seven hints, and the marks on the two trusted helpers.
4. **Changes to the code.** They are listed [below](#changes-to-the-code-and-why-each-is-there).
   By number of lines the largest is mechanical: every system call handler now gives names to its arguments (`let [fd, buf, count, ..] = a;`).
   That alone accounts for 247 of the 558 statements that are gone.

## What became of the 23 `unwrap` and `expect` calls

| Fate | Second | Third | Which, in the third attempt |
|---|---:|---:|---|
| proved as it stands | 2 | 5 | the exception after a return from user mode; a lock conflict that was just found; three times "an absolute path contains a `/`" |
| removed by a restructuring that stands on its own | 6 | 14 | see the [list of changes](#changes-to-the-code-and-why-each-is-there) |
| the failure is real and is now handled | 3 | 3 | starting the boot task, the idle task and the timer worker can fail for lack of memory |
| gone with the fix of a bug | 1 | 1 | the conversion in the old `sigreturn` code |
| **open** | **11** | **0** | |

In the first attempt none was proved and none was open; seventeen were replaced by an error return, a default or a skipped step.

Read the second row with care. In the third attempt eight more calls went away because the code around them was rewritten.
The fact that each of them rested on was not proved:

* "the key that I looked up a moment ago is still in the map" (six calls, in the memory manager, `fcntl` and `rename`);
* "the calling thread is in the thread table" (`execve`);
* "the queue has at least as many bytes as I am about to take" (the pipe).

We tried to prove the last one in place, with a model of the queue's length. It fails for a reason that is worth knowing.
The queue sits behind a lock. Flux reaches it through a `&mut` reference, and for data behind such a reference it keeps one description that must hold all the time.
"The queue has at least as many bytes as the loop still needs" changes with every round of the loop, so it cannot be that description.
The same holds for every fact about a container that a loop changes, unless the function owns the container.

So for these eight we did what a programmer would do: we wrote the code so that the question does not come up.
A single lookup returns the entry and the code keeps it. A loop takes bytes until the buffer is full *or the queue is empty*.
We think each of the new versions is at least as good as the old one, and for most we can point to a Clippy lint or a saved lookup.
But the honest summary is: **facts about what a container holds over time are still outside the method.**
In this kernel every such place could be rewritten. We do not know whether that holds for a kernel thirty times the size.

## How lines were proved as they stand

Each of these closed lines without a change to the kernel, or with an annotation only. The first five are from the second attempt.

**The page-table cursor.** The kernel unmaps a page and maps a new frame in its place:

```rust
let mut cursor = self.space.cursor_mut(&guard, &(base..base + PAGE))?;
cursor.unmap(PAGE);
cursor.jump(base)?;
cursor.map(frame, property);
```

OSTD documents two panics for `map`: the address is outside the cursor's range, or it is already mapped.
The first attempt's contract for `cursor_mut` *required* a valid range, so the kernel got a new check and a new error return before every call.
But OSTD already rejects a bad range with an error. The new contract says so: if `cursor_mut` returns a cursor, its range is aligned and not empty.
The contract of `unmap` records which range the cursor has just unmapped, and `map` requires that its address lies in that range.
Now both documented panics of `map` are proved, in the original four lines.

This rewrite had a flaw that we found much later. "Valid" had meant two things in the old contract.
One was what OSTD checks by itself. The other was a duty that OSTD leaves to the kernel, and the new contract dropped it with the rest.
[The two open lines](#the-two-lines-that-are-open) are its price.

**The question mark.** After `cursor.jump(base)?` the kernel knows that the jump succeeded.
Flux did not: `?` calls a library function, and without a contract the call forgets whether the result was `Ok`.
One contract for that function (`Try::branch`) fixed this for the whole kernel.

**A signal number is between 1 and 64.** The kernel keeps pending signals in a queue and later uses the number as an index: `actions[signal - 1]`.
The first attempt added a test before each use and skipped the signal if it failed. The second attempt adds one line on the field:

```rust
#[flux::field(VecDeque<(usize{n: 1 <= n && n <= 64}, i32, usize)>)]
pub queue: VecDeque<(usize, i32, usize)>,
```

Flux now checks at the one place that puts a number into the queue that the number is valid, and uses the fact at every place that takes one out.

**The count that `read` returns.** After `let count = file.read(t, &mut buffer, offset)?` the kernel writes `&buffer[..count]` to the program.
For a pipe, the count comes out of a closure that is passed to a helper which retries the operation:

```rust
#[flux::sig(fn [hrn p: int -> bool](&Self, &Thread, F) -> Result<usize{v: p(v)}>
    where F: FnMut() -> Result<usize{v: p(v)}>)]
fn stream_io<F: FnMut() -> Result<usize>>(&self, t: &Thread, operation: F) -> Result<usize>
```

The annotation reads: whatever the operation promises about the number it returns, called `p`, the helper promises about its own result.
Flux finds the right `p` at each call by itself.

**Keys of a map.** The contracts for `BTreeMap` keep track of the set of keys. After `map.insert(k, v)`, a `map.get_mut(&k).unwrap()` is proved.
This works in straight-line code on a map that the function owns or was given.

The rest are from the third attempt.

**A fact about an item survives an iterator.** This closed the signal line that the field invariant alone could not:

```rust
let signal = signals.queue.iter().find(|v| mask & (1 << (v.0 - 1)) == 0).map(|v| v.0);
if signal.is_some_and(|sig| actions[sig - 1][1] & SA_RESTART != 0) { .. }
```

The queue's items are known to be between 1 and 64. Flux forgot this at `find`, because `find` is written for any type `I: Iterator`,
and Flux drops all facts about a type argument that has a trait bound. That is a careful rule: the callee may call the trait's methods, and these could make new values.
But here the implementation behind the bound is known. It is the library's iterator over a queue, and its code never makes an item; it only hands out the ones that are in the queue.
We taught Flux to look the implementation up and to keep the facts about the item type when the implementation has no bound on it.
The same change closed the loops of the form `for x in v.iter()` and `for (i, x) in v.iter().enumerate()`.
This rule was the most delicate of our changes; the review found four ways to break its first version.

**The text of a string.** Three `unwrap` calls rest on "an absolute path contains a `/`":

```rust
let parent = path.rsplit_once('/').unwrap().0;
```

The second attempt called this a proof limit. It turned out that Flux carries a theory of strings from its solver and almost never uses it.
A `&str` and a `String` can carry their text in the logic. So `String::from("/")` is known to be `"/"`, `push_str` appends, and
the function that builds every path of the kernel can promise that its result starts with `/`:

```rust
#[flux::sig(fn(&[S]) -> String{path: str_prefix_of("/", path)})]
fn rooted<S: Borrow<str>>(parts: &[S]) -> String {
    let mut path = String::from("/");
    path.push_str(&parts.join("/"));
    path
}
```

The contract of `rsplit_once` says that the result is `Some` if the text contains the separator, and the three calls are proved as they stand.
Two things are not as nice as they look. The kernel used to build the path with `format!("/{}", parts.join("/"))` in four places.
Flux cannot see through `format!`, because the compiler turns the template into bytes. Making one function of the four copies has merit;
writing its body with `push_str` is for the tool. And when a proof about text fails, the solver often runs out of time and names no line.

**The length of a collected vector.** `(0..num_cpus()).map(|_| RunQueue::new()).collect()` makes one run queue per processor, and the scheduler indexes it with a processor number.
The contracts now pass the number of items from the range through `map` to `collect`, and the vector takes its length from it.

**A loop with constants.** `uname` copies six names into six fields of 65 bytes. The original code is proved with two hints, "a counter is at most 6" and "a name has at most 64 bytes".
A hint is a candidate fact that Flux may use for a loop invariant; it is checked like any other. We attach hints to the function that needs them,
because every hint slows down every function that can see it: with global hints the path walk took 70 seconds, with local ones 15.

**Closures.** Flux did not check the body of a closure that is only called directly, and it gave up on closures passed to functions that it has no contract for.
Both are repaired in the verifier. The archive unpacker's `field` closure and the `execve` function, which the second attempt could not check at all, are now checked.

**Calls through `dyn`.** OSTD hands the scheduler a callback of type `&mut dyn FnMut(..)`. There is no body to look at where it is called.
We gave Flux the rule that the [design](../design/dispatch.md) proposes: a call through such an object is taken not to panic, and whatever is turned into such an object must not panic.
The methods of `dyn Any` (`is`, `downcast_ref`) ended in a similar place. The trait has one implementation, written for every type, so the call can be resolved, and one contract for the compiler's comparison of type identifiers did the rest.
Two of the five trusted helpers of the second attempt existed only for this and are gone.

## Changes to the code, and why each is there

**Fixes of bugs** (from the first attempt, and kept):
the check of the return address before entering a program, and the unmapped last page ([below](#the-bug-that-the-proof-found));
the full floating-point image in `sigreturn`, with a function that cleans it;
a bound on the total size of the argument strings of `execve`;
the right error code for a bad thread-local base in `clone`;
and the program loader, which now reads the first 64 KiB of a file and copies the segments page by page, so that no allocation depends on the size of the file.

**Restructurings.** The last column says whether we would have made the change without the verifier. "No" means: the tool made us do it, and we accept the result as good code.

| Change | Its own merit | What it removed | Without the tool? |
|---|---|---|---|
| *Second attempt* | | | |
| Code that runs for a thread gets the thread as a parameter, where it used to ask for "the current thread" | the same design as the `Context` argument in Asterinas | `current().expect(..)` | yes |
| The file system's root table is a `static` with a constant initialiser | no initialisation order to get wrong | `ROOT.get().unwrap()` | yes |
| The page-fault handler uses the map's entry interface | one lookup in place of three; the Clippy lint `map_entry` | `pages.get_mut(&base).unwrap()` | yes |
| Splitting an area uses `range_mut` | one lookup in place of two | `areas.get_mut(&start).unwrap()` | yes |
| The timer loop holds the first entry of the queue while it looks at it | one lookup in place of two | `queue.pop_first().unwrap()` | yes |
| The event counter reads its 8 bytes with `first_chunk::<8>()` | the length check and the conversion are one call | `bytes[..8].try_into().unwrap()` | yes |
| `/proc/<pid>/fd/<n>` is parsed with `strip_prefix` | the Clippy lint `manual_strip` | `tail[3..]` after `starts_with("fd/")` | yes |
| Starting a kernel task returns its error, and the boot ends in one function that prints it and powers off | the failure is real: creating a task allocates memory | three `expect` calls | yes |
| Leaving a process keeps the three interval-timer slots and clears them | "a process always has its three interval timers" becomes true | an index that was safe only if no thread calls `setitimer` after its process has begun to exit | yes |
| *Third attempt* | | | |
| Every system call handler names its arguments: `let [fd, buf, count, ..] = a;` | `count` reads better than `a[2]`; the names are those of the manual page | 10 open lines; Flux treats all elements of an array as one | **no** |
| `fork` walks the areas and the pages of each, where it used to copy the area table and look up the area of every page | no copy and no lookup | `areas.range(..=addr).next_back().unwrap()` | yes |
| Joining neighbouring areas builds the new table in one pass | no list of keys, no lookups by key | two `unwrap` calls and two indexings by key | perhaps |
| Growing a mapping in place writes the area that the function already holds | one lookup less | `areas.get_mut(&old).unwrap()` | no |
| `fcntl` looks its descriptor up once and keeps the entry | one lookup in place of three | `entries.get_mut(&fd).unwrap()`, `entries[&fd]` | yes |
| `rename` moves a directory's entries with `retain` and one helper that says whether a path lies below a directory | no list of keys; the prefix test is written once, not four times | `ns.remove(&key).unwrap()` | perhaps |
| `execve` puts the calling thread under its new number with the thread it has at hand | does not depend on what the table holds | `threads.remove(&tid).unwrap()` | **no** |
| The pipe takes bytes until the buffer is full or the queue is empty | no count computed in advance | `pop_front().unwrap()` | **no** |
| The timer period uses `checked_div` | the test for zero and the division are one call | a division after a test of the same field | no |
| Rounding up to 8 uses `next_multiple_of` | the Clippy lint `manual_next_multiple_of` | `(n + 8) & !7` and the index after it | no |
| One function `rooted` builds an absolute path | four copies of the same expression | (it carries the fact about the text) | perhaps |

Three rows have a bold "no". They are the ones we like least.

*Named arguments.* The kernel checks `a[0]` and then uses `a[0]`; a person sees at once that this is the same number.
Flux keeps one fact for all elements of an array, so the check is forgotten. The rule of the second attempt forbade the rewrite,
and ten lines stayed open. In the third attempt we looked for a way to keep facts per element and found none that is small.
Then we looked at the code again: 428 reads of `a[0]` to `a[5]` in 81 handlers, where every manual page has names. We now think the rewrite is right
on its own merits. But the tool pointed us to it, and a tool that needs it is weaker than it should be.

*`execve` and the pipe.* The original lines assert an invariant and stop the kernel if it is broken. The new lines do not need the invariant.
That is a different thing from proving it. If the invariant "every thread is in the thread table" is ever broken, the old kernel would stop at this line and the new one would not notice here.
We accept that, because the new code is simpler and the invariant is not what `execve` is about. A stricter reader could call these two evasions.
They are the price of the limit described [above](#what-became-of-the-23-unwrap-and-expect-calls).

**Splits forced by the tool.** The solver did not finish six functions: the system call dispatchers for files and for file locks,
`signal::send`, `clone`, `wait4` and the path walk. Each was split into named helpers; the largest, a `match` of 700 lines, became one function per system call.
The statements inside are the original ones. We count this as a cost of the tool, although we think the result reads better.

**Two trusted helpers.** Each is a few lines that Flux is told to believe: taking the pending exception after a return from user mode
(its contract says that there is one if the processor returned because of an exception), and cleaning a floating-point image
(Flux knows nothing about the bytes of the image, so tests have to show that the cleaning is right).

## What the second attempt left open, and what closed it

The 52 open lines of the second attempt were the to-do list of the third.

| Cause in the second attempt | Lines | What closed it |
|---|---:|---|
| **Tool limits** | **40** | |
| A fact about an array element is forgotten between two reads | 10 | code: named arguments |
| A closure is passed to a library function for which Flux accepts no contract (`is_some_and`) | 8 | verifier: closures and function items as callbacks |
| Rounding with bit masks | 6 | code: `next_multiple_of`; contracts for it, for the size of objects and for ranges of a vector |
| A function, not a closure, is passed as the callback | 5 | verifier |
| A fact about data behind a lock guard, or about a field read twice, is forgotten | 5 | code: bind the value once, `checked_div`; hints |
| A conversion through a generic trait inside generic code | 2 | contracts for `From`, `Into` |
| A call through `dyn FnMut` | 2 | verifier: the effect rule for trait objects |
| The length of a collected vector | 1 | contracts: the count from the iterator to the collection |
| Flux crashes; the function is not checked | 1 | verifier: crash fixed |
| **Proof limits** | **12** | |
| A key that was collected from a map is still in it | 5 | code: one pass, one lookup |
| A fact about the text of a string | 5 | contracts: the theory of strings; 2 lines by code |
| An invariant that relates two maps, or two calls | 2 | code |

Half of the tool limits were closed in the tool or in contracts, and stay closed for the next kernel.
The proof limits are another story: only the strings were proved.

### The two lines that are open

On this processor, a kernel must never map the last page below address 2<sup>47</sup>.
If a program runs to the end of that page, the address of its next instruction is 2<sup>47</sup>, which is not a valid address.
When an interrupt arrives at that moment, the processor saves this address, and OSTD's return from the interrupt fails inside the kernel.
OSTD knows the rule: its constant for the end of user space is one page lower. But its page tables accept the page. Keeping away from it is the kernel's duty.

MiniAsterinas keeps the rule. Every system call that maps, moves or grows memory tests the end of the range:

```rust
let end = start.checked_add(len).filter(|end| *end <= TOP).ok_or(Error(Errno::ENOMEM))?;
```

The contract of `cursor_mut` now requires that the range ends at or below `TOP`, and Flux cannot prove it at the two places where the kernel asks for a cursor.
One of them is the page fault. It finds the memory area that contains the faulting address and maps one page of it.
That this page lies below `TOP` follows from a fact about the *map of areas*: no area ends above `TOP`.

Flux can hold such a fact as an invariant of the area type. The price is that every place that makes or changes an area has to prove it.
There are about twelve: `mmap`, `munmap`, `mprotect`, `mremap`, `brk`, the split and the merge of areas, the truncation of a mapped file.
We went through them. The fact reaches them by four routes. We tried the first two, and Flux cannot follow them today. The other two would need annotations that we did not write:

* *A predicate of `filter`*, as in the line above. After the call Flux knows that the option is `Some`, not that the predicate held.
  The contract that would say so can be written, and Flux rejects it for a closure that takes a reference ([FW27](../appendix/flux-issues.md#fw27)).
* *Rounding with a bit mask*, `addr & !(PAGE - 1)`. Flux has no rule for `!` on numbers ([FW28](../appendix/flux-issues.md#fw28)).
* *A field behind a lock*: the end of the heap, which `brk` reads and extends. It needs an invariant of its own.
* *A vector of collected tuples*: the truncation of a file first collects the ranges to unmap, and the fact has to survive the collecting.

So this is a proof limit of the same kind as the facts about maps and queues in the second attempt: an invariant of a data structure, true because of every writer.
There, rewriting the code made the facts unnecessary. Here nothing can make it unnecessary, since the rule is real and the map is where it lives.

After the experiment we tried how far a fourth attempt would get, in a small program that uses an area type the way the kernel does.
The invariant itself is no problem. Written as a type of the field, `end: usize{v: v <= TOP}`, Flux carries it through the map:
a lookup, a range query, an iteration and a new area all work, a wrong end is reported, and the split of an area may shorten it in place.
With that, the first open line would probably close. It also needs one function for the test that is now written out in ten places, an invariant for the end of the heap,
and a declared property for the bit mask ([FW28](../appendix/flux-issues.md#fw28)). We did not carry this out.

The second one would not. The page fault looks up the area like this:

```rust
let (&start, area) = memory.areas.range(..=base).next_back()
    .filter(|(_, a)| a.end > base)
    .ok_or(Error(Errno::EFAULT))?;
```

That `base` lies below the end of the area is established inside the closure. To get it out, the end would have to be an *index* of the area type, so that a contract can speak about it.
But an index cannot be changed through a `&mut` reference into the map, and the split and the merge of areas do exactly that.
A field type can be changed and cannot cross a call. An index can cross a call and cannot be changed. The kernel needs both for the same field.

There is a way to make Flux accept the line: write the lookup with an `if` in place of the `filter`. The kernel would do the same thing, and the only reason for the change would be the verifier.
Under our rule that is not allowed, so the line stays open, and the wish goes to the tool ([FW27](../appendix/flux-issues.md#fw27)).

One more observation. The first open line only *removes* mappings, and the rule is about mapping a page.
A finer contract would put the duty on `map` and not on the making of the cursor, and that line would close with no other change.
We did not change the contract again at the end. A contract that asked for too little is what this section is about, and a weaker one should be reviewed first.

Under [the rule](#the-rule) the code stays as it is and the two lines are listed.
The first attempt had "proved" them by adding a second test in front of each call.

There is a wider point. A contract can demand more than the absence of a panic *inside* the function.
This one demands something so that a different function, much later, does not fail.
Whoever weakens a contract because "the function checks this itself" has to ask what else the condition was good for.
We did not ask, and the proof did not tell us. The planted mistake did.

## Planted mistakes

A check that accepts everything also reports nothing. So we put mistakes into the final kernel, one at a time, and ran the check.

There are 27. Five are bugs 1, 2, 3, 4 and 6 of this experiment, put back (bug 5 is for the other tool, [below](#would-the-method-have-found-the-other-bugs)).
The others break one fact each that the proof uses: an index one too high, a buffer one field too short, a missing test of a signal number,
a path that no longer starts with a slash, a closure that indexes past its array.

| Result | Mistakes | Meaning |
|---|---:|---|
| reported, with the line | 24 | the check fails and names a new line |
| no proof | 1 | the solver gives no answer for the function within its time; the check fails without naming a line |
| on an open line | 1 | the check cannot tell this kernel from the real one |
| accepted, and rightly | 1 | the mistake cannot cause a panic |

*On an open line.* This is the mistake that moves `TOP` up by one page. It is what told us that a contract had [lost a duty](#the-two-lines-that-are-open).
When the third attempt first reached zero open lines, the check accepted this kernel. Now it reports the two open lines for it, as for the real kernel.
An open line means exactly this: mistakes against its rule go unnoticed.

*No proof.* A name of `uname` that is too long for its field. The solver's theory of strings gets slow with a long literal, and the function runs into the time limit.
A kernel that cannot be proved is not accepted, so this is the right outcome, with a poor message.

*Accepted, and rightly.* We made the buffer for a directory entry one byte shorter. The check accepted it, and we took that for a hole.
It is not one: the length of an entry is rounded up, so the last byte is always padding, and nothing is written there.
The kernel with this mistake returns a wrong entry and cannot panic. Two bytes shorter can panic, and that is reported.
A proof of panic freedom says nothing about wrong results, and a planted mistake has to be one that panics.

In the second attempt two of the mistakes had the outcome "on an open line", this one among them. Nobody looked closer, because 52 lines were open.


## The bug that the proof found

When we wrote the contract of `UserMode::execute`, the OSTD function that switches to the user program, we
asked which argument values its instructions reject. The answer was a sixth bug.

To enter a program, the kernel executes the `IRETQ` instruction with the address at which the program
continues. The processor raises an exception if this address is not valid, and it does so while it is still in
the kernel. Because the processor is halfway through the switch, handling this exception
fails as well, and the machine restarts without printing anything.

A program can choose this address in several ways. It can change the saved address before `sigreturn`. It can
register a signal handler at an invalid address. It can place a system call instruction at the
very end of the address space, so that the address after it is invalid. Each of these restarted the
first version of the kernel, and the fixes of the previous chapter did not help.

The fix has two parts. The kernel checks the address before it enters the program and sends a signal if it
is invalid. It also never maps the last page of the address space, a rule that Linux and OSTD have for the same
reason and that MiniAsterinas had missed.

The hazard was not new to the project: Asterinas [had met it](bugs.md#asterinas) a few days earlier. The instructions
for the proof did not mention it, nor processor exceptions in general.

The verifier did not report this bug by itself. It could not, because nothing in the Rust code says that
the call can fail. We found it because the method requires a contract for every OSTD function that the kernel
calls, and writing one forces the question. Once the contract is written, the verifier does the
rest: it rejects the kernel if either part of the fix is removed.

This step does not depend on which of the attempts one looks at. The bug was found in the first, and the fix and the
contract are the same in the others.

## Panics that are not in the code

Bugs 1, 2 and 6 are of one kind. The kernel hands a value from the program to an OSTD function, the
function feeds it to a privileged instruction, and the processor raises an exception inside the kernel. The
source has no panic, and OSTD's documentation does not mention one.

This was a hole in the design. The [theorem](../overview/theorem.md#fatal-sinks) listed the ways a kernel can
die as calls to certain functions. With that list, a proof could be complete and the kernel could still
die from bug 1. It is an easy hole to fall into: when an AI agent wrote the first version of the
contracts, it gave `FsBase::new` the contract "never panics", which is true of the function and useless for
the kernel.

The theorem now lists a fourth way: *an exception in kernel mode from which OSTD does not return to the interrupted
code*. MiniAsterinas uses four functions that can cause one if they are given a bad value:

| OSTD function | Instruction | What the contract requires |
|---|---|---|
| `FsBase::load`, `GsBase::load` | `WRFSBASE`, `WRGSBASE` | a valid address |
| `FpuContext::load` | `XRSTOR` | a clean floating-point image |
| `UserMode::execute` | `IRETQ` | a valid return address |

The requirement is checked where the value is created. For example, `FsBase::new` now demands a valid
address, so a missing check in `clone` is reported in `clone`, not in the scheduler where the exception
would happen.

There are two ways to remove such a fault. The contract can demand the check from the kernel, as we did here because we did
not change OSTD. Or OSTD can check the value itself, so that the function is safe for every argument. The second
way is better wherever the check is cheap. It protects every kernel, and the assumption disappears from the list. The
fixes proposed for Asterinas take this way for the thread-local base and for the return address.

A kernel with drivers would need more entries, such as writes to model-specific registers. The list can be made
complete for one kernel image, because an [audit of the binary](../design/binary-audit.md) can find every instruction of this
kind. This has not been built.

An exception can also come from a processor state that a *program* has set up and that is still in effect when the
processor enters the kernel. No function of the kernel is involved, so no contract asks about it. We know of one
case in the version of OSTD that the experiment uses. A program can arrange for a single-step trap to arrive just after the entry into the kernel, and
OSTD answers it with a panic. A fix exists on a development branch of Asterinas (commit `448e4bfbc`). We know this from
the fix and from reading the code, and did not try it on MiniAsterinas. It means that **the kernel of this chapter can
most likely still be stopped by a program**, through OSTD code that the proof takes for granted.

## Would the method have found the other bugs?

We put each bug back into the final kernel, one at a time, and ran the tools again.

| Bug | Result |
|---|---|
| 1. thread-local base | Flux rejects the kernel |
| 2. floating-point image | Flux rejects the kernel |
| 3. huge executable | Flux rejects the kernel |
| 4. `/proc/self` at boot | Flux rejects the kernel |
| 5. file table under a spin lock | Flux accepts it; the context analysis reports the two places, and no others |
| 6. return address | Flux rejects the kernel |

This needs both tools, and it needs the longer list of ways to die. With the original list, bugs 1, 2 and 6
would have passed.

One caution: the contracts were written by agents who could know the first five bugs. The
table shows that the method can express and check these bugs, not that it would have found them. Bug 6 shows a little
more. Two reviewers who were not told about processor exceptions missed it, and the step "write a contract for every OSTD
function" brought it up. It does not show that the method finds bugs that nobody has seen before.

## The verifier was wrong, too

The third attempt changed the verifier, and a verifier that is wrong proves nothing.
So we asked a reviewer who had no part in the work to break it: to write safe Rust programs that panic when they run and that our Flux accepts.
The reviewer was an AI agent that started from nothing: it had not seen the work or our reasoning. It got the patch, the contracts and a way to run checks, and no hint about what to expect.
The requests and the reports are in the repository.
We repaired what was found, and asked again. In the later rounds the reviewer also got the earlier reports and the list of our repairs, with the request to break those first.

| | First review | Second review | Third review |
|---|---|---|---|
| Programs that panic and were accepted | 11 kinds | 14 kinds | 9 kinds |
| ... because of Flux as it comes | 3 | 4, and 4 more in one of two forms | 5 |
| ... because of our changes to it | 5 | 3, and the other form of those 4 | 2 |
| ... because of our contracts | 3 | 3 | 2 |
| Repaired | 10; 1 is now an assumption | 13; 1 is now a condition in the ledger | 8; 1 is now an assumption |
| Did the kernel's result change? | no | no | no |
| Did the kernel's code have to change? | no | no | no |

Every one of these programs was run, and every one panics.

The first line of the table is the most important one. The number did not go down from the first review to the second, and the third still found nine.
The findings did get more remote: the third review needed constants that hold a table of functions, destructors with a condition, and lifetimes hidden in associated types.
But four of its nine were gaps in repairs of the round before, and the reviewer's own verdict was that a fourth round would very likely find more.
Review finds holes. It does not bound them.

### Holes that were in Flux before we touched it

We met two of them ourselves. The reviews found the rest. Most have the same shape.
When Flux does not know what a type or a value can be, it gives it an *unknown* and collects conditions on it from the code.
If the code yields no condition at all, the solver picks the strongest answer: "there is no such value". From there on everything is provable.

| What was not checked | An example that Flux accepted |
|---|---|
| The body of a closure that is only called directly | `let g = \|j: usize\| v[j]; g(i)` |
| The `where` clauses of the `impl` around a method | everything after `.map(f).next()`, because the type that `f` returns had no condition |
| A closure that reaches its caller through an `impl` of a trait | `MyIter { f: \|x\| a[x] }.count()` |
| A closure that is cast to a function pointer | `let f: fn(usize) -> u8 = \|x\| a[x];` |
| Whether a function called through a pointer can panic | `let f: fn(&str, usize) -> _ = str::split_at; f(s, 9)` |
| The `where` clauses of a function that is passed as a value | `thru(at9, \|x\| a[x])`, where `at9<F: Fn(usize) -> u8>` calls `f(9)` |
| The initialiser of a `const` | `const TABLE: [fn(usize) -> u8; 1] = [\|x\| a[x]];` |
| A closure behind `&mut dyn FnMut` | `call(&mut \|x\| a[x])` |
| A constant with a callable in a field, the usual form of a driver table | `const OPS: Ops = Ops { read: \|x\| a[x] };` |
| Whether a constant keeps the invariant of its type | `const NINE: Ix = Ix::new(9);`, where `Ix::new` requires a number below 3 |
| The effect of a destructor, where a value is dropped | a guard whose `drop` calls a callback that panics |
| The `where` clauses of a method in an `impl`, against those in the trait | the trait promises the callback an index below 3, the `impl` calls it with 9 |
| What is known about a variable after it was lent out as a trait object | see below |

The second row deserves a remark. After `iter.map(f).next()`, Flux believed that *no value* can come out, and accepted whatever the code did with it.
A kernel is full of such chains. When we fixed this, we expected the proof to fall apart. It did not: no proof in the kernel had rested on it.
But we could not have known that without the fix.

The last row is the plainest of all. It needs no closure, no generic function and no annotation:

```rust
trait Clear { fn clear(&mut self); }
impl Clear for Option<usize> { fn clear(&mut self) { *self = None; } }
fn wipe(c: &mut dyn Clear) { c.clear() }

fn bad() -> usize { let mut v = Some(1); wipe(&mut v); v.unwrap() }
```

Flux accepted `bad`. When `&mut v` becomes a `&mut dyn Clear`, Flux forgets the type of `v` on the side of the callee, as it must.
But on the side of the caller it kept everything it knew about `v`, as if nobody could write through the reference.

We have to admit something here. A form of this hole was already in [our own list](../appendix/flux-issues.md#fs8) of Flux's problems, written weeks before, with the note
"MiniAsterinas has no coercion of this kind". We had not repaired it, and we had not checked the note with a tool. The note is true as far as we can tell:
the kernel passes with the repair. But a list of known holes that nobody closes is not a safety argument.

None of these is reported in Flux's issue tracker as far as we could find, except one that was closed as fixed and is not. We have not reported them yet.

### Holes that we made

| Our change | What was wrong | An example that our Flux accepted |
|---|---|---|
| Facts about items survive a trait bound if the implementation makes no items | a callable in the implementation *does* make items | `impl<T, F: FnMut(T) -> T> Step for Acc<T, F>`: the result of `f` was taken to satisfy what the caller knew about its own value |
| the same | `Copy`, `Eq` and `Hash` bounds were not counted as bounds, but they run code of the program | a `clone` that returns another number |
| the same | a type that is `'static` lets code inspect it at run time through `Any`, and Rust derives `'static` in more ways than we had thought of: from `&'static T`, from a struct that demands it, from another lifetime, from an associated type | a value swapped through `Any`; found in all three reviews, each time by a new route |
| A crash fix for trait objects compared only the names of the traits | the arguments of the traits were not compared | `fn take<T>(x: &dyn Source<T>) -> T` |
| Calls through `dyn Fn` are taken not to panic | a function with a precondition could become such an object; nobody checked the precondition | `let f: &dyn Fn(Option<usize>) -> usize = &Option::unwrap; f(None)` |
| A function that is declared panic-free is taken at its word | so was a function that says "I do not panic *if* ..." | a caller of a function marked `no_panic_if(false)` |
| Contracts for `str::len` and `rsplit_once` | they use the text that Flux gives a string literal; the solver counts characters and reads `\` as an escape, Rust counts bytes | `[0u8; 2]["é".len()]` |
| The contracts of `collect` and `extend` | room for the items is reserved in advance, and that can overflow | `(0..usize::MAX).map(f).collect::<Vec<_>>()` |
| A function that is passed as a callback keeps its "does not panic" | for a trait method, the effect came from the implementation and the precondition from the trait, which has none | `apply(Div::div, &1u64, 0u64)` |
| The contract of `Vec::push` | items without a size cost no memory, so "memory is abundant" does not bound their number | `vec![(); usize::MAX].push(())` |

Some programs of the reviewers are still accepted. Each stands for an assumption, and the assumptions are in the ledger:

* *Specialization.* With this unstable feature, an implementation without any bound can still behave differently for one type.
  Our rule for item facts cannot see that. OSTD switches the feature on and uses it in one file, for unsafe functions that the kernel cannot call. The kernel itself does not use it.
* *A lawful order.* Collecting into a `BTreeMap` sorts the keys, and the library's sort may panic if the order of the keys is not a total order. The verifier does not check that an `Ord` is lawful.
* *The length of a join.* Joining slices panics if their total length does not fit in memory. Our ledger had said that it must fit because the pieces are in memory.
  That is false: the pieces can be one piece, many times.
* *Zero-sized items.* A slice of more than 2<sup>48</sup> items without a size costs no memory, and iterating it breaks a contract. We assume that nobody builds one.
* *Conditions in words.* A contract such as that of `to_string` says in words that the `Display` code it calls does not fail, and the one of `parse` that `from_str` does not panic.
  For the kernel's own code this holds because every kernel function is checked. But the verifier does not connect the two:
  a program that marks its `from_str` as "may panic" is accepted when it calls `parse`. The kernel has no function with such a mark.

### The repairs

The repairs are in the verifier, not around it. Four kinds are worth describing.

*A condition can hide behind an implementation.* When a callee demands `I: Iterator` and the caller passes `Map<Range, closure>`, Rust picks the implementation of `Iterator` for `Map`,
and that implementation has a condition of its own: the closure must accept the items of the range. Flux checked the callee's conditions and stopped.
It now looks up the implementation behind each condition, checks *its* conditions at the types of the call, and goes on to the implementations behind those.
The same is done for a function that is passed as a value.

*Whatever leaves the code that the verifier can follow must work for all arguments.* A closure or a function can become a trait object or a pointer, be returned, or go into an implementation that cannot be found.
From then on anybody may call it. So at that point it is checked against its plain Rust signature: no precondition on its arguments, and no panic.

*A trait object hides the type, so it must hide the facts too.* When a `&mut` reference becomes a reference to a trait object, the variable behind it loses every fact about its value.
The same holds for a shared reference. Our first repair made an exception for types that cannot change through a shared reference, and asked the compiler which those are.
The compiler's answer looks at the top of a type only: a reference to a `Cell`, or a vector of them, counts as unchangeable. The exception is gone.

*What is not checked is refused.* Flux does not check the code that makes a constant. So a constant is accepted only if its type is plain data all the way down: numbers, text, and references, arrays and tuples of these.
Flux does not check the places where values are dropped against their destructors. So a destructor of the kernel must not panic, without a condition.
In the same way our Flux reports as "not supported" a refined `where` clause on a trait method, and an opaque type that becomes a trait object.
Refusing is safe, and it has a cost: a kernel that uses these has to wait for the proper rule. MiniAsterinas uses none of them.

After the repairs of all three rounds, all programs of the three reviewers are reported, except those for the assumptions above.
The kernel's result is the same. In all three rounds, not one line of the kernel had to change. One contract was made stronger: the number of processors is now known to fit in 32 bits, so that
the vector of run queues cannot overflow.

### What this means

*Changing the verifier is the most dangerous kind of proof step.* An evasion in the kernel changes one line. A hole in the verifier accepts a class of programs.
Our third attempt reported "0 lines open" with a verifier that had at least thirty-four holes, about half of them of our making.

*Reading our own changes did not find them.* Each change came with small tests: programs that must be reported and programs that must pass.
All tests passed. The holes were in cases that we had not thought of, which is what a hole is. A reviewer whose only task was to break the tool found the first one within minutes.

*The kernel's result survived, and we think we know why.* The holes are about closures that travel through function pointers, trait objects and hand-written implementations, and about types that are inspected at run time.
MiniAsterinas does little of this. It passes closures to library adapters and to OSTD, and that is all. A kernel that uses callbacks heavily, as drivers do, would meet these corners.
So the result for this kernel is more believable than the verifier is in general, and the difference matters for the next kernel.

*The design had named these holes, and we built features first.* [Hardening](../design/hardening.md#the-hardened-rule-set-effects) lists rules that a verifier must have before its "no report" means anything.
Five of them, about closure bodies, casts to pointers and trait objects, and facts kept through generic code, describe almost every hole in the tables above.
They were written before the experiment and marked "missing". When we changed Flux, we built what the open lines asked for: closures as callbacks, facts through iterators, calls through `dyn Fn`.
Each of these features is safe only together with the rules, and we added the rules one review at a time.

*Review alone does not converge fast enough.* Three rounds found 34 kinds of holes: 11, then 14, then 9.
What would help more than a further round is a different kind of evidence. One candidate is a generator that builds a small program for every way in which a callable or a reference can move
(through each kind of cast, each kind of bound, each kind of item) and runs each one, so that a missing case shows up as a panic and not as a reviewer's idea.
Another is a proof of the type system's rules on paper or in a proof assistant, which exists for the core of Flux and not for its handling of closures, effects and trait objects.
[Hardening](../design/hardening.md) describes the first; we did not build it.

*The tests that came out of the reviews stay.* There are now about 520 small functions in 84 files that the verifier must report, from the three reviews and from our own probes. Most are attempts of the reviewers that were reported from the start.
Each one that was ever accepted has the output of a real run that shows the panic. One script checks them all, and a change to the verifier or to a contract has to keep them reported.

*An unknown that nothing constrains should be an error.* Most of the old holes are of this kind. A verifier could report "I learned nothing about this value" where it now concludes "there is none".
This is our first wish for Flux.

## Can we trust the result?

Apart from the verifier itself, we tested the result in these ways.

* **Planted mistakes make the check fail**: 25 of the 26 that can panic. The other one falls on an open line. See [above](#planted-mistakes).
* **No checked place is believed to be unreachable.** From contradictory assumptions one can prove anything.
  We planted a call that can never be allowed after every simple `let` in the kernel, and at the start of every closure: 825 calls.
  The verifier rejects 817. Two are in `sanitize_fpu`, which is trusted and so not checked.
  Six have no answer. They are in the second half of one function, the program loader. A call planted there, even alone, is neither accepted nor reported:
  the solver runs for 15 minutes and gives up. It could not show that the assumptions at that place contradict each other, and it could not show that they do not.
  The real proof of that function takes less than a second. To show that assumptions are consistent, the solver has to find an example, and that can be much harder than a proof.
  So this is a limit of the test, and for these six places the test is missing.
  (Planted all at once, the thirty calls in that function make the solver give up on the whole function. The tool plants them a few at a time there.)
* **The result can be repeated** from a copy that contains only files of this repository, a checkout of Flux, and our patch to it.
* **A second reader checked the contracts** of the second attempt, without being told what to expect.
  Of 108 contracts it judged 25 to be wrong and 22 to promise less than they could. We corrected them. The result for the kernel did not change.
* **The check must see every function.** A script compares the functions in the source with those that Flux reports as checked. They agree, except for the two trusted helpers and the entry point.

### Eight times a result was wrong

Apart from the holes above, each of these looked like success.

**The first attempt.** "No report", after changing what the kernel does.

**The checker hid a failed proof.** We gave `File::read` the contract "returns at most the length of the buffer" and the check passed.
It should not have: at that time nothing proved the claim for pipes.
Flux prints most errors with a file and a line. For a postcondition that a function fails to establish, it prints no position.
Our script collected errors by position, and dropped this one.
We found it only because a planted mistake at the place that *uses* the contract was accepted when it should not have been.

**Undoing a change brought a bug back.** To undo the first attempt's rewrite of the program loader, we restored the original file.
The original has [bug 3](bugs.md) in its second form: it allocates memory for the whole executable.
The verifier had no objection, since it assumes that memory is abundant. The reproducer `exec_many` stopped the kernel, and so we noticed.
Undoing is a change like any other and needs the same tests.

**A planted mistake hid the next one.** Flux reports a failed check and then *assumes that it held*. That is sensible for a programmer, who wants one report per mistake.
For a test of the verifier it means: plant one mistake per run.
It also meant that each of the 52 open lines of the second attempt weakened the lines after it.

**Solver processes that nobody waited for.** When the solver ran out of time, our script moved on and the solver kept running.
After a few such runs eight of them were using the machine, and later runs reported time limits for functions that are proved in seconds.
A time limit is not a proof and not a report; the script now treats it as a failure of the run and stops the leftover processes.

**The test of the planted mistakes accepted everything.** After a change to the checking script, all 26 planted mistakes came back as "accepted".
The script had a syntax error, checked nothing, and the test read "no unexpected report" as a pass.
The test now asks for evidence that the check ran: a count of checked functions above zero.

**A contract lost a duty.** The third attempt reached "0 lines open" with a contract for the page-table cursor that no longer said "never the last page".
Nothing was wrong with the verifier or with the kernel. The proof was complete, and it was a proof of less than we thought.
See [above](#the-two-lines-that-are-open). In the second attempt the same planted mistake had fallen on a line that was open anyway, so the test said "no proof here" and we read on.

**A set of tests that had stopped testing.** We keep small programs that test the contracts one by one: for each contract, one program that keeps it and one that breaks it.
In the third attempt the type of the page-table cursor got two more indices. Three of the programs no longer compiled, and nobody ran them again.
The last recorded result, from before the change, said "passed". We found this at the very end, when we repeated every check from the published copy.
After the repair all 72 pairs pass. Three of them had to change for another reason: they expected a report at a call, and our Flux now reports the implementation that panics, once, and not the call as well.

The common pattern: **every tool in the chain can fail in the direction of "no report"**, and a result of "nothing found" has to be tested as hard as a finding.

## What the proof did not say

At a point when the verifier reported nothing, a reader pointed at the program loader. Our first fix of
[bug 3](bugs.md) refused programs above 128 MiB, but the loader still allocated memory for the whole file. A file
of 128 MiB can be almost empty and cost the program nothing. We wrote a program that starts forty such files at the
same time. The kernel, with its finished proof, ran out of memory and stopped.

The proof was not wrong. It assumes that memory is abundant, and says so. But the assumption hid a real mistake:
the program decided how much memory the kernel used, and it paid nothing for it. The loader now reads the file in small
pieces, and the kernel survives.

Two lessons follow. An assumption is a place where bugs can hide, so each one deserves a reader who looks for
them. And "memory is abundant" is too generous. A better assumption is that memory suffices for allocations whose
size a program cannot choose for free. Our tools do not check that. We have not looked for every way in which a program can
use up the memory of MiniAsterinas, and we expect that there are others.

## What the result depends on

The full list of contracts is `specs/ledger.json` under `prototypes/mini-asterinas/proof/flux/`. In short:

* **A verifier that we changed.** Flux runs with about forty changes of ours, about 1,800 lines in ten files. They are in the repository as one patch file.
  A reviewer attacked them three times and found holes each time. The repairs of the third round have not been reviewed at all. The authors of Flux have not seen any of it.
  This is the largest single item of trust in the result.
* **What our Flux refuses.** It reports as "not supported": a constant whose type is not plain data, a refined `where` clause on a trait method, a destructor with a condition, an opaque type that becomes a trait object.
  The kernel uses none of these. If it did, the check would fail, not pass.
* **The contracts.** There are 486. By their category, 290 describe a library function wherever it is called,
  106 depend on the types it is used with, 22 on the situation in which it is called, 40 on a property of
  OSTD, 21 on available memory, 6 on harmless text formatting, and 1 on the absence of undefined behaviour.
  Each has a citation of the source code that it describes. They were written by reading that code. Only
  the ones for basic operations, such as numbers and slices, are also tested by running the real functions.
* **Postconditions.** The proof leans on what contracts promise about results: the keys of a map after an insertion,
  the position of a cursor after a jump, the outcome behind a `?`, the text of a string, the length of a collected vector.
  A false promise of this kind lets the verifier prove false things, and no call site will complain.
* **Conditions that exist only as text.** 254 contracts have a condition. For somewhat more than half of them it is a sentence for a human reader,
  such as "comparing two keys does not panic" or "a current task exists".
  The context analysis checks one such condition, "may sleep". Nothing checks the rest.
* **Sizes.** Two assumptions about the machine: an object in memory has at most 2^48 bytes (the address space of the processor, with four levels of page tables),
  and an item of a collection is smaller than 32 KiB. The second is needed so that reserving room for 2^48 items cannot overflow. Neither is checked.
* **Two functions of the kernel and its entry point** that Flux does not check, as described above.
  The entry point is a macro of OSTD that contains one assertion about the boot.
* **No specialization** in code that the kernel calls with its own types, as described above.
* **Destructors.** Flux does not check the code that runs when a value is dropped. The kernel's own destructors are
  checked as functions. Those of OSTD and of the libraries, for example of lock guards, page tables and tasks, are assumed not to
  panic. Some contain an `unwrap` that rests on an invariant of OSTD.
* **Function pointers and trait objects from elsewhere.** A call through a function pointer or a `dyn Fn` object is taken not to panic.
  The verifier enforces this where the kernel makes such a value. For values that OSTD hands to the kernel it is an assumption.
* **OSTD's own code.** The contracts cover the functions of OSTD that the kernel *calls*. They do not cover code of OSTD that runs without
  being called: the entry from a system call, an interrupt or an exception, the boot code, and the start of a task.
  We assume that this code neither panics nor faults, whatever a program does. As told
  [above](#panics-that-are-not-in-the-code), this is most likely false in one case.
* **The same program.** The verifier did not see exactly the kernel that is built. It used a compiler that is one week newer, with a
  slightly different standard library, no optimisation, and one more feature of OSTD switched on. The entry point is hidden from it.
  We know of no consequence, but we did not run the check that the design asks for.
* **The context analysis** resolves a call through a trait object to every implementation in the kernel image. So its
  result holds for this image and not for one with new code. It cannot follow about 200 calls, most of them in a disassembler that OSTD contains, and
  treats them as calls that do not sleep.
* **The general assumptions** of [the theorem](../overview/theorem.md), such as abundant memory and enough stack.

### Which parts of the design were used

| Part of the design | In this experiment |
|---|---|
| Verifier with hardening rules | Flux with about forty changes; about thirty of them close holes, and they amount to five of the design's hardening rules |
| Ghost context | only for sleeping in atomic mode |
| Concurrency argument | not exercised, since there is one processor |
| Types for structure | the thread as a parameter; the rewrites of the third attempt that make an invariant unnecessary |
| Trust ledger | a list of contracts and a list of open lines, simpler than the [design](../design/trust.md) asks for |
| Agents behind a gate | no gate in the first attempt, and it showed. Afterwards a script compared every changed statement with the original |
| Review by an adversary | not in the design before; added after the third attempt |
| Check that both tools see the same program | not done |
| Binary audit | not done |

By the terms of the theorem this is a *conditional* result.
It is conditional because two kernel functions are trusted, because the verifier is our own, and because one condition, that the checked program is the built one, was not checked.
There is also one point where the kernel
breaks the letter of the theorem: it powers the machine off with a failure code when the first program exits with an error, or when the boot fails. That is a
wanted behaviour, and the theorem has no name for it yet.

## What we learned

**A verifier's silence is a bad goal.** The first attempt was told to reach zero reports and did, by changing what the kernel does.
The third attempt reached zero reports with a verifier that accepted wrong programs.
Both times every test we had passed. The goal has to be stated on three things together: the reports, the difference to the code, and an attack on whatever was built to get there.

**The list of open lines was the most useful thing we produced.**
"52 lines, here they are, here is why" told us what to build. Half of the causes were gone after work on the tool and the contracts, and that work serves any kernel.
A proof that starts by rewriting the code never sees this list.

**Most of the proving is in the contracts of the libraries, and it is reusable.**
The contract for `?`, the key sets of `BTreeMap`, the cursor model, the text of strings and the count of an iterator are not about MiniAsterinas.

**Invariants on fields are cheap and strong.** One line on the signal queue removed four checks that the first attempt had added.
Flux checks the invariant where the data is written and offers it where the data is read, including behind a lock.

**Facts about items must survive the standard library's generic code.** A kernel does not index in loops; it calls `iter().find(..)`, `.map(..)`, `.enumerate()`.
A verifier that forgets what it knows about the items at every trait bound proves little about such code.
Keeping the facts when the implementation behind the bound cannot make items is the change that moved the most lines, and the one that was hardest to get right.

**What stays outside is state over time.** No open line was ever about a single value.
The ones that the tool could not close are about what a map or a queue holds a few statements later, behind a lock or inside a loop.
We removed them by rewriting, and say so. The two lines that are open at the end are of this kind too, and could not be removed: the rule about the last page is a fact about every area in the memory map.
A method for a large kernel needs a real answer here:
containers whose contents are tracked through `&mut`, or interfaces that return what was found so that nothing has to be looked up twice.
The second is a matter of style, and Rust's library already leans that way (`entry`, `retain`, `first_chunk`, `strip_prefix`).

**The solver decides how long a function may be, and how many hints it may see.** Six functions had to be split. The whole run takes three and a half minutes.
A `match` with a hundred arms in one function is not checkable today, and that is how system call dispatchers are usually written.

**A "0" is relative to the contracts.** The third attempt reached zero open lines with a contract that asked for too little.
The planted mistakes found it. They are the cheapest tool in this chapter and found two of the eight wrong results.
The list of planted mistakes should grow with the contracts: for each condition that a contract states, one mistake that breaks it.

**A verifier that was changed to close lines has to be attacked, and the attack has to be planned for.** The three reviews cost more than the changes they reviewed.
They found 34 holes and did not reach an end. We count this as the main open problem of the method, ahead of any of its limits in expressiveness.

**A proof of panic freedom needs tests next to it.** Two of our first five fixes were bad, two of the first attempt's new error paths were wrong,
and undoing one change brought a bug back. The verifier cannot report any of these: none is a panic in the checked code.

## What we changed in the design

* The theorem has a fourth kind of [fatal sink](../overview/theorem.md#fatal-sinks): exceptions of
  privileged instructions.
* The [contract rules](../design/contracts.md#ostd) require that the author of an OSTD contract follows the
  function down to its instructions, and asks what values they reject.
* The [rule of this chapter](#the-rule) is part of the design: a change that replaces a panicking operation by an error return,
  a default or a skipped step is not a proof step. It needs the same review as a change of behaviour, because it is one.
* The gate for agents compares the code before and after, and not only the verifier's output.
* The check keeps a list of open lines with a cause for each, and fails in both directions.
* A change to the verifier or to a contract is reviewed by someone whose task is to break it, and the programs that the reviewer writes become permanent tests.
  [Hardening](../design/hardening.md) describes the tests.
* A contradiction test and a test with planted mistakes belong in continuous integration. Both must show that the check ran.
