# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/ipc_ids.rs:26` | `ipc::ipc_ids::IpcIds::<T>::new` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:26` | `ipc::ipc_ids::IpcIds::<T>::new` | call to id_alloc[8257]::{impl#0}::alloc_specific may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:24` | `ipc::ipc_ids::IpcIds::<T>::new` | call to id_alloc[8257]::{impl#0}::with_capacity may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ns.rs:55` | `ipc::ipc_ns::IpcNamespace::get_init_singleton` | call to spin[deee]::once::{impl#4}::call_once may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:202` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::setval` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:321` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:312` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::ops::Drop>::drop` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semctl.rs:25` | `syscall::semctl::sys_semctl` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:50` | `syscall::semctl::sys_semctl` | call to aster_core[6934]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | call to ostd[0e74]::mm::io::VmIo::write_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semctl.rs:42` | `syscall::semctl::sys_semctl` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semctl.rs:60` | `syscall::semctl::sys_semctl` | call to aster_core[6934]::ipc::semaphore::system_v::sem_set::{impl#1}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/syscall/semop.rs:40` | `syscall::semop::sys_semtimedop` | call to ostd[0e74]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semop.rs:74` | `syscall::semop::do_sys_semtimedop` | call to ostd[0e74]::mm::io::VmIo::read_val may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/syscall/semop.rs:74` | `syscall::semop::do_sys_semtimedop` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:44` | `ipc::ipc_ids::IpcIds::<T>::with` | call to alloc[95af]::collections::btree::map::{impl#20}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:62` | `ipc::ipc_ids::IpcIds::<T>::remove` | call to alloc[95af]::collections::btree::map::{impl#20}::entry may panic: MightPanic(UnresolvedCall(DefId(1:3733 ~ core[c3cc]::clone::Clone::clone))) |
| `kernel/core/src/ipc/ipc_ids.rs:66` | `ipc::ipc_ids::IpcIds::<T>::remove` | call to alloc[95af]::collections::btree::map::entry::{impl#7}::get may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:69` | `ipc::ipc_ids::IpcIds::<T>::remove` | call to ostd[0e74]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:67` | `ipc::ipc_ids::IpcIds::<T>::remove` | call to alloc[95af]::collections::btree::map::entry::{impl#7}::remove may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:69` | `ipc::ipc_ids::IpcIds::<T>::remove` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:95` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to ostd[0e74]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:87` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:92` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ids.rs:83` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to ostd[0e74]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:83` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to id_alloc[8257]::{impl#0}::alloc may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:87` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | refinement type error |
| `kernel/core/src/ipc/ipc_ids.rs:99` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to alloc[95af]::collections::btree::map::{impl#20}::insert may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:95` | `ipc::ipc_ids::IpcIds::<T>::insert_auto` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:133` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to alloc[95af]::collections::btree::map::{impl#20}::insert may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/ipc_ids.rs:126` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ids.rs:129` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to id_alloc[8257]::{impl#0}::free may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:117` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to ostd[0e74]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:117` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to id_alloc[8257]::{impl#0}::alloc_specific may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ids.rs:129` | `ipc::ipc_ids::IpcIds::<T>::insert_at` | call to ostd[0e74]::sync::spin::{impl#2}::lock may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/ipc_ns.rs:105` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) |
| `kernel/core/src/ipc/ipc_ns.rs:107` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::ops::function::FnOnce::call_once may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/ipc_ns.rs:106` | `ipc::ipc_ns::IpcNamespace::with_sem_set` | call to core[c3cc]::result::{impl#28}::from_residual may panic: MightPanic(UnresolvedCall(DefId(1:4085 ~ core[c3cc]::convert::From::from))) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:23` | `<ipc::semaphore::system_v::sem::SemBuf as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field3_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:33` | `<ipc::semaphore::system_v::sem::Status as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_c_like_enum_write_str may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:33` | `<ipc::semaphore::system_v::sem::Status as core::cmp::PartialEq>::eq` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::new` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::load` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::store` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | call to core[c3cc]::sync::atomic::{impl#46}::swap may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::swap` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | call to core[c3cc]::convert::Into::into may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | call to core[c3cc]::sync::atomic::{impl#46}::compare_exchange may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::compare_exchange` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | call to core[c3cc]::ops::function::FnMut::call_mut may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | call to core[c3cc]::sync::atomic::{impl#46}::update may panic: MightPanic(UnresolvedCall(DefId(1:4806 ~ core[c3cc]::ops::function::FnMut::call_mut))) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::update` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | call to core[c3cc]::ops::function::FnMut::call_mut may panic: MightPanic(NotInCallGraph) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | call to core[c3cc]::option::{impl#0}::map may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | refinement type error |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:50` | `ipc::semaphore::system_v::sem::AtomicStatus::try_update` | call to core[c3cc]::sync::atomic::{impl#46}::try_update may panic: MightPanic(UnresolvedCall(DefId(1:4806 ~ core[c3cc]::ops::function::FnMut::call_mut))) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:66` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:66` | `<ipc::semaphore::system_v::sem::PendingBlocker as core::cmp::PartialEq>::eq` | call to core[c3cc]::intrinsics::discriminant_value may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:159` | `<ipc::semaphore::system_v::sem::Semaphore as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field2_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:255` | `ipc::semaphore::system_v::sem::sem_op` | call to ostd[0e74]::sync::wait::{impl#4}::new_pair may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:243` | `ipc::semaphore::system_v::sem::sem_op` | call to ostd[0e74]::sync::wait::{impl#6}::wake_up may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:307` | `ipc::semaphore::system_v::sem::sem_op` | call to alloc[95af]::collections::linked_list::{impl#8}::retain may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:292` | `ipc::semaphore::system_v::sem::sem_op` | call to core[c3cc]::convert::{impl#3}::into may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:235` | `ipc::semaphore::system_v::sem::sem_op` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:405` | `ipc::semaphore::system_v::sem::update_pending_alter` | call to core[c3cc]::cmp::PartialEq::ne may panic: MightPanic(Transitive) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:34` | `<ipc::semaphore::system_v::sem_set::SemaphoreSet as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field5_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:55` | `<ipc::semaphore::system_v::sem_set::IpcPerm as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:76` | `<ipc::semaphore::system_v::sem_set::SemidDs as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:101` | `<ipc::semaphore::system_v::sem_set::SemSetInner as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field3_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/semaphore/system_v/mod.rs:11` | `<ipc::semaphore::system_v::PermissionMode as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/mod.rs:27` | `<ipc::IpcFlags as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_field1_finish may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/mod.rs:43` | `<ipc::IpcControlCmd as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_c_like_enum_write_str may panic: MightPanic(NoMIRAvailable) |
| `kernel/core/src/ipc/mod.rs:58` | `<ipc::IpcPermission as core::fmt::Debug>::fmt` | call to core[c3cc]::fmt::{impl#13}::debug_struct_fields_finish may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/internal.rs:20` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::hash::Hash>::hash` | call to core[c3cc]::hash::impls::{impl#10}::hash may panic: MightPanic(UnresolvedCall(DefId(1:14193 ~ core[c3cc]::hash::Hasher::write_u16))) |
| `flux-vendor/bitflags/src/internal.rs:74` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Display>::fmt` | call to bitflags[9a35]::parser::to_writer may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/internal.rs:82` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::str::FromStr>::from_str` | call to bitflags[9a35]::parser::from_str may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:171` | `ipc::semaphore::system_v::_::InternalBitFlags::all` | call to bitflags[9a35]::traits::{impl#0}::value may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:171` | `ipc::semaphore::system_v::_::InternalBitFlags::all` | assertion might fail: possible out-of-bounds access |
| `flux-vendor/bitflags/src/public.rs:224` | `ipc::semaphore::system_v::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:365` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Binary>::fmt` | call to core[c3cc]::fmt::num::{impl#20}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:376` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::Octal>::fmt` | call to core[c3cc]::fmt::num::{impl#22}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:387` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::LowerHex>::fmt` | call to core[c3cc]::fmt::num::{impl#24}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:398` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::fmt::UpperHex>::fmt` | call to core[c3cc]::fmt::num::{impl#26}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:506` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::iter::Extend<ipc::semaphore::system_v::_::InternalBitFlags>>::extend` | call to core[c3cc]::iter::traits::collect::IntoIterator::into_iter may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:506` | `<ipc::semaphore::system_v::_::InternalBitFlags as core::iter::Extend<ipc::semaphore::system_v::_::InternalBitFlags>>::extend` | call to core[c3cc]::iter::traits::iterator::Iterator::next may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:316` | `ipc::semaphore::system_v::_::InternalBitFlags::iter` | call to bitflags[9a35]::iter::{impl#1}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:329` | `ipc::semaphore::system_v::_::InternalBitFlags::iter_names` | call to bitflags[9a35]::iter::{impl#4}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:506` | `ipc::semaphore::system_v::_::<impl core::iter::Extend<ipc::semaphore::system_v::PermissionMode> for ipc::semaphore::system_v::PermissionMode>::extend` | call to core[c3cc]::iter::traits::iterator::Iterator::next may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:506` | `ipc::semaphore::system_v::_::<impl core::iter::Extend<ipc::semaphore::system_v::PermissionMode> for ipc::semaphore::system_v::PermissionMode>::extend` | call to core[c3cc]::iter::traits::collect::IntoIterator::into_iter may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:316` | `ipc::semaphore::system_v::_::<impl ipc::semaphore::system_v::PermissionMode>::iter` | call to bitflags[9a35]::iter::{impl#1}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:329` | `ipc::semaphore::system_v::_::<impl ipc::semaphore::system_v::PermissionMode>::iter_names` | call to bitflags[9a35]::iter::{impl#4}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/internal.rs:20` | `<ipc::_::InternalBitFlags as core::hash::Hash>::hash` | call to core[c3cc]::hash::impls::{impl#11}::hash may panic: MightPanic(UnresolvedCall(DefId(1:14194 ~ core[c3cc]::hash::Hasher::write_u32))) |
| `flux-vendor/bitflags/src/internal.rs:74` | `<ipc::_::InternalBitFlags as core::fmt::Display>::fmt` | call to bitflags[9a35]::parser::to_writer may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/internal.rs:82` | `<ipc::_::InternalBitFlags as core::str::FromStr>::from_str` | call to bitflags[9a35]::parser::from_str may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:171` | `ipc::_::InternalBitFlags::all` | call to bitflags[9a35]::traits::{impl#0}::value may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:171` | `ipc::_::InternalBitFlags::all` | assertion might fail: possible out-of-bounds access |
| `flux-vendor/bitflags/src/public.rs:224` | `ipc::_::InternalBitFlags::from_name` | call to core[c3cc]::cmp::impls::{impl#9}::eq may panic: MightPanic(Transitive) |
| `flux-vendor/bitflags/src/public.rs:365` | `<ipc::_::InternalBitFlags as core::fmt::Binary>::fmt` | call to core[c3cc]::fmt::num::{impl#28}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:376` | `<ipc::_::InternalBitFlags as core::fmt::Octal>::fmt` | call to core[c3cc]::fmt::num::{impl#30}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:387` | `<ipc::_::InternalBitFlags as core::fmt::LowerHex>::fmt` | call to core[c3cc]::fmt::num::{impl#32}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:398` | `<ipc::_::InternalBitFlags as core::fmt::UpperHex>::fmt` | call to core[c3cc]::fmt::num::{impl#34}::fmt may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:506` | `<ipc::_::InternalBitFlags as core::iter::Extend<ipc::_::InternalBitFlags>>::extend` | call to core[c3cc]::iter::traits::collect::IntoIterator::into_iter may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:506` | `<ipc::_::InternalBitFlags as core::iter::Extend<ipc::_::InternalBitFlags>>::extend` | call to core[c3cc]::iter::traits::iterator::Iterator::next may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:316` | `ipc::_::InternalBitFlags::iter` | call to bitflags[9a35]::iter::{impl#1}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:329` | `ipc::_::InternalBitFlags::iter_names` | call to bitflags[9a35]::iter::{impl#4}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:506` | `ipc::_::<impl core::iter::Extend<ipc::IpcFlags> for ipc::IpcFlags>::extend` | call to core[c3cc]::iter::traits::collect::IntoIterator::into_iter may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:506` | `ipc::_::<impl core::iter::Extend<ipc::IpcFlags> for ipc::IpcFlags>::extend` | call to core[c3cc]::iter::traits::iterator::Iterator::next may panic: MightPanic(NotInCallGraph) |
| `flux-vendor/bitflags/src/public.rs:316` | `ipc::_::<impl ipc::IpcFlags>::iter` | call to bitflags[9a35]::iter::{impl#1}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
| `flux-vendor/bitflags/src/public.rs:329` | `ipc::_::<impl ipc::IpcFlags>::iter_names` | call to bitflags[9a35]::iter::{impl#4}::__private_const_new may panic: MightPanic(NoMIRAvailable) |
