# Unapplied API proposal

`atomic-status-fixed-ordering.patch` narrows the generated private `AtomicStatus` API to the constructor, load, and store actually used by IPC. The generated API currently accepts invalid load/store/failure orderings and arbitrary conversion/callback implementations; such arguments can panic. Production IPC calls use Relaxed. No arbitrary-user-input syscall panic is established by this observation.

The proposal fixes ordering to Relaxed and accepts only Status values. It removes unused generated operations. This changes the internal API and is not part of `patches/ipc.patch`. It does not establish the remaining shared-state proof that loads always convert back to a valid Status. No blanket atomic-success contract is proposed. The proposal has not been built or Flux-verified.

`ipc-id-capacity-check.patch` stores the table's configured upper ID and rejects larger IDs before `IdAlloc::alloc_specific`. The current type `IpcId` bounds IDs by i32::MAX, while a particular table may be smaller. Therefore the internal `insert_at` API can reach the allocator's bounds panic when passed a valid IpcId above its own capacity. Existing namespace callers hash keys into the configured range; this finding does not establish a syscall-reachable panic. The added guard changes that internal misuse case from panic to EINVAL. It is unapplied and has not been built or Flux-verified.

Both proposals apply after the main experimental patches. They were checked with `git apply --check` only; neither is in the checked main tree.
