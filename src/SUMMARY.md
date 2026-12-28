# Summary

[Introduction](README.md)

# Design

- [Motivation](motivation.md)

- [Background & Motivating Examples](background/README.md)
  - [A Formal-Verification Primer for Kernel Developers](background/verification-primer.md)
  - [Panics in Rust and in Asterinas](background/panics-in-rust.md)
  - [Recover from Panics, or Prevent Them?](background/recover-or-prevent.md)
  - [Motivating Examples](background/motivating-examples.md)
  - [The Tool Landscape](background/tool-landscape.md)
  
- [Design Overview](overview/README.md)
  - [The Theorem and Its Assumptions](overview/theorem.md)
  - [Architecture](overview/architecture.md)
  - [A Walk-Through](overview/walkthrough.md)

- [Detailed Design](design/README.md)
  - [The Panic Obligation Ledger](design/ledger.md)
  - [The Verifier: Flux in No-Panic Mode](design/verifier.md)
  - [Soundness Hardening](design/hardening.md)
  - [The Contract Library](design/contracts.md)
  - [Discharging Obligations: A Catalog by Justification Class](design/catalog.md)
  - [Ghost Context: Effects for Ambient Facts](design/ghost-context.md)
  - [Soundness Under Concurrency](design/concurrency.md)
  - [Indirect Calls, Entry Points, and Closure](design/dispatch.md)
  - [The Agentic Proof Loop](design/agents.md)
  - [Trust and the TCB](design/trust.md)
  - [The Binary-Level Audit](design/binary-audit.md)
  - [Integration, CI, and Rollout](design/rollout.md)

- [Discussions](discussion/README.md)
  - [Limitations](discussion/limitations.md)
  - [Alternatives Considered](discussion/alternatives.md)
  - [Related Work](discussion/related-work.md)
  - [Research Agenda](discussion/research.md)

# Validation

- [A Kernel-Scale Experiment: MiniAsterinas](experiment/README.md)
  - [Finding the Panics](experiment/bugs.md)
  - [Proving It Panic-Free](experiment/proof.md)

# Appendix

- [Appendix: Notes and Intermediate Results](appendix/README.md)
  - [A. Census of Panic Sites](appendix/census.md)
  - [B. Trial: Flux on the Core Kernel](appendix/flux-trial.md)
  - [C. The Pattern Suite: Flux vs. Verus](appendix/pattern-suite.md)
  - [D. Proving Real Modules in Place](appendix/verified-modules.md)
  - [E. Ghost-Context Prototype](appendix/ctx-prototype.md)
  - [F. Binary Audit Results](appendix/binary-audit.md)
  - [G. Findings](appendix/findings.md)
  - [H. Reproducing the Experiments](appendix/reproduce.md)
  - [I. Case Study: A Verified Crate](appendix/ring-buffer.md)
  - [J. Experiment: Recovering from Panics by Unwinding](appendix/unwinding.md)
  - [K. Flux: Known Issues and Wish List](appendix/flux-issues.md)
