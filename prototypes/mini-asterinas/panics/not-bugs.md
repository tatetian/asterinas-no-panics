# Sites that were looked at and are not counted as bugs

Review 1 raised two `unwrap`s that cannot be reached with the present code. They are not counted as
bugs. The verifier in Phase 3 will still have to discharge them, and that is recorded there.

* `AddressSpace::fork`, `vm/mod.rs`: `areas.range(..=addr).next_back().unwrap()` on every resident
  page. It holds because a page is only ever inserted inside an area and removed with it. Nothing in
  `fork` states the invariant.
* `exec`, `process/mod.rs`: `THREADS.remove(&t.tid()).unwrap()` for a thread that is not the group
  leader. It holds because the running thread is still registered and the other threads have drained.

The `exit`/`exec` destructor bug (`exit-drops-file-in-atomic`) is counted, as `argued`, because it is
a real defect that one CPU merely hides.
