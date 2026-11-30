# Checkpoint C6 Main Experiment Approval Proposal: Comprehensive Empirical Evaluation

**Project:** TemporalGuard  
**Research Title:** Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes  
**Target Conference:** 10th International Conference on Innovative Computing and Communication (ICICC 2027)  
**Track:** Innovative Communication Networks and Security  
**Submission Status:** DRAFT PROPOSAL AWAITING USER AUTHORIZATION (NO MAIN EXPERIMENTS LAUNCHED)  

---

## 1. Operating Principle & Mandate

TemporalGuard operates under strict laboratory safety boundaries. **No large-scale main conference experiment campaigns (E1–E12) will be initiated without explicit prior user authorization.**

This proposal establishes:
1. The 12-experiment main evaluation framework (E1–E12).
2. The maintained laboratory migration plan (`temporalguard-lab-v2`).
3. Statistical rigor, random seeds, ground-truth oracles, and resource budgets.

---

## 2. Experimental Campaign Architecture (E1–E12)

| Experiment ID | Title & Scientific Objective | Independent Variables | Dependent Variables | Ground Truth / Baseline | Scenario Scope |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **E1** | **Transient Violation Detection** | Rollout policy overlap, cross-endpoint separation | Detection rate, counterexample length | Exact exhaustive BFS ($M_2$) | S01–S50 |
| **E2** | **State-Space Reduction** | Algorithm (`TG-EXACT`, `TG-ENV`, `TG-POR`, `TG-HYBRID`) | Discovered & expanded state count | `TG-EXACT` | S01–S50 |
| **E3** | **Verification Runtime** | Scale of workloads (5 to 100 pods), operation count | Total runtime (ms), memory footprint | `TG-EXACT` | S01–S50 |
| **E4** | **Robust Safe Update Planning** | Ordering constraints, dependency density | Internal barrier count, plan validity | Exhaustive Oracle ($2^{n-1}$) | S51–S70 |
| **E5** | **Kubernetes Operational Validation** | Deployment mode (Unplanned vs. BMRUP M4) | Packet leaks, required flow drops | Live Cilium eBPF packet trace | S31, S51, S52 |
| **E6** | **Algorithm Ablation** | Pruning heuristics (Basic vs. Joint vs. Hybrid) | Pruned state ratio, certificate overhead | `TG-EXACT` | S01–S50 |
| **E7** | **Scalability Bounds** | Cluster size ($N=50$ pods, $M=20$ policies) | State expansion limits, timeouts | Asymptotic bounds $O(2^n)$ | Synthetic scaling suite |
| **E8** | **Differential Correctness** | Verification status across all algorithms | Verdict consistency (100% agreement) | `ExactVerifier` | All scenarios |
| **E9** | **Dependency Density** | Number of operation DAG edges | Feasible plan existence, barriers | Exhaustive Oracle | S51–S70 |
| **E10** | **Invariant Relevance** | Ratio of policy-covered selectors to monitored invariant flows | Pruned frontier size | Baseline unguided BFS | S01–S50 |
| **E11** | **Joint Envelope Precision** | Cross-endpoint rule correlations | Bounds tightness, certificate time | Basic ICEP | S01–S50 |
| **E12** | **Worst-Case & Negative Limits** | Infeasible scenarios, cycle deadlocks, tight resource limits | Safe abort status, `UNKNOWN` handling | Theoretical impossibility bounds | S56, S57, S58 |

---

## 3. Maintained Laboratory Migration Plan

Prior to running E5 on live infrastructure:
- **Phase 1**: Cleanly tear down legacy `temporalguard-lab` (`LEGACY_VERSION_DEVELOPMENT_PILOT`).
- **Phase 2**: Provision `temporalguard-lab-v2` with pinned maintained versions:
  - Kind: `v0.27.0`
  - Kubernetes: `v1.33.0`
  - Cilium: `v1.17.2` (or `v1.18.0`)
- **Resource Limits**: Dedicated 4.5 GiB RAM budget, single-experiment sequential execution to prevent WSL2 thrashing.

---

## 4. Next Actions Awaiting Explicit Direction

This proposal is presented for review and approval. **No main experiments will be launched until Checkpoint C6 receives explicit user authorization.**
