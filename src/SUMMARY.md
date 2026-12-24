# Summary

[Introduction](README.md)

# Motivation

- [Motivation](motivation.md)

# Background & Motivating Examples

- [Background & Motivating Examples](background/README.md)
  - [A Primer on Formal Verification](background/verification-primer.md)
  - [Panics in Rust and in Asterinas](background/panics-in-rust.md)
  - [Motivating Examples: Why Code Does Not Panic](background/motivating-examples.md)
  - [The Tool Landscape](background/tool-landscape.md)

# Design Overview

- [Design Overview](overview/README.md)
  - [The Panic-Freedom Theorem](overview/theorem.md)
  - [Architecture](overview/architecture.md)
  - [A Walkthrough](overview/walkthrough.md)

# Detailed Design

- [Detailed Design](design/README.md)
  - [The Panic Obligation Ledger](design/ledger.md)
  - [The Verifier: Flux in No-Panic Mode](design/verifier.md)
  - [Soundness Hardening](design/hardening.md)
  - [The Contract Library](design/contracts.md)
  - [Discharging Obligations: A Catalog](design/catalog.md)
  - [Ghost Context: Effects for Ambient Facts](design/ghost-context.md)
  - [Soundness Under Concurrency](design/concurrency.md)
  - [Indirect Calls, Entry Points, and Closure](design/dispatch.md)
  - [The Agentic Proof Loop](design/agents.md)
  - [Trust and the TCB](design/trust.md)
  - [The Binary-Level Audit](design/binary-audit.md)
  - [Integration, CI, and Rollout](design/rollout.md)

# Discussions

- [Discussions](discussion/README.md)
  - [Limitations](discussion/limitations.md)
  - [Alternatives Considered](discussion/alternatives.md)
  - [Related Work](discussion/related-work.md)
  - [Research Agenda](discussion/research.md)

# Appendix

- [Appendix: Notes and Intermediate Results](appendix/README.md)
  - [A. Census of Panic Sites](appendix/census.md)
  - [B. Trial: Flux on the Core Kernel](appendix/flux-trial.md)
  - [C. The Pattern Suite: Flux vs. Verus](appendix/pattern-suite.md)
  - [D. Verified Modules](appendix/verified-modules.md)
  - [E. Ghost-Context Prototype](appendix/ctx-prototype.md)
  - [F. Binary Audit Results](appendix/binary-audit.md)
  - [G. Findings: Possible Panics in Today's Kernel](appendix/findings.md)
  - [H. Reproducing the Experiments](appendix/reproduce.md)
