# Follow-up: iterating on interface decisions

After iteration 2 was complete, its `declared` variant was re-run twice with more
interface bounds, to see how fast "needs a trait-bound decision" obligations converge.
Only `ctx-protocol.toml` changed.

| Protocol | Non-sleeping interface patterns | Declared sleep obligations (all / `aster_core`) | … ending at an undecided interface | … with a concrete chain to `might_sleep` | Atomic-entry obligations | Implementations exceeding their interface bound that may sleep (all records exceeding a bound: 857 / 862 / 855) |
|---|---:|---:|---:|---:|---:|---:|
| `ctx-protocol.toml` | 15 | 1,285 / 675 | 1,285 | 0 | 143 | 853 |
| `ctx-protocol-ext.toml` | 26 | 439 / 159 | 437 | 2 | 10 | 793 |
| `ctx-protocol-ext2.toml` | 31 | 133 / 79 | 117 | 16 | 6 | 746 |

Round 1 added: `Scheduler`, `Log` (OSTD), `Clock`, `GlobalFrameAllocator`, `Observer`,
`Apic`, `IfaceInternal`, `SocketOption::as_any*`, `MultiRead/MultiWrite::sum_lens`.
Round 2 added: `AnyFrameMeta`, `log::Log`, `AnyConsoleDevice::send`,
smoltcp's congestion `Controller`, `TimerFn`.

None of the implementations of the 16 added interfaces has a concrete path to
`might_sleep`; the logger and the frame allocator were flagged after round 1 only because
they call `AnyConsoleDevice::send` and `AnyFrameMeta::on_drop`, which round 2 decided.

Commands:

```sh
python3 analyze2.py --facts results/facts --out results-ext  --protocol ctx-protocol-ext.toml
python3 analyze2.py --facts results/facts --out results-ext2 --protocol ctx-protocol-ext2.toml
```

(The `join-*`, `direct-only-*`, and graph dumps in these two output directories were
deleted; they are identical to those in `results/`.)

The 16 concrete chains under the final protocol all pass through `Arc` drop glue into the
tear-down of a mount namespace (`MountNamespace::drop` takes a sleeping lock). They are
reported at calls made while a file-table, backlog, VT-manager, or reverse-map lock is
held, where a reference-counted temporary is dropped. Whether any of those drops can be
the *last* reference was not established either way.

## Variant 3: cross-check of the round-3 scheduler ledger

`ctx-protocol-ext3.toml` is variant 2 plus one interface bound,
`aster_core::sched::stats::scheduler_stats::SchedulerStats::*` (must not sleep, needs no
initialised global), added when the context records of the round-3 scheduler ledger
(`../complete-sched/ledger-scheduler.json`) were compared with this analysis.

```sh
python3 analyze2.py --facts results/facts --out results-ext3 --protocol ctx-protocol-ext3.toml
```

Result: atomic-entry obligations 6 → 5 (the scheduler's load-average timer callback is no
longer reported); sleep sites unchanged at 133; implementation-bound violations unchanged
at 855, i.e. the only implementation (`ClassScheduler`, spin locks only) satisfies the
bound. Analysis time 82 s on the existing facts.
