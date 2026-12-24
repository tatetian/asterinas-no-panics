# The callers of `RingBuffer::new`

`RingBuffer::new(capacity)` has a precondition: the capacity is a power of two, and
`capacity * size_of::<T>()` is at most `MAX_NBYTES`. The crate's proof assumes it. This
file records where the kernel discharges it.

The verifier was run on the whole core kernel (`aster-core`) with the final ring-buffer
crate and the three caller annotations of `patches/aster-core.patch`. That run is not a
proof of the core kernel: it reports 13,241 diagnostics elsewhere. What matters here is
that it reports **none** about the precondition, at any of the call sites below, and none
at all in `kernel/core/src/util/ring_buffer.rs`.

| Call site | Call | Argument | Verifier |
|---|---|---|---|
| `device/tty/line_discipline.rs:89` | `RingBuffer::new(BUFFER_CAPACITY)` | 8192, items of 1 byte | checked |
| `device/pty/driver.rs:43` | `RingBuffer::new(BUFFER_CAPACITY)` | 8192, items of 1 byte | checked |
| `net/socket/unix/stream/connected.rs:43` | `RingBuffer::new(UNIX_STREAM_DEFAULT_BUF_SIZE)` | 65536, items of 1 byte | checked |
| `net/socket/unix/stream/connected.rs:44` | same | 65536, items of 1 byte | checked |
| `fs/pipe/common.rs:381` | `new_pair_with_capacity(DEFAULT_PIPE_BUF_SIZE)` | 65536, items of 1 byte | checked |
| `fs/pipe/common.rs:388` | `RingBuffer::new(capacity)` inside `new_pair_with_capacity` | the function's parameter; the precondition is passed on in its signature | checked |
| `device/evdev/file.rs:221` | `RingBuffer::new(buffer_size)` inside `EvdevFile::new` | parameter, items of 24 bytes; precondition passed on | checked |
| `device/evdev/mod.rs:184` | `EvdevFile::new(buffer_size, ..)` inside `create_file` | parameter; precondition passed on | checked |
| `device/evdev/mod.rs`, `open` | `create_file(EVDEV_BUFFER_SIZE)` | 64, items of 24 bytes | **not checked** |

"Checked" means: the function containing the call is checked by the verifier in this run,
and the run has no diagnostic about the precondition at that line. It is not a proof of
the function as a whole, which may have other diagnostics.

The last row is the one unchecked link. `open` is among the functions that the
whole-kernel run excludes because Flux fails on them with an internal error (the
exclusion list `prototypes/flux-census/aster-exp.patch`, book Appendix B). The argument
is the constant 64, and 64 × 24 bytes is valid by inspection.

## Did the verifier really check them?

A negative control answers this. We changed the four capacity constants to values that
are not powers of two (8191, 8190, 65535, 65537) and ran the verifier again. Compared with
the run on the same sources, it reported exactly five additional diagnostics, all
"precondition cannot be proved", at the five call sites that use those constants; no
diagnostic disappeared (13,152 → 13,157;
`results/logs/aster-core-before-extension-fix.diagnostics.gz` and
`aster-core-negative-control.diagnostics.gz`). The control was made before the
kernel-side extension was restructured, which is why its base is that earlier run and not
the final one.

A second control concerns the item size. The annotations of the event-device callers
state the size of an event as the literal 24. Four probe functions that construct a ring
buffer of 24-byte items show what the verifier does with such a statement
(`probes/rb-ext-probe.rs`, `results/logs/extension-probe.log`):

| Caller states | Verifier |
|---|---|
| `valid_capacity(n, 24)` | accepted |
| `valid_capacity(n, 23)` | accepted |
| `valid_capacity(n, 8)` | rejected |
| nothing | rejected |

Accepting 23 is correct, not a miss: when the capacity is a power of two,
`capacity * 23 <= MAX_NBYTES` already implies `capacity * 24 <= MAX_NBYTES`. A literal
that is too small to imply the bound is rejected, because the verifier computes the real
size of the item type at the call to `RingBuffer::new`.

## The kernel-side extension

`kernel/core/src/util/ring_buffer.rs` adds user-space reads and writes to the ring buffer
and is the code through which pipes, terminals and sockets use it. With the unmodified
extension and all contracts in place, the verifier reported four errors there: each `skip(offset)` on a cursor needs
`offset <= capacity`, and the old code computed the offset and obtained the cursor through
separate calls, so the verifier could not connect them. After the restructuring in
`patches/aster-core.patch` (one reference to the buffer, and the new `offset_of` helper),
it reports none.

## Logs

* `results/logs/aster-core-final-patched.diagnostics.gz`: final sources and final
  contracts, verifier with the fix of `flux-assert-fix.patch` (13,241 diagnostics).
* `results/logs/aster-core-final-unpatched.diagnostics.gz` and
  `results/logs/aster-core-patched-same-contracts.diagnostics.gz`: final sources, verifier
  without and with the fix, both with the contracts as they were before the two unused
  ones were deleted (13,140 and 13,233 diagnostics). This pair measures the effect of the
  fix alone. The eight diagnostics between 13,233 and 13,241 are calls to `Arc::deref` on
  trait objects elsewhere in the kernel, which the deleted contract had covered.
* `results/logs/aster-core-negative-control.diagnostics.gz` and
  `aster-core-before-extension-fix.diagnostics.gz`: the negative control and its base
  (verifier without the fix; the control concerns preconditions, which the fix does not
  touch).
