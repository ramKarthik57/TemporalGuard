# TemporalGuard Experimental Methodology

**Project:** TemporalGuard  
**Target Conference:** ICICC 2027 (Innovative Communication Networks and Security)  
**Conservative Planning Deadline:** December 5, 2026

---

## 1. Experiment Families & Priority Tiers

- **Priority Tier A (Essential CPU-Only Core Evaluation)**:
  - **E0 / E8**: Semantic & Differential Correctness (1,000+ unique seeded scenarios across TG-EXACT, TG-ENV-BASIC, TG-ENV-JOINT, TG-POR, TG-IPOR, TG-HYBRID).
  - **E1**: Transient Violation Detection (M1 vs. M2 rollout anomalies).
  - **E2 / E3**: State-Space Reduction & Verification Runtime (paired comparisons of discovered/expanded states and end-to-end runtime including certificate overhead).
  - **E4**: Robust Safe Update Planning (BMRUP vs. P0–P3 baselines on barrier count, planning time, cache overhead, and ExactPlanValidator cost).
  - **E6 / E11**: Joint ICEP Ablation & Precision (Basic vs. Joint lower-bound precision gains).
  - **E7**: Practical Scalability (controlled operation counts $n \in \{2, 4, 6, 8, 10, 12, 16\}$ and workload sizes $w \in \{4, 8, 16, 32, 64\}$).
- **Priority Tier B (Operational Validation)**:
  - **E5**: Live Kubernetes/Cilium Observations (bounded rollout trials, probe calibration, `REVISION_WAIT_COMPLETED` barrier timing).
- **Priority Tier C (Extended Analysis, Resource Permitting)**:
  - **E9 / E10 / E12**: Dependency density, invariant relevance, and worst-case / negative results.

## 2. Baselines
- **Verification**: `B0` (Final-state-only), `B1` (Exhaustive schedule enumeration), `B2` (TG-EXACT), `B3` (TG-ENV-BASIC), `B4` (TG-ENV-JOINT), `B5` (TG-POR), `B6` (TG-IPOR), `B7` (TG-HYBRID).
- **Planning**: `P0` (No intermediate barriers), `P1` (Barrier after every operation — note: single operation can still be unsafe under M2), `P2` (Exhaustive fixed-order), `P4–P6` (BMRUP with Exact / Basic ICEP / Joint ICEP).

## 3. Statistical & Measurement Protocol
- Paired comparisons per scenario seed; report medians, P95, IQRs, and completion rates separately from timeouts (`UNKNOWN`).
- Never compute speedups over unobserved/timed-out baselines as if measured.
- Separate discovered states from expanded states; never report certificate counts as concrete states eliminated.
- Separate CPU-only benchmarks from active Kubernetes cluster workloads to prevent CPU/memory interference.
