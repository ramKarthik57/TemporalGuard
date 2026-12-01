# TemporalGuard Conference Paper Support — Methodology & Theorems

**Project:** TemporalGuard  
**Target Conference:** ICICC 2027 (*Innovative Communication Networks and Security*)  
**Conservative Deadline:** December 5, 2026

---

## 1. Research Questions
- **RQ1 (Detection)**: Can asynchronous endpoint-view transition verification (`Model M2`) detect transient network policy violations missed by final-state-only and atomic sequential (`M1`) verification?
- **RQ2 (Precision & Pruning)**: Does Joint-Predicate Connectivity Envelope Pruning (`TG-ENV-JOINT` / ICEP) strictly improve safe-region certification precision and reduce explicit state exploration compared to Basic ICEP (`TG-ENV-BASIC`) and `TG-EXACT`?
- **RQ3 (Robust Planning)**: Can `BMRUP` synthesize deployment plans under `M4` with minimal internal synchronization barriers within the declared fixed-order plan space while passing independent exact validation?
- **RQ4 (Operational Relevance)**: How do `M2` and `M4` correspond to observed Kubernetes/Cilium eBPF behavior under bounded laboratory trials?

## 2. Formal Theorem Statements (Verified in Stage 10–11)
1. **Theorem J1 (Soundness of Joint Directional Bounds)**: For any future-version domain $D = \prod_{k} D_{e,k}$, $\text{JointLower}(D) \implies \forall \pi \in D, \text{DirAllowed}(\pi)$ and $\exists \pi \in D, \text{DirAllowed}(\pi) \implies \text{Upper}(D)$.
2. **Theorem J2 (Product Exactness)**: Over the independent abstract product $\prod_{k} D_{e,k}$, $\text{JointLower}(D) \equiv \forall \pi \in D, \text{DirAllowed}(\pi)$.
3. **Theorem J3 (Precision Dominance)**: $\text{BasicLower}(D) \implies \text{JointLower}(D)$, with strict improvement on 26/2,801 non-empty domain tuples up to $k=4$ policies.
4. **Theorem C1 (Future-Version Domain Containment)**: For every reachable state $s$, descendant $t \in \text{Reach}(s)$, endpoint $e$, and policy $k$, $\text{EffectiveVersion}(t, e, k) \in \text{Domain}(s, e, k)$.
5. **Theorem M2/M4 Acyclicity**: Under the lexicographical rank $(\text{unsubmitted\_ops}, \text{pending\_events})$, every transition in `ModelM2` and `ModelM4` strictly decreases the rank.
