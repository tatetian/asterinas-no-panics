No behavior-changing kernel patch was applied or proposed in this ablation.

The remaining context boundary is a specification/tool-design finding: sleeping
Mutex/RwMutex operations require non-atomic context, but their present APIs do
not carry a verified ambient-context refinement. A future checked capability or
thread-local effect must account for IRQ state, preemption nesting, RAII Drop,
reentrancy and forgotten guards. A blanket no_panic annotation or an unconnected
phantom token would not discharge this obligation. Likewise, Task::current's
Option result cannot be strengthened to always-Some in bootstrap context.

Generic formatting needs effects for both formatter arguments and destination
Write implementations. This experiment leaves those calls open.
