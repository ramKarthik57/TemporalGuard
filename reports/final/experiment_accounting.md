# Stage 12 Experiment Accounting Reconciliation

**Total CPU Main Campaign Runs:** **9,390** (Verified 100% against raw CSV files)

| Experiment ID | Unique Inputs | Algorithms | Attempted Runs | Completed Runs | UNKNOWN / Timeout | Timing Repetitions | Reused / Shared | Raw Evidence Path |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **E0** (Semantic) | 1,000 fixtures | 1 (`evaluate_connectivity` vs Oracle) | 1,000 | 1,000 | 0 | 1 | 0 | `experiments/raw/main/E0/e0_semantic_results.csv` |
| **E8** (Differential) | 1,000 scenarios | 6 (`TG-EXACT`, `BASIC`, `JOINT`, `POR`, `IPOR`, `HYBRID`) | 6,000 | 6,000 | 0 | 1 | 0 | `experiments/raw/main/E8/e8_differential_runs.csv` |
| **E1** (Detection) | 70 scenarios (`S01–S70`) | 3 (`M0`, `M1`, `M2`) | 210 | 210 | 0 | 1 | 0 | `experiments/raw/main/E1/e1_detection_results.csv` |
| **E2/E3/E6/E11** (Paired) | 200 scenarios (100 SAFE, 100 UNSAFE) | 6 verifiers | 1,920 | 1,920 | 0 | 5 (first 30), 1 (next 170) | 1,920 (shared across E2/E3/E6/E11) | `experiments/raw/main/E2/e2_e3_paired_runs.csv` |
| **E4** (Planning) | 109 scenarios (9 corpus + 100 gen) | 2 (`BMRUP`, `Exhaustive`) | 218 | 218 | 0 | 1 | 0 | `experiments/raw/main/E4/e4_planning_results.csv` |
| **E7** (Scalability) | 10 sweep points ($n \in \{2..8\}$, $w \in \{4..64\}$) | 3–4 verifiers | 35 | 29 | 6 (`TG-EXACT` only) | 1 | 0 | `experiments/raw/main/E7/e7_scalability_results.csv` |
| **E9/E10/E12** (Extended) | 3 scenarios | 2–3 verifiers | 7 | 7 | 0 | 1 | 0 | `experiments/raw/main/E9/e9_e10_e12_results.csv` |
| **Total** | **2,392** | — | **9,390** | **9,384** | **6** | — | — | `experiments/manifests/raw_checksums.sha256` |

## Accounting Clarifications
- **Shared Executions (`E2/E3/E6/E11`)**: The 1,920 timed runs (`30 * 5 reps * 6 algs + 170 * 1 rep * 6 algs = 900 + 1,020 = 1,920`) are counted **once** in the 9,390 total, even though their metrics are analyzed across E2 (state reduction), E3 (runtime/memory), E6 (ablation), and E11 (`H_JOINT_ICEP_PRECISION` subset).
- **Historical Laboratory (`E5`)**: 10 natural rollout trials + 1 planned trial + 24 static conformance probes are preserved separately as `LEGACY_VERSION_DEVELOPMENT_PILOT` and are **not** included in the 9,390 CPU run count.
- **Post-Processing**: Generating `T1–T10`, `F01–F14`, and 3,204 counterexample replays are verification/analysis steps, not counted as additional benchmark runs.
