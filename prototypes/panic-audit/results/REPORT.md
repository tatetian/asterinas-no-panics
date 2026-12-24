# Release kernel binary panic audit



Input: `/root/Workspace/asterinas-no-panic/target/x86_64-unknown-none/release/asterinas-osdk-bin`  
SHA-256: `ac574fe615994e70f1c42944d320d2046ee7a72a3e33302a657cc8f1bab6a53e`.

This is a static binary census and direct-control-flow analysis, not a proof that the kernel is panic-free. No kernel-entry-point completeness argument or indirect target analysis is supplied.

## Image and control flow

| Measure | Value |
| --- | --- |
| Distinct STT_FUNC entry addresses | 10515 |
| Function symbol aliases | 12338 |
| Additional assembly label regions | 311 |
| Function addresses with aliases assigned to different crates | 14 |
| .text bytes | 4572350 |
| Unique direct graph edges | 30303 |
| Panic call/jmp sites (all kinds) | 10535 |
| Allocation-kind sites (excluded by assumption) | 1798 |
| Non-allocation sites | 8737 |
| Indirect calls / jumps (all regions) | 5632 / 2004 |
| Cross-function conditional branches / fallthrough | 42 / 258 |
| Non-entry sink targets | 0 |

Counts below use distinct STT_FUNC addresses; aliases share a node. Assembly STT_NOTYPE regions are included in graph propagation and separately counted. The strict clean metric also rejects unmangled symbols and overlapping symbol ranges, because their assembly control-flow contracts are unvalidated. Symbol crate is a heuristic: the leading type/module, not any occurrence in a generic argument. For trait implementations on foreign types this may differ from the implementation crate; aliases use a deterministic lexicographically first representative. Source crate means the innermost DWARF file's nearest Cargo manifest (standard-library and registry paths handled separately).

## Call sites by sink kind and innermost source crate

| Kind | aster-core | other kernel | ostd | core | alloc | third-party | other/unknown | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| explicit | 112 | 181 | 362 | 76 | 642 | 596 | 32 | 2001 |
| assert | 4 | 19 | 50 | 10 | 0 | 10 | 21 | 114 |
| unwrap_option | 184 | 12 | 6 | 2431 | 3 | 2 | 0 | 2638 |
| expect_option | 50 | 1 | 1 | 449 | 1 | 1 | 1 | 504 |
| unwrap_result | 23 | 10 | 3 | 1226 | 3 | 0 | 0 | 1265 |
| bounds | 76 | 40 | 78 | 186 | 1 | 51 | 8 | 440 |
| slice_index | 9 | 2 | 1 | 338 | 5 | 1 | 0 | 356 |
| arith | 36 | 19 | 13 | 10 | 0 | 5 | 3 | 86 |
| refcell | 22 | 0 | 0 | 444 | 0 | 0 | 1 | 467 |
| alloc | 67 | 18 | 3 | 3 | 1633 | 74 | 0 | 1798 |
| other | 123 | 10 | 53 | 47 | 623 | 0 | 10 | 866 |

Each machine instruction is counted once. Calls between sink helpers are included; `containing_function_is_sink` permits filtering them. An ordinary `assert!` often lowers to an explicit panic API, whereas `assert_eq!` can use `assert_failed`; these are sink kinds, not source-syntax counts. A Result `expect` and `unwrap` can use the same `unwrap_failed` sink; the kind is the binary API, not necessarily the exact Rust syntax. `error_type` preserves its monomorphized type, when present; the shared inner helper has none.

## aster-core source attribution

706 sites have innermost source in aster-core; these can reside in symbols owned by other crates after monomorphization/inlining. Separately, 4960 sites occur in aster-core-owned symbols, including inline standard-library failures. `nearest_aster_core_frame` retains the closest available nonzero aster-core source frame without changing innermost attribution.

| Module | explicit | assert | unwrap_option | expect_option | unwrap_result | bounds | slice_index | arith | refcell | alloc | other | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| arch | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 4 |
| context | 0 | 0 | 81 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 81 |
| device | 4 | 0 | 5 | 1 | 1 | 18 | 7 | 1 | 0 | 7 | 0 | 44 |
| error | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| events | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 2 |
| fs | 44 | 0 | 38 | 22 | 1 | 25 | 2 | 32 | 0 | 20 | 89 | 273 |
| init | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 5 |
| ipc | 0 | 0 | 3 | 0 | 0 | 3 | 0 | 0 | 0 | 1 | 0 | 7 |
| lib | 0 | 0 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 4 |
| net | 9 | 1 | 3 | 5 | 4 | 12 | 0 | 0 | 0 | 0 | 0 | 34 |
| process | 28 | 2 | 11 | 16 | 9 | 7 | 0 | 0 | 9 | 15 | 23 | 120 |
| sched | 2 | 1 | 1 | 0 | 1 | 8 | 0 | 3 | 0 | 0 | 0 | 16 |
| security | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 2 | 1 | 5 |
| syscall | 3 | 0 | 30 | 2 | 4 | 2 | 0 | 0 | 7 | 6 | 2 | 56 |
| thread | 1 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 12 |
| time | 1 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 7 |
| util | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 8 | 0 | 15 |
| vdso | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| vm | 10 | 0 | 1 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 2 | 17 |

### Top 25 containing functions (aster-core source sites)

Counts are grouped by demangled containing-function name, pooling duplicate names at distinct addresses. These tables use innermost source attribution, not symbol ownership.

