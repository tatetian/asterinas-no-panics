# Final source-location residual diagnostics

| Location | Diagnostic | Reason |
|---|---|---|
| `kernel/core/src/ipc/ipc_ids.rs:25:9` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/ipc_ids.rs:23:32` | call to id_alloc[8257]::{impl#0}::with_capacity may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:25:9` | call to id_alloc[8257]::{impl#0}::alloc_specific may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:29:27` | call to ostd[379f]::sync::spin::{impl#0}::new may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ns.rs:55:9` | call to spin[deee]::once::{impl#4}::call_once may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ns.rs:56:25` | call to alloc[95af]::rcs::arc::{impl#32}::clone may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:106:23` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:136:9` | call to core[c3cc]::fmt::{impl#13}::debug_struct may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:136:9` | call to core[c3cc]::fmt::builders::{impl#4}::field may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:136:9` | call to core[c3cc]::fmt::builders::{impl#4}::field may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:136:9` | call to core[c3cc]::fmt::builders::{impl#4}::field may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:136:9` | call to core[c3cc]::fmt::builders::{impl#4}::finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:291:13` | call to alloc[95af]::collections::linked_list::{impl#8}::retain may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:276:48` | call to core[c3cc]::convert::{impl#3}::into may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:219:16` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:244:13` | call to alloc[95af]::collections::linked_list::{impl#8}::push_back may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:225:32` | call to alloc[95af]::collections::linked_list::{impl#31}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:227:25` | call to ostd[379f]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:246:13` | call to alloc[95af]::collections::linked_list::{impl#8}::push_back may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:238:22` | call to alloc[95af]::rcs::arc::{impl#32}::clone may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:239:31` | call to ostd[379f]::sync::wait::{impl#4}::new_pair may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:388:13` | call to alloc[95af]::collections::linked_list::{impl#7}::append may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:386:28` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:387:12` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:394:9` | call to alloc[95af]::collections::linked_list::{impl#7}::append may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:393:51` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:414:12` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:440:13` | call to alloc[95af]::collections::linked_list::{impl#7}::append may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:440:36` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:465:24` | assertion might fail: possible out-of-bounds access | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:140:27` | call to core[c3cc]::iter::adapters::filter::{impl#3}::count may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:134:21` | call to ostd[379f]::sync::mutex::{impl#1}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:143:26` | call to core[c3cc]::result::{impl#34}::eq may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:138:26` | call to core[c3cc]::result::{impl#34}::eq may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:135:27` | call to core[c3cc]::iter::adapters::filter::{impl#3}::count may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:156:21` | call to core[c3cc]::iter::adapters::filter::{impl#3}::count may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:159:26` | call to core[c3cc]::result::{impl#34}::eq may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:155:21` | call to ostd[379f]::sync::mutex::{impl#1}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:193:17` | call to ostd[379f]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:191:24` | call to alloc[95af]::collections::linked_list::{impl#31}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:236:9` | call to ostd[379f]::sync::mutex::{impl#1}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:254:13` | call to alloc[95af]::vec::{impl#45}::push may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:252:24` | call to alloc[95af]::vec::{impl#0}::with_capacity may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:253:18` | call to core[c3cc]::iter::range::{impl#6}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:263:23` | call to alloc[95af]::vec::{impl#1}::into_boxed_slice may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:308:30` | call to alloc[95af]::collections::linked_list::{impl#16}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:299:30` | call to alloc[95af]::collections::linked_list::{impl#16}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:302:17` | call to ostd[379f]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:311:17` | call to ostd[379f]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/syscall/semctl.rs:50:17` | call to aster_core[dd80]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semctl.rs:42:20` | call to ostd[379f]::mm::io::VmIo::write_val may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/syscall/semctl.rs:42:20` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semctl.rs:60:17` | call to aster_core[dd80]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semctl.rs:25:15` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semop.rs:40:13` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semop.rs:40:13` | call to ostd[379f]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/syscall/semop.rs:73:21` | call to ostd[379f]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/syscall/semop.rs:72:14` | call to core[c3cc]::iter::range::{impl#6}::next may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semop.rs:73:9` | call to alloc[95af]::vec::{impl#45}::push may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semop.rs:71:22` | call to alloc[95af]::vec::{impl#0}::with_capacity may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/syscall/semop.rs:73:21` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:40:23` | call to ostd[379f]::sync::rwmutex::{impl#1}::read may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:42:28` | call to alloc[95af]::collections::btree::map::{impl#20}::get may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:58:27` | call to ostd[379f]::sync::rwmutex::{impl#1}::write may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:60:38` | call to alloc[95af]::collections::btree::map::{impl#20}::entry may panic: MightPanic(UnresolvedCall(DefId(1:3733 ~ core[c3cc]::clone::Clone::clone))) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:64:20` | call to alloc[95af]::collections::btree::map::entry::{impl#7}::get may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:67:9` | call to ostd[379f]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:65:9` | call to alloc[95af]::collections::btree::map::entry::{impl#7}::remove may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:67:9` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:79:27` | call to ostd[379f]::sync::rwmutex::{impl#1}::write may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:85:23` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/ipc_ids.rs:93:17` | call to ostd[379f]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:90:28` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:81:24` | call to ostd[379f]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:81:24` | call to id_alloc[8257]::{impl#0}::alloc may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:85:23` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/ipc_ids.rs:97:9` | call to alloc[95af]::collections::btree::map::{impl#20}::insert may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:93:17` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:123:17` | call to ostd[379f]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:123:17` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:111:12` | call to ostd[379f]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:109:27` | call to ostd[379f]::sync::rwmutex::{impl#1}::write may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:111:12` | call to id_alloc[8257]::{impl#0}::alloc_specific may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ids.rs:127:9` | call to alloc[95af]::collections::btree::map::{impl#20}::insert may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:120:28` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/ipc_ids.rs:133:10` | call to core[c3cc]::fmt::{impl#13}::write_str may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/ipc_ns.rs:107:13` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/ipc_ns.rs:106:13` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/ipc_ns.rs:105:9` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:23` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field3_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to zerocopy[1b78]::_#6::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to zerocopy[1b78]::_#6::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to zerocopy[1b78]::_#34::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23:1` | call to zerocopy[1b78]::_#34::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:31:23` | call to core[c3cc]::fmt::{impl#13}::debug_c_like_enum_write_str may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:31:30` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::sync::atomic::{impl#46}::swap may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::sync::atomic::{impl#46}::compare_exchange may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::ops::function::FnMut::call_mut may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::sync::atomic::{impl#46}::update may panic: MightPanic(UnresolvedCall(DefId(1:4806 ~ core[c3cc]::ops::function::FnMut::call_mut))) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::sync::atomic::{impl#46}::try_update may panic: MightPanic(UnresolvedCall(DefId(1:4806 ~ core[c3cc]::ops::function::FnMut::call_mut))) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::ops::function::FnMut::call_mut may panic: MightPanic(NotInCallGraph) | generic/indirect effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | call to core[c3cc]::option::{impl#0}::map may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:48:1` | refinement type error | value/state relation not proved |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:60:23` | call to core[c3cc]::fmt::{impl#13}::write_str may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:60:23` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:60:30` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:144:10` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field2_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:34:10` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field5_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:23` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to zerocopy[1b78]::_#39::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to zerocopy[1b78]::_#39::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to zerocopy[1b78]::_#34::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:54:1` | call to zerocopy[1b78]::_#34::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:23` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to zerocopy[1b78]::_#39::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to zerocopy[1b78]::_#39::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to zerocopy[1b78]::_#34::{impl#0}::raw_from_ptr_len may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to core[c3cc]::ptr::non_null::{impl#3}::new_unchecked may panic: MightPanic(Transitive) | transitive panic effect unresolved |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:75:1` | call to zerocopy[1b78]::_#34::{impl#0}::pointer_to_metadata may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:100:10` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field3_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/semaphore/system_v/mod.rs:11:27` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/mod.rs:27:27` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/mod.rs:43:23` | call to core[c3cc]::fmt::{impl#13}::debug_c_like_enum_write_str may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
| `kernel/core/src/ipc/mod.rs:58:10` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) | external callee lacks a usable contract |
