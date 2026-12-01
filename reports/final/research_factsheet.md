# TemporalGuard — Authoritative Research Factsheet (Stage 12)

- **Final Research Title**: Temporal Invariant-Guided Verification of Transient Network Policy Violations in Kubernetes
- **Target Conference**: ICICC 2027 (*Innovative Communication Networks and Security*) | **Conservative Deadline**: December 5, 2026
- **Frozen Campaign Git Commit**: `f69ab28` | **Config SHA256**: `4790a0cdaa436ea852c5bf504450ed785433f87a6f6d3076238c70aa1d540f7a`
- **Primary Contribution**: **Joint ICEP** ($\text{JointLower} = \text{MustPermit} \lor \neg\text{MayBlock}$) over conservative future-version domains with zero-trust safe-region certificates.
- **Complementary & Supporting Contributions**: **TG-IPOR / TG-HYBRID** (conservative monitored-endpoint POR + ICEP composition) and **BMRUP** (fixed-order shortest-path DP barrier synthesis over `Model M4`).
- **Supported Scope**: Layer 4 TCP east-west `networking.k8s.io/v1` NetworkPolicy over fixed pod/namespace inventories (excludes `ipBlock`, named ports, `endPort`, UDP/SCTP, dynamic pod churn).
- **Final Experiment Counts (`9,390` CPU Runs)**: `E0` (`1,000`), `E8` (`6,000`), `E1` (`210`), `E2/E3/E6/E11` (`1,920` shared), `E4` (`218`), `E7` (`35`), `E9/E10/E12` (`7`).
- **Principal Correctness**: `1,000/1,000` semantic oracle agreements (`E0`); `6,000/6,000` held-out differential agreements (`E8`, `0` discrepancies, `3,204` counterexamples replayed); `2,801/2,801` Boolean domain checks (`26` strict improvements); `28,224/28,224` domain containment checks (`0` violations); `7/7` recomputed-hash tampered certificates rejected; `77/77` automated tests passing (`89.14%` stmt, `78.27%` branch, `86.40%` combined).
- **Principal Detection (`E1`, `S01–S70`)**: `Final-State-Only` = `23` unsafe, `M1` = `34` unsafe, `M2` = `59` unsafe (**`36` transient violations missed by final-state-only**, **`25` missed by M1**, `|Final - M2| = 0`).
- **Joint ICEP Precision (`E11`, `20` Class H instances)**: `TG-ENV-BASIC` = `729` states, `1,164.25 ms`, `324` leaf certs vs `TG-ENV-JOINT` = **`1` state, `1.20 ms`** (**970x speedup**).
- **State Reduction & Runtime (`E2/E3`, `100` SAFE instances)**: `TG-EXACT` = `729` states, `1,226.68 ms`, `878.29 KB` (`tracemalloc` heap) vs `TG-ENV-JOINT` = **`1` state (`99.86%` reduction), `1.21 ms` (`1,015.67x` median paired speedup, 95% CI `[986.40x, 1036.88x]`), `6.24 KB`**.
- **Robust Planning (`E4`, `109` unique scenarios)**: `109/109 (100%)` agreement (`83/83` feasible with median `1` internal barrier, `26/26` infeasible).
- **Historical Lab (`E5`, `LEGACY_VERSION_DEVELOPMENT_PILOT`)**: Kind v0.27.0 / K8s v1.32.2 / Cilium v1.17.0; `24/24` static C01–C18 conformance; `10` natural trials (`3,379` forbidden / `5,668` required attempts, `NO_VIOLATION_OBSERVED` at `28.1 Hz`); `1` planned trial (`s31_planned_001`, `1,020 ms`, `REVISION_WAIT_COMPLETED`).
- **Negative Results (`E12`)**: `70–84` slowdown cases on early-unsafe instances (`0.20x` min speedup for `TG-HYBRID`); `-37.5%` median paired state penalty (`25–27` vs `17` states) for POR variants on `100` UNSAFE instances; `TG-EXACT` hits `5,000` states / `3.0s` (`UNKNOWN`) at $n \ge 4, w \ge 8$ (`E7`).
- **Main Figures & Tables**: `F01–F14` (PNG + PDF) in `experiments/figures/main/`; `T1–T10` (CSV + MD) in `experiments/tables/main/`.
