# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:76` | `ipc::semaphore::system_v::sem::PendingOp::new` | call to core[c3cc]::panicking::panic may panic: MightPanic(NoMIRAvailable) |
