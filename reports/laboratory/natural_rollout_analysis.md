# Natural Rollout Analysis: S31 and S51 Empirical Trials

**Project:** TemporalGuard  
**Laboratory Testbed:** `temporalguard-lab`  
**Dataset:** `experiments/processed/laboratory/trial_summary.csv`  
**Date:** 2026-11-30  

---

## 1. Natural S31 Migration Trials (Same-Node Overlapping Replacement)

- **Scenario**: `CREATE(pol-b)` then `DELETE(pol-a)` on `temporalguard-lab-worker2` (database pod).
- **Trials Executed**: 5 independent rollout trials (`s31_natural_001` through `005`).
- **Trial-Level Outcome**: 5 completed rollout trials, 0 failed, 0 inconclusive.
- **Probe-Level Measurements**:
  - Forbidden Attempts: **1,689 total** across 5 trials.
  - Forbidden Connections Allowed: **0** (0.0%).
  - Required Attempts: **2,833 total** across 5 trials.
  - Required Connections Allowed: **2,833** (100.0%).
  - Required Connections Dropped: **0** (0.0%).
- **Empirical Interpretation**:
  No successful forbidden TCP connection was observed during the completed natural rollout trials under the tested low-load laboratory conditions. Finite sampling (~28 Hz) and connection-establishment constraints limit the detection of transient exposure windows. This finding does not establish universal Cilium safety, absence of sub-sampling exposure windows, or causal prevention across all cluster topologies.

---

## 2. Natural S51 Cross-Endpoint Handoff Trials

- **Scenario**: Source frontend egress protection removed (`DELETE pol-fe-egress` on worker 1) after destination database ingress protection established (`CREATE pol-db-ingress` on worker 2).
- **Trials Executed**: 5 independent rollout trials (`s51_natural_001` through `005`).
- **Trial-Level Outcome**: 5 completed rollout trials, 0 failed, 0 inconclusive.
- **Probe-Level Measurements**:
  - Forbidden Attempts: **1,690 total** across 5 trials.
  - Forbidden Connections Allowed: **0** (0.0%).
  - Required Attempts: **2,835 total** across 5 trials.
  - Required Connections Allowed: **2,835** (100.0%).
  - Required Connections Dropped: **0** (0.0%).
- **Empirical Interpretation**:
  No successful forbidden TCP connection was observed during the completed natural rollout trials under the tested low-load laboratory conditions. Under these quiescent laboratory conditions, Kubernetes apiserver updates propagated rapidly without inducing the inter-node agent interleavings modeled in the worst-case envelope $M_2$.

---

## 3. Scientific Categorization & Model Correspondence

| Scenario | Model $M_1$ (Atomic Sequential) | Model $M_2$ (Asynchronous Worst-Case) | Live Cluster Observation | Final Scientific Classification |
| :--- | :--- | :--- | :--- | :--- |
| **S31** | `SAFE` | `UNSAFE` (Witness trace: $A$ uncommitted before $B$ applied) | `NO_VIOLATION_OBSERVED` | `MODEL_BEHAVIOR_CONSISTENT_WITH_OBSERVATIONS` ($M_2$ is conservative overapproximation) |
| **S51** | `SAFE` | `UNSAFE` (Witness trace: egress removed before ingress applied) | `NO_VIOLATION_OBSERVED` | `MODEL_BEHAVIOR_CONSISTENT_WITH_OBSERVATIONS` ($M_2$ is conservative overapproximation) |

> [!IMPORTANT]
> **Scientific Integrity Boundary**: Observing zero violations in finite trials under low load does not disprove the existence of transient vulnerability windows under high load, network partitions, or agent CPU throttling. Model $M_2$ safely serves as a conservative verification envelope, ensuring that verified safe plans (via BMRUP) remain robust against arbitrary real-world scheduler delays.
