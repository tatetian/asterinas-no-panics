# Architecture

Stoic consists of six components. Five are thin; one — the verifier — is an existing tool
that we configure, harden, and extend.

```mermaid
flowchart TB
    subgraph repo["Asterinas repository"]
        K["Kernel crates<br/>(safe Rust + annotations)"]
        SPECS["<b>Contract library</b><br/>core / alloc / OSTD / third-party"]
        TL["<b>Trust ledger</b><br/>trusted contracts, environment axioms"]
        BASE["Baseline (ratchet file)"]
    end

    subgraph tool["Verification tool chain"]
        FX["<b>Verifier</b>: Flux, no-panic mode<br/>• panic-effect inference<br/>• refinement checking<br/>• ghost-context inference (extension)"]
        OL["<b>Obligation ledger</b>"]
        AU["<b>Binary audit</b>"]
    end

    subgraph proc["Process"]
        AG["<b>Agentic proof loop</b>"]
        CI["CI gate"]
    end

    K --> FX
    SPECS --> FX
    FX --> OL
    OL --> AG
    AG --> K
    AG --> SPECS
    OL --> CI
    TL --> CI
    BASE --> CI
    K -->|release build| AU
    OL --> AU
    AU --> CI
```

## 1. The verifier

[Flux](https://github.com/flux-rs/flux) is a refinement type checker for Rust implemented as a
`rustc` plugin. It reads the same MIR the compiler generates code from, so there is no
separate model of the program.
We run it with two settings:

* **`no-panic = true`** — every function in the crate must be shown unable to reach a panic;
* **`check-overflow = "lazy"`** — an arithmetic operation that may overflow produces an
  unknown value (sound for wrapping release builds, without demanding overflow proofs).

Flux contributes two of the three proof techniques out of the box:

* a **panic-effect inference** over a call graph of monomorphic instances, which decides for
  each callee whether it can never panic, and
* **liquid refinement type checking**, which proves compiler-inserted checks, discharges
  conditional panic contracts (`no_panic_if`) at call sites, and makes panic sites on
  infeasible paths vanish.

Our experiments ([Flux trial](../appendix/flux-trial.md)) show that its reasoning is adequate for
kernel code but that it needs work in four areas, which the detailed design addresses:

| Area | Finding | Design response |
|---|---|---|
| Soundness | Drop glue of external types and calls through function pointers are not accounted for | [Soundness hardening](../design/hardening.md) |
| Contracts | Most reported errors are calls into `core`, `alloc`, and OSTD without a panic contract | [Contract library](../design/contracts.md) |
| Context | No mechanism for ambient facts | [Ghost context](../design/ghost-context.md) |
| Robustness | Internal errors on some Rust features; solver blow-up on a few very large functions | [The verifier](../design/verifier.md), upstream fixes |

## 2. The contract library

A set of specification-only crates that state, for functions outside the verified set,
*when* they panic and what they guarantee:

```rust
#[extern_spec]
impl<T> Option<T> {
    #[no_panic]
    #[spec(fn(Option<T>[true]) -> T)]          // may only be called on Some
    fn unwrap(self) -> T;
}
```

There are three sub-libraries with different trust levels:
`core`/`alloc` (derived from documentation and source; cross-checked by effect inference
and by tests), OSTD (derived from `# Panics` sections; trusted until OSTD itself is verified),
and third-party crates. The library is the largest one-off investment of the approach and
the part most reusable outside Asterinas.

## 3. The obligation ledger

A machine-readable inventory, one record per panic site and configuration:

```json
{"id": "aster_core::process::signal::sig_disposition::SigDispositions::get#bounds#0",
 "span": "kernel/core/src/process/signal/sig_disposition.rs:30:9",
 "sink": "bounds-check",
 "status": "proved",
 "by": "refinement",
 "class": "J4"}
```

It is produced by the verifier, not written by hand.
It serves as the work queue for agents, as the progress metric,
as the baseline for the CI ratchet, and as the reference for the binary audit.

## 4. The trust ledger

The complement of the obligation ledger: everything the theorem *assumes*.
Each entry is a trusted contract, an ignored item, or an environment axiom, with an owner,
a justification, and the evidence that supports it.
It is generated from the sources (so nothing can be trusted without appearing in it) and
protected by code ownership rules (so nothing can be added without a human).

## 5. The agentic proof loop

An orchestrator hands open obligations to worker agents.
A worker classifies the site, applies the technique the catalog prescribes for its class,
runs the verifier, and iterates.
Workers are untrusted: their output is accepted only if the verifier accepts it and the
gate's mechanical checks pass.

## 6. The binary audit

A script that disassembles the release kernel, finds every call to a fatal sink,
attributes it to source through debug information, and checks it against the obligation
ledger. It shares no code with the verifier. It trusts the ELF file, symbol names (to find
the sinks), and the DWARF line tables (to attribute them). It is a check of coverage on
the artefact that ships: it finds code the verifier never visited, and it cannot find a
missing call edge or a verified body that differs from the built one.

## How the pieces relate to the criteria

| Criterion | Carried by |
|---|---|
| Automated | Effect inference and liquid inference (no annotations); agents (annotations); ledger and gate (bookkeeping) |
| Expressive | Flux on unmodified Rust; trait-level contracts; invariants through locks; ghost context; typed refactorings where types are erased |
| Systematic | Funnel-based enumeration; justification taxonomy with a technique per class; ledger accounting for every site |
| Sound | Modular refinement typing on safe Rust; hardening of known gaps in both the effect and the refinement layer; an allow-list of annotation forms and a MIR comparison, so that the verified program is the built one; explicit trust ledger; binary coverage audit |

## Where annotations live

Three placements, by purpose:

* **In the kernel source**, next to the code, for contracts and invariants of kernel items.
  They are tool attributes behind a configuration flag that only the verifier sets,
  so for plain `rustc` they do not exist and the kernel compiles unchanged:

  ```rust
  pub struct SigNum {
      #[cfg_attr(flux, flux::field(u8{v: 1 <= v && v <= 64}))]
      sig_num: u8,
  }
  ```

  Examples elsewhere in this book drop the wrapper and write `#[field(..)]`, `#[sig(..)]`
  or `#[spec(..)]` for brevity. Annotations written by agents are better kept in
  detached specification files, so that the kernel sources contain no text that depends
  on the flag ([the gate](../design/agents.md#gate)).

  Besides driving the proof, such annotations are precise documentation.
* **In the contract library**, for items of other crates.
* **Nowhere**, for everything that is inferred: local variables, loop invariants, closure
  types, panic effects, and context requirements.