| Function | Sites |
| --- | --- |
| aster_core::process::clone::clone_child | 11 |
| aster_core::process::execve::do_execve_no_return | 8 |
| &lt;aster_core::fs::fs_impls::procfs::pid::task::ns::NsDirOps as aster_core::fs::fs_impls::procfs::template::dir::ProcDirOps&gt;::lookup_child | 7 |
| &lt;ostd::sync::wait::WaitQueue as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;&lt;aster_core::device::tty::vt::manager::VtManager&gt;::wait_for_vt_active::{closure#0}, ()&gt; | 6 |
| aster_core::fs::initramfs::init_in_first_kthread | 6 |
| &lt;aster_core::fs::fs_impls::ext2::inode::block_manager::block_ptr_tree::BlockPtrTree&gt;::resolve_block_range | 6 |
| &lt;aster_core::fs::fs_impls::sysfs::inode::SysFsInode as aster_core::fs::vfs::fs_apis::inode::Inode&gt;::lookup (.llvm.12855331017492537557) | 5 |
| &lt;aster_core::fs::fs_impls::ramfs::fs::RamInode&gt;::create_impl (.llvm.8330459757425962492) | 5 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;&lt;aster_core::process::posix_thread::ptrace::TraceeStatus&gt;::do_ptrace_stop::{closure#0}, ()&gt; | 5 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;aster_core::syscall::rt_sigsuspend::sys_rt_sigsuspend::{closure#0}, !&gt; | 5 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;aster_core::syscall::pause::sys_pause::{closure#0}, !&gt; | 5 |
| &lt;aster_core::fs::fs_impls::exfat::inode::ExfatInodeInner&gt;::get_sector_id | 5 |
| &lt;aster_core::fs::fs_impls::exfat::fat::ExfatChain as aster_core::fs::fs_impls::exfat::fat::ClusterAllocator&gt;::extend_clusters | 5 |
| &lt;aster_core::fs::fs_impls::exfat::inode::ExfatInode as aster_core::fs::vfs::fs_apis::inode::Inode&gt;::sync | 5 |
| &lt;aster_core::fs::fs_impls::ramfs::fs::RamInode&gt;::mknod_impl (.llvm.8330459757425962492) | 4 |
| &lt;aster_core::sched::sched_class::ClassScheduler as ostd::task::scheduler::Scheduler&gt;::enqueue | 4 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;&lt;aster_core::fs::file::flock::FlockList&gt;::set_lock::{closure#0}, core::result::Result&lt;(), aster_core::error::Error&gt;&gt; | 4 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;&lt;aster_core::fs::vfs::range_lock::RangeLockList&gt;::set_lock::{closure#0}, core::result::Result&lt;(), aster_core::error::Error&gt;&gt; | 4 |
| &lt;ostd::sync::wait::WaitQueue as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout_impl::&lt;aster_core::process::wait::do_wait::{closure#1}::{closure#0}, core::result::Result&lt;core::option::Option&lt;aster_core::process::wait::WaitStatus&gt;, aster_core::error::Error&gt;&gt; | 4 |
| &lt;ostd::sync::wait::Waiter as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout::&lt;aster_core::syscall::rt_sigtimedwait::sys_rt_sigtimedwait::{closure#1}::{closure#0}, core::option::Option&lt;aster_core::time::wait::ManagedTimeout&gt;, alloc::boxed::Box&lt;dyn aster_core::process::signal::signals::Signal&gt;&gt; | 4 |
| &lt;ostd::sync::wait::WaitQueue as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout::&lt;&lt;aster_core::net::socket::unix::datagram::message::MessageQueue&gt;::block_send&lt;&lt;aster_core::net::socket::unix::datagram::socket::UnixDatagramSocket&gt;::do_send::{closure#1}, usize&gt;::{closure#0}, core::option::Option&lt;&amp;core::time::Duration&gt;, core::result::Result&lt;usize, aster_core::error::Error&gt;&gt; | 4 |
| &lt;ostd::sync::wait::WaitQueue as aster_core::process::signal::pause::Pause&gt;::pause_until_or_timeout::&lt;&lt;aster_core::net::socket::unix::stream::listener::Backlog&gt;::block_connect&lt;&lt;aster_core::net::socket::unix::stream::socket::UnixStreamSocket as aster_core::net::socket::Socket&gt;::connect::{closure#0}&gt;::{closure#0}, core::option::Option&lt;&amp;core::time::Duration&gt;, core::result::Result&lt;(), aster_core::error::Error&gt;&gt; | 4 |
| aster_core::process::wait::do_wait::{closure#1}::{closure#0} | 4 |
| &lt;aster_core::process::process::job_control::JobControl&gt;::wait_until_in_foreground | 4 |
| &lt;aster_core::fs::fs_impls::exfat::inode::ExfatInode&gt;::delete_inode | 4 |

### Top 25 source files

| File | Sites |
| --- | --- |
| kernel/core/src/context.rs | 81 |
| kernel/core/src/process/signal/pause.rs | 40 |
| kernel/core/src/fs/fs_impls/exfat/inode.rs | 28 |
| kernel/core/src/fs/fs_impls/procfs/template/dir.rs | 23 |
| kernel/core/src/fs/fs_impls/ramfs/fs.rs | 19 |
| kernel/core/src/process/posix_thread/mod.rs | 15 |
| kernel/core/src/device/tty/vt/manager/mod.rs | 15 |
| kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs | 14 |
| kernel/core/src/fs/fs_impls/exfat/fat.rs | 13 |
| kernel/core/src/fs/utils/systree_inode.rs | 12 |
| kernel/core/src/net/socket/netlink/table/mod.rs | 12 |
| kernel/core/src/device/tty/mod.rs | 11 |
| kernel/core/src/process/clone.rs | 11 |
| kernel/core/src/fs/fs_impls/pseudofs/nsfs.rs | 10 |
| kernel/core/src/fs/fs_impls/ext2/block_group.rs | 10 |
| kernel/core/src/fs/fs_impls/ext2/fs.rs | 10 |
| kernel/core/src/fs/fs_impls/overlayfs/inode/xattr.rs | 9 |
| kernel/core/src/fs/vfs/fs_apis/registry.rs | 9 |
| kernel/core/src/process/credentials/credentials_.rs | 8 |
| kernel/core/src/fs/fs_impls/virtiofs/inode/page_cache.rs | 8 |
| kernel/core/src/fs/fs_impls/procfs/pid/task/ns.rs | 7 |
| kernel/core/src/fs/fs_impls/overlayfs/inode/dir/rename.rs | 7 |
| kernel/core/src/process/execve.rs | 7 |
| kernel/core/src/sched/sched_class/mod.rs | 6 |
| kernel/core/src/fs/fs_impls/procfs/template/file.rs | 6 |

## Function reachability

### Including allocation failures

| Symbol scope | Functions | Metric | Count | Fraction |
| --- | --- | --- | --- | --- |
| overall | 10515 | directly_contains_site | 4006 | 38.10% |
| overall | 10515 | can_reach_sink | 6983 | 66.41% |
| overall | 10515 | local_no_path_no_indirect | 2811 | 26.73% |
| overall | 10515 | no_direct_path_with_local_indirect | 721 | 6.86% |
| overall | 10515 | strict_closed_direct_graph_clean | 2309 | 21.96% |
| aster_core | 4441 | directly_contains_site | 1748 | 39.36% |
| aster_core | 4441 | can_reach_sink | 2713 | 61.09% |
| aster_core | 4441 | local_no_path_no_indirect | 1608 | 36.21% |
| aster_core | 4441 | no_direct_path_with_local_indirect | 120 | 2.70% |
| aster_core | 4441 | strict_closed_direct_graph_clean | 1503 | 33.84% |

### Excluding allocation failures

| Symbol scope | Functions | Metric | Count | Fraction |
| --- | --- | --- | --- | --- |
| overall | 10515 | directly_contains_site | 3443 | 32.74% |
| overall | 10515 | can_reach_sink | 6978 | 66.36% |
| overall | 10515 | local_no_path_no_indirect | 2815 | 26.77% |
| overall | 10515 | no_direct_path_with_local_indirect | 722 | 6.87% |
| overall | 10515 | strict_closed_direct_graph_clean | 2309 | 21.96% |
| aster_core | 4441 | directly_contains_site | 1603 | 36.10% |
| aster_core | 4441 | can_reach_sink | 2713 | 61.09% |
| aster_core | 4441 | local_no_path_no_indirect | 1608 | 36.21% |
| aster_core | 4441 | no_direct_path_with_local_indirect | 120 | 2.70% |
| aster_core | 4441 | strict_closed_direct_graph_clean | 1503 | 33.84% |

| Symbol scope | Indirect call sites | Indirect jump sites |
| --- | --- | --- |
| overall | 5627 | 2002 |
| aster_core | 2883 | 411 |

`local_no_path_no_indirect` is the requested local criterion, **not a sound panic-freedom proof**: a direct callee may itself dispatch indirectly. `strict_closed_direct_graph_clean` additionally excludes every function that directly reaches an indirect transfer, unresolved instruction/transfer, incomplete function coverage, or unvalidated assembly region. It is a stronger result within this graph abstraction, not a formal machine-code proof. Hardware faults, interrupt handlers, unwinding/exception edges, decoding correctness and the completeness of sink recognition remain outside that claim.

Reachability includes each sink itself (zero-length paths). Inline UD2/UD1 instructions are reported separately and excluded from the strict clean set; they are not themselves call/jmp sites. Their mere presence does not make a function a sink. Allocation exclusion blocks allocation sink nodes and traversal through them; merely omitting allocation seeds would incorrectly reintroduce them through their calls to panic_fmt/abort. The caller remains subject to all its other branches. The direct-site metric without allocation also excludes allocation sink bodies. Capacity overflow and raw_vec::handle_error are excluded as requested, although abundant memory alone does not rule out invalid/overflowing capacity requests. Other aborts/invariant failures inside allocation routines remain included.

## Sink identification and evidence

Named failure APIs are matched by their defining path, never a generic substring such as 'panic'. The actual handler chain was inspected: core::panicking::panic_fmt → __rustc::rust_begin_unwind → __ostd_panic_handler → aster_core::thread::oops::panic_handler. The linked handler overrides OSTD's weak default. OSTD abort calls poweroff with Failure. The additional named helpers panic_arc_overflow, panic_on_ord_violation, panic_page_convert_error and slice copy length mismatch were inspected in the toolchain/repository sources. PanicInfo/Location formatting, print_stack_trace::callback, and catch_unwind are not sinks merely because their names mention panic. The complete accepted inventory is below; discovery of additional wrappers does not presume that every transitive caller is a sink.

Other wrappers are discovered by a least fixed point on instruction successors: all modeled paths from entry must reach a known sink or UD2/UD1, with no return, unresolved transfer, indirect transfer, or unproved cycle along those paths. Discovery rejects ordinary non-sink calls. This is essential: a call to a scheduler or successful poweroff followed by unreachable! does not imply unconditional panic. The relaxed diagnostic for already-named sinks assumes preceding direct calls return and is not used to add wrappers. This local CFG rule remains incomplete; it is not a general termination proof. Allocation-only wrappers are labeled alloc only when this test cannot establish a non-allocation failure. Sink names and per-symbol evidence follow; cfg_reaches_another_sink in summary.json independently records the structural check for named seeds.

| Kind | Address | Bytes | Symbol | Evidence |
| --- | --- | --- | --- | --- |
| unwrap_result | 0xffffffff8804b000 | 31 | core::result::unwrap_failed::&lt;core::str::error::Utf8Error&gt; (.llvm.13155991260973746801) | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff8804bcd7 | 60 | &lt;alloc::vec::Vec&lt;_, _&gt;&gt;::insert_mut::assert_failed | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff8804bd13 | 67 | &lt;alloc::vec::Vec&lt;_, _&gt;&gt;::swap_remove::assert_failed | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff8804bd56 | 60 | &lt;alloc::vec::Vec&lt;_, _&gt;&gt;::remove::assert_failed | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff8804bd92 | 60 | &lt;alloc::vec::Vec&lt;_, _&gt;&gt;::split_off::assert_failed | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff8804c130 | 37 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; (.llvm.846021608600564195) | named runtime failure API / inspected handler or abort implementation |
| alloc | 0xffffffff8804cfb1 | 15 | alloc::alloc::handle_alloc_error | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff8804cfc0 | 21 | alloc::rcs::arc::panic_arc_overflow | named runtime failure API / inspected handler or abort implementation |
| alloc | 0xffffffff8804d833 | 16 | alloc::raw_vec::handle_error | named runtime failure API / inspected handler or abort implementation |
| alloc | 0xffffffff8804d850 | 25 | alloc::raw_vec::capacity_overflow | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff8804e040 | 54 | core::panicking::assert_failed::&lt;smoltcp::phy::Medium, smoltcp::phy::Medium&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88053a60 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff8805b800 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;usize, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff88063100 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], aster_block::partition::GptEntry&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88063120 | 21 | core::result::unwrap_failed::&lt;int_to_c_enum::TryFromIntError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88063140 | 25 | core::result::unwrap_failed::&lt;aster_block::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88063160 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8806ceb0 | 16 | core::result::unwrap_failed::&lt;alloc::ffi::c_str::NulError&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff880f4de0 | 25 | &lt;ostd::cpu::local::dyn_cpu_local::DynamicStorage&lt;core::sync::atomic::Atomic&lt;isize&gt;&gt; as core::ops::drop::Drop&gt;::drop | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff881747a2 | 2 | &lt;&amp;aster_core::net::socket::netlink::message::attr::noattr::NoAttr as core::fmt::Debug&gt;::fmt | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff88183ce0 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;u8, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} (.llvm.5089063753522716653) | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff88220020 | 1173 | aster_core::thread::oops::panic_handler (.llvm.4408407388555947541) | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff882312c0 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::mem::MemFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::read_at | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff882312e0 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::mem::MemFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::write_at | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff88231440 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::maps::MapsFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::read_at | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff88231460 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::maps::MapsFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::write_at | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff882344b0 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::mem::MemFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::read_at_ahead | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff882344e0 | 25 | &lt;aster_core::fs::fs_impls::procfs::template::file::ProcFile&lt;aster_core::fs::fs_impls::procfs::pid::task::maps::MapsFileOps&gt; as aster_core::fs::vfs::fs_apis::inode::FileOps&gt;::read_at_ahead | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff88235b48 | 6 | __ostd_panic_handler | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ea00 | 31 | core::result::unwrap_failed::&lt;alloc::rcs::arc::Arc&lt;dyn core::any::Any + core::marker::Send + core::marker::Sync&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ea20 | 23 | core::result::unwrap_failed::&lt;alloc::rcs::arc::Arc&lt;ostd::task::Task&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ea40 | 31 | core::result::unwrap_failed::&lt;bitvec::ptr::span::BitSpanError&lt;u8&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ea60 | 31 | core::result::unwrap_failed::&lt;bitvec::ptr::span::BitSpanError&lt;u64&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ea80 | 21 | core::result::unwrap_failed::&lt;int_to_c_enum::TryFromIntError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eaa0 | 16 | core::result::unwrap_failed::&lt;aster_systree::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eab0 | 31 | core::result::unwrap_failed::&lt;smallvec::CollectionAllocErr&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ead0 | 31 | core::result::unwrap_failed::&lt;component::ComponentSystemInitError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eaf0 | 21 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eb10 | 30 | core::result::unwrap_failed::&lt;aster_core::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eb30 | 25 | core::result::unwrap_failed::&lt;aster_bigtcp::errors::BindError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eb50 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eb70 | 21 | core::result::unwrap_failed::&lt;core::ffi::c_str::FromBytesUntilNulError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eb90 | 16 | core::result::unwrap_failed::&lt;core::str::error::Utf8Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828eba0 | 21 | core::result::unwrap_failed::&lt;core::alloc::layout::LayoutError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ebc0 | 16 | core::result::unwrap_failed::&lt;aster_device::common::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ebd0 | 16 | core::result::unwrap_failed::&lt;alloc::ffi::c_str::FromVecWithNulError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ebe0 | 16 | core::result::unwrap_failed::&lt;alloc::ffi::c_str::NulError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ebf0 | 16 | core::result::unwrap_failed::&lt;smoltcp::wire::ip::Cidr&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec00 | 21 | core::result::unwrap_failed::&lt;smoltcp::iface::route::RouteTableFull&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec20 | 25 | core::result::unwrap_failed::&lt;smoltcp::socket::tcp::ListenError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec40 | 16 | core::result::unwrap_failed::&lt;aster_core::vm::page_cache::vmo::VmoCommitError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec50 | 21 | core::result::unwrap_failed::&lt;aster_core::process::credentials::capabilities::InvalidCapSetError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec70 | 25 | core::result::unwrap_failed::&lt;ostd::mm::frame::meta::GetFrameError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ec90 | 21 | core::result::unwrap_failed::&lt;aster_core::fs::vfs::path::dentry::SetNameAndParentError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ecb0 | 25 | core::result::unwrap_failed::&lt;aster_core::fs::vfs::path::resolver::SplitPathError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ecd0 | 21 | core::result::unwrap_failed::&lt;aster_core::fs::fs_impls::devtmpfs::tree::InvalidDevtmpfsPath&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ecf0 | 31 | core::result::unwrap_failed::&lt;&amp;str&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8828ed10 | 21 | core::result::unwrap_failed::&lt;()&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff8831f3c7 | 54 | core::panicking::assert_failed::&lt;bool, bool&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8834dc00 | 16 | core::result::unwrap_failed::&lt;aster_systree::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8834dc10 | 21 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8834dc30 | 16 | core::result::unwrap_failed::&lt;aster_device::common::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff88362a60 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;u32, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff8837a630 | 21 | core::result::unwrap_failed::&lt;aster_core::fs::fs_impls::devtmpfs::tree::InvalidDevtmpfsPath&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff8837b5f0 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;u32, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff88380e90 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88383ee0 | 38 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; (.llvm.888988299727937352) | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88387fb0 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8838d640 | 37 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; (.llvm.8512151815066587015) | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff883a4960 | 25 | &lt;aster_nvme::transport::pci::driver::NvmePciDriver as aster_device::bus::driver::Driver&lt;aster_pci::bus::PciBus&gt;&gt;::on_release | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff883a6c50 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883a6c70 | 16 | core::result::unwrap_failed::&lt;aster_device::common::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ad710 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ad730 | 16 | core::result::unwrap_failed::&lt;aster_device::common::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883be590 | 37 | core::result::unwrap_failed::&lt;core::ffi::c_str::FromBytesUntilNulError&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff883c3470 | 25 | &lt;ostd::cpu::local::dyn_cpu_local::DynamicStorage&lt;core::sync::atomic::Atomic&lt;isize&gt;&gt; as core::ops::drop::Drop&gt;::drop | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff883d2d40 | 42 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883d2d70 | 42 | core::result::unwrap_failed::&lt;ostd::mm::frame::meta::GetFrameError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff330 | 31 | core::result::unwrap_failed::&lt;smallvec::CollectionAllocErr&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff350 | 25 | core::result::unwrap_failed::&lt;aster_block::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff370 | 25 | core::result::unwrap_failed::&lt;aster_virtio::queue::AddBufsError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff390 | 25 | core::result::unwrap_failed::&lt;aster_virtio::transport::VirtioTransportError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff3b0 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff883ff3d0 | 16 | core::result::unwrap_failed::&lt;aster_device::common::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff884061ff | 54 | core::panicking::assert_failed::&lt;u16, u16&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff88406570 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;usize, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff8841c9a0 | 25 | &lt;aster_virtio::transport::pci::driver::VirtioPciDriver as aster_device::bus::driver::Driver&lt;aster_pci::bus::PciBus&gt;&gt;::on_release | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| other | 0xffffffff8841df70 | 6 | __rustc::rust_begin_unwind | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff88426dd0 | 25 | core::slice::sort::shared::smallsort::panic_on_ord_violation | named runtime failure API / inspected handler or abort implementation |
| expect_option | 0xffffffff884288e0 | 50 | core::option::expect_failed | named runtime failure API / inspected handler or abort implementation |
| unwrap_option | 0xffffffff88428920 | 21 | core::option::unwrap_failed | named runtime failure API / inspected handler or abort implementation |
| arith | 0xffffffff88428940 | 21 | core::panicking::panic_const::panic_const_div_by_zero | named runtime failure API / inspected handler or abort implementation |
| arith | 0xffffffff88428960 | 21 | core::panicking::panic_const::panic_const_rem_by_zero | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff88428b50 | 38 | &lt;core::slice::index::RangeError&gt;::report | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| slice_index | 0xffffffff88428b80 | 223 | core::slice::index::slice_index_fail | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff8842937e | 54 | core::panicking::assert_failed::&lt;u64, u64&gt; | named runtime failure API / inspected handler or abort implementation |
| slice_index | 0xffffffff884293b8 | 6 | core::str::slice_error_fail | named runtime failure API / inspected handler or abort implementation |
| slice_index | 0xffffffff884293c0 | 940 | core::str::slice_error_fail_rt | named runtime failure API / inspected handler or abort implementation |
| explicit | 0xffffffff88429770 | 21 | core::panicking::todo_default_msg | named runtime failure API / inspected handler or abort implementation |
| bounds | 0xffffffff88429785 | 60 | core::panicking::panic_bounds_check | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff884297c1 | 238 | core::panicking::assert_failed_inner | named runtime failure API / inspected handler or abort implementation |
| explicit | 0xffffffff884298b0 | 21 | core::panicking::unreachable_default_msg | named runtime failure API / inspected handler or abort implementation |
| explicit | 0xffffffff884298d0 | 21 | core::panicking::unimplemented_default_msg | named runtime failure API / inspected handler or abort implementation |
| explicit | 0xffffffff884298f0 | 14 | core::panicking::panic | named runtime failure API / inspected handler or abort implementation |
| explicit | 0xffffffff88429900 | 43 | core::panicking::panic_fmt | named runtime failure API / inspected handler or abort implementation |
| slice_index | 0xffffffff88429930 | 69 | core::slice::copy_from_slice_impl::len_mismatch_fail | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88429b20 | 21 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88429f90 | 82 | core::result::unwrap_failed::unwrap_failed_inner | named runtime failure API / inspected handler or abort implementation |
| refcell | 0xffffffff8842a520 | 43 | core::cell::panic_already_borrowed | named runtime failure API / inspected handler or abort implementation |
| refcell | 0xffffffff8842a550 | 43 | core::cell::panic_already_mutably_borrowed | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88439350 | 21 | core::result::unwrap_failed::&lt;core::array::TryFromSliceError&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff8843f780 | 67 | &lt;usize as bitvec::slice::api::BitSliceIndex&lt;u8, bitvec::order::Lsb0&gt;&gt;::index::{closure#0} (.llvm.16513524159691598328) | local CFG least fixed point: every modeled path hits a sink/trap; non-sink calls, indirect transfers and cycles rejected |
| unwrap_result | 0xffffffff884402c0 | 54 | core::result::unwrap_failed::&lt;smallvec::CollectionAllocErr&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884445e0 | 25 | core::result::unwrap_failed::&lt;multiboot2_common::MemoryError&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff884445f9 | 54 | core::panicking::assert_failed::&lt;usize, usize&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88444930 | 25 | core::result::unwrap_failed::&lt;ostd::mm::frame::meta::GetFrameError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451780 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;256&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884517a0 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;16&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884517c0 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;512&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884517e0 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;32&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451800 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;1024&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451820 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;64&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451840 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;2048&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451860 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;128&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff88451880 | 23 | core::result::unwrap_failed::&lt;ostd::mm::frame::Frame&lt;ostd::mm::frame::linked_list::Link&lt;ostd::mm::heap::slab::SlabMeta&lt;8&gt;&gt;&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884518a0 | 21 | core::result::unwrap_failed::&lt;core::alloc::AllocError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884518c0 | 25 | core::result::unwrap_failed::&lt;ostd::mm::frame::meta::GetFrameError&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff88461b30 | 11 | ostd::panic::abort | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff88462cba | 54 | core::panicking::assert_failed::&lt;x86_64::registers::segmentation::SegmentSelector, x86_64::registers::segmentation::SegmentSelector&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff88462cf0 | 54 | core::panicking::assert_failed::&lt;u8, u8&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a130 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::AnddHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a150 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::AtsrHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a170 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::DrhdHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a190 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::RmrrHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a1b0 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::SatcHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a1d0 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::SidpHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a1f0 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::DeviceScopeHeader&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a210 | 31 | core::result::unwrap_failed::&lt;zerocopy::error::SizeError&lt;&amp;[u8], ostd::arch::kernel::acpi::remapping::Rhsa&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a230 | 23 | core::result::unwrap_failed::&lt;core::num::nonzero::NonZero&lt;usize&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a250 | 31 | core::result::unwrap_failed::&lt;bitvec::ptr::span::BitSpanError&lt;u64&gt;&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a270 | 30 | core::result::unwrap_failed::&lt;acpi::AcpiError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a290 | 31 | core::result::unwrap_failed::&lt;smallvec::CollectionAllocErr&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a2b0 | 25 | core::result::unwrap_failed::&lt;tdx_guest::AcceptError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a2d0 | 42 | core::result::unwrap_failed::&lt;tdx_guest::TopologyError&gt; (.llvm.5830079423327340917) | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a300 | 21 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a320 | 42 | core::result::unwrap_failed::&lt;multiboot2::boot_information::LoadError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a350 | 25 | core::result::unwrap_failed::&lt;tdx_guest::tdcall::TdCallError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a370 | 25 | core::result::unwrap_failed::&lt;ostd::error::Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a390 | 25 | core::result::unwrap_failed::&lt;core::num::error::TryFromIntError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a3b0 | 16 | core::result::unwrap_failed::&lt;core::str::error::Utf8Error&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a3c0 | 21 | core::result::unwrap_failed::&lt;core::alloc::layout::LayoutError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a3e0 | 16 | core::result::unwrap_failed::&lt;ostd::mm::page_table::PageTableError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a3f0 | 21 | core::result::unwrap_failed::&lt;ostd::cpu::id::CpuIdFromIntError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a410 | 16 | core::result::unwrap_failed::&lt;ostd::arch::iommu::IommuError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a420 | 16 | core::result::unwrap_failed::&lt;ostd::arch::tdx_guest::PageConvertError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a430 | 21 | core::result::unwrap_failed::&lt;ostd::boot::memory_region::ArrayFullError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a450 | 21 | core::result::unwrap_failed::&lt;ostd::util::range_alloc::RangeAllocError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a470 | 21 | core::result::unwrap_failed::&lt;x86_64::structures::paging::page::AddressNotAligned&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a490 | 25 | core::result::unwrap_failed::&lt;ostd::mm::frame::meta::GetFrameError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a4b0 | 37 | core::result::unwrap_failed::&lt;ostd::arch::kernel::apic::ApicInitError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8846a4e0 | 21 | core::result::unwrap_failed::&lt;()&gt; | named runtime failure API / inspected handler or abort implementation |
| other | 0xffffffff884753c0 | 119 | ostd::mm::dma::util::panic_page_convert_error | named runtime failure API / inspected handler or abort implementation |
| alloc | 0xffffffff88493660 | 15 | __rustc::__rust_alloc_error_handler | named runtime failure API / inspected handler or abort implementation |
| alloc | 0xffffffff884947b0 | 317 | ostd::mm::heap::handle_alloc_error (.llvm.14914111020658555667) | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8849e150 | 37 | core::result::unwrap_failed::&lt;core::fmt::Error&gt; (.llvm.13414093338772286030) | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8849e180 | 25 | core::result::unwrap_failed::&lt;tdx_guest::ve::MmioError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8849e1a0 | 25 | core::result::unwrap_failed::&lt;tdx_guest::tdvmcall::TdVmcallError&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff8849e1c0 | 35 | core::result::unwrap_failed::&lt;iced_x86::iced_error::IcedError&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff884a12f0 | 54 | core::panicking::assert_failed::&lt;u32, u32&gt; | named runtime failure API / inspected handler or abort implementation |
| unwrap_result | 0xffffffff884a5730 | 21 | core::result::unwrap_failed::&lt;gimli::read::util::sealed::CapacityFull&gt; | named runtime failure API / inspected handler or abort implementation |
| assert | 0xffffffff884a6bc8 | 54 | core::panicking::assert_failed::&lt;usize, usize&gt; | named runtime failure API / inspected handler or abort implementation |

## Code-size estimate

**192,846 bytes** in 10,535 decoded straight-line fragments ending at a sink call/jmp (4.22% of .text); sink transfer instructions alone occupy **52,675 bytes**. Fragments start at entry/branch targets or after a call/branch. This is a reproducible local footprint proxy, not an estimate of bytes that the linker could remove: it can overcount shared setup and undercount preceding guards, argument setup split by calls, sink bodies, messages, location records and alignment. No strings/location ownership claim is made. All sink transfers in this image are CALL instructions; tail JMP handling is implemented and regression-tested, but adds no sites in this image.

## Reproducible source cross-check

Uniform random sample of 15 distinct sites from the 218 sites with innermost source crate aster-core and a nonzero DWARF line, sorted by address before sampling, Python Random seed 20261223. Sites whose line is zero are in the census but cannot be line-checked and are excluded from this sample. The source line and ±3 lines were opened; notes are manual observations, not automatic syntax classifications. Source/ELF correspondence relies on this checkout matching the build; DWARF is not a source-content attestation.

| Site | Kind | Innermost source | Observed Rust construct |
| --- | --- | --- | --- |
| 0xffffffff882da7a3 | explicit | kernel/core/src/device/misc/tdxguest.rs:126 | todo!() for an unhandled TdCallError variant. |
| 0xffffffff88293ea0 | bounds | kernel/core/src/fs/fs_impls/overlayfs/inode/lookup.rs:370 | Bounds check for lower_layers[layer_index - 1]. |
| 0xffffffff8823ddbe | explicit | kernel/core/src/process/signal/sig_num.rs:30 | panic!("invalid signal number") in SigNum::from_u8. |
| 0xffffffff880f8194 | bounds | kernel/core/src/sched/sched_class/real_time.rs:114 | Bounds check for self.queue[usize::from(prio)]. |
| 0xffffffff8829a592 | explicit | kernel/core/src/fs/fs_impls/overlayfs/inode/dir/rename.rs:607 | unreachable!() when target_opaque_needed has no visible target inode. |
| 0xffffffff882f796e | bounds | kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs:780 | Bounds check for indirect_blocks[indirect_blk_idx + 1]. |
| 0xffffffff88301157 | explicit | kernel/core/src/util/read_cstring.rs:142 | unreachable!() after the has_zero byte search. |
| 0xffffffff88105522 | explicit | kernel/core/src/process/posix_thread/mod.rs:181 | assert!(signalled_waker.is_none()); lowered to core::panicking::panic (explicit kind). |
| 0xffffffff88104bb5 | explicit | kernel/core/src/process/posix_thread/mod.rs:181 | The same assert!(signalled_waker.is_none()), in a different instantiated caller. |
| 0xffffffff881080b1 | explicit | kernel/core/src/process/posix_thread/mod.rs:181 | The same assert!(signalled_waker.is_none()), in another instantiated caller. |
| 0xffffffff88110c47 | explicit | kernel/core/src/fs/fs_impls/overlayfs/inode/xattr.rs:73 | unreachable!() for an unsupported overlay xattr namespace/type combination. |
| 0xffffffff8829990e | explicit | kernel/core/src/arch/x86/ptrace.rs:401 | unreachable!() for an unexpected debug-register index. |
| 0xffffffff882d4d86 | bounds | kernel/core/src/device/tty/vt/manager/mod.rs:463 | Bounds check for self.state.gens[target.to_zero_based()] on the read side of wrapping_add. |
| 0xffffffff88187f83 | arith | kernel/core/src/fs/fs_impls/exfat/inode.rs:234 | Integer division by self.fs().sector_size(); sink is panic_const_div_by_zero. |
| 0xffffffff88254e16 | other | kernel/core/src/fs/fs_impls/procfs/template/dir.rs:66 | parent.upgrade().unwrap().fs(): this instruction calls panic_arc_overflow from Weak::upgrade strong-count checking; the Option unwrap failure is a separate site. |

## Approximations, direction and scope

* Direct edges include call, inter-function jmp, cross-function conditional branches, and fallthrough. Intra-function jumps are CFG edges, not tail calls. A transfer into a function interior maps to its containing symbol, over-approximating whole-function behavior. All syntactic edges are included, including infeasible branches, so direct reachability can over-approximate executable paths. Edges after nonreturning calls or exception landing pads can likewise be infeasible; they are retained conservatively.

* Indirect calls/jumps are counted separately and never guessed. This under-approximates full reachability. Jump tables are counted as indirect jumps even when they stay inside one function, which makes the strict clean set smaller. No dispatch/vtable/interrupt/unwind target resolution is performed.

* Inlining places a callee's panic instruction in the caller's symbol. Every available DWARF inline frame is preserved, innermost and outermost are both explicit. Limited line tables may omit inline ancestry; no ancestry is invented. LLVM cold-block/site merging can merge multiple source failures into one instruction, so this is a machine-site census and can undercount source constructs. Outlined cold functions have separate graph nodes; their source can be unknown or compiler-generated.

* STT_FUNC ranges come from ELF sizes, aliases are coalesced, zero-size and uncovered assembly labels receive inferred boundaries. Their safety is not certified. Overlapping ranges assign each instruction to the latest entry address; fallthrough links shared suffixes, and both entries are excluded from the strict clean set. .bsp_boot/.ap_boot can contain mixed 16/32/64-bit code/data; objdump's x86-64 decoding there is not a valid boot proof. Unowned padding/data is reported separately. UD2/UD1 inside function ranges are separately reported as potential failure origins (possibly unreachable, hence over-approximation); INT3 padding and ordinary HLT are not automatically panic sinks. CPU exceptions/debug traps and arbitrary termination mechanisms can therefore be missed.

* Named sinks rely on inspected runtime contracts and symbol names. Structural discovery is deliberately incomplete for cycles, indirect dispatch and unsupported instructions. Unknown panic mechanisms or failure paths hidden in assembly can cause undercounting. The low TCB still includes this parser, ELF symbols/DWARF, rust-objdump's decoder and addr2line; formal verification would need to validate these or replace them with checked certificates.

* Allocation exclusion is an explicit path assumption, not derived from the binary. No kernel entry-point set has been proved complete, and direct reachability is syntactic rather than a feasibility proof. Compiler correctness alone is not sufficient for this prototype to certify the entire kernel.

### Attribution and decoding diagnostics

```json

{
  "attribution": {
    "missing_innermost_line": 755,
    "missing_outermost_line": 811,
    "multiple_frames": 9041,
    "symbol_core_source_elsewhere": 4315
  },
  "diagnostics": {
    "parsed_instructions": 1113033,
    "unowned_disassembled_bytes": {
      ".text": 70521
    },
    "unowned_instruction_mnemonics": {
      "int3": 70521
    },
    "unowned_control_transfers": [],
    "unparsed_instruction_lines": [],
    "overlapping_symbol_regions": [
      {
        "first": "0xffffffff8849643c",
        "second": "0xffffffff8849645f"
      }
    ],
    "raw_stt_func_symbols": 12338
  },
  "trap_instruction_count": 1051,
  "functions_reaching_traps": 7052,
  "tools": {
    "objdump": "LLVM (http://llvm.org/):",
    "nm": "llvm-nm, compatible with GNU nm",
    "symbolizer": "GNU addr2line (GNU Binutils for Ubuntu) 2.42"
  }
}

```

## Machine-readable artifacts

`sites.jsonl.gz` contains all sites and complete available inline stacks. `summary.json` contains metrics, sink inventory, sample source excerpts and provenance. `functions.jsonl.gz` contains each graph node, aliases, direct successors, indirect counts, unresolved transfers and membership flags for the reachability/clean sets. Temporary disassembly/symbolizer files are removed by default.

## Validation

| Check | Result |
| --- | --- |
| readobj function aliases / distinct entries | 12338 / 10515 matched |
| readobj .text bytes | 4572350 matched |
| Direct-transfer targets decoded from ELF bytes | All 10535 matched |
| Independent fresh objdump site census | All 10535 matched; no missing/extra entries |
| Independent indirect call / jump census | 5632 / 2004 matched |
| Forward-edge reachability fixed points | Both allocation modes matched reverse-BFS results |
| Strict clean sets | Closed under direct edges; no local indirect/unknown/trap hazards |
| Metrics and table partitions | Consistent |
| Source sample | 15 reviewed excerpts match current files |
| Regression tests | 13 passed |

See validation.json for the validation implementation hash. All 15 manually reviewed source excerpts are stored in summary.json.
