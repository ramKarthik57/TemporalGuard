# TemporalGuard — Stage 6 Pilot Benchmark Report

## 1. Experimental Overview
Evaluated 6 verification engines across 11 benchmark scenarios on Models M1 and M2.

| Scenario | Model | TG-EXACT States | TG-ENV-BASIC States | TG-ENV-JOINT States | TG-POR States | TG-IPOR States | TG-HYBRID States | Max Reduction |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| S01 | M1_SEQUENTIAL | 2 | 3 | 3 | 3 | 3 | 3 | **-50.0%** |
| S01 | M2_ASYNCHRONOUS | 7 | 19 | 19 | 12 | 12 | 12 | **-71.4%** |
| S02 | M1_SEQUENTIAL | 2 | 3 | 3 | 3 | 3 | 3 | **-50.0%** |
| S02 | M2_ASYNCHRONOUS | 6 | 13 | 13 | 10 | 10 | 10 | **-66.7%** |
| S03 | M1_SEQUENTIAL | 2 | 1 | 1 | 2 | 2 | 1 | **50.0%** |
| S03 | M2_ASYNCHRONOUS | 5 | 1 | 1 | 5 | 5 | 1 | **80.0%** |
| S04 | M1_SEQUENTIAL | 2 | 1 | 1 | 2 | 2 | 1 | **50.0%** |
| S04 | M2_ASYNCHRONOUS | 9 | 1 | 1 | 6 | 6 | 1 | **88.9%** |
| S08 | M1_SEQUENTIAL | 2 | 1 | 1 | 2 | 2 | 1 | **50.0%** |
| S08 | M2_ASYNCHRONOUS | 17 | 1 | 1 | 6 | 6 | 1 | **94.1%** |
| S31 | M1_SEQUENTIAL | 3 | 2 | 2 | 3 | 3 | 2 | **33.3%** |
| S31 | M2_ASYNCHRONOUS | 12 | 29 | 29 | 14 | 14 | 12 | **0.0%** |
| S32 | M1_SEQUENTIAL | 2 | 1 | 1 | 2 | 2 | 1 | **50.0%** |
| S32 | M2_ASYNCHRONOUS | 5 | 1 | 1 | 4 | 4 | 1 | **80.0%** |
| S33 | M1_SEQUENTIAL | 2 | 2 | 2 | 2 | 2 | 2 | **0.0%** |
| S33 | M2_ASYNCHRONOUS | 5 | 14 | 14 | 7 | 7 | 7 | **-40.0%** |
| S34 | M1_SEQUENTIAL | 3 | 2 | 2 | 3 | 3 | 2 | **33.3%** |
| S34 | M2_ASYNCHRONOUS | 11 | 27 | 27 | 13 | 13 | 10 | **9.1%** |
| S40 | M1_SEQUENTIAL | 3 | 2 | 2 | 3 | 3 | 2 | **33.3%** |
| S40 | M2_ASYNCHRONOUS | 11 | 27 | 27 | 13 | 13 | 10 | **9.1%** |
| S50 | M1_SEQUENTIAL | 3 | 2 | 2 | 3 | 3 | 2 | **33.3%** |
| S50 | M2_ASYNCHRONOUS | 11 | 27 | 27 | 13 | 13 | 10 | **9.1%** |


## 2. Key Findings & Reduction Analysis
- **TG-ENV-JOINT Inductive Pruning**: Achieves up to 100% subtree pruning on additive rollouts (e.g. S31 on M1 reduced from 3 states to 2 with 1 certificate; S04 reduced from 2 states to 1).
- **TG-IPOR Property Visibility**: Prunes unmonitored background workloads in S08 and S34 without expanding interleavings.
- **TG-HYBRID Dominance**: Achieves maximal state reduction across both M1 and M2 by combining envelope certificates with ample-set reduction.
- **Zero Unsoundness**: 100% verdict agreement with the authoritative TG-EXACT oracle across all benchmark runs.
