# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:478` | `ipc::semaphore::system_v::sem::perform_atomic_semop` | call to core[c3cc]::panicking::panic may panic: MightPanic(NoMIRAvailable) |
