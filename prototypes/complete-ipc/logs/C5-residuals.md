# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:175` | `ipc::semaphore::system_v::sem_set::SemaphoreSet::num_sems` | call to core[c3cc]::panicking::panic may panic: MightPanic(NoMIRAvailable) |
