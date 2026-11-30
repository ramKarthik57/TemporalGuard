# ADR-004: Invariant-Guided Connectivity Envelopes (ICEP)

## Context
Exhaustively searching all asynchronous policy update interleavings incurs exponential complexity in the number of update operations ($O(2^n)$ in $M_1$, and $O(2^n \cdot v^{e \cdot p})$ in $M_2$). Many sub-trees represent update sequences where all possible future states trivially satisfy the security invariants.

## Decision
We formulate Invariant-Guided Connectivity Envelope Pruning (ICEP) as the primary candidate research contribution. ICEP computes conservative lower ($MustAllow$) and upper ($MayAllow$) bounds across the set of pending policy versions. If an envelope certifies that all forbidden flows are guaranteed denied and all required flows are guaranteed allowed, the entire future sub-tree is pruned with an auditable `SafetyCertificate`.

## Consequences
- **Positive**: Enables exponential state-space pruning without individual path exploration; generates verifiable pruning certificates; specifically leverages the additive union semantics of Kubernetes NetworkPolicies.
- **Negative**: Overlapping or highly dependent policy topologies may produce inconclusive bounds, requiring conservative fallback to branch exploration.
