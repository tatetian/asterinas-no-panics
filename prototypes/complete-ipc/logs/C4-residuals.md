# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:255` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::new` | call to core[c3cc]::panicking::panic may panic: MightPanic(NoMIRAvailable) |
