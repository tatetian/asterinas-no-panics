# Measured curve

| Stage | Scope bodies | Body checks | Clean bodies | Clean % | Diagnostics | Wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| baseline-final | 21231 | 21231 | 14091 | 66.37 | 21476 | 388.6 |
| S1 | 21231 | 21221 | 14123 | 66.52 | 21026 | 817.0 |
| S2 | 21231 | 21221 | 14580 | 68.67 | 15463 | 511.6 |
| S3 | 21231 | 21231 | 14581 | 68.68 | 15512 | 439.7 |
| S4 | 21231 | 21231 | 14625 | 68.89 | 15228 | 413.2 |
| S5 | 21231 | 21231 | 14756 | 69.50 | 14782 | 419.2 |

## Comparable diagnostic kinds

| Kind | baseline-final | S1 | S2 | S3 | S4 | S5 |
|---|---:|---:|---:|---:|---:|---:|
| assert | 193 | 168 | 168 | 171 | 171 | 171 |
| direct-panic | 280 | 275 | 275 | 276 | 279 | 279 |
| callee-conditional | 4124 | 2357 | 2370 | 2376 | 2379 | 2089 |
| callee-total | 7956 | 7584 | 2038 | 2041 | 1776 | 1590 |
| callee-unknown | 6778 | 6694 | 6665 | 6691 | 6664 | 6657 |
| dyn/indirect | 1302 | 1278 | 1280 | 1295 | 1295 | 1289 |
| refinement | 1 | 1817 | 1819 | 1816 | 1819 | 1862 |
| flux-internal | 842 | 853 | 848 | 846 | 845 | 845 |

## Final residual provenance

| Category | Diagnostics |
|---|---:|
| unknown external effect (unaudited or callback-dependent) | 6657 |
| unwrap/expect precondition | 1632 |
| audited total: missing contract/effect | 1590 |
| conditional library effect (contract missing) | 1514 |
| indirect/generic effect | 1289 |
| tool limitation | 845 |
| context: requires non-atomic context (ctx-assumption, open) | 575 |
| explicit panic | 279 |
| library bounds/length precondition | 176 |
| compiler assertion (bounds/division/etc.) | 171 |
| other library/refinement precondition | 45 |
| other refinement obligation | 9 |

Compiler assertions: assertion might fail: possible division by zero: 22, assertion might fail: possible out-of-bounds access: 145, assertion might fail: possible remainder with a divisor of zero: 4.

## Residual by top-level module

Counts below are diagnostics, including multiplicity; ledger-summary.md separately counts deduplicated sink records.

| Module | Diagnostics | Checks | Panic | Refinement | Conditional call | Total call | Unknown call | Indirect | Tool |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| arch | 241 | 0 | 2 | 16 | 10 | 25 | 119 | 3 | 66 |
| boot | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| context | 25 | 0 | 0 | 2 | 3 | 0 | 19 | 1 | 0 |
| device | 1021 | 15 | 6 | 110 | 111 | 91 | 506 | 49 | 133 |
| driver | 5 | 0 | 0 | 0 | 0 | 2 | 3 | 0 | 0 |
| error | 7 | 0 | 1 | 0 | 0 | 2 | 3 | 1 | 0 |
| events | 108 | 3 | 1 | 2 | 18 | 13 | 58 | 13 | 0 |
| fs | 4844 | 64 | 107 | 321 | 896 | 629 | 2209 | 424 | 194 |
| init | 56 | 0 | 1 | 9 | 6 | 2 | 33 | 3 | 2 |
| ipc | 219 | 3 | 0 | 12 | 28 | 12 | 98 | 25 | 41 |
| net | 1465 | 15 | 30 | 148 | 240 | 136 | 728 | 87 | 81 |
| power | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| process | 1606 | 15 | 56 | 202 | 354 | 148 | 604 | 141 | 86 |
| sched | 234 | 12 | 5 | 16 | 30 | 24 | 107 | 40 | 0 |
| security | 211 | 1 | 0 | 13 | 27 | 24 | 132 | 12 | 2 |
| syscall | 2963 | 36 | 7 | 769 | 194 | 281 | 1156 | 349 | 171 |
| thread | 174 | 0 | 0 | 28 | 26 | 34 | 78 | 8 | 0 |
| time | 288 | 2 | 3 | 22 | 30 | 55 | 137 | 28 | 11 |
| util | 505 | 1 | 8 | 108 | 39 | 33 | 228 | 44 | 44 |
| vdso | 79 | 1 | 2 | 14 | 7 | 6 | 34 | 1 | 14 |
| vm | 728 | 3 | 50 | 70 | 70 | 73 | 402 | 60 | 0 |

