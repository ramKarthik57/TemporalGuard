# ADR-001: Pure Python Decoupled Verification Engine

## Context
TemporalGuard requires high-performance mathematical verification of Kubernetes NetworkPolicy transition graphs. The system must operate both in isolated desktop research environments and when coupled with experimental Kubernetes clusters.

## Decision
We decouple the verification core (`temporalguard.semantics`, `temporalguard.transitions`, `temporalguard.verification`, `temporalguard.planning`) completely from external daemons, Kubernetes APIs, Docker runtimes, or CNI binaries. The core is implemented in pure, deterministic Python (tested on Python 3.14.7) using immutable data structures (`frozen=True`) and integer/tuple bitsets for state hashing.

## Consequences
- **Positive**: 100% offline-capable, cross-platform reproducibility, zero setup friction, fast unit and property-based test execution via pytest and Hypothesis.
- **Negative**: High-level language overhead compared to C/Rust; addressed via memoization, compact tuple representations, and partial-order reduction.
