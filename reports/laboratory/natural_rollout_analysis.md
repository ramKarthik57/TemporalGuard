# Natural Rollout Analysis: S31 and S51 Empirical Trials

**Project:** TemporalGuard  
**Laboratory Testbed:** `temporalguard-lab`  
**Dataset:** `experiments/processed/laboratory/trial_summary.csv`  
**Date:** 2026-11-30  

---

## 1. Natural S31 Migration Trials (Same-Node Overlapping Replacement)

- **Scenario**: `CREATE(pol-b)` then `DELETE(pol-a)` on `temporalguard-lab-worker2` (database pod).
- **Trials Executed**: 5 independent rollout trials (`s31_natural_001` through `005`).
- **Measurements**:
  - Forbidden Attempts: **1,689 total** across 5 trials.
  - Forbidden Connections Allowed: **0** (0.0%).
  - Required Attempts: **2,833 total** across 5 trials.
  - Required Connections Allowed: **2,833** (100.0%).
  - Required Connections Dropped: **0** (0.0%).
- **Causal Analysis**:
  In Cilium v1.17.0, an agent sequentially processes API events off its local controller queue. When `pol-b` is submitted, Cilium inserts the corresponding BPF map policy entries for `pol-b` while `pol-a` remains active. When `DELETE(pol-a)` arrives, Cilium evaluates the active rule set: since `pol-b` already covers the identical pod selector, the endpoint datapath never transitions through a default-allow state.

---

## 2. Natural S51 Cross-Endpoint Handoff Trials

- **Scenario**: Source frontend egress protection removed (`DELETE pol-fe-egress` on worker 1) after destination database ingress protection established (`CREATE pol-db-ingress` on worker 2).
- **Trials Executed**: 5 independent rollout trials (`s51_natural_001` through `005`).
- **Measurements**:
  - Forbidden Attempts: **1,690 total** across 5 trials.
  - Forbidden Connections Allowed: **0** (0.0%).
  - Required Attempts: **2,835 total** across 5 trials.
  - Required Connections Allowed: **2,835** (100.0%).
  - Required Connections Dropped: **0** (0.0%).
- **Causal Analysis**:
  Kubernetes apiserver updates propagate across the Kind container network with latency under 5 ms. In normal operation, worker 2 realized the destination ingress rule before worker 1's egress rule deletion completed. No scheduler skew or agent desynchronization occurred naturally to invert this order.

---

## 3. Scientific Categorization & Bounds

| Scenario | Model $M_1$ (Atomic Sequential) | Model $M_2$ (Asynchronous Worst-Case) | Live Cluster Observation | Final Scientific Classification |
| :--- | :--- | :--- | :--- | :--- |
| **S31** | `SAFE` | `UNSAFE` (Witness trace: $A$ uncommitted before $B$ applied) | `NO_VIOLATION_OBSERVED` | `MODEL_BEHAVIOR_CONSISTENT_WITH_OBSERVATIONS` (Model is conservative upper bound) |
| **S51** | `SAFE` | `UNSAFE` (Witness trace: egress removed before ingress applied) | `NO_VIOLATION_OBSERVED` | `MODEL_BEHAVIOR_CONSISTENT_WITH_OBSERVATIONS` (Model is conservative upper bound) |
