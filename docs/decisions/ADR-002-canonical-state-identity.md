# ADR-002: Exact Structural Canonical State Representation

## Context
During state-space exploration, different execution interleavings may arrive at identical policy configurations. Conversely, two states may exhibit identical current network connectivity matrices while possessing different pending asynchronous events or future enabled operations.

## Decision
We define canonical state identity strictly over structural variables:
$$s = (completed\_ops, \mathbf{C}_{desired}, \mathbf{E}_{views}, \mathbf{Q}_{pending}, sync\_stage)$$
States are merged if and only if all structural components are equal. We strictly reject merging states based solely on identical current connectivity matrices.

## Consequences
- **Positive**: Guarantees soundness; prevents merging states with identical current permissions but diverging future trajectories.
- **Negative**: Retains more distinct states than aggressive abstract quotienting; mitigated via ICEP safe-region certificate pruning.
