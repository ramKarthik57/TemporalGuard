# TemporalGuard — Open Research Questions & Theoretical Inquiries

This document tracks unresolved theoretical questions, empirical validation items, and research inquiries currently under investigation.

---

### Open Question Q1: Exact vs. Conservative Asynchronous Abstractions ($M_2$ vs. $M_3$)
- **Question**: To what extent do real-world CNI implementations (specifically Cilium on Linux kernels 6.x) exhibit endpoint-view divergence across multi-policy updates?
- **Investigation Plan**: In Stage 8, execute controlled multi-policy updates across multi-node Kind topologies, capturing high-resolution Hubble ring-buffer flow logs and timestamped `cilium-dbg policy wait` revisions to measure real datapath skew.

---

### Open Question Q2: Tightening ICEP Bounds via Symbolic SMT Encodings
- **Question**: When conservative envelope bounds ($DirectionLower, DirectionUpper$) return inconclusive results ($MayAllow = \text{true}, MustAllow = \text{false}$) due to overlapping selectors, can a lightweight Z3 SMT check over the future version domain resolve satisfiability faster than explicit branch exploration?
- **Investigation Plan**: Profile Z3 solving latency versus BFS branch exploration on generated synthetic scenarios with high dependency densities ($d > 0.7$).

---

### Open Question Q3: Minimizing Synchronization Barriers in Multi-Policy Rollouts
- **Question**: Given a set of $n$ policy update operations, what is the computational complexity of synthesizing an update sequence with the strictly minimum number of synchronization barriers ($M_4$) such that all asynchronous interleavings remain safe?
- **Hypothesis**: The decision problem is NP-hard by reduction from Topological Sort with Subset Disjunctive Constraints. We investigate heuristic topological ordering with barrier insertion.

---

### Open Question Q4: Long-Lived Established Connections vs. New Handshakes
- **Question**: How should policy verification account for existing TCP connections in Linux connection tracking (`nf_conntrack`) when a policy isolates an endpoint?
- **Scope Boundary**: In standard Kubernetes, NetworkPolicies govern new connection attempts; existing connections established prior to isolation may continue until closed by application endpoints. We formalize this distinction in `docs/threat_model.md`.
