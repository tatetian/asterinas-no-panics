# Optional API change, not applied to the proof candidate

`limited-atomic-api.patch` replaces the two scheduler-generated atomic wrappers
with the concrete new/load/store operations their existing callers use. It fixes
load/store to Relaxed, removes arbitrary Into and callback parameters, and migrates
the five process-nice call sites plus the policy-kind accesses. All current uses
already request Relaxed. This intentionally narrows the crate-private API and
removes currently unused swap/compare-exchange/update operations, so it is kept
separate from behavior-preserving verification changes.

This removes the invalid-ordering and arbitrary conversion/callback witnesses
from these two wrapper APIs. It does NOT prove their stored-range invariant or
remove the checked integer conversion's unwrap. Nor does it address arbitrary
callbacks elsewhere in the scheduler or arbitrary formatting sinks. It has not
been compiled or Flux-verified; the ordinary-build result in REPORT.md is for the
main proof candidate only. Some imports in migrated callers may become unused.

The patch was generated against aster-seed's source text; its touched code is
otherwise unchanged by the main candidate. Review API compatibility before use.