## Top 40 files

External macro coordinates are mapped to the outermost aster-core expansion when available. Counts retain diagnostic multiplicity.

| File | Diagnostics |
|---|---:|
| kernel/core/src/context.rs | 601 |
| kernel/core/src/process/signal/c_types.rs | 306 |
| kernel/core/src/syscall/mod.rs | 249 |
| kernel/core/src/syscall/arch/x86.rs | 246 |
| kernel/core/src/fs/fs_impls/exfat/dentry.rs | 211 |
| kernel/core/src/fs/fs_impls/ramfs/fs.rs | 188 |
| kernel/core/src/fs/file/file_table.rs | 187 |
| kernel/core/src/net/socket/util/ioctl.rs | 184 |
| kernel/core/src/fs/fs_impls/exfat/inode.rs | 174 |
| kernel/core/src/device/fb.rs | 159 |
| kernel/core/src/fs/fs_impls/cgroupfs/systree_node.rs | 157 |
| kernel/core/src/vm/page_cache/vmo/mod.rs | 153 |
| kernel/core/src/fs/fs_impls/ext2/super_block.rs | 149 |
| kernel/core/src/device/misc/tdxguest.rs | 145 |
| kernel/core/src/fs/vfs/path/mount.rs | 139 |
| kernel/core/src/arch/x86/ptrace.rs | 132 |
| kernel/core/src/vm/vmar/vm_mapping.rs | 131 |
| kernel/core/src/fs/fs_impls/ext2/xattr.rs | 108 |
| kernel/core/src/fs/fs_impls/virtiofs/inode/ops.rs | 108 |
| kernel/core/src/device/tty/termio.rs | 105 |
| kernel/core/src/arch/x86/cpu.rs | 95 |
| kernel/core/src/fs/fs_impls/ext2/block_group.rs | 95 |
| kernel/core/src/device/evdev/file.rs | 94 |
| kernel/core/src/net/socket/netlink/message/segment/header.rs | 94 |
| kernel/core/src/fs/vfs/path/dentry.rs | 87 |
| kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs | 87 |
| kernel/core/src/syscall/statx.rs | 85 |
| kernel/core/src/security/tsm.rs | 83 |
| kernel/core/src/fs/fs_impls/virtiofs/inode/mod.rs | 80 |
| kernel/core/src/vdso.rs | 79 |
| kernel/core/src/fs/fs_impls/cgroupfs/controller/cpu.rs | 77 |
| kernel/core/src/fs/vfs/notify/inotify.rs | 76 |
| kernel/core/src/fs/fs_impls/cgroupfs/controller/mod.rs | 74 |
| kernel/core/src/ipc/semaphore/system_v/sem_set.rs | 74 |
| kernel/core/src/fs/vfs/path/mount_propagation.rs | 71 |
| kernel/core/src/ipc/semaphore/system_v/sem.rs | 70 |
| kernel/core/src/process/posix_thread/futex.rs | 70 |
| kernel/core/src/fs/fs_impls/ext2/inode/mod.rs | 69 |
| kernel/core/src/fs/fs_impls/overlayfs/fs/mount/options.rs | 69 |
| kernel/core/src/fs/fs_impls/ext2/fs.rs | 67 |

## Callee concentration

Counts include direct callees reported by Flux (including explicit panic helpers), not callee-less refinement or indirect diagnostics.

| Stage | Call diagnostics | Distinct callees | Callees for 50% | For 80% | For 90% |
|---|---:|---:|---:|---:|---:|
| baseline-final | 20440 | 1423 | 30 | 147 | 354 |
| S5 | 11904 | 1332 | 44 | 230 | 485 |
