# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/ipc_ns.rs:55` | `ipc::ipc_ns::IpcNamespace::get_init_singleton` | call to spin[deee]::once::{impl#4}::call_once may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:202` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::setval` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:321` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:312` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:60` | `syscall::semctl::sys_semctl` | call to aster_core[82ce]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:25` | `syscall::semctl::sys_semctl` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | call to ostd[0e74]::mm::io::VmIo::write_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semctl.rs:50` | `syscall::semctl::sys_semctl` | call to aster_core[82ce]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | call to ostd[0e74]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semop.rs:74` | `syscall::semop::do_sys_semtimedop` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semop.rs:74` | `syscall::semop::do_sys_semtimedop` | call to ostd[0e74]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:76` | `ipc::ipc_ids::IpcIds::<T>::remove` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:99` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ids.rs:94` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:94` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:102` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:90` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:102` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:124` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:136` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:133` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ns.rs:105` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) |
| `kernel/core/src/ipc/ipc_ns.rs:106` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) |
| `kernel/core/src/ipc/ipc_ns.rs:107` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:33` | `<ipc::semaphore::system_v::sem::Status as core::cmp::PartialEq>::eq` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:66` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::cmp::PartialEq>::eq` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:235` | `ipc::semaphore::system_v::sem::sem_op` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:255` | `ipc::semaphore::system_v::sem::sem_op` | call to ostd[0e74]::sync::wait::{impl#4}::new_pair may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:243` | `ipc::semaphore::system_v::sem::sem_op` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:307` | `ipc::semaphore::system_v::sem::sem_op` | call to alloc[95af]::collections::linked_list::{impl#8}::retain may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:292` | `ipc::semaphore::system_v::sem::sem_op` | call to core[c3cc]::convert::{impl#3}::into may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:405` | `ipc::semaphore::system_v::sem::update_pending_alter` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:225` | `ipc::semaphore::system_v::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:225` | `ipc::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
