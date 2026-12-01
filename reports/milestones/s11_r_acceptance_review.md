# Stage 11 Main Research Experimental Evaluation Acceptance Review (S11-R)

**Project:** TemporalGuard  
**Research Title:** Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes  
**Target Conference:** ICICC 2027 (*Innovative Communication Networks and Security*)  
**Conservative Submission Deadline:** December 5, 2026  
**Review Date:** 2026-12-01  
**Status:** COMPLETE — SUBMITTED FOR STAGE 12 FINALIZATION

---

## 1–3. Git Commit, Frozen Configuration & Environment
- **Frozen Git Commit**: `b397bf9` (clean working tree prior to Stage 11 execution).
- **Frozen Configuration**: [main_config.json](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/configs/main/main_config.json) | **SHA256**: `4790a0cdaa436ea852c5bf504450ed785433f87a6f6d3076238c70aa1d540f7a`.
- **Execution Manifest**: [main_campaign.json](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/manifests/main_campaign.json), [c6_execution_manifest.md](file:///c:/Users/Ram/Desktop/TemporalGuard/reports/milestones/c6_execution_manifest.md).
- **Environment**: Windows 11 / Python 3.14.7, 15.4 GB RAM (5.68 GB free at start, 3.66 GB free at end), 38.51 GB free disk, CPU 19.2%–25.9%, 1 concurrent worker.
- **S31 `29` vs `30` Reconciliation**: Complete M2 graph has 73 states; eager invariant checking (`TG-EXACT`, `TG-ENV-JOINT`) discovers 12 states (3 expanded); lazy pop-time BFS discovers 30 states (12 expanded); historical Stage 6 `29` states excluded 1 state (`s0` or witness) under lazy instrumentation. All Stage 11 comparisons freeze eager successor checking.

## 4. Final Algorithm Eligibility Decisions
- Recorded in [main_algorithm_eligibility.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/reports/milestones/main_algorithm_eligibility.csv):
  - `FINAL_STATE_ONLY`: `ELIGIBLE_DETECTION_ONLY`
  - `TG-EXACT`: `ELIGIBLE_SOUND_REFERENCE`
  - `TG-ENV-BASIC`, `TG-ENV-JOINT`, `TG-POR`, `TG-IPOR`, `TG-HYBRID`: `ELIGIBLE_SOUND_VERIFIER`
  - `BMRUP`: `ELIGIBLE_PLANNER_FIXED_ORDER`

## 5–8. Held-Out Datasets, Seeds & Configurations
- **E0 Semantic Fixtures**: `1,000` unique fixtures, seed `1001`.
- **E8 Held-Out Differential**: `1,000` unique scenarios across all 15 workload classes (`A–O`), seed `2027` (`466` SAFE, `534` UNSAFE).
- **E2/E3/E6/E11 Paired Performance**: `200` balanced scenarios (`100` SAFE, `100` UNSAFE), seed `3027`, `5` repetitions on first `30` scenarios (`1,920` timed runs).
- **E4 Planning**: `109` unique scenarios (`9` corpus + `100` generated), seed `4027`.
- **E7 Scalability**: `35` runs across $n \in \{2,3,4,6,8\}$ and $w \in \{4,8,16,32,64\}$, seed `5027`, `timeout=3.0s`, `max_states=5,000`.
- **E9/E10/E12**: `7` extended runs, seeds `6027`–`8027`.

## 9–21. Experiment Results (E0–E12)
- **E0 (Semantic)**: `1,000 / 1,000` agreements, `0` discrepancies ([e0_semantic_results.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/raw/main/E0/e0_semantic_results.csv)).
- **E1 (Detection)**: `70` corpus scenarios (`S01–S70`): `23` Final-State-Only unsafe, `34` M1 unsafe, `59` M2 unsafe — **`36` transient violations missed by final-state-only** ([e1_detection_results.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/raw/main/E1/e1_detection_results.csv)).
- **E2 / E3 / E6 (Reduction, Runtime, Memory, Ablation)**:
  - **100 SAFE instances**: `TG-EXACT` median `729` states (`1,226.68 ms`, `878.3 KB`); `TG-POR` & `TG-IPOR` `200` states (`72.57%` reduction, `~7.1x–7.3x` speedup); `TG-ENV-BASIC` `1` state (`99.86%`, `1.29 ms`, `971.9x`); `TG-ENV-JOINT` `1` state (`99.86%`, `1.21 ms`, **`1,015.7x` speedup**, `6.24 KB`); `TG-HYBRID` `1` state (`99.86%`, `1.37 ms`, `918.8x`).
  - **100 UNSAFE instances**: `TG-EXACT`/`TG-ENV-BASIC`/`TG-ENV-JOINT` median `17` states (`6.56–7.09 ms`); `TG-POR`/`TG-IPOR`/`TG-HYBRID` `25–27` states (`-37.5%` reduction, `0.41x–0.64x`).
- **E4 (BMRUP Planning)**: `109 / 109 (100%)` fixed-order optimality agreement with `ExhaustivePlanner` (`83` feasible with median `1` barrier, `26` infeasible `NO_SAFE_PLAN_WITHIN_MODEL`); median planning `2.50 ms` (corpus) / `4.78 ms` (generated), validation `2.14 ms` (corpus) / `117.53 ms` (generated) ([e4_planning_results.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/raw/main/E4/e4_planning_results.csv)).
- **E5 (Historical Lab Analysis)**: `24/24` C01–C18 static conformance; `11` trials (`3,379` forbidden attempts, `0` allowed, `NO_VIOLATION_OBSERVED` under `28.1 Hz` probing); `s31_planned_001` `REVISION_WAIT_COMPLETED` (`1,020 ms`). Legacy cluster `temporalguard-lab` preserved untouched.
- **E7 (Scalability)**: `TG-EXACT` hit `max_states=5,000` / `3.0s` (`UNKNOWN`) at $n \ge 4$ and $w \ge 8$, whereas `TG-ENV-JOINT` and `TG-HYBRID` completed 100% of sweeps in `0.5–7.9 ms` (`1` state) ([e7_scalability_results.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/raw/main/E7/e7_scalability_results.csv)).
- **E8 (Held-Out Differential)**: `1,000` scenarios, `6,000` runs, `0` conclusive disagreements, `3,204` counterexamples replayed cleanly ([e8_differential_runs.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/raw/main/E8/e8_differential_runs.csv)).
- **E9 / E10 / E12 (Density & Negative Results)**: Dense dependencies and early-unsafe witnesses incur overhead (`70`–`84` slowdown cases across optimized verifiers; min speedup `0.20x` for `TG-HYBRID`, `0.43x` for `TG-ENV-JOINT`; worst state reduction `-58.8%` for POR/IPOR) ([T10_negative_results.md](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/tables/main/T10_negative_results.md)).
- **E11 (Joint ICEP Precision)**: `2,801` Boolean combinations (`0` unsound, `26` strict improvements); on `20` `H_JOINT_ICEP_PRECISION` instances, `TG-ENV-BASIC` explored `729` states (`1,164.25 ms`) vs `TG-ENV-JOINT` `1` state (`1.20 ms`, **970x speedup**).

## 22–33. Execution Counts, Witness Replay, Certificates & Statistics
- **Total Main Runs Executed**: `1,000 (E0) + 6,000 (E8) + 210 (E1) + 1,920 (E2/E3) + 218 (E4) + 35 (E7) + 7 (E9/E12) = 9,390` runs.
- **Timeouts / UNKNOWNs**: Occurred only in `E7` scalability stress sweeps for `TG-EXACT` (at $n \ge 4, w \ge 8$) as designed; `0` unexpected failures.
- **Counterexamples**: `3,204 / 3,204` replayed cleanly in `E8`.
- **Statistical Protocol**: Per-scenario median across `5` repetitions for timed runs; paired comparisons against `TG-EXACT`; safe vs unsafe analyzed separately.

## 34–37. Figures, Tables, Raw Checksums & Reproduction
- **14 Publication Figures (PNG + PDF)**: `experiments/figures/main/F01_*` through `F14_*` (mirrored in `paper_support/figures/`).
- **10 Conference Tables (CSV + Markdown)**: `experiments/tables/main/T1_*` through `T10_*` (mirrored in `paper_support/tables/`).
- **Raw Checksums**: [raw_checksums.sha256](file:///c:/Users/Ram/Desktop/TemporalGuard/experiments/manifests/raw_checksums.sha256).
- **Reproduction Commands**:
  - `python -m experiments.runners.run_main_campaign`
  - `python -m experiments.runners.postprocess_main`

## 38–45. Proof Obligations, Novelty, Claims, Limitations & Stage 12 Plan
- **Updated Claim Matrix**: [claim_evidence_matrix.csv](file:///c:/Users/Ram/Desktop/TemporalGuard/research/claim_evidence_matrix.csv).
- **Supported Claims**: `C1–C6` (`SUPPORTED_BY_EXECUTED_EXPERIMENTS` / `SUPPORTED_WITHIN_MODEL`), `C7–C8` (`EMPIRICALLY_OBSERVED`), `C9–C10` (`PROVISIONAL`).
- **Remaining Limitations**: `M3` provisional; operational barrier `REVISION_WAIT_COMPLETED` only; BMRUP fixed-order optimality only; slowdowns on early-unsafe instances.
- **Maintained Lab Proposal**: `Kind v0.33.0 / K8s v1.36.4 / Cilium v1.20.5` staged for separate authorization if live-cluster E5 expansion is desired.
- **Stage 12 Finalization Plan**: Freeze final artifact bundle, verify all table/figure cross-references, and finalize ICICC 2027 paper-support package before December 5, 2026.
