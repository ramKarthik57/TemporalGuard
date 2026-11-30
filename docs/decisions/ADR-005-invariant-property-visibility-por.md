# ADR-005: Invariant Property Visibility in Ample-Set Partial-Order Reduction

## Context
Standard Dynamic Partial-Order Reduction (DPOR) and ample-set POR rely on transition commutativity. However, two policy transitions may commute to the exact same final state while one transition ordering traverses an intermediate state that violates a security invariant.

## Decision
We classify IPOR as a Kubernetes-specific adaptation of established ample-set POR theory. We enforce an explicit **Invariant Property Visibility** condition (Condition C3): any transition that alters the isolation status or permission of any flow in the active invariant set $\mathcal{F}_I$ is classified as visible. Only actions that are provably invisible with respect to $\mathcal{F}_I$ and mutually independent can be reduced.

## Consequences
- **Positive**: Preserves the reachability of all counterexamples while pruning equivalent interleavings of invariant-irrelevant updates.
- **Negative**: When all operations affect invariant flows, no reduction occurs (correctly falling back to full expansion).
