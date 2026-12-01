# TemporalGuard Proof Obligations (O1–O17)

**Project:** TemporalGuard  
**Last Updated:** 2026-12-01 (Stage 10 Pre-Conference Validation)  

Each obligation is tracked with explicit separation across: **Mathematical Argument**, **Implementation**, **Independent Testing**, **Empirical Validation**, **Operational Applicability**, and **Remaining Limitations**.

| ID | Obligation | Mathematical Argument | Implementation | Independent Testing | Empirical Validation | Operational Applicability | Remaining Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **O1** | Policy semantic correctness | Sound (K8s v1 TCP subset) | Complete (`semantics/`) | 1,000 unique oracle fixtures + 30 edge cases (0 discrepancies) | 24/24 C01–C18 static probes matched Cilium eBPF | Standard `networking.k8s.io/v1` TCP | `ipBlock`, named ports, `endPort`, UDP/SCTP out of scope |
| **O2** | Transition soundness | Sound (`M0, M1, M2, M4`) | Complete (`transitions/`) | Exact vs. manual BFS enumeration match | Consistent with `M2` conservative envelope | Abstracts K8s API + agent FIFO | `M3` remains `M3_PROVISIONAL` |
| **O3** | Transition completeness | Complete for finite `M1/M2` | Complete | Verified on M1/M2 state-space enumeration | N/A (CPU model) | Assumes declared op list | Infinite dynamic pod churn excluded |
| **O4** | State-equivalence correctness | Canonical hash includes all future-relevant dims | Complete (`CanonicalState`) | 5-dim adversarial identity tests passed | N/A | Exact canonical equality | No heuristic state merging |
| **O5** | Dependency conservativeness | Sound (`DependencyAnalyzer`) | Complete (fixed `REPLACE` visibility + C1 future-op check) | Adversarial same-resource & future-dep tests passed | N/A | Model `M2` only | Monitored-endpoint check is conservatively coarse |
| **O6** | POR correctness (TG-POR / TG-IPOR) | C0–C3 ample-set conditions | Complete (`PartialOrderVerifier`) | 1,000 differential scenarios (5,000 opt runs, 0 discrepancies) | N/A | Eligible for CPU evaluation | IPOR relies on conservative endpoint visibility |
| **O7** | Connectivity-envelope containment | Proven (`Theorem J1–J3` + Domain Containment) | Complete (`FutureVersionDomainBuilder`, `DirectionalConnectivityBounds`) | 2,801 Boolean tuples (0 unsound) + 28,224 domain checks (0 violations) | N/A | Exact over independent product | Concrete cross-policy correlations may overapproximate |
| **O8** | Safe-region pruning correctness | Sound (`EnvelopePruningVerifier`, `HybridVerifier`) | Complete | 1,000-scenario differential suite (0 discrepancies) | N/A | Eligible for CPU evaluation | Hybrid relies on O6 + O7 composition |
| **O9** | Counterexample validity | Exact path replay under `ModelM2` | Complete (`CounterexampleReplayer`, fixed `s0` trace bug) | 5,580 counterexamples replayed (100% valid) | Witness traces align with `M2` | CPU-replayable witnesses | Lab observation of `M2` race depends on timing |
| **O10** | Robust planner correctness | Fixed-order DP over `M4` | Complete (`BarrierOptimizer`, fixed `UNKNOWN` infeasibility bug) | S51–S55 exhaustive match + S31/S51/S52/S56/S69/S70 + `UNKNOWN` tests | 1 `s31_planned_001` pilot trial | Requires qualified barrier | Global variable-order optimality not claimed |
| **O11** | Resource-limit correctness | Incomplete search returns `UNKNOWN` / `PLAN_SEARCH_INCOMPLETE` | Complete | Tested `max_states=0`, `max_transitions=0`, `timeout=1e-9`, negative limits | N/A | Fail-closed behavior | None within declared limits |
| **O12** | Laboratory isolation & context safety | N/A (engineering invariant) | Complete (`ContextGuard`) | Unit tests reject missing kubeconfig, wrong context, wrong namespace | Verified on `temporalguard-lab` | Dedicated kubeconfig only | Relies on local filesystem permissions |
| **O13** | Supported policy semantic correspondence | Finite sample agreement | Complete (`conformance_matrix.csv`) | 24/24 probes matched | Live Cilium v1.17.0 (Kind v0.27.0) | Legacy K8s v1.32.2 | Finite sample; does not prove universal equivalence |
| **O14** | Operational trace mapping | Partial (`REVISION_WAIT_COMPLETED`) | Complete (`infrastructure/`) | Trial reconstruction verified | 11 lab trials (`s31`, `s51`) | Kind/Cilium `LEGACY_VERSION_DEVELOPMENT_PILOT` | Full pod-to-BPF-map lineage unmapped |
| **O15** | Synchronization evidence correctness | Provisional (`REVISION_WAIT_COMPLETED`) | Complete (`barrier_qualification_and_m3.md`) | Hierarchy tested | 1,020 ms wait in `s31_planned_001` | Operational wait only | `BARRIER_QUALIFIED_WITHIN_ASSUMPTIONS` not yet met |
| **O16** | Model-to-Cilium correspondence | `M2` is conservative upper bound | Complete (`M3_PROVISIONAL` documented) | N/A | 0 leaks in 10 natural trials (`NO_VIOLATION_OBSERVED`) | Low-load single-host Kind | Does not prove impossibility under high load |
| **O17** | Experimental measurement validity | Sequential delay-after-completion model | Complete (`probe_calibration.md`) | Recomputed intervals from `trial_summary.csv` | 47.2 Hz (BE) vs 28.1 Hz (FE) | ~35.6 ms mean denied interval | Finite sampling cannot rule out sub-35ms windows |
