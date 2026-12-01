# TemporalGuard Conference Paper Support — Experimental Results Summary

**Campaign ID:** `TG-C6-MAIN-2026`  
**Git Commit:** `b397bf9` | **Config SHA256:** `4790a0cdaa436ea852c5bf504450ed785433f87a6f6d3076238c70aa1d540f7a`

1. **E0 (Semantic Correctness)**: `1,000/1,000` unique SHA256 fixtures agreed with `IndependentSemanticOracle` (`0` discrepancies).
2. **E8 (Held-Out Differential Verification)**: `1,000` held-out scenarios (`466` SAFE, `534` UNSAFE), `6,000` algorithm runs across 6 verifiers, `0` conclusive disagreements, `3,204` counterexamples replayed cleanly (`100%`).
3. **E1 (Transient Detection)**: On `70` corpus scenarios (`S01–S70`), `Final-State-Only` flagged `23` unsafe, `M1` flagged `34`, and `M2` flagged `59` — **`36` asynchronous violations were missed by final-state-only verification**.
4. **E2/E3/E6 (State Reduction, Runtime & Ablation)**: On `100` paired SAFE instances (`n=3, w=3`), `TG-EXACT` required median `729` states (`1,226.68 ms`, `878.3 KB`); `TG-POR`/`TG-IPOR` required `200` states (`72.57%` reduction, `~7.1x–7.3x` speedup); `TG-ENV-JOINT` certified `s0` in `1` state (`99.86%` reduction, `1.21 ms`, **`1,015.67x` speedup**, `6.24 KB`).
5. **E11 (Joint ICEP Precision)**: On `20` `H_JOINT_ICEP_PRECISION` challenge instances, `TG-ENV-BASIC` explored `729` states (`1,164.25 ms`), whereas `TG-ENV-JOINT` certified `s0` in `1` state (`1.20 ms` — **970x speedup over Basic ICEP**).
6. **E4 (BMRUP Planning)**: Across `109` unique planning scenarios (`9` corpus + `100` generated), `BMRUP` achieved **`109/109 (100%)` fixed-order optimality agreement** against `ExhaustivePlanner`, reducing internal barriers from `n-1` (`P1`) to median `1` barrier.
7. **E12 (Negative Results)**: On `100` UNSAFE instances, `TG-POR`/`TG-IPOR`/`TG-HYBRID` incurred a `-37.5%` state penalty (`27` vs `17` states) and `0.41x–0.64x` slowdown due to ample-set deferral of violating commits; `TG-ENV-JOINT` had `70` slowdown cases (min speedup `0.43x`) on early-witness instances.
8. **E5 (Historical Lab)**: `24/24` static C01–C18 conformance; `11` trials (`3,379` forbidden attempts, `0` allowed, `NO_VIOLATION_OBSERVED` under `28.1 Hz` probing); `s31_planned_001` `REVISION_WAIT_COMPLETED` (`1,020 ms`).
