# ADR-003: Stratified Operational Models (M0 through M4)

## Context
Verifying network updates under an assumption of global atomicity fails to catch transient violations occurring in distributed CNI environments. However, modeling all theoretical distributed interleavings can introduce state-space explosion and spurious counterexamples that are impossible in real CNI implementations due to internal agent serialization.

## Decision
We implement a stratified hierarchy of operational models:
- **$M_0$**: Atomic configuration transition (baseline).
- **$M_1$**: Sequential API operations with immediate convergence.
- **$M_2$**: Bounded asynchronous endpoint-view model (conservative overapproximation).
- **$M_3$**: Cilium-informed operational model (provisional, node-local serialization).
- **$M_4$**: Controlled synchronization model (barrier-based execution).

## Consequences
- **Positive**: Enables rigorous ablation studies, establishes bounds between conservative abstractions and real CNI behavior, and prevents conflating theoretical hazards with confirmed cluster vulnerabilities.
- **Negative**: Requires maintaining and validating multiple transition generators.
