# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/syscall/semctl.rs:50` | `syscall::semctl::sys_semctl` | call to aster_core[272c]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:60` | `syscall::semctl::sys_semctl` | call to aster_core[272c]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:76` | `ipc::ipc_ids::IpcIds::<T>::remove` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:99` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:94` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:94` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:99` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:96` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ids.rs:90` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:130` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ids.rs:121` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:133` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | refinement type error |
| `kernel/core/src/ipc/ipc_ns.rs:107` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:235` | `ipc::semaphore::system_v::sem::sem_op` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:405` | `ipc::semaphore::system_v::sem::update_pending_alter` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:225` | `ipc::semaphore::system_v::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:225` | `ipc::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
