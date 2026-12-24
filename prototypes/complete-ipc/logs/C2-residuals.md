# Module-owned residuals

| Primary location | Owner or expansion | Diagnostic |
|---|---|---|
| `kernel/core/src/ipc/semaphore/system_v/sem.rs:119` | `ipc::semaphore::system_v::sem::PendingOp::blocker` | call to core[c3cc]::panicking::panic may panic: MightPanic(NoMIRAvailable) |
