# TemporalGuard — Final Research Questions Matrix

1. **RQ1 (Detection)**: Can asynchronous endpoint-view verification (`Model M2`) identify modeled invariant violations missed by static or sequential verification?
   - **Evidence (`E1`)**: On `70` corpus scenarios (`S01–S70`), `Final-State-Only` detected `23` unsafe, `M1` detected `34`, and `M2` detected `59` (**`36` missed by final-state-only**, **`25` missed by M1**).
2. **RQ2 (Pruning & Efficiency)**: Can conservative connectivity envelopes (`ICEP`) reduce explicit transition exploration while preserving modeled safety verdicts?
   - **Evidence (`E2/E3/E8`)**: `0` discrepancies across `1,000` held-out scenarios (`6,000` runs). On `100` safe instances, `TG-ENV-JOINT` reduced median discovered states from `729` (`TG-EXACT`) to `1` (**99.86% reduction**, **1,015.67x** median paired speedup).
3. **RQ3 (Joint ICEP Precision)**: Does Joint ICEP improve abstraction precision and verification performance relative to Basic ICEP?
   - **Evidence (`E11`)**: `2,801/2,801` exact Boolean domain matches (`26` strict improvements). On `20` `H_JOINT_ICEP_PRECISION` challenge instances, `TG-ENV-BASIC` explored `729` states (`1,164.25 ms`) vs. `TG-ENV-JOINT` `1` state (`1.20 ms` — **970x speedup**).
4. **RQ4 (Robust Planning)**: Can robust fixed-order planning (`BMRUP`) minimize intermediate synchronization barriers while preserving modeled safety and completion?
   - **Evidence (`E4`)**: `109/109 (100%)` fixed-order optimality agreement against `ExhaustivePlanner` (`83` feasible with median `1` barrier, `26` infeasible).
5. **RQ5 (Operational Correspondence)**: How do modeled policy-transition risks correspond to finite Kubernetes and Cilium observations?
   - **Evidence (`E5`)**: `24/24` static C01–C18 conformance; `0` observed forbidden connections across `10` low-load natural trials (`3,379` forbidden attempts at `28.1 Hz`), consistent with `M2` as a conservative upper bound (`NO_VIOLATION_OBSERVED`).
